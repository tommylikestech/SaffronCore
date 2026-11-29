import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';

// These actors are in the wallpaper layer, below application windows. They do
// not reserve workspace, intercept application clicks or display invented data.
export class DesktopCards {
    constructor(settings, focus, toggleFocus) {
        this._settings = settings;
        this._focus = focus;
        this._signals = [];
        this.actor = new St.BoxLayout({vertical: true, style_class: 'saffroncore-cards'});
        const pair = new St.BoxLayout({style_class: 'saffroncore-card-pair'});
        this._clock = new St.Label({style_class: 'saffroncore-card-clock'});
        this._day = new St.Label({style_class: 'saffroncore-card-day'});
        this._date = new St.Label({style_class: 'saffroncore-card-date'});
        this._month = new St.Label({style_class: 'saffroncore-card-caption'});
        pair.add_child(this._card('saffroncore-clock-card', 'Open clocks', [
            new St.Label({text: 'LOCAL TIME', style_class: 'saffroncore-card-eyebrow'}), this._clock, this._day,
        ], () => Util.spawn(['gnome-clocks'])));
        pair.add_child(this._card('saffroncore-calendar-card', 'Open calendar', [
            new St.Label({text: 'TODAY', style_class: 'saffroncore-card-eyebrow'}), this._date, this._month,
        ], () => Util.spawn(['gnome-calendar'])));
        this.actor.add_child(pair);
        this._focusTime = new St.Label({style_class: 'saffroncore-card-focus-time'});
        this._focusCaption = new St.Label({style_class: 'saffroncore-card-caption'});
        this.actor.add_child(this._card('saffroncore-focus-card', 'Start or end a 25 minute focus', [
            new St.Label({text: 'A MOMENT FOR YOU', style_class: 'saffroncore-card-eyebrow'}),
            this._focusTime, this._focusCaption,
        ], toggleFocus));
        this.actor.add_child(this._card('saffroncore-personalize-card', 'Personalize SaffronCore', [
            new St.Label({text: 'Make it yours  ↗', style_class: 'saffroncore-card-personalize'}),
        ], () => Util.spawn(['saffroncore-welcome', '--page=appearance'])));
        Main.layoutManager._backgroundGroup.add_child(this.actor);
        Main.layoutManager.trackChrome(this.actor, {affectsStruts: false, trackFullscreen: true});
        this._connect(Main.layoutManager, 'monitors-changed', () => this._layout());
        this._connect(Main.sessionMode, 'updated', () => this._layout());
        this._connect(Main.overview, 'showing', () => this._layout());
        this._connect(Main.overview, 'hidden', () => this._layout());
        this._connect(settings, 'changed::show-desktop-cards', () => this._layout());
        this._connect(settings, 'changed::focus-until', () => this._tick());
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 30, () => {
            this._tick(); return GLib.SOURCE_CONTINUE;
        });
        this._layout();
        this._tick();
    }

    _connect(object, signal, callback) { this._signals.push([object, object.connect(signal, callback)]); }

    _card(style, name, children, action) {
        const button = new St.Button({style_class: `saffroncore-desktop-card ${style}`, can_focus: true, accessible_name: name});
        const content = new St.BoxLayout({vertical: true, style_class: 'saffroncore-card-content'});
        for (const child of children) content.add_child(child);
        button.set_child(content);
        button.connect('clicked', action);
        return button;
    }

    _layout() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor) return;
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        this.actor.visible = this._settings.get_boolean('show-desktop-cards') &&
            !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter && !Main.overview.visible &&
            monitor.width / scale >= 960 && monitor.height / scale >= 650;
        this.actor.set_position(monitor.x + monitor.width - 338 * scale, monitor.y + 76 * scale);
        this._tick();
    }

    _tick() {
        if (!this.actor.visible) return;
        const now = GLib.DateTime.new_now_local();
        this._clock.text = now.format('%H:%M');
        this._day.text = now.format('%A');
        this._date.text = now.format('%e').trim();
        this._month.text = now.format('%B %Y');
        this._focusTime.text = this._focus.active ? this._focus.text : '25:00';
        this._focusCaption.text = this._focus.active ? 'In focus · tap to finish' : 'Less noise. One thing at a time.';
    }

    refresh() { this._tick(); }

    destroy() {
        GLib.Source.remove(this._timer);
        for (const [object, id] of this._signals) object.disconnect(id);
        Main.layoutManager.untrackChrome(this.actor);
        this.actor.destroy();
    }
}
