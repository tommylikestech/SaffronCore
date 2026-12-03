import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import GnomeDesktop from 'gi://GnomeDesktop';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as AuthPrompt from 'resource:///org/gnome/shell/gdm/authPrompt.js';
import * as UnlockDialog from 'resource:///org/gnome/shell/ui/unlockDialog.js';

let welcomed = false;

// Presentation only. The original GDM AuthPrompt continues to own the password
// entry, PAM conversation, sensitivity, retries, errors and authentication result.
export class Greeting {
    constructor() {
        this._settings = new Gio.Settings({schema_id: 'org.gnome.shell.extensions.saffroncore'});
        this._interface = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._lockClocks = new Map();
        this._settingIds = [];
        for (const key of ['lock-clock-style', 'lock-clock-size', 'lock-show-date', 'lock-show-greeting', 'lock-glass-opacity'])
            this._settingIds.push(this._settings.connect(`changed::${key}`, () => this._apply()));
        this._formatId = this._interface.connect('changed::clock-format', () => this._tick());
        this._prompts = new Map();
        this._injections = new InjectionManager();
        this._clock = new GnomeDesktop.WallClock();
        this._clockId = this._clock.connect('notify::clock', () => this._tick());
        const decoration = this;
        this._injections.overrideMethod(UnlockDialog.UnlockDialog.prototype, '_init', original => function(...args) {
            original.apply(this, args);
            decoration._decorateClock(this._clock);
        });
        this._decorateClock(Main.screenShield?._dialog?._clock);
        this._injections.overrideMethod(AuthPrompt.AuthPrompt.prototype, 'setUser', original => function(user) {
            original.call(this, user);
            decoration._decorate(this, user);
        });
        const prompt = Main.screenShield?._dialog?._authPrompt;
        if (prompt) this._decorate(prompt, prompt._userWell.get_child()?._user ?? null);
        Main.layoutManager.uiGroup.add_style_class_name('saffroncore-greeting-theme');
    }

    _decorate(prompt, user) {
        let item = this._prompts.get(prompt);
        if (!item) {
            const header = new St.BoxLayout({vertical: true, style_class: 'saffroncore-auth-header', x_align: Clutter.ActorAlign.CENTER});
            const clock = new St.Widget({layout_manager: new Clutter.BinLayout(), style_class: 'saffroncore-auth-clock'});
            const glass = new St.Widget({style_class: 'saffroncore-auth-glass', x_expand: true, y_expand: true});
            glass.add_effect_with_name('saffroncore-frost', new Shell.BlurEffect({mode: Shell.BlurMode.BACKGROUND, radius: 28, brightness: 1.0}));
            clock.add_child(glass);
            const time = new St.Label({style_class: 'saffroncore-auth-time', x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER});
            clock.add_child(time);
            header.add_child(clock);
            const date = new St.Label({style_class: 'saffroncore-auth-date', x_align: Clutter.ActorAlign.CENTER});
            header.add_child(date);
            header.add_child(new St.Icon({icon_name: 'saffroncore', icon_size: 32, x_align: Clutter.ActorAlign.CENTER}));
            const greeting = new St.Label({style_class: 'saffroncore-auth-hello', x_align: Clutter.ActorAlign.CENTER});
            header.add_child(greeting);
            prompt.insert_child_at_index(header, 0);
            prompt.add_style_class_name('saffroncore-auth');
            item = {header, clock, glass, time, date, greeting, name: '', wasVisible: prompt._userWell.visible};
            item.verifiedId = prompt._userVerifier.connect('verification-complete', () => {
                greeting.text = item.name ? `Welcome, ${item.name}` : 'Welcome';
            });
            item.destroyId = prompt.connect('destroy', () => this._prompts.delete(prompt));
            this._prompts.set(prompt, item);
        }
        item.name = (user?.get_real_name() || user?.get_user_name() || '').slice(0, 80);
        item.greeting.text = item.name ? `Hello, ${item.name}` : 'Hello';
        prompt._userWell.hide();
        this._apply();
        this._tick();
    }

