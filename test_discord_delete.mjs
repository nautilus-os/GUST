// Discord Anywhere delete permissions. Run: node test_discord_delete.mjs
import fs from 'fs';
import assert from 'assert';

const html = fs.readFileSync('/home/lane/GUST/index.html', 'utf8');
const grab = sig => {
  const i = html.indexOf(sig); if (i < 0) throw new Error('not found: ' + sig);
  let d = 0, k = html.indexOf('{', i);
  for (; k < html.length; k++) { if (html[k] === '{') d++; else if (html[k] === '}') { d--; if (!d) { k++; break; } } }
  return html.slice(i, k);
};

const G = { user: { id: 'me' }, channels: new Map(), guilds: new Map(), members: new Map() };
const canDelete = new Function('G',
  html.match(/const PERM_ADMIN=8n, PERM_MANAGE_MESSAGES=8192n;/)[0] + '\n' +
  grab('function canDelete(') + '\nreturn canDelete;')(G);

G.channels.set('c1', { id: 'c1', guild_id: 'g1' });
G.channels.set('dm', { id: 'dm' });                       // DM: no guild_id
const EVERYONE = { id: 'g1', permissions: '0' };
G.guilds.set('g1', { id: 'g1', owner_id: 'someone-else', roles: [EVERYONE] });
G.members.set('g1', new Map([['me', { roles: [] }]]));

const mine = { author: { id: 'me' }, channel_id: 'c1' };
const theirs = { author: { id: 'them' }, channel_id: 'c1' };
const theirDM = { author: { id: 'them' }, channel_id: 'dm' };

assert.strictEqual(canDelete(mine), true, 'always your own');
assert.strictEqual(canDelete(theirDM), false, 'never someone else in a DM');
assert.strictEqual(canDelete(theirs), false, 'no perms -> no delete');

// Manage Messages (1<<13) via a role
const mod = { id: 'r-mod', permissions: String(1n << 13n) };
G.guilds.get('g1').roles.push(mod);
assert.strictEqual(canDelete(theirs), false, 'role exists but not assigned');
G.members.get('g1').get('me').roles = ['r-mod'];
assert.strictEqual(canDelete(theirs), true, 'Manage Messages -> delete');

// Administrator (1<<3) implies it
G.members.get('g1').get('me').roles = [];
EVERYONE.permissions = String(1n << 3n);
assert.strictEqual(canDelete(theirs), true, 'Administrator on @everyone -> delete');
EVERYONE.permissions = '0';

// guild owner always can
G.guilds.get('g1').owner_id = 'me';
assert.strictEqual(canDelete(theirs), true, 'owner -> delete');
G.guilds.get('g1').owner_id = 'someone-else';

// unknown member/roles must not claim permission
G.members.set('g1', new Map());
assert.strictEqual(canDelete(theirs), false, 'no member data -> no delete');

console.log('ok');
