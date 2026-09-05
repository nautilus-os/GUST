// Discord Anywhere unread indicators. Run: node test_discord_unread.mjs
import fs from 'fs';
import assert from 'assert';

const html = fs.readFileSync('/home/lane/GUST/index.html', 'utf8');
const grab = sig => {
  const i = html.indexOf(sig); if (i < 0) throw new Error('not found: ' + sig);
  let d = 0, k = html.indexOf('{', i);
  for (; k < html.length; k++) { if (html[k] === '{') d++; else if (html[k] === '}') { d--; if (!d) { k++; break; } } }
  return html.slice(i, k);
};

const G = {
  user: { id: 'me' }, activeChannel: 'other', channels: new Map(),
  messages: new Map(), users: new Map(),
  readState: new Map(), mentionCounts: new Map(), unread: new Set(),
};
const noop = () => {};
const { onMessage, isUnread, guildUnread } = new Function('G', 'appendMessage', 'ackChannel',
  'renderChannels', 'renderRail', 'notify', 'ingestMsgAuthor',
  [grab('function onMessage('), grab('function isUnread('), grab('function guildUnread(')].join('\n') +
  '\nreturn {onMessage, isUnread, guildUnread};'
)(G, noop, noop, noop, noop, noop, noop);

const chan = { id: 'c1', type: 0, guild_id: 'g1', last_message_id: '100' };
const dm = { id: 'd1', type: 1, last_message_id: '100' };
G.channels.set('c1', chan); G.channels.set('d1', dm);

assert.strictEqual(isUnread(chan), false, 'read channel starts clean');

// a live message in a channel you are not viewing
onMessage({ id: '101', channel_id: 'c1', author: { id: 'someone' }, mentions: [] });
assert.strictEqual(chan.last_message_id, '101', 'last_message_id must advance');
assert.strictEqual(isUnread(chan), true, 'channel lights up with no READY read_state');
assert.deepStrictEqual(guildUnread('g1'), { unread: true, mentions: 0 }, 'guild pill lights up');

// mention also bumps the red count
onMessage({ id: '102', channel_id: 'c1', author: { id: 'someone' }, mentions: [{ id: 'me' }] });
assert.deepStrictEqual(guildUnread('g1'), { unread: true, mentions: 1 }, 'mention badge counts');

// DMs have no guild_id — they must roll up to the @me rail button
onMessage({ id: '103', channel_id: 'd1', author: { id: 'someone' }, mentions: [{ id: 'me' }] });
assert.deepStrictEqual(guildUnread('@me'), { unread: true, mentions: 1 }, 'DM rolls up to @me');

// your own message never marks a channel unread
G.unread.delete('c1'); G.mentionCounts.set('c1', 0);
onMessage({ id: '104', channel_id: 'c1', author: { id: 'me' }, mentions: [] });
assert.strictEqual(isUnread(chan), false, 'own message stays read');

// reading it clears the indicator (readState path, no live flag)
G.readState.set('c1', '104');
assert.strictEqual(isUnread(chan), false, 'acked channel is clean');

console.log('ok');