    _decorateClock(clock) {
        if (!clock || this._lockClocks.has(clock)) return;
        const item = {timeStyle: clock._time.get_style(), dateVisible: clock._date.visible};
        item.destroyId = clock.connect('destroy', () => this._lockClocks.delete(clock));
        this._lockClocks.set(clock, item);
        this._apply();
    }

    _apply() {
        const size = this._settings.get_int('lock-clock-size');
        const glass = this._settings.get_string('lock-clock-style') === 'glass';
        const opacity = this._settings.get_int('lock-glass-opacity') / 100;
        const date = this._settings.get_boolean('lock-show-date');
        const greeting = this._settings.get_boolean('lock-show-greeting');
        for (const item of this._prompts.values()) {
            item.time.set_style(`font-size: ${size}pt; font-weight: ${glass ? 300 : 400};`);
            item.clock.set_style(`width: ${size * 5.5 + 48}px; height: ${size * 1.6 + 22}px;`);
            item.glass.visible = glass;
            item.glass.set_style(`background-color: rgba(222, 232, 255, ${opacity});`);
            item.date.visible = date;
            item.greeting.visible = greeting;
        }
        for (const clock of this._lockClocks.keys()) {
            clock._time.set_style(`font-size: ${size}pt; font-weight: ${glass ? 300 : 400}; padding: 12px 32px; border-radius: 28px;` +
                (glass ? ` background-color: rgba(222, 232, 255, ${opacity}); border: 1px solid rgba(235, 242, 255, .25);` : ''));
            clock._date.visible = date;
        }
    }

    _tick() {
        const now = GLib.DateTime.new_now_local();
        for (const item of this._prompts.values()) {
            item.time.text = now.format(this._interface.get_string('clock-format') === '12h' ? '%l:%M %p' : '%H:%M').trim();
            item.date.text = now.format('%A, %B %e');
        }
    }

    welcome() {
        if (welcomed || Main.sessionMode.isGreeter || Main.sessionMode.isLocked) return;
        welcomed = true;
        const name = (GLib.get_real_name() || GLib.get_user_name()).slice(0, 80);
        this._welcome = new St.Label({text: `Welcome, ${name}`, style_class: 'saffroncore-welcome-toast'});
        Main.layoutManager.addChrome(this._welcome, {affectsStruts: false, trackFullscreen: true});
        const monitor = Main.layoutManager.primaryMonitor;
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        this._welcome.set_position(monitor.x + 30 * scale, monitor.y + 26 * scale);
        this._welcomeTimer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 3, () => {
            Main.layoutManager.removeChrome(this._welcome);
            this._welcome.destroy();
            this._welcome = null;
            this._welcomeTimer = 0;
            return GLib.SOURCE_REMOVE;
        });
    }

    destroy() {
        if (this._welcomeTimer) GLib.Source.remove(this._welcomeTimer);
        if (this._welcome) { Main.layoutManager.removeChrome(this._welcome); this._welcome.destroy(); }
        this._injections.clear();
        for (const id of this._settingIds) this._settings.disconnect(id);
        this._interface.disconnect(this._formatId);
        for (const [clock, item] of this._lockClocks) {
            clock.disconnect(item.destroyId);
            clock._time.set_style(item.timeStyle);
            clock._date.visible = item.dateVisible;
        }
        this._lockClocks.clear();
        this._clock.disconnect(this._clockId);
        this._clock.run_dispose();
        for (const [prompt, item] of this._prompts) {
            prompt.disconnect(item.destroyId);
            prompt._userVerifier.disconnect(item.verifiedId);
            item.header.destroy();
            prompt.remove_style_class_name('saffroncore-auth');
            prompt._userWell.visible = item.wasVisible;
        }
        this._prompts.clear();
        Main.layoutManager.uiGroup.remove_style_class_name('saffroncore-greeting-theme');
    }
}
