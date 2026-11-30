import * as Util from 'resource:///org/gnome/shell/misc/util.js';

// Search is a normal, separately managed GTK window; web requests never run in Shell.
export class Compass {
    present() { Util.spawn(['saffroncore-compass']); }
    close() {}
    destroy() {}
}
