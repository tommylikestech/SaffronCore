import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import GnomeDesktop from 'gi://GnomeDesktop';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';

// These actors are in the wallpaper layer, below application windows. They do
// not reserve workspace, intercept application clicks or display invented data.
export class DesktopCards {
    constructor(settings, focus, toggleFocus) {
        this._settings = settings;
        this._interface = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._focus = focus;
        this._signals = [];
        this.actor = new St.BoxLayout({vertical: true, style_class: 'saffroncore-cards'});
        this._pair = new St.BoxLayout({style_class: 'saffroncore-card-pair'});
        this._clock = new St.Label({style_class: 'saffroncore-card-clock'});
        this._day = new St.Label({style_class: 'saffroncore-card-day'});
        this._date = new St.Label({style_class: 'saffroncore-card-date'});
        this._month = new St.Label({style_class: 'saffroncore-card-caption'});
        this._clockCard = this._card('saffroncore-clock-card', 'Clock', 'show-clock-widget', [
            new St.Label({text: 'LOCAL TIME', style_class: 'saffroncore-card-eyebrow'}), this._clock, this._day,
        ], () => Util.spawn(['gnome-clocks']));
        this._pair.add_child(this._clockCard);
        this._calendarCard = this._card('saffroncore-calendar-card', 'Calendar', 'show-calendar-widget', [
            new St.Label({text: 'TODAY', style_class: 'saffroncore-card-eyebrow'}), this._date, this._month,
        ], () => Util.spawn(['gnome-calendar']));
        this._pair.add_child(this._calendarCard);
        this.actor.add_child(this._pair);
        this._focusTime = new St.Label({style_class: 'saffroncore-card-focus-time'});
        this._focusCaption = new St.Label({style_class: 'saffroncore-card-caption'});
        this._focusCard = this._card('saffroncore-focus-card', 'Focus', 'show-focus-widget', [
            new St.Label({text: 'FOCUS', style_class: 'saffroncore-card-eyebrow'}),
            this._focusTime, this._focusCaption,
        ], toggleFocus);
        this.actor.add_child(this._focusCard);
        Main.layoutManager._backgroundGroup.add_child(this.actor);
        // GNOME's fullscreen tracker sets actor.visible itself at login and
        // overview transitions. Keep visibility owned by the widget settings;
        // this background layer already stays below fullscreen windows.
        Main.layoutManager.trackChrome(this.actor, {affectsStruts: false, trackFullscreen: false});
        this._connect(Main.layoutManager, 'monitors-changed', () => this._layout());
        this._connect(Main.sessionMode, 'updated', () => this._layout());
        this._connect(Main.overview, 'showing', () => this._layout());
        this._connect(Main.overview, 'hidden', () => this._layout());
        this._connect(settings, 'changed::show-desktop-cards', () => this._layout());
        this._connect(settings, 'changed::widget-position', () => this._layout());
        this._connect(settings, 'changed::focus-duration', () => this._tick());
        this._connect(this._interface, 'changed::clock-format', () => this._tick());
        for (const key of ['show-clock-widget', 'show-calendar-widget', 'show-focus-widget'])
            this._connect(settings, `changed::${key}`, () => this._layout());
        this._connect(settings, 'changed::focus-until', () => this._tick());
        this._wallClock = new GnomeDesktop.WallClock();
        this._connect(this._wallClock, 'notify::clock', () => this._tick());
        this._layout();
        this._tick();
    }

    _connect(object, signal, callback) { this._signals.push([object, object.connect(signal, callback)]); }

    _card(style, name, setting, children, action) {
        const card = new St.BoxLayout({vertical: true, style_class: `saffroncore-desktop-card ${style}`});
        const header = new St.BoxLayout();
        const title = children.shift();
        title.x_expand = true;
        header.add_child(title);
        const remove = new St.Button({style_class: 'saffroncore-widget-remove', can_focus: true,
            x_align: Clutter.ActorAlign.END, accessible_name: `Remove ${name} widget`,
            child: new St.Icon({icon_name: 'window-close-symbolic', icon_size: 12})});
        remove.connect('clicked', () => this._settings.set_boolean(setting, false));
        header.add_child(remove);
        card.add_child(header);
        const button = new St.Button({style_class: 'saffroncore-widget-open', can_focus: true, accessible_name: `Open ${name}`});
        const content = new St.BoxLayout({vertical: true, style_class: 'saffroncore-card-content'});
        for (const child of children) content.add_child(child);
        button.set_child(content);
        button.connect('clicked', action);
        card.add_child(button);
        return card;
    }

    _layout() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor) return;
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        this._clockCard.visible = this._settings.get_boolean('show-clock-widget');
        this._calendarCard.visible = this._settings.get_boolean('show-calendar-widget');
        this._focusCard.visible = this._settings.get_boolean('show-focus-widget');
        this._pair.visible = this._clockCard.visible || this._calendarCard.visible;
        this.actor.visible = this._settings.get_boolean('show-desktop-cards') &&
            (this._pair.visible || this._focusCard.visible) &&
            !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter && !Main.overview.visible &&
            monitor.width / scale >= 960 && monitor.height / scale >= 650;
        // Leave space for the compact activity row and notification-history row.
        this.actor.set_position(monitor.x + (this._settings.get_string('widget-position') === 'left' ? 20 * scale : monitor.width - 330 * scale), monitor.y + 112 * scale);
        this._tick();
    }

    _tick() {
        if (!this.actor.visible) return;
        const now = GLib.DateTime.new_now_local();
        const twelve = this._interface.get_string('clock-format') === '12h';
        this._clock.text = now.format(twelve ? '%l:%M %p' : '%H:%M').trim();
        this._clock.set_style(twelve ? 'font-size: 18pt;' : null);
        this._day.text = now.format('%A');
        this._date.text = now.format('%e').trim();
        this._month.text = now.format('%B %Y');
        const duration = this._settings.get_int('focus-duration');
        this._focusTime.text = this._focus.active ? this._focus.text : `${duration}:00`;
        this._focusCaption.text = this._focus.active ? 'End focus' : `Start ${duration}-minute timer`;
    }

    refresh() { this._tick(); }

    destroy() {
        for (const [object, id] of this._signals) object.disconnect(id);
        this._wallClock.run_dispose();
        Main.layoutManager.untrackChrome(this.actor);
        this.actor.destroy();
    }
}
