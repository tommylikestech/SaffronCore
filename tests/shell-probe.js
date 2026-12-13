// Read-only integration probe, installed ONLY in disposable QA VMs, never shipped.
import Gio from 'gi://Gio';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
export default class Probe extends Extension {
    enable() {
        this._bus = Gio.DBusExportedObject.wrapJSObject('<node><interface name="org.saffroncore.TestProbe"><method name="Read"><arg type="s" direction="out"/></method></interface></node>', this);
        this._bus.export(Gio.DBus.session, '/org/saffroncore/TestProbe');
    }
    Read() {
        this._actorIds ??= new WeakMap();
        this._nextActorId ??= 0;
        const actorId = actor => {
            if (!actor) return 0;
            if (!this._actorIds.has(actor)) this._actorIds.set(actor, ++this._nextActorId);
            return this._actorIds.get(actor);
        };
        const ext = Main.extensionManager.lookup('saffroncore@saffroncore.local')?.stateObj;
        const bar = ext?._productivity;
        const library = ext?._library;
        const tray = Main.messageTray;
        const cards = ext?._cards;
        const shelf = ext?._shelf;
        const monitor = Main.layoutManager.primaryMonitor;
        const work = Main.layoutManager.getWorkAreaForMonitor(Main.layoutManager.primaryIndex);
        const frame = global.display.focus_window?.get_frame_rect();
        return JSON.stringify({
            animations: St.Settings.get().enable_animations,
            bar: bar?._chrome.visible, barMapped: bar?._chrome.mapped,
            presentation: bar?._presentation,
            orb: bar?._orb?.mapped,
            orbBounds: bar?._orb?.mapped ? [...bar._orb.get_transformed_position(), ...bar._orb.get_transformed_size()] : null,
            orbStyle: bar?._orb?.child?.get_style(),
            barStyle: bar?.actor?.get_style(),
            artworkPath: bar?._artwork?._path,
            artworkProcess: !!bar?._artwork?._process,
            lockClocks: [...(ext?._greeting?._lockClocks?.keys() ?? [])].map(c=>({style:c._time.get_style(), date:c._date.visible})),
            authPrompts: [...(ext?._greeting?._prompts?.values() ?? [])].map(p=>({time:p.time.text,style:p.time.get_style(),glass:p.glass.visible,date:p.date.visible,greeting:p.greeting.visible})),
            barControls: bar?.actor ? (()=>{ const walk=a=>a.get_children().flatMap(c=>[c,...walk(c)]); return walk(bar.actor).filter(a=>a.can_focus&&a.mapped).map(a=>({name:a.accessible_name,bounds:[...a.get_transformed_position(),...a.get_transformed_size()]})); })() : [],
            notificationCount: bar?._notificationCount?.(),
            historyButton: bar?._notificationButton?.mapped ? [...bar._notificationButton.get_transformed_position(), ...bar._notificationButton.get_transformed_size()] : null,
            historyOpen: Main.panel.statusArea.dateMenu.menu.isOpen,
            historyScroll: (() => {const a=Main.panel.statusArea.dateMenu._messageList?._scrollView?.vadjustment;return a ? {value:a.value,upper:a.upper,page:a.page_size}:null;})(),
            notificationSources: Main.messageTray.getSources().map(source=>({title:source.title,notifications:source.notifications.map(n=>({title:n.title,body:n.body}))})),
            notificationActive: !!bar?._notificationActive,
            notificationState: tray._notificationState,
            notificationScale: [tray._bannerBin.scale_x, tray._bannerBin.scale_y],
            notificationBounds: [...tray._bannerBin.get_transformed_position(), ...tray._bannerBin.get_transformed_size()],
            notificationTitle: tray._notification?.title ?? null,
            notificationNativeActions: tray._notification?.actions?.length ?? 0,
            notificationStyled: tray._banner?.has_style_class_name('saffroncore-notification') ?? false,
            libraryOpen: library?.visible,
            libraryPage: library?._page,
            libraryProgress: library?._adjustment?.value,
            libraryPages: library?._pages,
            libraryCachedPages: library?._pageActors?.size,
            librarySwipe: library?._swipe?.enabled,
            overviewState: Main.overview._overview.controls._stateAdjustment.value,
            overviewAppsVisible: Main.overview._overview.controls._appDisplay.visible,
            spacesToolbar: !!ext?._spacesView?._bar.mapped,
            nativeSearchParent: Main.overview._overview.controls._searchEntry.get_parent() === ext?._spacesView?._bar,
            nativeSearchActive: Main.overview._overview.controls.searchController.searchActive,
            spacesAppsBounds: ext?._spacesView?._apps.mapped ? [...ext._spacesView._apps.get_transformed_position(), ...ext._spacesView._apps.get_transformed_size()] : null,
            controlCenter: !!ext?._controlCenter?._heading.mapped,
            settingsTarget: ext?._controlCenter?._settingsButton?._settingsApp.get_id() ?? null,
            settingsButtonBounds: ext?._controlCenter?._settingsButton?.mapped ? [...ext._controlCenter._settingsButton.get_transformed_position(), ...ext._controlCenter._settingsButton.get_transformed_size()] : null,
            focusToggle: ext?._controlCenter?._focusToggle.checked,
            widgetToggle: ext?._controlCenter?._widgets.checked,
            widgetToggleBounds: ext?._controlCenter?._widgets.mapped ? [...ext._controlCenter._widgets.get_transformed_position(), ...ext._controlCenter._widgets.get_transformed_size()] : null,
            authenticationDialogs: ext?._authentication?._dialogs.size ?? 0,
            controlCenterBounds: ext?._controlCenter?._menu.box.mapped ? [...ext._controlCenter._menu.box.get_transformed_position(), ...ext._controlCenter._menu.box.get_transformed_size()] : null,
            libraryBounds: library ? [...library.dialogLayout.get_transformed_position(), ...library.dialogLayout.get_transformed_size()] : null,
            libraryViewport: library ? [...library._viewport.get_transformed_position(), ...library._viewport.get_transformed_size()] : null,
            barOpacity: bar?._chrome.opacity,
            barTransition: !!bar?._chrome.get_transition('opacity'),
            barHeadingId: actorId(bar?._heading),
            barDetail: bar?._detail?.text,
            barFont: bar?._heading?.get_theme_node().get_font().to_string(),
            barWidth: bar?.actor.width, barHeight: bar?.actor.height,
            barX: bar?._chrome.x, barY: bar?._chrome.y,
            mediaExpanded: bar?._expanded,
            mediaPlayers: bar?._players?.size,
            cardsX: cards?.actor.x,
            cardsY: cards?.actor.y,
            quickHeader: Main.panel.statusArea.quickSettings.menu.box.get_first_child()?.has_style_class_name('saffroncore-surface-heading') || Main.panel.statusArea.quickSettings.menu.box.get_first_child()?.has_style_class_name('saffroncore-control-heading'),
            calendarHeader: Main.panel.statusArea.dateMenu.menu.box.get_first_child()?.has_style_class_name('saffroncore-surface-heading'),
            menuGlass: Main.panel.statusArea.quickSettings.menu.actor.has_style_class_name('saffroncore-glass'),
            edge: bar?._edge.visible,
            cards: cards?.actor.visible, clock: cards?._clockCard.visible,
            calendar: cards?._calendarCard.visible, focus: cards?._focusCard.visible,
            dash: Main.overview.dash.visible, dashHeight: Main.overview.dash.height,
            shelf: shelf?.actor.visible, shelfMapped: shelf?.actor.mapped,
            shelfParent: shelf?.actor.get_parent() === Main.panel._leftBox ? 'left' : 'center',
            panelY: Main.layoutManager.panelBox.y, panelHeight: Main.panel.height,
            overview: Main.overview.visible, locked: Main.sessionMode.isLocked,
            focusedWindow: global.display.focus_window?.get_title() ?? null,
            focusedApp: global.display.focus_window?.get_gtk_application_id() ?? null,
            focusedBounds: frame ? [frame.x, frame.y, frame.width, frame.height] : null,
            workTop: work.y, monitorTop: monitor.y,
        });
    }
    disable() { this._bus.unexport(); this._bus = null; }
}
