import Clutter from 'gi://Clutter';
import GObject from 'gi://GObject';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as ModalDialog from 'resource:///org/gnome/shell/ui/modalDialog.js';
import * as AppFavorites from 'resource:///org/gnome/shell/ui/appFavorites.js';
import {SwipeTracker} from 'resource:///org/gnome/shell/ui/swipeTracker.js';
import {rankMatches} from './search.js';
import {animateIn} from './motion.js';

export const Library = GObject.registerClass(class Library extends ModalDialog.ModalDialog {
    _init(ask) {
        super._init({styleClass: 'saffroncore-library', destroyOnClose: false});
        this._ask = ask;
        this._page = 0;
        this._appsDirty = true;
        this._pageActors = new Map();
        const top = new St.BoxLayout({style_class: 'library-top'});
        const title = new St.BoxLayout({vertical: true, x_expand: true});
        title.add_child(new St.Label({text: 'Your apps', style_class: 'library-title'}));
        title.add_child(new St.Label({text: 'Swipe between pages', style_class: 'library-subtitle'}));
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
        this._viewport = new St.Widget({reactive: true, clip_to_allocation: true, style_class: 'library-viewport'});
        this._strip = new St.Widget();
        this._viewport.add_child(this._strip);
        this.contentLayout.add_child(this._viewport);
        this._adjustment = new St.Adjustment({actor: this._viewport, lower: 0, upper: 1, page_size: 1});
        this._adjustment.connect('notify::value', () => this._positionPages());
        this._swipe = new SwipeTracker(this._viewport, Clutter.Orientation.HORIZONTAL, Shell.ActionMode.SYSTEM_MODAL, {allowDrag: false});
        this._swipe.enabled = false;
        this._swipe.connect('begin', (tracker, monitor) => {
            if (!this.mapped || monitor !== this._monitorConstraint.index || this._pages < 2) return;
            this._adjustment.remove_transition('value');
            this._swiping = true;
            tracker.confirmSwipe(this._pageWidth,
                Array.from({length: this._pages}, (_, i) => i), this._adjustment.value, Math.round(this._adjustment.value));
        });
        this._swipe.connect('update', (_tracker, progress) => { this._adjustment.value = progress; });
        this._swipe.connect('end', (_tracker, duration, page) => {
            this._swiping = false;
            this._goToPage(page, Math.min(320, duration));
        });
        this._viewport.connect('scroll-event', (_actor, event) => {
            if (this._swipe.canHandleScrollEvent(event)) return Clutter.EVENT_PROPAGATE;
            const direction = event.get_scroll_direction();
            if (direction === Clutter.ScrollDirection.SMOOTH) return Clutter.EVENT_PROPAGATE;
            const time = event.get_time();
            if (!this._lastScroll || time - this._lastScroll > 220) {
                this._turn([Clutter.ScrollDirection.UP, Clutter.ScrollDirection.LEFT].includes(direction) ? -1 : 1);
                this._lastScroll = time;
            }
            return Clutter.EVENT_STOP;
        });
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
            this._swipe.enabled = false;
            this._swipe.destroy();
            this._adjustment.remove_transition('value');
            Shell.AppSystem.get_default().disconnect(this._installedId);
            this._favorites.disconnect(this._favoritesId);
        });
    }

    vfunc_captured_event(event) {
        const type = event.type();
        if (type === Clutter.EventType.TOUCH_BEGIN && this._pointerDrag) return Clutter.EVENT_STOP;
        if ([Clutter.EventType.BUTTON_PRESS, Clutter.EventType.TOUCH_BEGIN].includes(type)) {
            const [x, y] = event.get_coords();
            const [left, top] = this.dialogLayout.get_transformed_position();
            const [width, height] = this.dialogLayout.get_transformed_size();
            if (x < left || x >= left + width || y < top || y >= top + height) {
                this.close();
                return Clutter.EVENT_STOP;
            }
            const [vx, vy] = this._viewport.get_transformed_position();
            const [vw, vh] = this._viewport.get_transformed_size();
            if (!this._pointerDrag && (type === Clutter.EventType.TOUCH_BEGIN || event.get_button() === 1) &&
                x >= vx && x < vx + vw && y >= vy && y < vy + vh) {
                this._adjustment.remove_transition('value');
                let target = global.stage.get_actor_at_pos(Clutter.PickMode.REACTIVE, x, y);
                while (target && target !== this._viewport && !target._saffronItem) target = target.get_parent();
                this._pointerDrag = {x, y, progress: this._adjustment.value, target,
                    slot: type === Clutter.EventType.TOUCH_BEGIN ? event.get_event_sequence().get_slot() : null};
                this._swipe.enabled = false;
                // Own the complete pointer sequence so a swipe cannot also launch an icon.
                return Clutter.EVENT_STOP;
            }
        }
        const drag = this._pointerDrag;
        if (drag && (drag.slot !== null ? [Clutter.EventType.TOUCH_UPDATE, Clutter.EventType.TOUCH_END, Clutter.EventType.TOUCH_CANCEL].includes(type) && event.get_event_sequence().get_slot() === drag.slot :
            [Clutter.EventType.MOTION, Clutter.EventType.BUTTON_RELEASE].includes(type))) {
            const [x, y] = event.get_coords();
            const dx = x - drag.x;
            if ([Clutter.EventType.MOTION, Clutter.EventType.TOUCH_UPDATE].includes(type)) {
                if (!this._swiping && Math.abs(dx) > 12 && Math.abs(dx) > Math.abs(y - drag.y)) {
                    this._swiping = true;
                    drag.target = null;
                }
                if (this._swiping) this._adjustment.value = Math.max(0, Math.min(this._pages - 1, drag.progress - dx / this._pageWidth));
            } else if ([Clutter.EventType.BUTTON_RELEASE, Clutter.EventType.TOUCH_END, Clutter.EventType.TOUCH_CANCEL].includes(type)) {
                const swiped = this._swiping;
                this._pointerDrag = null;
                this._swiping = false;
                this._swipe.enabled = this.mapped && this._pages > 1;
                if (swiped) {
                    const turn = type !== Clutter.EventType.TOUCH_CANCEL && Math.abs(dx) > this._pageWidth * 0.18 ? -Math.sign(dx) : 0;
                    this._goToPage(Math.round(drag.progress) + turn);
                } else if (type !== Clutter.EventType.TOUCH_CANCEL && Math.hypot(dx, y - drag.y) < 12) {
                    this._activate(drag.target?._saffronItem);
                }
            }
            return Clutter.EVENT_STOP;
        }
        return super.vfunc_captured_event(event);
    }

    close() {
        this._swipe.enabled = false;
        this._swiping = false;
        this._pointerDrag = null;
        this._adjustment.remove_transition('value');
        this.dialogLayout.remove_all_transitions();
        if (St.Settings.get().enable_animations && !Main.sessionMode.isLocked) {
            this.dialogLayout.ease({translation_y: 8, scale_x: 0.985, scale_y: 0.985,
                duration: 100, mode: Clutter.AnimationMode.EASE_IN_QUAD});
        }
        super.close();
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
        this._columns = Math.max(2, Math.min(7, Math.floor((monitor.width / scale - 150) / 112)));
        this._rows = Math.max(1, Math.min(4, Math.floor((monitor.height / scale - 380) / 106)));
        this.dialogLayout.set_style(`width: ${this._columns * 112 + 72}px;`);
        this._pageWidth = this._columns * 112 * scale;
        this._pageHeight = this._rows * 106 * scale;
        this._viewport.set_size(this._pageWidth, this._pageHeight);
        this._page = 0;
        this._entry.set_text('');
        if (this._appsDirty) this._loadApps();
        else this._render();
        if (this.open(global.get_current_time())) {
            this.dialogLayout.remove_all_transitions();
            this.dialogLayout.set_pivot_point(0.5, 0.5);
            this.dialogLayout.scale_x = this.dialogLayout.scale_y = 1;
            animateIn(this.dialogLayout, {y: 12, duration: 180});
            this._swipe.enabled = this._pages > 1;
        }
    }

    _turn(delta) {
        this._goToPage(this._page + delta);
    }

    _goToPage(page, duration = 240) {
        const previous = this._page;
        this._page = Math.max(0, Math.min(this._pages - 1, Math.round(page)));
        if (previous !== this._page) this._entry.grab_key_focus();
        this._updateFooter();
        this._adjustment.ease(this._page, {duration: St.Settings.get().enable_animations ? duration : 0,
            mode: Clutter.AnimationMode.EASE_OUT_CUBIC});
    }

    _updateFooter() {
        this._pageLabel.text = `${this._page + 1} / ${this._pages}`;
        this._previous.reactive = this._page > 0;
        this._next.reactive = this._page < this._pages - 1;
        this._previous.opacity = this._previous.reactive ? 255 : 70;
        this._next.opacity = this._next.reactive ? 255 : 70;
    }

    _render() {
        if (!this._apps || !this._columns) return;
        const query = this._entry.get_text().trim();
        this._matches = query ? rankMatches(this._apps, query, this._apps.length) : this._apps;
        const perPage = this._columns * this._rows;
        this._pages = Math.max(1, Math.ceil(this._matches.length / perPage));
        this._page = Math.min(this._page, this._pages - 1);
        const key = JSON.stringify([this._pageWidth, this._pageHeight, this._matches.map(item => item.app.get_id())]);
        if (this._gridKey !== key) {
            this._gridKey = key;
            this._strip.destroy_all_children();
            this._pageActors.clear();
        }
        this._adjustment.remove_transition('value');
        this._adjustment.upper = this._pages;
        this._adjustment.value = this._page;
        this._strip.set_size(this._pageWidth * this._pages, this._pageHeight);
        this._updateFooter();
        this._positionPages();
        this._swipe.enabled = this.mapped && this._pages > 1;
    }

    _positionPages() {
        if (!this._matches || !this._pageWidth) return;
        const progress = this._adjustment.value;
        // Keep only neighboring pages alive, even with a large app collection.
        const first = Math.max(0, Math.floor(progress) - 1);
        const last = Math.min(this._pages - 1, Math.ceil(progress) + 1);
        for (const [page, actor] of this._pageActors) {
            if (page < first || page > last) { actor.destroy(); this._pageActors.delete(page); }
        }
        for (let page = first; page <= last; page++) {
            if (!this._pageActors.has(page)) this._createPage(page);
            for (const button of this._pageActors.get(page).get_children()) button.can_focus = page === this._page;
        }
        this._strip.translation_x = -progress * this._pageWidth;
    }

    _createPage(page) {
        const grid = new St.Widget({layout_manager: new Clutter.GridLayout(), style_class: 'library-grid',
            x: page * this._pageWidth, width: this._pageWidth, height: this._pageHeight});
        this._strip.add_child(grid);
        this._pageActors.set(page, grid);
        const perPage = this._columns * this._rows;
        const visible = this._matches.slice(page * perPage, (page + 1) * perPage);
        const scale = St.ThemeContext.get_for_stage(global.stage).scale_factor;
        visible.forEach((item, index) => {
            const button = new St.Button({style_class: 'library-app', can_focus: true,
                accessible_name: item.title, width: 112 * scale, height: 106 * scale});
            button._saffronItem = item;
            const tile = new St.BoxLayout({vertical: true, style_class: 'library-app-content', x_align: Clutter.ActorAlign.CENTER});
            tile.add_child(item.app.create_icon_texture(54));
            const label = new St.Label({text: item.title, style_class: 'library-app-name', width: 104 * scale, x_align: Clutter.ActorAlign.CENTER});
            label.clutter_text.ellipsize = Pango.EllipsizeMode.END;
            tile.add_child(label);
            button.set_child(tile);
            button.connect('clicked', () => this._activate(item));
            grid.layout_manager.attach(button, index % this._columns, Math.floor(index / this._columns), 1, 1);
        });
        if (!this._matches.length)
            grid.layout_manager.attach(new St.Label({text: 'No matching apps. Try another name.', style_class: 'library-empty'}), 0, 0, this._columns, 1);
    }

    _activate(item) {
        if (!item || this._swiping) return;
        this.close();
        item.app.activate();
    }
});
