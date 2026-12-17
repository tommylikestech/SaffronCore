# SPDX-License-Identifier: GPL-3.0-or-later
"""Install attribution for SaffronCore integration, preserving upstream terms."""
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
NOTICE = (REPO / 'packages/saffroncore-desktop/root/usr/share/doc'
          / 'saffroncore-desktop/copyright')
EXCEPTIONS = {
    'saffroncore-native-session': (
        'The Flathub repository descriptor and public key come from Flathub.\n'
        ' See applications.md for the metadata source and fingerprint.'
    ),
    'saffroncore-recovery-update': (
        'Embedded Debian packages retain their own terms. Extract a bundled\n'
        ' .deb with dpkg-deb -x and read usr/share/doc/<package>/copyright.\n'
        ' See /usr/share/saffroncore-recovery-update/payload.json for the inventory.'
    ),
}


def install_notice(docs):
    """Use only for packages without a dedicated upstream copyright file."""
    name = docs.name
    template = NOTICE.read_text(encoding='utf-8')
    # Scope the grant to our work, including in packages with upstream files.
    source = next(line for line in template.splitlines() if line.startswith('Source: '))
    _, grant = template.split('Files: *\n', 1)
    with (docs / 'copyright').open('x', encoding='utf-8') as out:
        out.write(f'{name}\n{source}\n\n')
        out.write('Original SaffronCore code and artwork (GPL-3.0-or-later)\n')
        out.write(grant.rstrip() + '\n\nThird-party material retains its own license.\n')
        if name in EXCEPTIONS:
            out.write(EXCEPTIONS[name] + '\n')
    shutil.copyfile(REPO / 'LICENSE', docs / 'LICENSE-SaffronCore')
