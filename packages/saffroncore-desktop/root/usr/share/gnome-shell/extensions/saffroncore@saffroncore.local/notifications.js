import Clutter from 'gi://Clutter';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {State} from 'resource:///org/gnome/shell/ui/messageTray.js';

// Animate GNOME's actual banner. GNOME still owns queueing, urgency, privacy,
// actions, acknowledgement, sound and timeouts. Scoped to the supported Shell 48.
export class NotificationMotion {
    constructor(settings, bar) {
        this._settings = settings;
        this._bar = bar;
        this._tray = Main.messageTray;
        this._bin = this._tray._bannerBin;
        this._originals = new Map();
        this._wrap('_updateShowingNotification', original => (...args) => {
            if (!this._eligible()) {
                this._restore();
                return original.apply(this._tray, args);
            }
            const fresh = this._banner !== this._tray._banner;
            this._prepare();
            return this._animateCalls(original, args, true, fresh);
        });
        this._wrap('_hideNotification', original => (...args) => this._banner
            ? this._animateCalls(original, args, false, false)
            : original.apply(this._tray, args));
        this._wrap('_hideNotificationCompleted', original => (...args) => {
            this._restore();
            return original.apply(this._tray, args);
        });
    }

    _wrap(name, factory) {
        const original = this._tray[name];
        const wrapped = factory(original);
        this._originals.set(name, {original, wrapped});
        this._tray[name] = wrapped;
    }

    _eligible() {
        return this._settings.get_boolean('productivity-notifications') &&
            this._settings.get_boolean('show-productivity-bar') &&
            !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter &&
            !Main.overview.visible && !Main.layoutManager.primaryMonitor?.inFullscreen &&
            !['quickSettings', 'dateMenu'].some(name => Main.panel.statusArea[name].menu.isOpen);
    }

    _prepare() {
        const bin = this._bin;
        const banner = this._tray._banner;
        if (!this._banner) this._saved = {style: bin.get_style(), align: bin.x_align};
        if (this._banner !== banner) {
            this._banner = banner;
            this._bannerStyle = banner.get_style();
        }
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const monitor = Main.layoutManager.primaryMonitor;
        const width = Math.min(400, monitor.width / scale - 24);
        const position = this._settings.get_string('productivity-position');
        const pivot = position === 'left' ? 0 : position === 'center' ? 0.5 : 1;
        bin.x_align = position === 'left' ? Clutter.ActorAlign.START :
            position === 'center' ? Clutter.ActorAlign.CENTER : Clutter.ActorAlign.END;
        bin.set_style(`margin-left: 12px; margin-right: 12px; width: ${width}px;`);
        banner.add_style_class_name('saffroncore-notification');
        banner.set_style(`width: ${width}px;`);
        bin.set_pivot_point(pivot, 0);
        this._anchorY = 6 * scale;
        this._collapsedX = Math.min(1, (Math.min(330, monitor.width / scale - 48) + 22) / width);
        this._collapsedY = Math.min(0.6, 38 * scale / Math.max(64 * scale, banner.get_preferred_height(width * scale)[1]));
        this._bar.setNotificationActive(true);
    }

    _animateCalls(original, args, showing, fresh) {
        const bin = this._bin;
        const ease = bin.ease;
        const animated = St.Settings.get().enable_animations && (showing || args[0]);
        // The original methods keep their completion callbacks and state machine.
        // Only their two synchronous ease() calls use our geometry and timing.
        bin.ease = options => {
            if (fresh && 'opacity' in options) {
                bin.y = this._anchorY;
                bin.scale_x = animated ? this._collapsedX : 1;
                bin.scale_y = animated ? this._collapsedY : 1;
            }
            const revised = {...options, duration: animated ? (showing ? 240 : 180) : 0,
                mode: showing ? Clutter.AnimationMode.EASE_OUT_CUBIC : Clutter.AnimationMode.EASE_IN_OUT_CUBIC};
            if ('y' in options) {
                revised.y = this._anchorY;
                revised.scale_x = showing ? 1 : this._collapsedX;
                revised.scale_y = showing ? 1 : this._collapsedY;
                if (!showing) {
                    const stopped = options.onStopped;
                    revised.onStopped = (...values) => {
                        bin.scale_x = bin.scale_y = 1;
                        stopped?.(...values);
                    };
                }
            }
            return ease.call(bin, revised);
        };
        try { return original.apply(this._tray, args); }
        finally { bin.ease = ease; }
    }

    _restore() {
        if (!this._banner) return;
        this._banner.remove_style_class_name('saffroncore-notification');
        this._banner.set_style(this._bannerStyle);
        this._banner = null;
        this._bin.set_style(this._saved.style);
        this._bin.x_align = this._saved.align;
        this._bin.set_pivot_point(0, 0);
        this._bin.scale_x = this._bin.scale_y = 1;
        this._bar.setNotificationActive(false);
    }

    destroy() {
        for (const [name, {original, wrapped}] of this._originals) {
            if (this._tray[name] === wrapped) this._tray[name] = original;
        }
        const wasShowing = this._banner && this._tray._notificationState === State.SHOWING;
        this._restore();
        // Resume GNOME's transition if disabled halfway through an arrival.
        if (wasShowing) this._tray._updateShowingNotification();
        this._originals.clear();
    }
}
