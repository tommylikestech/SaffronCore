import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const source = await readFile(new URL('../packages/saffroncore-desktop/root/usr/share/gnome-shell/extensions/saffroncore@saffroncore.local/layout.js', import.meta.url), 'utf8');
const {barPresentation} = await import('data:text/javascript,' + encodeURIComponent(source));
for (let mask = 0; mask < 256; mask++) {
    const state = Object.fromEntries(['enabled','locked','overview','autoHide','desktop','revealed','focused','notification'].map((key, n) => [key, !!(mask & (1 << n))]));
    const result = barPresentation(state);
    if (!state.enabled || state.locked || state.overview || state.notification) assert.equal(result, 'hidden');
    else if (state.revealed || state.focused) assert.equal(result, 'expanded');
    else assert.equal(result, !state.autoHide || state.desktop ? 'orb' : 'hidden');
}
console.log('PASS: all 256 bar visibility combinations');
