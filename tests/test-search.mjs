import assert from 'node:assert/strict';
import {rankMatches} from '../packages/saffroncore-desktop/root/usr/share/gnome-shell/extensions/saffroncore@saffroncore.local/search.js';

const apps = [
    {title: 'Calculator Plus', detail: 'Scientific tools'},
    {title: 'Calculator', detail: 'Arithmetic'},
    {title: 'Hardware & power', detail: 'Processor information', keywords: 'intel amd battery'},
    {title: 'Café', detail: 'Coffee timer'},
];
assert.deepEqual(rankMatches(apps, 'calculator').map(a => a.title), ['Calculator', 'Calculator Plus']);
assert.equal(rankMatches(apps, '  CAFE  ')[0].title, 'Café');
assert.equal(rankMatches(apps, 'power intel')[0].title, 'Hardware & power');
assert.equal(rankMatches(apps, 'intel missing').length, 0);
assert.equal(rankMatches(apps, '$(touch /tmp/test);').length, 0);
assert.deepEqual(rankMatches(apps, '', 2), apps.slice(0, 2));
assert.equal(rankMatches(apps, 'c', 1).length, 1);
console.log('PASS: Compass ranking, accents, multiword metadata, no matches, and limits');
