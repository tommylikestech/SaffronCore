import Clutter from 'gi://Clutter';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as AppFavorites from 'resource:///org/gnome/shell/ui/appFavorites.js';

// Keep GNOME's real panel, accessibility, calendar and Quick Settings. Only its
// placement and the central application strip belong to SaffronCore.
export class Shelf {
    constructor(openLibrary) {
        this._signals = [];
        this._pointers = new Map();
        this._openLibrary = openLibrary;
        this._system = Shell.AppSystem.get_default();
        this._favorites = AppFavorites.getAppFavorites();
        this._tracker = Shell.WindowTracker.get_default();
        this._date = Main.panel.statusArea.dateMenu.container;
        this._dateParent = this._date.get_parent();
        this._dateIndex = this._dateParent.get_children().indexOf(this._date);
        this._dateParent.remove_child(this._date);
        Main.panel._rightBox.insert_child_at_index(this._date, 0);
        this.actor = new St.BoxLayout({style_class: 'saffroncore-shelf-apps', y_align: Clutter.ActorAlign.CENTER});
        Main.panel._centerBox.add_child(this.actor);
        Main.panel.add_style_class_name('saffroncore-bottom');
        this._connect(Main.layoutManager, 'monitors-changed', () => this._layout());
        this._connect(Main.layoutManager.panelBox, 'notify::height', () => this._position());
        this._connect(Main.layoutManager, 'startup-complete', () => this._layout());
        this._connect(Main.sessionMode, 'updated', () => this._layout());
        this._connect(Main.panel._rightBox, 'child-added', () => this._menus());
        this._connect(this._favorites, 'changed', () => this._render());
        this._connect(this._system, 'app-state-changed', () => this._render());
        this._connect(this._tracker, 'notify::focus-app', () => this._updateActive());
        this._connect(global.display, 'notify::focus-window', () => this._updateActive());
        this._layout();
    }

    _connect(object, signal, callback) { this._signals.push([object, object.connect(signal, callback)]); }

    _position() {
        const monitor = Main.layoutManager.primaryMonitor;
        if (!monitor) return;
        const locked = Main.sessionMode.isLocked || Main.sessionMode.isGreeter;
        Main.layoutManager.panelBox.set_position(monitor.x,
            locked ? monitor.y : monitor.y + monitor.height - Main.layoutManager.panelBox.height);
    }

    _menus() {
        for (const indicator of Object.values(Main.panel.statusArea)) {
            const pointer = indicator.menu?._boxPointer;
            if (!pointer) continue;
            if (!this._pointers.has(pointer)) this._pointers.set(pointer, pointer._userArrowSide);
            const side = Main.sessionMode.isLocked ? this._pointers.get(pointer) : St.Side.BOTTOM;
            pointer._userArrowSide = side;
            pointer.updateArrowSide(side);
        }
    }

    _layout() {
        const locked = Main.sessionMode.isLocked || Main.sessionMode.isGreeter;
        this.actor.visible = !locked;
        if (locked) Main.panel.remove_style_class_name('saffroncore-bottom');
        else {
            Main.panel.add_style_class_name('saffroncore-bottom');
            // Session mode can reparent the clock when returning from the lock screen.
            if (this._date.get_parent() !== Main.panel._rightBox) {
                this._date.get_parent()?.remove_child(this._date);
                Main.panel._rightBox.insert_child_at_index(this._date, 0);
            }
        }
        this._position();
        this._menus();
        this._render();
    }

    _render() {
        this.actor.destroy_all_children();
        this._buttons = [];
        const library = new St.Button({style_class: 'saffroncore-shelf-button', can_focus: true,
            accessible_name: 'App library, Super A', child: new St.Icon({icon_name: 'saffroncore-library', icon_size: 36})});
        library.connect('clicked', this._openLibrary);
        this.actor.add_child(library);
        const apps = [...this._favorites.getFavorites()];
        for (const app of this._system.get_running())
            if (!apps.some(item => item.get_id() === app.get_id())) apps.push(app);
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const maxWidth = Math.max(150, Math.min(640, (Main.layoutManager.primaryMonitor?.width ?? 1280) / scale - 510));
        const scroll = new St.ScrollView({style_class: 'saffroncore-shelf-scroll',
            hscrollbar_policy: St.PolicyType.EXTERNAL, vscrollbar_policy: St.PolicyType.NEVER,
            width: Math.min(maxWidth, apps.length * 48)});
        const strip = new St.BoxLayout({style_class: 'saffroncore-shelf-strip'});
        scroll.set_child(strip);
        scroll.connect('scroll-event', (_actor, event) => {
            const direction = event.get_scroll_direction();
            let delta = direction === Clutter.ScrollDirection.UP || direction === Clutter.ScrollDirection.LEFT ? -48 : 48;
            if (direction === Clutter.ScrollDirection.SMOOTH) {
                const [dx, dy] = event.get_scroll_delta();
                delta = (dx || dy) * 36;
            }
            const adjustment = scroll.hadjustment;
            adjustment.value = Math.max(adjustment.lower, Math.min(adjustment.upper - adjustment.page_size, adjustment.value + delta));
            return Clutter.EVENT_STOP;
        });
        this.actor.add_child(scroll);
        for (const app of apps) {
            const button = new St.Button({style_class: 'saffroncore-shelf-button', can_focus: true,
                accessible_name: app.get_name(), button_mask: St.ButtonMask.ONE | St.ButtonMask.TWO});
            const contents = new St.BoxLayout({vertical: true, style_class: 'saffroncore-shelf-icon'});
            contents.add_child(app.create_icon_texture(36));
            const dot = new St.Widget({style_class: 'saffroncore-running-dot', x_align: Clutter.ActorAlign.CENTER,
                opacity: app.get_state() === Shell.AppState.RUNNING ? 255 : 0});
            contents.add_child(dot);
            button.set_child(contents);
            button.connect('clicked', (_actor, mouseButton) => {
                Main.overview.hide();
                const windows = app.get_windows().filter(window => !window.skip_taskbar);
                if (mouseButton === 2 && app.can_open_new_window()) app.open_new_window(-1);
                else if (this._tracker.focus_app === app && windows.length === 1 && !windows[0].minimized)
                    windows[0].minimize();
                else if (this._tracker.focus_app === app && windows.length > 1) {
                    const current = windows.indexOf(global.display.focus_window);
                    Main.activateWindow(windows[(current + 1) % windows.length]);
                } else app.activate();
            });
            strip.add_child(button);
            this._buttons.push({app, button});
        }
        this._updateActive();
    }

    _updateActive() {
        for (const {app, button} of this._buttons ?? []) {
            if (app === this._tracker.focus_app) button.add_style_class_name('active');
            else button.remove_style_class_name('active');
        }
    }

    destroy() {
        for (const [object, id] of this._signals) object.disconnect(id);
        this.actor.destroy();
        for (const [pointer, side] of this._pointers) {
            if (!pointer.get_parent()) continue;
            pointer._userArrowSide = side;
            pointer.updateArrowSide(side);
        }
        this._pointers.clear();
        this._date.get_parent()?.remove_child(this._date);
        this._dateParent.insert_child_at_index(this._date, this._dateIndex);
        Main.panel.remove_style_class_name('saffroncore-bottom');
        const monitor = Main.layoutManager.primaryMonitor;
        if (monitor) Main.layoutManager.panelBox.set_position(monitor.x, monitor.y);
    }
}
