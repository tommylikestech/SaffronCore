import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

// One bounded helper per visible track. Network and decoding never block Shell.
export class MediaArtwork {
    constructor() { this._serial = 0; this._url = ''; this._path = ''; }

    set(url, icon) {
        this._icon = icon;
        if (url === this._url) {
            if (this._path) icon.gicon = new Gio.FileIcon({file: Gio.File.new_for_path(this._path)});
            return;
        }
        this.clear();
        this._icon = icon;
        this._url = url;
        if (!url || !/^(file|https):\/\//.test(url)) return;
        const serial = this._serial;
        const process = Gio.Subprocess.new(['/usr/bin/python3', '/usr/share/saffroncore/media_artwork.py', url],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        this._process = process;
        process.communicate_utf8_async(null, null, (child, result) => {
            try {
                const [, output] = child.communicate_utf8_finish(result);
                if (serial !== this._serial || !child.get_successful()) return;
                const path = output.trim();
                const directory = GLib.build_filenamev([GLib.get_user_runtime_dir(), 'saffroncore-artwork']);
                if (!path.startsWith(directory + '/') || !/\/[a-f0-9]{64}\.png$/.test(path)) return;
                this._path = path;
                this._icon.gicon = new Gio.FileIcon({file: Gio.File.new_for_path(path)});
            } catch (_) { /* The symbolic cover remains available offline. */ }
            finally { if (serial === this._serial) this._process = null; }
        });
    }

    clear() {
        this._serial++;
        this._process?.force_exit();
        this._process = null;
        this._url = this._path = '';
        this._icon = null;
    }

    destroy() { this.clear(); }
}
