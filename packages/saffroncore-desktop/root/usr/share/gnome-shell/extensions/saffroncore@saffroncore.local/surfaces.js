import St from 'gi://St';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';

// Keep GNOME's working controls, accessibility and menu lifecycle intact.
export class Surfaces {
    constructor(settings) {
        this._settings = settings;
        this._items = [];
        for (const [name, title] of [['quickSettings', 'Control center'], ['dateMenu', 'Calendar & notifications']]) {
            const menu = Main.panel.statusArea[name]?.menu;
            if (!menu?.box || !menu.actor) continue;
            const header = new St.BoxLayout({style_class: 'saffroncore-surface-heading'});
            header.add_child(new St.Icon({icon_name: 'saffroncore', icon_size: 20}));
            header.add_child(new St.Label({text: title, x_expand: true, y_align: Clutter.ActorAlign.CENTER}));
            const customize = new St.Button({can_focus: true, accessible_name: 'Customize SaffronCore',
                style_class: 'saffroncore-surface-settings', child: new St.Icon({icon_name: 'preferences-system-symbolic', icon_size: 17})});
            customize.connect('clicked', () => { menu.close(); Util.spawn(['saffroncore-welcome']); });
            header.add_child(customize);
            menu.box.insert_child_at_index(header, 0);
            menu.actor.add_style_class_name('saffroncore-surface');
            this._items.push({menu, header});
        }
        this._changed = settings.connect('changed::menu-effects', () => this.sync());
        this.sync();
    }
    sync() {
        for (const {menu} of this._items) {
            if (this._settings.get_boolean('menu-effects')) menu.actor.add_style_class_name('saffroncore-glass');
            else menu.actor.remove_style_class_name('saffroncore-glass');
        }
    }
    destroy() {
        this._settings.disconnect(this._changed);
        for (const {menu, header} of this._items) {
            menu.actor.remove_style_class_name('saffroncore-surface');
            menu.actor.remove_style_class_name('saffroncore-glass');
            header.destroy();
        }
    }
}
