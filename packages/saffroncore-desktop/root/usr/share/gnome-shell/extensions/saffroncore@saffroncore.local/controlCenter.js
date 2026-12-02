import Clutter from 'gi://Clutter';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';
import {QuickToggle} from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {animateIn} from './motion.js';

// SaffronCore owns the composition. The original hardware controls retain their
// services, submenus, accessibility, device discovery and permission checks.
export class ControlCenter {
    constructor(settings, focus, toggleFocus) {
        this._settings = settings;
        this._focus = focus;
        this._connections = [];
        this._menu = Main.panel.statusArea.quickSettings.menu;
        this._grid = this._menu._grid;
        this._menu.actor.add_style_class_name('saffroncore-control-center');
        this._heading = new St.BoxLayout({style_class: 'saffroncore-control-heading'});
        this._heading.add_child(new St.Icon({icon_name: 'saffroncore', icon_size: 30}));
        const titles = new St.BoxLayout({vertical: true, x_expand: true, y_align: Clutter.ActorAlign.CENTER});
        titles.add_child(new St.Label({text: 'Control center', style_class: 'saffroncore-control-title'}));
        titles.add_child(new St.Label({text: 'SaffronCore', style_class: 'saffroncore-control-subtitle'}));
        this._heading.add_child(titles);
        this._menu.box.insert_child_at_index(this._heading, 0);
        this._focusToggle = new QuickToggle({title: 'Focus', icon_name: 'saffroncore-focus-symbolic', toggle_mode: true});
        this._focusToggle.connect('clicked', toggleFocus);
        this._widgets = new QuickToggle({title: 'Desktop widgets', icon_name: 'view-grid-symbolic', toggle_mode: true});
        this._widgets.connect('clicked', () => settings.set_boolean('show-desktop-cards', this._widgets.checked));
        this._divider = new St.Widget({style_class: 'saffroncore-control-divider'});
        this._menu.addItem(this._divider, 2);
        this._menu.addItem(this._focusToggle);
        this._menu.addItem(this._widgets);
        this._footer = new St.BoxLayout({style_class: 'saffroncore-control-footer', x_expand: true});
        for (const [name, page, glyph] of [['Appearance', 'appearance', 'applications-graphics-symbolic'],
            ['Devices', 'devices', 'input-keyboard-symbolic'], ['Updates', null, 'software-update-available-symbolic']]) {
            const button = new St.Button({can_focus: true, x_expand: true, accessible_name: name, style_class: 'saffroncore-control-shortcut'});
            const line = new St.BoxLayout({style_class: 'saffroncore-control-shortcut-line', x_align: Clutter.ActorAlign.CENTER});
            line.add_child(new St.Icon({icon_name: glyph, icon_size: 16}));
            line.add_child(new St.Label({text: name, y_align: Clutter.ActorAlign.CENTER}));
            button.set_child(line);
            button.connect('clicked', () => this._open(page));
            this._footer.add_child(button);
        }
        this._menu.box.add_child(this._footer);
        // Session actions form the final native grid row, keeping their power
        // submenu inside the original overlay and keyboard navigation manager.
        for (const key of ['focus-until', 'show-desktop-cards', 'menu-effects'])
            this._connect(settings, 'changed::' + key, () => this.sync());
        this._connect(this._menu, 'open-state-changed', (_menu, open) => {
            if (open) { this.sync(); animateIn(this._menu.box, {y: 8, duration: 180}); }
        });
        this._connect(Main.layoutManager, 'monitors-changed', () => this.sync());
        this._connect(Main.sessionMode, 'updated', () => this.sync());
        this.sync();
    }
    _connect(object, signal, handler) { this._connections.push([object, object.connect(signal, handler)]); }
    _open(page) {
        this._menu.close();
        Main.overview.hide();
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter) return;
        Util.spawn(page === null ? ['saffroncore-system-update'] : ['saffroncore-welcome', '--page=' + page]);
    }
    sync() {
        const children = this._grid.get_children();
        const system = children.find(item => item instanceof St.Widget && item.has_style_class_name('quick-settings-system-item'));
        if (system && !this._system) {
            this._system = system;
            this._systemIndex = children.indexOf(system);
            const button = system.child.get_children().find(item => item._settingsApp);
            const home = Shell.AppSystem.get_default().lookup_app('org.saffroncore.Welcome.desktop');
            if (button && home) {
                this._settingsButton = button;
                this._settingsTarget = button._settingsApp;
                this._settingsName = button.accessible_name;
                button._settingsApp = home;
                button.accessible_name = 'SaffronCore Home';
            }
        }
        for (const item of [this._divider, this._focusToggle, this._widgets, this._system])
            if (item) this._grid.set_child_at_index(item, this._grid.get_n_children() - 1);
        this._focusToggle.checked = this._focus.active;
        this._focusToggle.title = this._focus.active ? 'Focus is on' : 'Focus';
        this._widgets.checked = this._settings.get_boolean('show-desktop-cards');
        const permitted = Main.sessionMode.allowSettings && !Main.sessionMode.isLocked;
        this._focusToggle.visible = permitted;
        this._widgets.visible = permitted;
        this._footer.visible = permitted;
        this._heading.visible = permitted;
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const compact = (Main.layoutManager.primaryMonitor?.height ?? 800) / scale < 700;
        if (compact) this._menu.actor.add_style_class_name('compact');
        else this._menu.actor.remove_style_class_name('compact');
        if (this._settings.get_boolean('menu-effects')) this._menu.actor.add_style_class_name('saffroncore-glass');
        else this._menu.actor.remove_style_class_name('saffroncore-glass');
    }
    open() {
        if (!Main.sessionMode.isLocked && !Main.sessionMode.isGreeter) this._menu.open();
    }
    destroy() {
        for (const [source, id] of this._connections) source.disconnect(id);
        this._menu.close();
        this._menu.box.remove_all_transitions();
        this._menu.box.opacity = 255;
        this._menu.box.translation_y = 0;
        this._heading.destroy(); this._footer.destroy();
        this._focusToggle.destroy(); this._widgets.destroy();
        this._divider.destroy();
        if (this._settingsButton) {
            this._settingsButton._settingsApp = this._settingsTarget;
            this._settingsButton.accessible_name = this._settingsName;
        }
        if (this._system?.get_parent() === this._grid)
            this._grid.set_child_at_index(this._system, Math.min(this._systemIndex, this._grid.get_n_children() - 1));
        for (const name of ['saffroncore-control-center', 'saffroncore-glass', 'compact'])
            this._menu.actor.remove_style_class_name(name);
        this._connections = [];
    }
}
