import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as AppFavorites from 'resource:///org/gnome/shell/ui/appFavorites.js';
import * as DND from 'resource:///org/gnome/shell/ui/dnd.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';
import {movePinnedApp} from './layout.js';

// Keep GNOME's real panel, accessibility, calendar and Quick Settings. Only its
// placement and the central application strip belong to SaffronCore.
export class Shelf {
    constructor(settings, openLibrary) {
        this._settings = settings;
        this._signals = [];
        this._appMenus = [];
        this._renderTimer = 0;
        this._dragging = false;
        this._dead = false;
        this._panelStyle = Main.panel.get_style();
        this._menuManager = new PopupMenu.PopupMenuManager(Main.panel);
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
        this._dash = Main.overview.dash;
        this._dashState = {visible: this._dash.visible, height: this._dash.height};
        this._dash.hide();
        this._dash.set_height(0);
        this._connect(this._dash, 'notify::visible', () => { if (this._dash.visible) this._dash.hide(); });
        Main.panel.add_style_class_name('saffroncore-bottom');
        this._connect(Main.layoutManager, 'monitors-changed', () => this._layout());
        this._connect(Main.layoutManager.panelBox, 'notify::height', () => this._position());
        this._connect(Main.layoutManager, 'startup-complete', () => this._layout());
        this._connect(Main.sessionMode, 'updated', () => this._layout());
        this._connect(Main.panel._rightBox, 'child-added', () => this._menus());
        this._connect(this._favorites, 'changed', () => this._queueRender());
        this._connect(this._system, 'app-state-changed', () => this._queueRender());
        this._connect(this._tracker, 'notify::focus-app', () => this._updateActive());
        this._connect(global.display, 'notify::focus-window', () => this._updateActive());
        for (const key of ['taskbar-icon-size', 'taskbar-alignment', 'taskbar-translucent'])
            this._connect(settings, `changed::${key}`, () => this._layout());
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
        if (locked) {
            Main.panel.remove_style_class_name('saffroncore-bottom');
            Main.panel.set_style(this._panelStyle);
        }
        else {
            Main.panel.add_style_class_name('saffroncore-bottom');
            Main.panel.set_style(`height: ${this._settings.get_int('taskbar-icon-size') + 20}px;`);
            // Session mode can reparent the clock when returning from the lock screen.
            if (this._date.get_parent() !== Main.panel._rightBox) {
                this._date.get_parent()?.remove_child(this._date);
                Main.panel._rightBox.insert_child_at_index(this._date, 0);
            }
        }
        if (this._settings.get_boolean('taskbar-translucent')) Main.panel.remove_style_class_name('saffroncore-solid');
        else Main.panel.add_style_class_name('saffroncore-solid');
        const parent = this._settings.get_string('taskbar-alignment') === 'left' ? Main.panel._leftBox : Main.panel._centerBox;
        if (this.actor.get_parent() !== parent) {
            this.actor.get_parent().remove_child(this.actor);
            parent.add_child(this.actor);
        }
        this._position();
        this._menus();
        this._queueRender();
    }

