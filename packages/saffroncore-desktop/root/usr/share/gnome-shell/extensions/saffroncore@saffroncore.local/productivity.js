import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GnomeDesktop from 'gi://GnomeDesktop';
import Meta from 'gi://Meta';
import Pango from 'gi://Pango';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';
import {barPresentation} from './layout.js';
import {MediaArtwork} from './artwork.js';
import {RevealMotion, animateIn} from './motion.js';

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
        this._notificationSources = new Map();
        this._cancel = new Gio.Cancellable();
        this._selection = 0;
        this._dead = false;
        this._refresh = 0;
        this._expanded = false;
        this._interface = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this.actor = new St.BoxLayout({vertical: true, style_class: 'saffroncore-productivity', reactive: true, accessible_name: 'Productivity Bar'});
        this._connect(this.actor, 'destroy', () => { this._dead = true; });
        this._revealed = false;
        this._showTimer = this._hideTimer = 0;
        this._chrome = new St.Bin({child: this.actor, reactive: true, track_hover: true,
            style: 'padding-top: 6px; padding-bottom: 4px;'});
        this._motion = new RevealMotion(this._chrome, {scaleX: 0.08, scaleY: 0.28});
        this._artwork = new MediaArtwork();
        this._orb = new St.Button({style_class: 'saffroncore-orb-hit', reactive: true, track_hover: true,
            can_focus: true, accessible_name: 'Expand Productivity Bar',
            child: new St.Widget({style_class: 'saffroncore-orb'})});
        Main.layoutManager.addChrome(this._orb, {affectsStruts: false, trackFullscreen: false});
        this._orbMotion = new RevealMotion(this._orb);
        this._connect(this._orb, 'notify::hover', () => this._edgeHover());
        this._connect(this._orb, 'clicked', () => this.reveal());
        this._edge = new St.Widget({reactive: true, track_hover: true, accessible_name: 'Reveal Productivity Bar'});
        // Overlay only: hidden controls must not leave an empty strip above apps.
        // Own visibility, including fullscreen, so GNOME cannot re-show a
        // disabled bar or its input edge during startup/overview transitions.
        Main.layoutManager.addChrome(this._chrome, {affectsStruts: false, trackFullscreen: false});
        Main.layoutManager.addChrome(this._edge, {affectsStruts: false, trackFullscreen: false});
        this._connect(this._edge, 'notify::hover', () => this._edgeHover());
        this._connect(this._chrome, 'notify::hover', () => {
            if (this._chrome.hover) this._revealed = true;
            this._queueHide();
        });
        this._connect(global.stage, 'notify::key-focus', () => this._queueHide());
        this._connect(global.display, 'notify::focus-window', () => this._focusChanged());
        this._connect(global.display, 'in-fullscreen-changed', () => this._syncVisibility());
        this._connect(global.workspace_manager, 'active-workspace-changed', () => this._focusChanged());
        this._connect(Main.overview, 'showing', () => this._layout());
        this._connect(Main.overview, 'hidden', () => this._layout());
        for (const name of ['quickSettings', 'dateMenu'])
            this._connect(Main.panel.statusArea[name].menu, 'open-state-changed', () => this._syncVisibility());
        this._connect(this.actor, 'key-press-event', (_actor, event) => {
            if (event.get_key_symbol() !== Clutter.KEY_Escape) return Clutter.EVENT_PROPAGATE;
            this._expanded = false;
            global.stage.set_key_focus(null);
            this._revealed = false;
            this._syncVisibility();
            return Clutter.EVENT_STOP;
        });
        this._clock = new GnomeDesktop.WallClock();
        this._connect(Main.messageTray, 'source-added', (_tray, source) => this._watchNotifications(source));
        this._connect(Main.messageTray, 'source-removed', (_tray, source) => {
            const signal = this._notificationSources.get(source);
            if (signal) source.disconnect(signal);
            this._notificationSources.delete(source);
            this.queueRender();
        });
        for (const source of Main.messageTray.getSources()) this._watchNotifications(source);
        this._connect(this._clock, 'notify::clock', () => this.queueRender());
        this._connect(this._interface, 'changed::clock-format', () => this._render());
        this._connect(Main.layoutManager, 'monitors-changed', () => this._layout());
        this._connect(Main.sessionMode, 'updated', () => this._layout());
        this._connect(settings, 'changed::show-productivity-bar', () => this._layout());
        this._connect(settings, 'changed::productivity-auto-hide', () => this._layout());
        this._connect(settings, 'changed::productivity-position', () => this._layout());
        this._connect(settings, 'changed::productivity-opacity', () => this._layout());
        this._connect(settings, 'changed::productivity-artwork', () => {
            this._artwork.clear(); this._structure = null; this.queueRender();
        });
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
                    let removed = false;
                    for (const [key, item] of this._providers)
                        if (item.owner === name) { this._providers.delete(key); removed = true; }
                    if (removed) this.queueRender();
                }
            });
        Gio.DBus.session.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'ListNames',
            null, new GLib.VariantType('(as)'), Gio.DBusCallFlags.NONE, 3000, this._cancel, (connection, result) => {
                try {
                    const [names] = connection.call_finish(result).deepUnpack();
                    if (!this._dead) names.filter(name => name.startsWith('org.mpris.MediaPlayer2.')).forEach(name => this._addPlayer(name));
                } catch (error) { if (!this._dead) console.warn(`SaffronCore media discovery: ${error.message}`); }
            });
        this._focusChanged();
        this._layout();
    }

    get Version() { return 1; }
    _connect(object, signal, callback) { this._signals.push([object, object.connect(signal, callback)]); }

    _watchNotifications(source) {
        if (this._notificationSources.has(source)) return;
        this._notificationSources.set(source, source.connect('notify::count', () => this.queueRender()));
        this.queueRender();
    }

    _notificationCount() {
        return [...this._notificationSources.keys()].reduce((total, source) => total + source.count, 0);
    }

    _openNotifications() {
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter || Main.overview.visible) return;
        // Use the existing scrollable history, keeping original actions, dismiss,
        // Clear, DND and privacy behavior. Do not create a second notification store.
        Main.panel.statusArea.dateMenu.menu.open();
    }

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
        if (this._dead) return;
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor) return;
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const width = Math.min(330, monitor.width / scale - 48);
        const opacity = this._settings.get_int('productivity-opacity') / 100;
        this.actor.set_style(`width: ${width}px; background-color: rgba(12, 15, 21, ${opacity});`);
        this._orb.child.set_style(`background-color: rgba(0, 0, 0, ${opacity});`);
        const total = (width + 22) * scale;
        const position = this._settings.get_string('productivity-position');
        const x = position === 'left' ? 12 * scale : position === 'center' ? (monitor.width - total) / 2 : monitor.width - total - 12 * scale;
        this._chrome.set_position(monitor.x + Math.max(0, x), monitor.y);
        const orbX = position === 'left' ? 12 * scale : position === 'center' ? (monitor.width - 44 * scale) / 2 : monitor.width - 56 * scale;
        this._orb.set_position(monitor.x + orbX, monitor.y);
        this._orb.set_size(44 * scale, 44 * scale);
        const pivot = position === 'left' ? 0 : position === 'center' ? 0.5 : 1;
        this._chrome.set_pivot_point(pivot, 0);
        this._edge.set_position(monitor.x, monitor.y);
        this._edge.set_size(monitor.width, Math.max(2, 3 * scale));
        this._revealed = false;
        this._syncVisibility();
    }

    _focusChanged() {
        if (this._window && this._windowSignal) this._window.disconnect(this._windowSignal);
        this._window = global.display.focus_window;
        this._windowSignal = this._window?.connect('notify::minimized', () => this._syncVisibility()) ?? 0;
        this._revealed = false;
        this._syncVisibility();
    }

    _focused() {
        if (this._dead) return false;
        const actor = global.stage.get_key_focus();
        return !!actor && this.actor.contains(actor);
    }

    _syncVisibility() {
        if (this._dead) return;
        const enabled = this._settings.get_boolean('show-productivity-bar');
        const locked = Main.sessionMode.isLocked || Main.sessionMode.isGreeter ||
            !!Main.layoutManager.primaryMonitor?.inFullscreen ||
            ['quickSettings', 'dateMenu'].some(name => Main.panel.statusArea[name].menu.isOpen);
        const window = global.display.focus_window;
        const desktop = !window || window.minimized || window.get_window_type() === Meta.WindowType.DESKTOP;
        this._edge.visible = enabled && !locked && !Main.overview.visible;
        const presentation = barPresentation({enabled, locked, overview: Main.overview.visible,
            autoHide: this._settings.get_boolean('productivity-auto-hide'), desktop,
            revealed: this._revealed, focused: this._focused(), notification: this._notificationActive});
        this._presentation = presentation;
        const visible = presentation === 'expanded';
        this._orbMotion.setVisible(presentation === 'orb', locked || Main.overview.visible || !enabled || this._notificationActive);
        this._visible = visible;
        this._motion.setVisible(visible && !this._notificationActive,
            locked || Main.overview.visible || !enabled || this._notificationActive);
        if (visible) this.actor.show();
        if (!visible) this._expanded = false;
        if (visible) this._render();
    }

    _edgeHover() {
        if (this._showTimer) GLib.Source.remove(this._showTimer);
        this._showTimer = 0;
        if (this._edge.hover || this._orb.hover) {
            if (this._hideTimer) GLib.Source.remove(this._hideTimer);
            this._hideTimer = 0;
            this._showTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 130, () => {
                this._showTimer = 0;
                if (!this._dead && (this._edge.hover || this._orb.hover)) { this._revealed = true; this._syncVisibility(); }
                return GLib.SOURCE_REMOVE;
            });
        } else this._queueHide();
    }

    _queueHide() {
        if (this._hideTimer) GLib.Source.remove(this._hideTimer);
        this._hideTimer = 0;
        if (this._dead || this._edge.hover || this._orb.hover || this._chrome.hover || this._focused()) return;
        this._hideTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 450, () => {
            this._hideTimer = 0;
            if (!this._dead && !this._edge.hover && !this._orb.hover && !this._chrome.hover && !this._focused()) {
                this._revealed = false;
                this._syncVisibility();
            }
            return GLib.SOURCE_REMOVE;
        });
    }

    reveal() {
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter || !this._settings.get_boolean('show-productivity-bar')) return;
        Main.overview.hide();
        this._revealed = true;
        this._syncVisibility();
        this.actor.navigate_focus(null, St.DirectionType.TAB_FORWARD, false);
    }

    setNotificationActive(active) {
        this._notificationActive = active;
        if (active) this._expanded = false;
        this._syncVisibility();
    }

    _render() {
        if (this._dead || !this._visible) return;
        const time = GLib.DateTime.new_now_local().format(this._interface.get_string('clock-format') === '12h' ? '%l:%M %p' : '%H:%M').trim();
        const media = [...this._players.values()].map(item => item.proxy).filter(proxy => proxy.CanControl && (proxy.CanPlay || proxy.CanPause))
            .sort((a, b) => Number(b.PlaybackStatus === 'Playing') - Number(a.PlaybackStatus === 'Playing'));
        const items = [...media.map(proxy => ({proxy})), ...this._providers.values()];
        if (this._focus.active) items.push({focus: true});
        this._selection %= Math.max(1, items.length);
        const item = items[this._selection];
        let title = 'No active tasks';
        let subtitle = '';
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
        if (!item?.proxy) this._expanded = false;
        const proxy = item?.proxy;
        const art = this._settings.get_boolean('productivity-artwork') ? proxy?.Metadata?.['mpris:artUrl']?.deepUnpack() : '';
        const artUrl = typeof art === 'string' ? art.slice(0, 4096) : '';
        const structure = JSON.stringify([proxy?.g_name_owner ?? item?.owner ?? '', proxy?.g_name ?? item?.id ?? '',
            !!item?.focus, icon, artUrl, !!subtitle, this._expanded, items.length,
            proxy ? [proxy.PlaybackStatus, proxy.CanPause, proxy.CanPlay, proxy.CanGoPrevious, proxy.CanGoNext] : item?.actions ?? {}]);
        if (structure === this._structure) {
            this._notificationLabel.text = `Notifications · ${this._notificationCount()}`;
            this._clockLabel.text = time;
            this._heading.text = title;
            if (subtitle) this._detail.text = subtitle;
            if (this._expandedTitle) this._expandedTitle.text = title;
            if (this._expandedArtist) this._expandedArtist.text = subtitle;
            return;
        }
        this._structure = structure;
        const focused = this._focused() ? global.stage.get_key_focus()?.accessible_name : null;
        const expanding = this._expanded && !this._expandedTitle;
        this._expandedTitle = this._expandedArtist = null;
        this.actor.destroy_all_children();
        const row = new St.BoxLayout({style_class: 'productivity-row', x_expand: true});
        this.actor.add_child(row);
        this._clockLabel = new St.Label({text: time, style_class: 'productivity-clock', y_align: Clutter.ActorAlign.CENTER});
        row.add_child(this._clockLabel);
        const cover = new St.Icon({icon_name: icon, icon_size: item?.proxy ? 36 : 18,
            style_class: 'productivity-cover', y_align: Clutter.ActorAlign.CENTER});
        row.add_child(cover);
        this._artwork.set(artUrl, cover);
        const words = new St.BoxLayout({vertical: true, x_expand: true, y_align: Clutter.ActorAlign.CENTER});
        const heading = new St.Label({text: title, style_class: 'productivity-title'});
        const detail = new St.Label({text: subtitle, style_class: 'productivity-detail'});
        this._heading = heading;
        this._detail = detail;
        heading.clutter_text.ellipsize = Pango.EllipsizeMode.END;
        detail.clutter_text.ellipsize = Pango.EllipsizeMode.END;
        words.add_child(heading);
        if (subtitle) words.add_child(detail);
        else { detail.destroy(); this._detail = null; }
        if (item?.proxy) {
            const expand = new St.Button({child: words, x_expand: true, can_focus: true,
                style_class: 'productivity-track', accessible_name: 'Toggle media controls'});
            expand.connect('clicked', () => { this._expanded = !this._expanded; this._render(); });
            row.add_child(expand);
        } else {
            this._expanded = false;
            row.add_child(words);
        }
        if (item?.proxy) {
            const proxy = item.proxy;
            row.add_child(this._button(proxy.PlaybackStatus === 'Playing' ? 'media-playback-pause-symbolic' : 'media-playback-start-symbolic',
                'Play or pause', () => this._mediaCommand(proxy, 'PlayPause'), proxy.PlaybackStatus === 'Playing' ? proxy.CanPause : proxy.CanPlay));
            if (this._expanded) {
                const expanded = new St.BoxLayout({vertical: true, style_class: 'productivity-expanded'});
                const name = new St.Label({text: title, style_class: 'productivity-expanded-title'});
                this._expandedTitle = name;
                name.clutter_text.ellipsize = Pango.EllipsizeMode.END;
                expanded.add_child(name);
                const artist = new St.Label({text: subtitle, style_class: 'productivity-detail'});
                this._expandedArtist = artist;
                artist.clutter_text.ellipsize = Pango.EllipsizeMode.END;
                expanded.add_child(artist);
                const controls = new St.BoxLayout({style_class: 'productivity-controls', x_align: Clutter.ActorAlign.CENTER});
                controls.add_child(this._button('media-skip-backward-symbolic', 'Previous track', () => this._mediaCommand(proxy, 'Previous'), proxy.CanGoPrevious));
                controls.add_child(this._button(proxy.PlaybackStatus === 'Playing' ? 'media-playback-pause-symbolic' : 'media-playback-start-symbolic',
                    'Pause or resume media', () => this._mediaCommand(proxy, 'PlayPause'), proxy.PlaybackStatus === 'Playing' ? proxy.CanPause : proxy.CanPlay));
                controls.add_child(this._button('media-skip-forward-symbolic', 'Next track', () => this._mediaCommand(proxy, 'Next'), proxy.CanGoNext));
                expanded.add_child(controls);
                this.actor.add_child(expanded);
                if (expanding) animateIn(expanded, {y: -4, duration: 130});
            }
        } else if (item?.focus) {
            row.add_child(this._button('media-playback-stop-symbolic', 'End focus', this._toggleFocus));
        } else if (item) {
            for (const [action, label] of Object.entries(item.actions)) {
                const caption = new St.Label({text: label});
                caption.clutter_text.ellipsize = Pango.EllipsizeMode.END;
                const button = new St.Button({child: caption, accessible_name: label,
                    style_class: 'productivity-action', style: 'max-width: 70px;', can_focus: true});
                button.connect('clicked', () => {
                    if (!Main.sessionMode.isLocked)
                        Gio.DBus.session.emit_signal(item.owner, PATH, 'org.saffroncore.Productivity1', 'ActionInvoked', new GLib.Variant('(ss)', [item.id, action]));
                });
                row.add_child(button);
            }
        } else {
            row.add_child(this._button('document-new-symbolic', 'Open SaffronCore Notes', () => Util.spawn(['saffroncore-notes'])));
        }
        if (items.length > 1)
            row.add_child(this._button('view-more-symbolic', 'Next activity', () => { this._selection++; this._render(); }));
        const notifications = new St.BoxLayout({style_class: 'productivity-notification-row', x_expand: true});
        notifications.add_child(new St.Icon({icon_name: 'preferences-system-notifications-symbolic', icon_size: 14,
            y_align: Clutter.ActorAlign.CENTER}));
        this._notificationLabel = new St.Label({text: `Notifications · ${this._notificationCount()}`,
            x_expand: true, y_align: Clutter.ActorAlign.CENTER});
        notifications.add_child(this._notificationLabel);
        notifications.add_child(new St.Icon({icon_name: 'go-next-symbolic', icon_size: 12,
            y_align: Clutter.ActorAlign.CENTER}));
        this._notificationButton = new St.Button({child: notifications, x_expand: true, can_focus: true,
            style_class: 'productivity-notifications', accessible_name: 'Open notification history'});
        this._notificationButton.connect('clicked', () => this._openNotifications());
        this.actor.add_child(this._notificationButton);
        if (focused) {
            const find = actor => actor.get_children().flatMap(child => [child, ...find(child)]);
            const replacement = find(this.actor).find(child => child.can_focus && child.accessible_name === focused);
            if (replacement) replacement.grab_key_focus();
        }
    }

    destroy() {
        this._dead = true;
        this._motion.destroy();
        this._orbMotion.destroy();
        this._artwork.destroy();
        Main.layoutManager.removeChrome(this._orb);
        this._orb.destroy();
        this._cancel.cancel();
        if (this._refresh) GLib.Source.remove(this._refresh);
        if (this._showTimer) GLib.Source.remove(this._showTimer);
        if (this._hideTimer) GLib.Source.remove(this._hideTimer);
        if (this._window && this._windowSignal) this._window.disconnect(this._windowSignal);
        for (const [object, id] of this._signals) object.disconnect(id);
        for (const [source, signal] of this._notificationSources) source.disconnect(signal);
        this._notificationSources.clear();
        Gio.DBus.session.signal_unsubscribe(this._busSignal);
        this._exported.unexport();
        Gio.bus_unown_name(this._nameId);
        for (const name of this._players.keys()) this._removePlayer(name);
        this._providers.clear();
        this._clock.run_dispose();
        Main.layoutManager.removeChrome(this._chrome);
        Main.layoutManager.removeChrome(this._edge);
        this._edge.destroy();
        this._chrome.destroy();
    }
}
