import assert from 'node:assert/strict';
import {barVisible, movePinnedApp} from '../packages/saffroncore-desktop/root/usr/share/gnome-shell/extensions/saffroncore@saffroncore.local/layout.js';
const state = {enabled: true, locked: false, overview: false, autoHide: true, desktop: true, revealed: false, focused: false};
assert.equal(barVisible(state), true, 'visible on an empty desktop');
assert.equal(barVisible({...state, desktop: false}), false, 'hidden over apps');
assert.equal(barVisible({...state, desktop: false, revealed: true}), true, 'top edge reveals over apps');
assert.equal(barVisible({...state, desktop: false, focused: true}), true, 'keyboard controls remain reachable');
assert.equal(barVisible({...state, desktop: false, autoHide: false}), true, 'explicit always-visible setting');
for (const extra of [{locked: true}, {overview: true}, {enabled: false}])
    assert.equal(barVisible({...state, revealed: true, focused: true, ...extra}), false);
assert.deepEqual(movePinnedApp(['a','b','c'], 'a', 'c', true), ['b','c','a']);
assert.deepEqual(movePinnedApp(['a','b','c'], 'c', 'a'), ['c','a','b']);
assert.deepEqual(movePinnedApp(['a','b','c'], 'b', 'b', true), ['a','b','c']);
assert.deepEqual(movePinnedApp(['a','b','c'], 'new', 'b'), ['a','new','b','c']);
assert.deepEqual(movePinnedApp(['uninstalled.desktop','b'], 'new', null), ['uninstalled.desktop','b','new']);
console.log('PASS: smart bar visibility, lock/overview precedence, pinned-app moves and retained unknown favorites');
