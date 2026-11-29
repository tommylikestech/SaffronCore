import GLib from 'gi://GLib';

// Own only the banner preference we changed. An explicit user change wins.
export class Focus {
    constructor(settings, notifications, changed) {
        this.settings = settings;
        this.notifications = notifications;
        this.changed = changed;
        this._updating = false;
        this._settingsId = settings.connect('changed::focus-until', () => this.sync());
        this._bannersId = notifications.connect('changed::show-banners', () => {
            if (!this._updating && this.active && notifications.get_boolean('show-banners')) this.stop();
        });
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
            this.sync();
            return GLib.SOURCE_CONTINUE;
        });
        this.sync();
    }
    get remaining() {
        return Math.max(0, this.settings.get_int64('focus-until') - Math.floor(GLib.get_real_time() / 1000000));
    }
    get active() { return this.remaining > 0; }
    get text() {
        const seconds = this.remaining;
        return seconds ? `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}` : 'Focus';
    }
    toggle() {
        if (this.active) this.stop();
        else this.settings.set_int64('focus-until', Math.floor(GLib.get_real_time() / 1000000) + 25 * 60);
    }
    stop() { this.settings.set_int64('focus-until', 0); }
    sync() {
        if (this._updating) return;
        this._updating = true;
        if (this.active) {
            if (!this.settings.get_boolean('focus-owns-banners')) {
                this.settings.set_boolean('focus-previous-banners', this.notifications.get_boolean('show-banners'));
                this.settings.set_boolean('focus-owns-banners', true);
                this.notifications.set_boolean('show-banners', false);
            }
        } else if (this.settings.get_boolean('focus-owns-banners')) {
            if (!this.notifications.get_boolean('show-banners'))
                this.notifications.set_boolean('show-banners', this.settings.get_boolean('focus-previous-banners'));
            this.settings.set_boolean('focus-owns-banners', false);
            this.settings.set_int64('focus-until', 0);
        }
        this._updating = false;
        this.changed();
    }
    destroy() {
        GLib.Source.remove(this._timer);
        this.settings.disconnect(this._settingsId);
        this.notifications.disconnect(this._bannersId);
        this.settings.set_int64('focus-until', 0);
        this.sync();
    }
}
