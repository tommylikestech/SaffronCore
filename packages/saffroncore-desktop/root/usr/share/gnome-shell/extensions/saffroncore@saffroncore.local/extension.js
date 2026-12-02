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
import {Shelf} from './shelf.js';
import {Library} from './library.js';
import {DesktopCards} from './cards.js';
import {Greeting} from './greeting.js';
import {ProductivityBar} from './productivity.js';
import {Surfaces} from './surfaces.js';
import {NotificationMotion} from './notifications.js';
import {ControlCenter} from './controlCenter.js';
import {AuthenticationBranding} from './authentication.js';
import {SpacesView} from './spaces.js';

const Launcher = GObject.registerClass(class Launcher extends PanelMenu.Button {
    _init(open, settings) {
        super._init(0.0, 'Ask SaffronCore', true);
        const button = new St.Button({style_class: 'saffroncore-launcher', can_focus: true, accessible_name: 'Open Ask SaffronCore, Super K'});
        const line = new St.BoxLayout({style_class: 'saffroncore-brand'});
        line.add_child(new St.Icon({icon_name: 'saffroncore', icon_size: 22}));
        const label = new St.Label({text: 'Ask SaffronCore', y_align: Clutter.ActorAlign.CENTER});
        line.add_child(label);
        const update = () => { label.visible = settings.get_boolean('taskbar-search-label'); };
        const changed = settings.connect('changed::taskbar-search-label', update);
        this.connect('destroy', () => settings.disconnect(changed));
        update();
        line.add_child(new St.Icon({icon_name: 'system-search-symbolic', icon_size: 13, style_class: 'saffroncore-launch-glyph'}));
        button.set_child(line);
        button.connect('clicked', open);
        this.add_child(button);
    }
});

const Spaces = GObject.registerClass(class Spaces extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'SaffronCore Spaces');
        this._label = new St.Label({style_class: 'saffroncore-space-label', y_align: Clutter.ActorAlign.CENTER});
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
        this._label.text = '◫';
        this.menu.removeAll();
        const heading = new PopupMenu.PopupMenuItem('Workspaces', {reactive: false});
        heading.add_style_class_name('saffroncore-menu-heading');
        this.menu.addMenuItem(heading);
        for (let i = 0; i < manager.n_workspaces; i++) {
            const workspace = manager.get_workspace_by_index(i);
            const windows = workspace.list_windows().filter(window => !window.skip_taskbar);
            const item = this.menu.addAction(`Desktop ${i + 1}   ${windows.length ? `${windows.length} windows` : 'Empty'}`,
                () => workspace.activate(global.get_current_time()));
            if (i === current) item.setOrnament(PopupMenu.Ornament.DOT);
        }
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this.menu.addAction('See all spaces', () => Main.overview.show());
    }
});

const FocusIndicator = GObject.registerClass(class FocusIndicator extends PanelMenu.Button {
    _init(toggle) {
        super._init(0.0, 'SaffronCore Focus');
        const line = new St.BoxLayout({style_class: 'saffroncore-focus-pill'});
        line.add_child(new St.Icon({icon_name: 'saffroncore-focus-symbolic', icon_size: 16}));
        this.label = new St.Label({text: 'Focus', y_align: Clutter.ActorAlign.CENTER});
        line.add_child(this.label);
        this.add_child(line);
        const heading = new PopupMenu.PopupMenuItem('Focus timer', {reactive: false});
        heading.add_style_class_name('saffroncore-menu-heading');
        this.menu.addMenuItem(heading);
        this.action = this.menu.addAction('Start focus', toggle);
        this.menu.addMenuItem(new PopupMenu.PopupMenuItem('Notification banners pause, then return.', {reactive: false}));
    }
    update(focus) {
        this.label.text = focus.text;
        this.action.label.text = focus.active ? 'End focus' : 'Start focus';
        if (focus.active) this.add_style_class_name('saffroncore-focus-active');
        else this.remove_style_class_name('saffroncore-focus-active');
    }
});

const DBUS = '<node><interface name="org.saffroncore.Shell"><method name="OpenCompass"/><method name="OpenLibrary"/><method name="OpenControlCenter"/><method name="ToggleFocus"/></interface></node>';

