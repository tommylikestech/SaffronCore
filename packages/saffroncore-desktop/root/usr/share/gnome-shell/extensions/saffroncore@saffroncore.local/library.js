import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as ModalDialog from 'resource:///org/gnome/shell/ui/modalDialog.js';
import * as AppFavorites from 'resource:///org/gnome/shell/ui/appFavorites.js';
import {rankMatches} from './search.js';
import {animateIn} from './motion.js';

export const Library = GObject.registerClass(class Library extends ModalDialog.ModalDialog {
    _init(ask) {
        super._init({styleClass: 'saffroncore-library', destroyOnClose: false});
        this._ask = ask;
        this._page = 0;
        this._appsDirty = true;
        const top = new St.BoxLayout({style_class: 'library-top'});
        const title = new St.BoxLayout({vertical: true, x_expand: true});
        title.add_child(new St.Label({text: 'SAFFRONCORE', style_class: 'library-eyebrow'}));
        title.add_child(new St.Label({text: 'Your apps.', style_class: 'library-title'}));
        top.add_child(title);
        const close = new St.Button({style_class: 'library-close', can_focus: true, accessible_name: 'Close app library',
            child: new St.Icon({icon_name: 'window-close-symbolic', icon_size: 18})});
        close.connect('clicked', () => this.close());
        top.add_child(close);
        this.contentLayout.add_child(top);
        this._entry = new St.Entry({style_class: 'library-search', can_focus: true, hint_text: 'Find an app',
            accessible_name: 'Find an installed application',
            primary_icon: new St.Icon({icon_name: 'system-search-symbolic', icon_size: 18})});
        this.contentLayout.add_child(this._entry);
        this._entry.clutter_text.connect('text-changed', () => { this._page = 0; this._render(); });
        this._entry.clutter_text.connect('activate', () => this._activate(this._matches[this._page * this._rows * this._columns]));
        this._grid = new St.Widget({layout_manager: new Clutter.GridLayout(), style_class: 'library-grid', x_expand: true});
        this.contentLayout.add_child(this._grid);
        const footer = new St.BoxLayout({style_class: 'library-footer'});
        this._previous = new St.Button({label: '‹', style_class: 'library-page-button', can_focus: true, accessible_name: 'Previous apps'});
        this._next = new St.Button({label: '›', style_class: 'library-page-button', can_focus: true, accessible_name: 'Next apps'});
        this._previous.connect('clicked', () => this._turn(-1));
        this._next.connect('clicked', () => this._turn(1));
        this._pageLabel = new St.Label({style_class: 'library-page-label', y_align: Clutter.ActorAlign.CENTER});
        footer.add_child(this._previous);
        footer.add_child(this._pageLabel);
        footer.add_child(this._next);
        const askButton = new St.Button({label: 'Ask SaffronCore  ↗', style_class: 'library-ask', can_focus: true,
            x_expand: true, x_align: Clutter.ActorAlign.END});
        askButton.connect('clicked', () => { this.close(); this._ask(); });
        footer.add_child(askButton);
        this.contentLayout.add_child(footer);
        this.buttonLayout.hide();
        this.setInitialKeyFocus(this._entry);
        this.connect('key-press-event', (_actor, event) => {
            const key = event.get_key_symbol();
            if (key === Clutter.KEY_Escape) { this.close(); return Clutter.EVENT_STOP; }
            if (key === Clutter.KEY_Page_Down || key === Clutter.KEY_Page_Up) {
                this._turn(key === Clutter.KEY_Page_Down ? 1 : -1);
                return Clutter.EVENT_STOP;
            }
            return Clutter.EVENT_PROPAGATE;
        });
        this._installedId = Shell.AppSystem.get_default().connect('installed-changed', () => {
            this._appsDirty = true;
            this._gridKey = null;
            if (this.visible) this._loadApps();
        });
        this._favorites = AppFavorites.getAppFavorites();
        this._favoritesId = this._favorites.connect('changed', () => { this._appsDirty = true; });
        this.connect('destroy', () => {
            Shell.AppSystem.get_default().disconnect(this._installedId);
            this._favorites.disconnect(this._favoritesId);
        });
    }

    _loadApps() {
        this._appsDirty = false;
        const system = Shell.AppSystem.get_default();
        const favorites = AppFavorites.getAppFavorites().getFavorites().map(app => app.get_id());
        this._apps = system.get_installed().filter(info => info.should_show())
            .map(info => system.lookup_app(info.get_id())).filter(Boolean)
            .sort((a, b) => {
                const ai = favorites.indexOf(a.get_id());
                const bi = favorites.indexOf(b.get_id());
                return (ai < 0 ? 999 : ai) - (bi < 0 ? 999 : bi) || a.get_name().localeCompare(b.get_name());
            }).map(app => ({app, title: app.get_name(), keywords: (app.get_app_info().get_keywords() || []).join(' ')}));
        this._render();
    }

    present() {
        const monitor = Main.layoutManager.currentMonitor ?? Main.layoutManager.primaryMonitor;
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        this._columns = Math.max(3, Math.min(8, Math.floor((monitor.width / scale - 150) / 112)));
        this._rows = Math.max(2, Math.min(4, Math.floor((monitor.height / scale - 310) / 106)));
        this.dialogLayout.set_style(`width: ${this._columns * 112 + 72}px;`);
        this._page = 0;
        this._entry.set_text('');
        if (this._appsDirty) this._loadApps();
        else this._render();
        this.open(global.get_current_time());
    }

    _turn(delta) {
        const previous = this._page;
        this._page = Math.max(0, Math.min(this._pages - 1, this._page + delta));
        this._render();
        if (previous !== this._page) animateIn(this._grid, {x: delta * 12, y: 0, duration: 140});
    }

    _render() {
        if (!this._apps || !this._columns) return;
        const query = this._entry.get_text().trim();
        this._matches = query ? rankMatches(this._apps, query, this._apps.length) : this._apps;
        const perPage = this._columns * this._rows;
        this._pages = Math.max(1, Math.ceil(this._matches.length / perPage));
        this._page = Math.min(this._page, this._pages - 1);
        this._pageLabel.text = `${this._page + 1} / ${this._pages}`;
        this._previous.reactive = this._page > 0;
        this._next.reactive = this._page < this._pages - 1;
        this._previous.opacity = this._previous.reactive ? 255 : 70;
        this._next.opacity = this._next.reactive ? 255 : 70;
        const visible = this._matches.slice(this._page * perPage, (this._page + 1) * perPage);
        const key = JSON.stringify([this._columns, this._rows, visible.map(item => item.app.get_id())]);
        if (this._gridKey === key) return;
        this._gridKey = key;
        this._grid.remove_all_transitions();
        this._grid.opacity = 255;
        this._grid.translation_x = this._grid.translation_y = 0;
        this._grid.destroy_all_children();
        this._grid.set_height(this._rows * 106);
        visible.forEach((item, index) => {
            const button = new St.Button({style_class: 'library-app', can_focus: true,
                accessible_name: item.title, width: 112, height: 106});
            const tile = new St.BoxLayout({vertical: true, style_class: 'library-app-content', x_align: Clutter.ActorAlign.CENTER});
            tile.add_child(item.app.create_icon_texture(54));
            const label = new St.Label({text: item.title, style_class: 'library-app-name', width: 104, x_align: Clutter.ActorAlign.CENTER});
            label.clutter_text.ellipsize = Pango.EllipsizeMode.END;
            tile.add_child(label);
            button.set_child(tile);
            button.connect('clicked', () => this._activate(item));
            this._grid.layout_manager.attach(button, index % this._columns, Math.floor(index / this._columns), 1, 1);
        });
        if (!this._matches.length)
            this._grid.layout_manager.attach(new St.Label({text: 'No matching apps. Try another name.', style_class: 'library-empty'}), 0, 0, this._columns, 1);
    }

    _activate(item) {
        if (!item) return;
        this.close();
        item.app.activate();
    }
});
