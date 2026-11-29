import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GnomeDesktop from 'gi://GnomeDesktop';
import Pango from 'gi://Pango';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';

const MEDIA = `<node><interface name="org.mpris.MediaPlayer2.Player">
<method name="PlayPause"/><method name="Next"/><method name="Previous"/>
<property name="PlaybackStatus" type="s" access="read"/>
<property name="Metadata" type="a{sv}" access="read"/>
<property name="CanControl" type="b" access="read"/>
<property name="CanPlay" type="b" access="read"/>
<property name="CanPause" type="b" access="read"/>
<property name="CanGoNext" type="b" access="read"/>
<property name="CanGoPrevious" type="b" access="read"/>
</interface></node>`;
const MediaProxy = Gio.DBusProxy.makeProxyWrapper(MEDIA);
const API = `<node><interface name="org.saffroncore.Productivity1">
<method name="Publish"><arg type="s" direction="in" name="id"/><arg type="s" direction="in" name="title"/>
<arg type="s" direction="in" name="subtitle"/><arg type="s" direction="in" name="icon"/>
<arg type="d" direction="in" name="progress"/><arg type="a{ss}" direction="in" name="actions"/></method>
<method name="Withdraw"><arg type="s" direction="in" name="id"/></method>
<signal name="ActionInvoked"><arg type="s" name="id"/><arg type="s" name="action"/></signal>
<property name="Version" type="u" access="read"/>
</interface></node>`;
const PATH = '/org/saffroncore/Productivity';
const CONTROLS = /[\x00-\x1f\x7f-\x9f\u2028\u2029]/;
function mediaText(value, limit) { return value.replace(/[\x00-\x1f\x7f-\x9f\u2028\u2029]/g, ' ').slice(0, limit); }

