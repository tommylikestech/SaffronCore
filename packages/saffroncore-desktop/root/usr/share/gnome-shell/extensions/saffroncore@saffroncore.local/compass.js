import * as Util from 'resource:///org/gnome/shell/misc/util.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

// Search is a normal, separately managed GTK window; web requests never run in Shell.
export class Compass {
    constructor() {
        this._windows = new Map();
        this._map = global.window_manager.connect('map', (_manager, actor) => {
            const window = actor.meta_window;
            if (window.get_gtk_application_id() !== 'org.saffroncore.Compass' || this._windows.has(window)) return;
            this._place(window, true);
            const size = window.connect('size-changed', () => this._place(window));
            const gone = window.connect('unmanaged', () => {
                window.disconnect(size);
                window.disconnect(gone);
                this._windows.delete(window);
            });
            this._windows.set(window, [size, gone]);
        });
    }

    _place(window, initial = false) {
        const work = Main.layoutManager.getWorkAreaForMonitor(window.get_monitor());
        const rect = window.get_frame_rect();
        const scale = Main.layoutManager.monitors[window.get_monitor()]?.geometry_scale ?? 1;
        const inset = 12 * scale;
        const x = initial ? work.x + (work.width - rect.width) / 2 : rect.x;
        const y = initial ? work.y + work.height * 0.18 : rect.y;
        const left = Math.max(work.x + inset, Math.min(x, work.x + work.width - rect.width - inset));
        const top = Math.max(work.y + inset, Math.min(y, work.y + work.height - rect.height - inset));
        if (Math.round(left) !== rect.x || Math.round(top) !== rect.y)
            window.move_frame(false, Math.round(left), Math.round(top));
    }

    present() { Util.spawn(['saffroncore-compass']); }
    close() {}
    destroy() {
        global.window_manager.disconnect(this._map);
        for (const [window, ids] of this._windows) ids.forEach(id => window.disconnect(id));
        this._windows.clear();
    }
}
