// Discord Anywhere stick-to-bottom logic. Run: node test_discord_scroll.mjs
import fs from 'fs';
import assert from 'assert';

const html = fs.readFileSync('/home/lane/GUST/index.html', 'utf8');
const src = html.match(/let stickBottom=true;[\s\S]*?\}\)\(\);/)[0];

const handlers = {};
const observed = [];
const box = {
  scrollTop: 0, scrollHeight: 1000, clientHeight: 500, children: [],
  addEventListener: (t, fn) => (handlers[t] = fn),
};
class ResizeObserver {                       // records what we re-arm on
  constructor(cb) { this.cb = cb; }
  disconnect() { observed.length = 0; }
  observe(el) { observed.push(el); }
}
const $ = () => box;
const { pinBottom, watchGrowth } = new Function('$', 'ResizeObserver',
  src + '\nreturn {pinBottom, watchGrowth};')($, ResizeObserver);

// rendered, pinned to bottom
box.scrollTop = box.scrollHeight - box.clientHeight;   // 500
handlers.scroll();

// avatars/attachments land late and grow the list -> RO fires -> re-pin
box.scrollHeight = 1400;
pinBottom();
assert.strictEqual(box.scrollTop, 1400, 'should re-pin to bottom when content grows');

// compose area grows -> box shrinks -> newest message must not fall below the fold
box.clientHeight = 300;
pinBottom();
assert.strictEqual(box.scrollTop, 1400, 'should re-pin when the box itself shrinks');
box.clientHeight = 500;

// user scrolled up to read history -> late growth must not yank them down
box.scrollTop = 200;
handlers.scroll();
box.scrollHeight = 1800;
pinBottom();
assert.strictEqual(box.scrollTop, 200, 'should stay put when user scrolled up');

// scrolling back near the bottom re-arms the stick (150px slack)
box.scrollTop = 1800 - 500 - 100;
handlers.scroll();
box.scrollHeight = 2000;
pinBottom();
assert.strictEqual(box.scrollTop, 2000, 'should re-arm within 150px of bottom');

// every row is watched, not just the container — a single late image is enough to drift
box.children = ['row1', 'row2', 'row3'];
watchGrowth();
assert.deepStrictEqual(observed, [box, 'row1', 'row2', 'row3'], 'box + all rows observed');

console.log('ok');
