import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as ModalDialog from 'resource:///org/gnome/shell/ui/modalDialog.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';
import {rankMatches} from './search.js';

export const Compass = GObject.registerClass(class Compass extends ModalDialog.ModalDialog {
    _init(actions) {
        super._init({styleClass: 'saffroncore-compass', destroyOnClose: false});
        this._actions = actions;
        this._rows = [];
        this._selected = 0;
        const masthead = new St.BoxLayout({style_class: 'compass-masthead'});
        masthead.add_child(new St.Icon({icon_name: 'saffroncore-compass', icon_size: 38}));
        const titles = new St.BoxLayout({vertical: true, x_expand: true});
        titles.add_child(new St.Label({text: 'SAFFRONCORE · ONE', style_class: 'compass-eyebrow'}));
        titles.add_child(new St.Label({text: 'Ask SaffronCore', style_class: 'compass-title'}));
        masthead.add_child(titles);
        const close = new St.Button({style_class: 'compass-close', can_focus: true,
            accessible_name: 'Close Ask SaffronCore', child: new St.Icon({icon_name: 'window-close-symbolic', icon_size: 18})});
        close.connect('clicked', () => this.close());
        masthead.add_child(close);
        this.contentLayout.add_child(masthead);
        this._entry = new St.Entry({style_class: 'compass-search', can_focus: true,
            hint_text: 'What would you like to find or do?', accessible_name: 'Search the web or open an app',
            primary_icon: new St.Icon({icon_name: 'system-search-symbolic', icon_size: 20})});
        this.contentLayout.add_child(this._entry);
        this._caption = new St.Label({style_class: 'compass-section'});
        this.contentLayout.add_child(this._caption);
        this._list = new St.BoxLayout({vertical: true, style_class: 'compass-results'});
        this.contentLayout.add_child(this._list);
        this.contentLayout.add_child(new St.Label({text: 'Only submitted web searches leave your device.   Enter to open.', style_class: 'compass-hint'}));
        this.buttonLayout.hide();
        this.setInitialKeyFocus(this._entry);
        this._entry.clutter_text.connect('text-changed', () => this._render());
        this._entry.clutter_text.connect('activate', () => this._activate(this._selected));
        this.connect('key-press-event', (_actor, event) => {
            const key = event.get_key_symbol();
            if (key === Clutter.KEY_Escape) {
                this.close();
                return Clutter.EVENT_STOP;
            }
            if (key === Clutter.KEY_Down || key === Clutter.KEY_Up) {
                if (this._rows.length)
                    this._select((this._selected + (key === Clutter.KEY_Down ? 1 : -1) + this._rows.length) % this._rows.length);
                return Clutter.EVENT_STOP;
            }
            return Clutter.EVENT_PROPAGATE;
        });
    }

    present() {
        const monitor = global.display.get_monitor_geometry(global.display.get_current_monitor());
        this._limit = Math.max(3, Math.min(7, Math.floor((monitor.height - 330) / 66)));
        const system = Shell.AppSystem.get_default();
        this._apps = system.get_installed()
            .filter(info => info.should_show())
            .map(info => system.lookup_app(info.get_id()))
            .filter(app => app !== null)
            .sort((a, b) => a.get_name().localeCompare(b.get_name()))
            .map(app => ({title: app.get_name(), detail: app.get_description() || 'Application',
                keywords: (app.get_app_info().get_keywords() || []).join(' '), app,
                activate: () => app.activate()}));
        this._entry.set_text('');
        this._render();
        this.open(global.get_current_time());
    }

    _render() {
        const query = this._entry.get_text().trim();
        const actions = this._actions();
        const matches = rankMatches(query ? [...actions, ...(this._apps ?? [])] : actions, query, (this._limit ?? 6) - (query ? 1 : 0));
        if (query) matches.unshift({title: 'Search the web', detail: query + ' · opens your browser', icon: 'system-search-symbolic', activate: () => Util.spawn(['ask-saffroncore', query])});
        this._caption.text = query ? `${matches.length} RESULT${matches.length === 1 ? '' : 'S'}` : 'YOUR SAFFRONCORE';
        this._list.destroy_all_children();
        this._rows = [];
        for (const item of matches) {
            const row = new St.Button({style_class: 'compass-result', can_focus: true, x_expand: true,
                accessible_name: `${item.title}, ${item.detail}`});
            const line = new St.BoxLayout({style_class: 'compass-result-line', x_expand: true, x_align: Clutter.ActorAlign.FILL});
            line.add_child(item.app ? item.app.create_icon_texture(34) : new St.Icon({icon_name: item.icon, icon_size: 30, style_class: 'compass-action-icon'}));
            const words = new St.BoxLayout({vertical: true, x_expand: true});
            words.add_child(new St.Label({text: item.title, style_class: 'compass-result-title'}));
            const detail = new St.Label({text: item.detail, style_class: 'compass-result-detail'});
            detail.clutter_text.ellipsize = Pango.EllipsizeMode.END;
            words.add_child(detail);
            line.add_child(words);
            if (item.app)
                line.add_child(new St.Label({text: 'APP', style_class: 'compass-result-kind', y_align: Clutter.ActorAlign.CENTER}));
            row.set_child(line);
            const index = this._rows.length;
            row.connect('clicked', () => this._activate(index));
            row.connect('key-focus-in', () => this._select(index));
            this._list.add_child(row);
            this._rows.push({row, item});
        }
        if (!matches.length)
            this._list.add_child(new St.Label({text: 'No matches. Try an app name, “power”, or “focus”.', style_class: 'compass-empty'}));
        this._select(0);
    }

    _select(index) {
        this._selected = index;
        this._rows.forEach(({row}, i) => {
            if (i === index) row.add_style_class_name('selected');
            else row.remove_style_class_name('selected');
        });
    }

    _activate(index) {
        const result = this._rows[index];
        if (!result) return;
        this.close();
        result.item.activate();
    }
});
