import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';
import {Compass} from './compass.js';
import {Focus} from './focus.js';

const Launcher = GObject.registerClass(class Launcher extends PanelMenu.Button {
    _init(open) {
        super._init(0.0, 'Ask Safron', true);
        const button = new St.Button({style_class: 'saffron-launcher', can_focus: true, accessible_name: 'Open Ask Safron, Super K'});
        const line = new St.BoxLayout({style_class: 'saffron-brand'});
        line.add_child(new St.Icon({icon_name: 'saffron', icon_size: 22}));
        line.add_child(new St.Label({text: 'Saffron', y_align: Clutter.ActorAlign.CENTER}));
        line.add_child(new St.Icon({icon_name: 'system-search-symbolic', icon_size: 13, style_class: 'saffron-launch-glyph'}));
        button.set_child(line);
        button.connect('clicked', open);
        this.add_child(button);
    }
});

const Spaces = GObject.registerClass(class Spaces extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Saffron Spaces');
        this._label = new St.Label({style_class: 'saffron-space-label', y_align: Clutter.ActorAlign.CENTER});
        this.add_child(this._label);
        const manager = global.workspace_manager;
        this._activeId = manager.connect('active-workspace-changed', () => this.update());
        this._countId = manager.connect('notify::n-workspaces', () => this.update());
        this.menu.connect('open-state-changed', (_menu, open) => { if (open) this.update(); });
        this.connect('destroy', () => {
            manager.disconnect(this._activeId);
            manager.disconnect(this._countId);
        });
        this.update();
    }
    update() {
        const manager = global.workspace_manager;
        const current = manager.get_active_workspace_index();
        this._label.text = `Space ${String(current + 1).padStart(2, '0')}  ···`;
        this.menu.removeAll();
        const heading = new PopupMenu.PopupMenuItem('A little room to think', {reactive: false});
        heading.add_style_class_name('saffron-menu-heading');
        this.menu.addMenuItem(heading);
        for (let i = 0; i < manager.n_workspaces; i++) {
            const workspace = manager.get_workspace_by_index(i);
            const windows = workspace.list_windows().filter(window => !window.skip_taskbar);
            const item = this.menu.addAction(`Space ${String(i + 1).padStart(2, '0')}   ${windows.length ? `${windows.length} open` : 'A fresh start'}`,
                () => workspace.activate(global.get_current_time()));
            if (i === current) item.setOrnament(PopupMenu.Ornament.DOT);
        }
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this.menu.addAction('See all spaces', () => Main.overview.show());
    }
});

const FocusIndicator = GObject.registerClass(class FocusIndicator extends PanelMenu.Button {
    _init(toggle) {
        super._init(0.0, 'Saffron Focus');
        const line = new St.BoxLayout({style_class: 'saffron-focus-pill'});
        line.add_child(new St.Icon({icon_name: 'saffron-focus-symbolic', icon_size: 16}));
        this.label = new St.Label({text: 'Focus', y_align: Clutter.ActorAlign.CENTER});
        line.add_child(this.label);
        this.add_child(line);
        const heading = new PopupMenu.PopupMenuItem('Make room for one thing.', {reactive: false});
        heading.add_style_class_name('saffron-menu-heading');
        this.menu.addMenuItem(heading);
        this.action = this.menu.addAction('Start a 25-minute focus', toggle);
        this.menu.addMenuItem(new PopupMenu.PopupMenuItem('Notification banners pause, then return.', {reactive: false}));
    }
    update(focus) {
        this.label.text = focus.text;
        this.action.label.text = focus.active ? 'End focus' : 'Start a 25-minute focus';
        if (focus.active) this.add_style_class_name('saffron-focus-active');
        else this.remove_style_class_name('saffron-focus-active');
    }
});

const DBUS = '<node><interface name="org.saffron.Shell"><method name="OpenCompass"/><method name="ToggleFocus"/></interface></node>';

