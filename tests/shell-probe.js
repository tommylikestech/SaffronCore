// Read-only integration probe, installed ONLY in disposable QA VMs, never shipped.
import Gio from 'gi://Gio';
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
        const cards = ext?._cards;
        const shelf = ext?._shelf;
        const monitor = Main.layoutManager.primaryMonitor;
        const work = Main.layoutManager.getWorkAreaForMonitor(Main.layoutManager.primaryIndex);
        return JSON.stringify({
            bar: bar?._chrome.visible, barMapped: bar?._chrome.mapped,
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
            quickHeader: Main.panel.statusArea.quickSettings.menu.box.get_first_child()?.has_style_class_name('saffroncore-surface-heading'),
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
            workTop: work.y, monitorTop: monitor.y,
        });
    }
    disable() { this._bus.unexport(); this._bus = null; }
}