export default class SaffronCoreExtension extends Extension {
    enable() {
        this._greeting = new Greeting();
        this._authentication = new AuthenticationBranding();
        this._greeterOnly = Main.sessionMode.isGreeter;
        if (this._greeterOnly) return;
        this._settings = this.getSettings();
        this._surfaces = new Surfaces(this._settings);
        Main.panel.add_style_class_name('saffroncore-panel');
        this._launcher = new Launcher(() => this.OpenCompass(), this._settings);
        this._spaces = new Spaces();
        this._focusIndicator = new FocusIndicator(() => this.ToggleFocus());
        this._focus = new Focus(this._settings, new Gio.Settings({schema_id: 'org.gnome.desktop.notifications'}), () => {
            if (this._focus) this._focusIndicator.update(this._focus);
            this._productivity?.queueRender();
            this._cards?.refresh();
        });
        this._focusIndicator.update(this._focus);
        this._controlCenter = new ControlCenter(this._settings, this._focus, () => this.ToggleFocus());
        this._compass = new Compass(() => this.actions());
        this._library = new Library(() => this.OpenCompass());
        this._spacesView = new SpacesView(() => this.OpenLibrary());
        Main.panel.addToStatusArea('saffroncore-launcher', this._launcher, 0, 'left');
        Main.panel.addToStatusArea('saffroncore-spaces', this._spaces, 1, 'left');
        Main.panel.addToStatusArea('saffroncore-focus', this._focusIndicator, 0, 'right');
        this._shelf = new Shelf(this._settings, () => this.OpenLibrary());
        this._cards = new DesktopCards(this._settings, this._focus, () => this.ToggleFocus());
        this._productivity = new ProductivityBar(this._settings, this._focus, () => this.ToggleFocus());
        this._notifications = new NotificationMotion(this._settings, this._productivity);
        this._activities = Main.panel.statusArea.activities;
        this._activitiesVisible = this._activities?.visible;
        this._activities?.hide();
        Main.wm.addKeybinding('open-compass', this._settings, Meta.KeyBindingFlags.NONE,
            Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW, () => this.OpenCompass());
        Main.wm.addKeybinding('open-notes', this._settings, Meta.KeyBindingFlags.NONE,
            Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW, () => Util.spawn(['saffroncore-notes']));
        Main.wm.addKeybinding('open-productivity', this._settings, Meta.KeyBindingFlags.NONE,
            Shell.ActionMode.NORMAL, () => this._productivity.reveal());
        Main.wm.setCustomKeybindingHandler('toggle-application-view',
            Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW, () => this.OpenLibrary());
        this._exported = Gio.DBusExportedObject.wrapJSObject(DBUS, this);
        this._exported.export(Gio.DBus.session, '/org/saffroncore/Shell');
        this._sessionId = Main.sessionMode.connect('updated', () => this.syncSession());
        this._startupId = Main.layoutManager.connect('startup-complete', () => {
            Main.overview.hide();
            this._greeting.welcome();
            Main.layoutManager.disconnect(this._startupId);
            this._startupId = 0;
        });
        this.syncSession();
        Util.spawn(['/usr/bin/python3', '/usr/share/saffroncore/session.py']);
    }
    syncSession() {
        const visible = !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter;
        [this._launcher, this._spaces].forEach(actor => { actor.visible = visible; });
        this._focusIndicator.hide();
        if (!visible) { this._compass.close(); this._library.close(); }
    }
    OpenCompass() {
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter) return;
        Main.overview.hide();
        this._library.close();
        this._focusIndicator.menu.close();
        this._spaces.menu.close();
        this._compass.present();
    }
    OpenLibrary() {
        if (Main.sessionMode.isLocked || Main.sessionMode.isGreeter) return;
        Main.overview.hide();
        this._compass.close();
        this._spaces.menu.close();
        this._library.present();
    }
    ToggleFocus() {
        if (!Main.sessionMode.isLocked && !Main.sessionMode.isGreeter) this._focus.toggle();
    }
    OpenControlCenter() { this._controlCenter.open(); }
    actions() {
        return [
            {title: 'App library', detail: 'All your apps, in one place', icon: 'saffroncore-library', keywords: 'apps applications launcher', activate: () => this.OpenLibrary()},
            {title: 'SaffronCore Notes', detail: 'Private local notes and a daily checklist', icon: 'saffroncore-notes', keywords: 'write task todo productivity', activate: () => Util.spawn(['saffroncore-notes'])},
            {title: 'SaffronCore Home', detail: 'Desktop preferences and system information', icon: 'saffroncore', keywords: 'welcome settings system', activate: () => Util.spawn(['saffroncore-welcome'])},
            {title: this._focus.active ? 'End focus' : 'Start a focus', detail: this._focus.active ? `${this._focus.text} remaining · restore notification banners` : 'Focus timer with notification banners paused', icon: 'saffroncore-focus-symbolic', keywords: 'quiet notifications timer', activate: () => this.ToggleFocus()},
            {title: 'Desktop appearance', detail: 'Wallpaper, colors and effects', icon: 'applications-graphics-symbolic', keywords: 'wallpaper dock theme glass', activate: () => Util.spawn(['saffroncore-welcome', '--page=appearance'])},
            {title: 'Taskbar settings', detail: 'Size, appearance and pinned apps', icon: 'view-grid-symbolic', keywords: 'dock icons reorder move pin customize', activate: () => Util.spawn(['saffroncore-welcome', '--page=taskbar'])},
            {title: 'Desktop widgets', detail: 'Choose clock, calendar and Focus widgets', icon: 'preferences-desktop-display-symbolic', keywords: 'cards remove customize', activate: () => Util.spawn(['saffroncore-welcome', '--page=widgets'])},
            {title: 'Productivity Bar settings', detail: 'Position, visibility and keyboard access', icon: 'audio-x-generic-symbolic', keywords: 'media autohide top bar', activate: () => Util.spawn(['saffroncore-welcome', '--page=productivity'])},
            {title: 'Hardware & power', detail: 'Hardware information and power profiles', icon: 'computer-symbolic', keywords: 'cpu intel amd battery performance', activate: () => Util.spawn(['saffroncore-welcome', '--page=hardware'])},
            {title: 'See your spaces', detail: 'Windows and workspaces, together', icon: 'view-grid-symbolic', keywords: 'overview switch desktop', activate: () => Main.overview.show()},
            {title: 'System updates', detail: 'USB recommended · online testing available', icon: 'org.gnome.Software', keywords: 'install update packages', activate: () => Util.spawn(['saffroncore-system-update'])},
        ];
    }
    disable() {
        this._greeting?.destroy();
        this._authentication?.destroy();
        this._authentication = null;
        this._greeting = null;
        if (this._greeterOnly) return;
        this._surfaces?.destroy();
        this._controlCenter?.destroy();
        this._controlCenter = null;
        this._spacesView?.destroy();
        this._spacesView = null;
        this._surfaces = null;
        if (this._startupId) Main.layoutManager.disconnect(this._startupId);
        if (this._sessionId) Main.sessionMode.disconnect(this._sessionId);
        Main.wm.removeKeybinding('open-compass');
        Main.wm.removeKeybinding('open-notes');
        Main.wm.removeKeybinding('open-productivity');
        Main.wm.setCustomKeybindingHandler('toggle-application-view',
            Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW, () => Main.overview.showApps());
        this._exported?.unexport();
        this._compass?.destroy();
        this._notifications?.destroy();
        this._notifications = null;
        this._productivity?.destroy();
        this._productivity = null;
        this._library?.destroy();
        this._cards?.destroy();
        this._cards = null;
        this._shelf?.destroy();
        const shellSettings = new Gio.Settings({schema_id: 'org.gnome.shell'});
        const stillEnabled = shellSettings.get_strv('enabled-extensions').includes(this.uuid) &&
            !shellSettings.get_strv('disabled-extensions').includes(this.uuid) &&
            !shellSettings.get_boolean('disable-user-extensions');
        this._focus?.destroy(stillEnabled);
        this._launcher?.destroy();
        this._spaces?.destroy();
        this._focusIndicator?.destroy();
        if (this._activitiesVisible) this._activities?.show();
        Main.panel.remove_style_class_name('saffroncore-panel');
        this._startupId = this._sessionId = 0;
        this._compass = this._focus = this._launcher = this._spaces = this._focusIndicator = null;
        this._settings = this._exported = this._activities = null;
        this._library = this._cards = this._shelf = null;
    }
}