export default class SaffronExtension extends Extension {
    enable() {
        this._settings = this.getSettings();
        Main.panel.add_style_class_name('saffron-panel');
        this._launcher = new Launcher(() => this.OpenCompass());
        this._spaces = new Spaces();
        this._focusIndicator = new FocusIndicator(() => this.ToggleFocus());
        this._focus = new Focus(this._settings, new Gio.Settings({schema_id: 'org.gnome.desktop.notifications'}), () => {
            if (this._focus) this._focusIndicator.update(this._focus);
        });
        this._focusIndicator.update(this._focus);
        this._compass = new Compass(() => this.actions());
        Main.panel.addToStatusArea('saffron-launcher', this._launcher, 0, 'left');
        Main.panel.addToStatusArea('saffron-spaces', this._spaces, 1, 'left');
        Main.panel.addToStatusArea('saffron-focus', this._focusIndicator, 0, 'right');
        this._activities = Main.panel.statusArea.activities;
        this._activitiesVisible = this._activities?.visible;
        this._activities?.hide();
        Main.wm.addKeybinding('open-compass', this._settings, Meta.KeyBindingFlags.NONE,
            Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW, () => this.OpenCompass());
        this._exported = Gio.DBusExportedObject.wrapJSObject(DBUS, this);
        this._exported.export(Gio.DBus.session, '/org/saffron/Shell');
        this._sessionId = Main.sessionMode.connect('updated', () => this.syncSession());
        this._startupId = Main.layoutManager.connect('startup-complete', () => {
            Main.overview.hide();
            Main.layoutManager.disconnect(this._startupId);
            this._startupId = 0;
        });
        this.syncSession();
    }
    syncSession() {
        const visible = !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter;
        [this._launcher, this._spaces, this._focusIndicator].forEach(actor => { actor.visible = visible; });
        if (!visible) this._compass.close();
    }
    OpenCompass() {
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter) return;
        Main.overview.hide();
        this._focusIndicator.menu.close();
        this._spaces.menu.close();
        this._compass.present();
    }
    ToggleFocus() {
        if (!Main.sessionMode.isLocked && !Main.sessionMode.isGreeter) this._focus.toggle();
    }
    actions() {
        return [
            {title: 'Saffron Home', detail: 'Your desktop, brought together', icon: 'saffron', keywords: 'welcome settings system', activate: () => Util.spawn(['saffron-welcome'])},
            {title: this._focus.active ? 'End focus' : 'Start a focus', detail: this._focus.active ? `${this._focus.text} remaining · restore notification banners` : '25 minutes with notification banners paused', icon: 'saffron-focus-symbolic', keywords: 'quiet notifications timer', activate: () => this.ToggleFocus()},
            {title: 'Scenes & appearance', detail: 'Change the atmosphere of your desktop', icon: 'applications-graphics-symbolic', keywords: 'wallpaper dock theme glass', activate: () => Util.spawn(['saffron-welcome', '--page=appearance'])},
            {title: 'Hardware & power', detail: 'Know your machine. Set its pace.', icon: 'computer-symbolic', keywords: 'cpu intel amd battery performance', activate: () => Util.spawn(['saffron-welcome', '--page=hardware'])},
            {title: 'See your spaces', detail: 'Windows and workspaces, together', icon: 'view-grid-symbolic', keywords: 'overview switch desktop', activate: () => Main.overview.show()},
            {title: 'System updates', detail: 'USB recommended · online testing available', icon: 'org.gnome.Software', keywords: 'install update packages', activate: () => Util.spawn(['saffron-system-update'])},
        ];
    }
    disable() {
        if (this._startupId) Main.layoutManager.disconnect(this._startupId);
        if (this._sessionId) Main.sessionMode.disconnect(this._sessionId);
        Main.wm.removeKeybinding('open-compass');
        this._exported?.unexport();
        this._compass?.destroy();
        this._focus?.destroy();
        this._launcher?.destroy();
        this._spaces?.destroy();
        this._focusIndicator?.destroy();
        if (this._activitiesVisible) this._activities?.show();
        Main.panel.remove_style_class_name('saffron-panel');
        this._startupId = this._sessionId = 0;
        this._compass = this._focus = this._launcher = this._spaces = this._focusIndicator = null;
        this._settings = this._exported = this._activities = null;
    }
}
