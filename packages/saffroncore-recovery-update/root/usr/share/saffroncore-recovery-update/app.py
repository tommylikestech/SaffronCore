#!/usr/bin/python3
import os
import json
from pathlib import Path
import sys
from update_app import Update, result_should_open

if __name__ == '__main__' and result_should_open():
    # The USB updater also runs before Home has been upgraded. Keep its native
    # fallback until the integrated pages are present on the installed desktop.
    try:
        capabilities = json.loads(Path('/usr/share/saffroncore/home-capabilities.json').read_text())
    except (OSError, ValueError):
        capabilities = {}
    # Alpha 1 advertises these pages but replaces them with an internal-build
    # notice. Keep the usable fallback until the offline core upgrade removes
    # its marker; otherwise that installation cannot prepare its own update.
    internal_alpha = Path('/usr/share/saffroncore/internal-alpha').exists()
    if capabilities.get('update-pages') == 1 and not internal_alpha:
        page = 'packages' if '--packages' in sys.argv else 'updates'
        os.execv('/usr/bin/saffroncore-welcome', ['saffroncore-welcome', '--page=' + page])
    Update().run([sys.argv[0]])