export class ProductivityBar {
    constructor(settings, focus, toggleFocus) {
        this._settings = settings;
        this._focus = focus;
        this._toggleFocus = toggleFocus;
        this._players = new Map();
        this._providers = new Map();
        this._pendingPlayers = new Set();
        this._signals = [];
        this._cancel = new Gio.Cancellable();
        this._selection = 0;
        this._dead = false;
        this._refresh = 0;
        this.actor = new St.BoxLayout({style_class: 'saffroncore-productivity', reactive: true, accessible_name: 'Productivity Bar'});
        // A transparent edge-connected container reserves work area. The glass
        // itself floats below the edge without covering maximized title bars.
        this._chrome = new St.Bin({child: this.actor, style: 'padding-top: 12px; padding-bottom: 10px;'});
        Main.layoutManager.addChrome(this._chrome, {affectsStruts: true, trackFullscreen: true});
        this._struts = true;
        this._clock = new GnomeDesktop.WallClock();
        this._connect(this._clock, 'notify::clock', () => this._render());
        this._connect(Main.layoutManager, 'monitors-changed', () => this._layout());
        this._connect(Main.sessionMode, 'updated', () => this._layout());
        this._connect(settings, 'changed::show-productivity-bar', () => this._layout());
        this._exported = Gio.DBusExportedObject.wrapJSObject(API, this);
        this._exported.export(Gio.DBus.session, PATH);
        this._nameId = Gio.bus_own_name_on_connection(Gio.DBus.session, 'org.saffroncore.Productivity', Gio.BusNameOwnerFlags.NONE, null, null);
        this._busSignal = Gio.DBus.session.signal_subscribe('org.freedesktop.DBus', 'org.freedesktop.DBus',
            'NameOwnerChanged', '/org/freedesktop/DBus', null, Gio.DBusSignalFlags.NONE,
            (_bus, _sender, _path, _interface, _signal, parameters) => {
                const [name, oldOwner, owner] = parameters.deepUnpack();
                if (name.startsWith('org.mpris.MediaPlayer2.')) {
                    if (oldOwner) this._removePlayer(name);
                    if (owner) this._addPlayer(name);
                }
                if (!owner) {
                    for (const [key, item] of this._providers)
                        if (item.owner === name) this._providers.delete(key);
                    this.queueRender();
                }
            });
        Gio.DBus.session.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'ListNames',
            null, new GLib.VariantType('(as)'), Gio.DBusCallFlags.NONE, 3000, this._cancel, (connection, result) => {
                try {
                    const [names] = connection.call_finish(result).deepUnpack();
                    if (!this._dead) names.filter(name => name.startsWith('org.mpris.MediaPlayer2.')).forEach(name => this._addPlayer(name));
                } catch (error) { if (!this._dead) console.warn(`SaffronCore media discovery: ${error.message}`); }
            });
        this._layout();
    }

    get Version() { return 1; }
    _connect(object, signal, callback) { this._signals.push([object, object.connect(signal, callback)]); }

    PublishAsync([id, title, subtitle, icon, progress, actions], invocation) {
        const owner = invocation.get_sender();
        const key = `${owner}\n${id}`;
        const invalid = !/^[a-zA-Z0-9_.-]{1,64}$/.test(id) || !title.trim() || title.length > 80 || CONTROLS.test(title) ||
            subtitle.length > 140 || CONTROLS.test(subtitle) || !/^[a-zA-Z0-9_.-]{1,80}$/.test(icon) || !Number.isFinite(progress) ||
            progress < -1 || progress > 1 || Object.keys(actions).length > 2 ||
            Object.entries(actions).some(([action, label]) => !/^[a-zA-Z0-9_.-]{1,32}$/.test(action) || !label.trim() || label.length > 24 || CONTROLS.test(label));
        let error = invalid ? 'Invalid activity fields' : null;
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter) error = 'The session is locked';
        if (!this._providers.has(key) && (this._providers.size >= 8 ||
            [...this._providers.values()].filter(item => item.owner === owner).length >= 2)) error = 'Activity limit reached';
        const now = GLib.get_monotonic_time();
        if (this._providers.has(key) && now - this._providers.get(key).updated < 100000) error = 'Publish at most ten times per second';
        if (error) {
            invocation.return_dbus_error('org.saffroncore.Productivity1.Rejected', error);
            return;
        }
        this._providers.set(key, {id, title, subtitle, icon, progress, actions, owner, updated: now});
        invocation.return_value(null);
        this.queueRender();
    }

    WithdrawAsync([id], invocation) {
        this._providers.delete(`${invocation.get_sender()}\n${id}`);
        invocation.return_value(null);
        this.queueRender();
    }

    _addPlayer(name) {
        if (this._players.has(name) || this._pendingPlayers.has(name) || this._players.size + this._pendingPlayers.size >= 16) return;
        this._pendingPlayers.add(name);
        new MediaProxy(Gio.DBus.session, name, '/org/mpris/MediaPlayer2', (proxy, error) => {
            this._pendingPlayers.delete(name);
            if (error || this._dead || !proxy.g_name_owner) { proxy?.run_dispose(); return; }
            const signal = proxy.connect('g-properties-changed', () => this.queueRender());
            this._players.set(name, {proxy, signal});
            this.queueRender();
        }, this._cancel);
    }

    _removePlayer(name) {
        const player = this._players.get(name);
        if (!player) return;
        player.proxy.disconnect(player.signal);
        player.proxy.run_dispose();
        this._players.delete(name);
        this.queueRender();
    }

    queueRender() {
        if (this._dead || this._refresh) return;
        this._refresh = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 100, () => {
            this._refresh = 0;
            if (!this._dead) this._render();
            return GLib.SOURCE_REMOVE;
        });
    }

    _button(icon, label, action, enabled = true) {
        const button = new St.Button({style_class: 'productivity-control', can_focus: enabled, reactive: enabled,
            accessible_name: label, opacity: enabled ? 255 : 70,
            child: new St.Icon({icon_name: icon, icon_size: 15})});
        button.connect('clicked', action);
        return button;
    }

    _mediaCommand(proxy, command) {
        if (Main.sessionMode.isLocked) return;
        proxy.call(command, null, Gio.DBusCallFlags.NONE, 3000, this._cancel, (connection, result) => {
            try { connection.call_finish(result); }
            catch (error) { if (!this._dead) Main.notify('SaffronCore', `The media player did not respond: ${error.message}`); }
        });
    }

    _layout() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor) return;
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        this.actor.visible = this._settings.get_boolean('show-productivity-bar') && !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter;
        this._chrome.visible = this.actor.visible;
        if (this._struts !== this.actor.visible) {
            Main.layoutManager.untrackChrome(this._chrome);
            Main.layoutManager.trackChrome(this._chrome, {affectsStruts: this.actor.visible, trackFullscreen: true});
            this._struts = this.actor.visible;
        }
        const width = Math.min(490, monitor.width / scale - 32);
        this.actor.set_style(`width: ${width}px;`);
        this._chrome.set_position(monitor.x + monitor.width - (width + 40) * scale, monitor.y);
        this._render();
    }

    _render() {
        if (!this.actor.visible || this._dead) return;
        this.actor.destroy_all_children();
        const clock = new St.Label({text: GLib.DateTime.new_now_local().format('%H:%M'), style_class: 'productivity-clock', y_align: Clutter.ActorAlign.CENTER});
        this.actor.add_child(clock);
        const media = [...this._players.values()].map(item => item.proxy).filter(proxy => proxy.CanControl && (proxy.CanPlay || proxy.CanPause))
            .sort((a, b) => Number(b.PlaybackStatus === 'Playing') - Number(a.PlaybackStatus === 'Playing'));
        const items = [...media.map(proxy => ({proxy})), ...this._providers.values()];
        if (this._focus.active) items.push({focus: true});
        this._selection %= Math.max(1, items.length);
        const item = items[this._selection];
        let title = 'Productivity Bar';
        let subtitle = 'A little room to get things done';
        let icon = 'saffroncore-notes';
        if (item?.proxy) {
            const metadata = item.proxy.Metadata ?? {};
            const track = metadata['xesam:title']?.deepUnpack();
            const artists = metadata['xesam:artist']?.deepUnpack();
            title = typeof track === 'string' ? mediaText(track, 120) : 'Now playing';
            subtitle = Array.isArray(artists) ? mediaText(artists.filter(artist => typeof artist === 'string').join(', '), 140) : item.proxy.PlaybackStatus;
            icon = 'audio-x-generic-symbolic';
        } else if (item?.focus) {
            title = 'Focus'; subtitle = `${this._focus.text} remaining`; icon = 'saffroncore-focus-symbolic';
        } else if (item) {
            title = item.title;
            subtitle = item.progress < 0 ? item.subtitle : `${Math.round(item.progress * 100)}% · ${item.subtitle}`;
            icon = item.icon;
        }
        this.actor.add_child(new St.Icon({icon_name: icon, icon_size: 26, y_align: Clutter.ActorAlign.CENTER}));
        const words = new St.BoxLayout({vertical: true, x_expand: true, y_align: Clutter.ActorAlign.CENTER});
        const heading = new St.Label({text: title, style_class: 'productivity-title'});
        const detail = new St.Label({text: subtitle, style_class: 'productivity-detail'});
        heading.clutter_text.ellipsize = Pango.EllipsizeMode.END;
        detail.clutter_text.ellipsize = Pango.EllipsizeMode.END;
        words.add_child(heading); words.add_child(detail);
        this.actor.add_child(words);
        if (item?.proxy) {
            const proxy = item.proxy;
            this.actor.add_child(this._button('media-skip-backward-symbolic', 'Previous track', () => this._mediaCommand(proxy, 'Previous'), proxy.CanGoPrevious));
            this.actor.add_child(this._button(proxy.PlaybackStatus === 'Playing' ? 'media-playback-pause-symbolic' : 'media-playback-start-symbolic',
                'Play or pause', () => this._mediaCommand(proxy, 'PlayPause'), proxy.PlaybackStatus === 'Playing' ? proxy.CanPause : proxy.CanPlay));
            this.actor.add_child(this._button('media-skip-forward-symbolic', 'Next track', () => this._mediaCommand(proxy, 'Next'), proxy.CanGoNext));
        } else if (item?.focus) {
            this.actor.add_child(this._button('media-playback-stop-symbolic', 'End focus', this._toggleFocus));
        } else if (item) {
            for (const [action, label] of Object.entries(item.actions)) {
                const button = new St.Button({label, style_class: 'productivity-action', can_focus: true});
                button.connect('clicked', () => {
                    if (!Main.sessionMode.isLocked)
                        Gio.DBus.session.emit_signal(item.owner, PATH, 'org.saffroncore.Productivity1', 'ActionInvoked', new GLib.Variant('(ss)', [item.id, action]));
                });
                this.actor.add_child(button);
            }
        } else {
            this.actor.add_child(this._button('document-new-symbolic', 'Open SaffronCore Notes', () => Util.spawn(['saffroncore-notes'])));
        }
        if (items.length > 1)
            this.actor.add_child(this._button('view-more-symbolic', 'Next activity', () => { this._selection++; this._render(); }));
    }

    destroy() {
        this._dead = true;
        this._cancel.cancel();
        if (this._refresh) GLib.Source.remove(this._refresh);
        for (const [object, id] of this._signals) object.disconnect(id);
        Gio.DBus.session.signal_unsubscribe(this._busSignal);
        this._exported.unexport();
        Gio.bus_unown_name(this._nameId);
        for (const name of this._players.keys()) this._removePlayer(name);
        this._providers.clear();
        this._clock.run_dispose();
        Main.layoutManager.removeChrome(this._chrome);
        this._chrome.destroy();
    }
}
