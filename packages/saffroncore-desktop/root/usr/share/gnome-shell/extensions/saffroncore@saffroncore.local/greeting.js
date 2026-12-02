import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import GnomeDesktop from 'gi://GnomeDesktop';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as AuthPrompt from 'resource:///org/gnome/shell/gdm/authPrompt.js';

let welcomed = false;

// Presentation only. The original GDM AuthPrompt continues to own the password
// entry, PAM conversation, sensitivity, retries, errors and authentication result.
export class Greeting {
    constructor() {
        this._prompts = new Map();
        this._injections = new InjectionManager();
        this._clock = new GnomeDesktop.WallClock();
        this._clockId = this._clock.connect('notify::clock', () => this._tick());
        const decoration = this;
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
            item = {header, time, date, greeting, name: '', wasVisible: prompt._userWell.visible};
            item.verifiedId = prompt._userVerifier.connect('verification-complete', () => {
                greeting.text = item.name ? `Welcome, ${item.name}` : 'Welcome';
            });
            item.destroyId = prompt.connect('destroy', () => this._prompts.delete(prompt));
            this._prompts.set(prompt, item);
        }
        item.name = (user?.get_real_name() || user?.get_user_name() || '').slice(0, 80);
        item.greeting.text = item.name ? `Hello, ${item.name}` : 'Hello';
        prompt._userWell.hide();
        this._tick();
    }

    _tick() {
        const now = GLib.DateTime.new_now_local();
        for (const item of this._prompts.values()) {
            item.time.text = now.format('%H:%M');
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