    _queueRender() {
        if (this._dead || this._renderTimer || this._dragging) return;
        this._renderTimer = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            this._renderTimer = 0;
            if (!this._dead && !this._dragging) this._render();
            return GLib.SOURCE_REMOVE;
        });
    }

    _render() {
        for (const menu of this._appMenus) { this._menuManager.removeMenu(menu); menu.destroy(); }
        this._appMenus = [];
        this.actor.destroy_all_children();
        this._buttons = [];
        const size = this._settings.get_int('taskbar-icon-size');
        const buttonStyle = `width: ${size + 8}px; height: ${size + 14}px;`;
        const library = new St.Button({style_class: 'saffroncore-shelf-button', can_focus: true,
            style: buttonStyle, accessible_name: 'App library, Super A', child: new St.Icon({icon_name: 'saffroncore-library', icon_size: size})});
        library.connect('clicked', this._openLibrary);
        this.actor.add_child(library);
        const apps = [...this._favorites.getFavorites()];
        for (const app of this._system.get_running())
            if (!apps.some(item => item.get_id() === app.get_id())) apps.push(app);
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const maxWidth = Math.max(150, Math.min(640, (Main.layoutManager.primaryMonitor?.width ?? 1280) / scale - 510));
        const scroll = new St.ScrollView({style_class: 'saffroncore-shelf-scroll',
            hscrollbar_policy: St.PolicyType.EXTERNAL, vscrollbar_policy: St.PolicyType.NEVER,
            width: Math.min(maxWidth, apps.length * (size + 12))});
        const strip = new St.BoxLayout({style_class: 'saffroncore-shelf-strip'});
        strip._delegate = {
            handleDragOver: source => this._canPin(source) ? DND.DragMotionResult.MOVE_DROP : DND.DragMotionResult.NO_DROP,
            acceptDrop: source => this._drop(source, null, false),
        };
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
                style: buttonStyle, accessible_name: app.get_name(), button_mask: St.ButtonMask.ONE | St.ButtonMask.TWO});
            const contents = new St.BoxLayout({vertical: true, style_class: 'saffroncore-shelf-icon'});
            const icon = app.create_icon_texture(size);
            contents.add_child(icon);
            const dot = new St.Widget({style_class: 'saffroncore-running-dot', x_align: Clutter.ActorAlign.CENTER,
                opacity: app.get_state() === Shell.AppState.RUNNING ? 255 : 0});
            contents.add_child(dot);
            button.set_child(contents);
            button._delegate = {
                app,
                getDragActor: () => app.create_icon_texture(size),
                getDragActorSource: () => icon,
                handleDragOver: source => {
                    const allowed = this._canPin(source);
                    if (allowed) button.add_style_class_name('drop-target');
                    return allowed ? DND.DragMotionResult.MOVE_DROP : DND.DragMotionResult.NO_DROP;
                },
                acceptDrop: (source, _actor, x) => this._drop(source, app.get_id(), x > button.width / 2),
            };
            button.connect('leave-event', () => { button.remove_style_class_name('drop-target'); return Clutter.EVENT_PROPAGATE; });
            const drag = DND.makeDraggable(button, {restoreOnSuccess: true});
            drag.connect('drag-begin', () => { this._dragging = true; });
            drag.connect('drag-end', () => {
                this._dragging = false;
                this._queueRender();
            });
            this._appMenu(button, app);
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

    _canPin(source) {
        return !!source?.app && !source.app.is_window_backed() && global.settings.is_writable('favorite-apps');
    }

    _drop(source, target, after) {
        if (!this._canPin(source)) return false;
        const ids = movePinnedApp(global.settings.get_strv('favorite-apps'), source.app.get_id(), target, after);
        // Defer the settings change until DND has released its source actor.
        GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            if (!this._dead) global.settings.set_strv('favorite-apps', ids);
            return GLib.SOURCE_REMOVE;
        });
        return true;
    }

    _appMenu(button, app) {
        const menu = new PopupMenu.PopupMenu(button, 0.5, St.Side.BOTTOM);
        Main.uiGroup.add_child(menu.actor);
        menu.actor.hide();
        this._menuManager.addMenu(menu);
        this._appMenus.push(menu);
        // GNOME also destroys a menu when its source actor disappears.
        // Remove that reference so a later redraw never destroys it twice.
        menu.connect('destroy', () => {
            this._appMenus = this._appMenus.filter(item => item !== menu);
        });
        const id = app.get_id();
        const pinned = this._favorites.isFavorite(id);
        const pin = menu.addAction(pinned ? 'Unpin from taskbar' : 'Pin to taskbar', () => {
            if (pinned) this._favorites.removeFavorite(id);
            else this._favorites.addFavorite(id);
        });
        pin.setSensitive(global.settings.is_writable('favorite-apps') && !app.is_window_backed());
        if (pinned) {
            const ids = global.settings.get_strv('favorite-apps');
            const index = ids.indexOf(id);
            const left = menu.addAction('Move left', () => global.settings.set_strv('favorite-apps', movePinnedApp(ids, id, ids[index - 1])));
            const right = menu.addAction('Move right', () => global.settings.set_strv('favorite-apps', movePinnedApp(ids, id, ids[index + 1], true)));
            left.setSensitive(index > 0 && global.settings.is_writable('favorite-apps'));
            right.setSensitive(index < ids.length - 1 && global.settings.is_writable('favorite-apps'));
        }
        menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        menu.addAction('Taskbar settings', () => Util.spawn(['saffroncore-welcome', '--page=taskbar']));
        button.connect('button-press-event', (_actor, event) => {
            if (event.get_button() !== 3) return Clutter.EVENT_PROPAGATE;
            menu.toggle();
            return Clutter.EVENT_STOP;
        });
        button.connect('key-press-event', (_actor, event) => {
            if (event.get_key_symbol() !== Clutter.KEY_Menu && !(event.get_key_symbol() === Clutter.KEY_F10 && event.get_state() & Clutter.ModifierType.SHIFT_MASK)) return Clutter.EVENT_PROPAGATE;
            menu.toggle(); return Clutter.EVENT_STOP;
        });
    }

    _updateActive() {
        for (const {app, button} of this._buttons ?? []) {
            if (app === this._tracker.focus_app) button.add_style_class_name('active');
            else button.remove_style_class_name('active');
        }
    }

    destroy() {
        this._dead = true;
        if (this._renderTimer) GLib.Source.remove(this._renderTimer);
        for (const [object, id] of this._signals) object.disconnect(id);
        for (const menu of this._appMenus) { this._menuManager.removeMenu(menu); menu.destroy(); }
        this._appMenus = [];
        this.actor.destroy();
        this._dash.set_height(-1);
        this._dash.visible = this._dashState.visible;
        for (const [pointer, side] of this._pointers) {
            if (!pointer.get_parent()) continue;
            pointer._userArrowSide = side;
            pointer.updateArrowSide(side);
        }
        this._pointers.clear();
        this._date.get_parent()?.remove_child(this._date);
        this._dateParent.insert_child_at_index(this._date, this._dateIndex);
        Main.panel.remove_style_class_name('saffroncore-bottom');
        Main.panel.remove_style_class_name('saffroncore-solid');
        Main.panel.set_style(this._panelStyle);
        const monitor = Main.layoutManager.primaryMonitor;
        if (monitor) Main.layoutManager.panelBox.set_position(monitor.x, monitor.y);
    }
}
