import Clutter from 'gi://Clutter';
import St from 'gi://St';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

// One native window/workspace compositor and one SaffronCore app library.
// Keep live window previews, drag-to-workspace, keyboard navigation and search.
export class SpacesView {
    constructor(openLibrary) {
        this._controls = Main.overview._overview.controls;
        this._entryBin = this._controls._searchEntryBin;
        this._entry = this._entryBin.get_child();
        this._entryBin.set_child(null);
        this._bar = new St.BoxLayout({style_class: 'saffroncore-spaces-toolbar'});
        this._identity = new St.BoxLayout({style_class: 'saffroncore-spaces-identity', y_align: Clutter.ActorAlign.CENTER});
        this._identity.add_child(new St.Icon({icon_name: 'saffroncore', icon_size: 28}));
        this._title = new St.Label({text: 'Spaces', y_align: Clutter.ActorAlign.CENTER});
        this._identity.add_child(this._title);
        this._bar.add_child(this._identity);
        this._bar.add_child(this._entry);
        this._apps = new St.Button({can_focus: true, accessible_name: 'Open your apps',
            style_class: 'saffroncore-spaces-apps', label: 'Your apps'});
        this._apps.connect('clicked', openLibrary);
        this._bar.add_child(this._apps);
        this._entryBin.set_child(this._bar);
        this._controls.add_style_class_name('saffroncore-spaces');
        this._injections = new InjectionManager();
        this._injections.overrideMethod(Main.overview, 'show', original => function(state, ...args) {
            if (state === 2) { openLibrary(); return; }
            return original.call(this, state, ...args);
        });
        this._injections.overrideMethod(this._controls, '_onShowAppsButtonToggled', original => function(...args) {
            if (this.dash.showAppsButton.checked) {
                this.dash.showAppsButton.checked = false;
                openLibrary();
                return;
            }
            return original.apply(this, args);
        });
        // Vertical overview gestures stop at Spaces. The library has its own
        // horizontal gestures, avoiding a second, hidden GNOME app grid.
        this._injections.overrideMethod(this._controls, 'gestureBegin', original => function(tracker) {
            return original.call(this, {confirmSwipe: (distance, points, progress, cancel) =>
                tracker.confirmSwipe(distance, points.filter(point => point <= 1), Math.min(progress, 1), Math.min(cancel, 1))});
        });
        this._monitorId = Main.layoutManager.connect('monitors-changed', () => this.sync());
        this._shownId = Main.overview.connect('showing', () => this.sync());
        this.sync();
    }
    sync() {
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const width = (Main.layoutManager.primaryMonitor?.width ?? 1280) / scale;
        this._identity.visible = width >= 900;
    }
    destroy() {
        this._injections.clear();
        Main.layoutManager.disconnect(this._monitorId);
        Main.overview.disconnect(this._shownId);
        this._entryBin.set_child(null);
        this._bar.remove_child(this._entry);
        this._entryBin.set_child(this._entry);
        this._bar.destroy();
        this._controls.remove_style_class_name('saffroncore-spaces');
    }
}
