Rewrite GUST — the single-file browser-in-a-browser at `/home/lane/GUST/index.html`.
This is a full rewrite, not a patch series. Read this whole brief before touching code.

<context>
GUST is one self-contained HTML file. A user downloads it, opens it from disk
(`file://`), and browses the web through it on a network that blocks the sites they
want. It exists for exactly one reason: **compatibility with sites nothing else can
reach, without ever touching the un-proxied network.** Everything else — the browser
masks, the extension runtime, the AI sidebar — is decoration on top of that.

Today it fails at its one reason in three specific ways, and the user's report is
verbatim: *"it gets stuck in a loop of benchmarking and loading... but when it does
load sometimes it gives me an error because its trying to load via my network, not
proxied!!!"* and *"All masks are slightly off, various small bugs."*

`/home/lane/GUST/AUDIT.md` is a measured audit of the current build. Every claim in
it was verified by reading the file and by driving the real app in vanilla headless
Chromium. Read it in full before you plan. It is evidence, not a spec — where it
names a line number, open the line.

Constraints that shaped this brief, so you can generalise from them rather than
following them mechanically:
- The app runs from `file://`. Service workers are unavailable. Every child frame
  (blob:, data:, srcdoc, about:blank) gets an **opaque origin**. `window.location`
  is `[[Unforgeable]]` — it cannot be redefined even same-origin. This is why page
  JS must be source-rewritten rather than shimmed at runtime.
- Testing must use vanilla Chromium with `--no-sandbox` **only**.
  `--disable-web-security` makes the child frame `file://` instead of opaque and
  gives false passes on the entire proxy layer.
- The existing file's comments are 8% of the app script. Each one records a bug
  someone already paid for (`redirect: 'manual'` rebasing BASE, `<noscript>`
  meta-refresh sending Google to the enable-JS page, data: URLs because an opaque
  frame cannot load parent blob: URLs, `locProxy` needing `ownKeys` traps). Those
  comments are the institutional memory of the project. **Carry the knowledge
  forward.** Losing it means re-paying for every one of those bugs.
</context>

<hard_requirements>

1. **One file.** The deliverable is `/home/lane/GUST/index.html` — self-contained,
   openable from `file://`, no build step, no external files.

2. **Zero un-proxied network access. This is the primary requirement.**
   After the rewrite, from first paint to any depth of browsing, the *browser* must
   make **zero** `http(s)` requests of its own. Every byte reaches the page through
   the WISP tunnel. Today the app makes 8 direct CDN requests on every boot and
   leaks fonts, sprites and scripts per site (AUDIT §2).

   Concretely this means:
   - No `<link>` / `<script src>` / `@import` to any external host, anywhere in the
     file — including inside the error page, all seven viewer templates, and the
     Discord template. Inline Font Awesome as a subsetted icon font or as SVG paths,
     and inline or drop the webfonts.
   - **Delete every "fall back to the real URL" branch.** There are at least eight
     (AUDIT §2). A proxy failure must render a placeholder, a broken-image icon, or
     nothing — never a direct request. A leak on failure is worse than a visible
     failure, because the whole point of the app is that the real network never sees
     the traffic.
   - Web Workers and SharedWorkers must run the proxy runtime **inside** the worker.
     Today the shim fetches worker source through the proxy and then runs it in a
     bare worker whose own `fetch`/`importScripts` go out direct.
   - `eval` and `new Function` bodies go through the same source rewriter as
     everything else.
   - Keep a self-check for this: a Playwright script that listens for every
     `http(s)` request the browser makes and asserts the count is zero across a boot
     plus a navigation to each of the sites in the compatibility list below.

3. **Boot deterministically, and never loop.**
   The benchmark→load→benchmark loop has one root cause: `_INST_ID` is read from
   `sessionStorage`, so every fresh launch mints a new localStorage prefix and
   orphans all state — including the relay health cache and the crash-loop breaker's
   own marker, which is why the breaker has never fired (AUDIT §1). Fix the storage
   identity, then make the boot path itself cheap:
   - One storage namespace that survives a new tab.
   - Relay selection must not cost 125 WebSocket handshakes and 120 seconds (the
     measured cost today, against a 25 s gate it can never win). Probe a
     handful of candidates concurrently, take the first that completes a real
     CONNECT+DATA round trip, and refine in the background. Persist incrementally,
     not once at the end of the whole sweep.
   - No splash that can outlive its own work. If relay selection is slow, the app
     shows the new-tab page and connects behind it.
   - The crash-loop breaker must actually run: read-and-clear a marker in the
     storage namespace that survives a new tab.
   - `test_bootloop.py` currently passes because it uses `page.reload()`, which
     preserves sessionStorage. Any test for this must open a **new tab**.

4. **Compatibility is the feature. Widen it.**
   These must load and be usable end to end, verified with screenshots:
   `example.com`, `wikipedia.org`, `news.ycombinator.com`, `github.com` (repo view,
   file view, commit list), `duckduckgo.com` (homepage **and** a live search with
   results that stay on screen), `google.com` search, `reddit.com`, `youtube.com`
   (search results and a watch page), `discord.com`, a Next.js SPA, a Vite SPA.

   The known ceiling is that page JS reading `window.location` gets blob garbage,
   so SPA routers render their own 404 (`spa-location-ceiling`). The current
   acorn-based `rewriteLocationRefs` is the right approach; it is applied unevenly.
   Apply **one** rewrite function at **one** choke point that every byte of JS
   entering the frame passes through — initial HTML, `<script src>`, ES modules,
   dynamically injected scripts, worker source, `eval`/`new Function` — covering
   `location` plus `document.cookie`, `fetch`, `XMLHttpRequest`, `WebSocket`,
   `EventSource`, `Worker`, `importScripts`, `history` and `postMessage` targets.
   A single choke point is the difference between "works on the sites we tested"
   and "works on sites we've never seen."

5. **Smaller, by deletion — not by compression.**
   Do **not** minify, do **not** collapse to one line, do **not** strip the
   explanatory comments. Get smaller by removing duplication and dead code.
   Current: 3.82 MB total, of which 1.07 MB is app script.
   Target: app script **under 550 KB** with the same user-visible feature set.
   AUDIT §5 lists the collapse targets; the large ones are:
   - Three transports (libcurl+WISP, Epoxy-from-a-CDN, native fetch) → one.
   - Two relay pools → one.
   - Three CSS URL rewriters → one.
   - Two Base64 implementations → zero (see requirement 6).
   - Five copy-pasted error-page blocks → one helper.
   - Seven viewer builders, each with its own full HTML document → one builder.
   - 1422 lines of settings markup + ~700 lines of hand-written wiring → one schema
     array that generates both.
   - 3230 lines of skin JS + 1473 lines of skin CSS → one skin descriptor per mask
     (design tokens + menu tree + new-tab spec) driving shared builders.
   - `discordTemplate`: 91 KB reimplementing Discord with its own transport, its own
     relay list and its own state store. **Delete it.** Route `discord.com` through
     the proxy like every other site. If Discord does not work through the proxy,
     that is a compatibility bug to fix in the proxy, which is where the value is.

6. **Fix the hot path.**
   Every proxied subresource is currently base64-encoded across `postMessage`
   (+33% and a large string allocation) **and** ArrayBuffer-cloned into
   `transferBuf`, a variable that appears exactly once in the file and is never
   read. Send the ArrayBuffer with a transfer list instead — zero copy, no base64
   on either side. Both consumers already decode straight back to a `Uint8Array`.
   This is the leading suspect for the renderer OOM that kills heavy pages.

7. **Masks must be pixel-honest.**
   A mask that is 95% right reads as *wrong*, which is the user's actual complaint.
   Fix the cross-cutting tells first, because they hit every mask at once (AUDIT §3):
   - `.view` has `border`, `border-radius` and `box-shadow`. No real browser insets
     its content area. Content is flush.
   - GUST's own status pill ("Ready", "1 pending…") sits in the tab strip on every
     mask. It belongs in GUST's own chrome only.
   - The reload button renders as a stop "✕" on an idle new tab.
   - A stray gear icon floats on the Firefox and Brave new-tab pages.
   - The `+` new-tab button carries a stuck dashed drop-target border.
   Then per mask: **Zen's new-tab page is literally empty**
   (`renderZenNTP(){ ntpEl.innerHTML=''; }`) and its sidebar shows a stray
   "Space / ↓ Clear" row and a duplicate "New Tab". Firefox and Brave show a tinted
   generic GUST new-tab with no wordmark and wrong layout. Opera GX's sidebar
   collides with the tab strip and its bookmarks bar is unstyled GUST chrome.
   Work from real screenshots of each browser, and screenshot your own result to
   compare. You have a browser and a screenshot tool; use them on this.

8. **Keep every feature that exists today.** Tabs (drag, context menu, hover cards,
   search panel), bookmarks bar, favorites, history, find-in-page, the element
   inspector, the log panel, metrics, the adblocker with allowlist, the cookie jar,
   per-origin page-localStorage, the size-validated cache, the extension runtime
   (real MV2/MV3 CRX install by Web Store ID, themes, content scripts, popups), the
   AI sidebar, the tutorial, keyboard shortcuts, translation, all six masks plus
   GUST+. Smaller means less code for the same behaviour, not fewer features.

</hard_requirements>

<preserve_verbatim>
These are load-bearing and were each paid for with a real bug. Carry them forward
with their explanatory comments:

- `redirect: 'manual'` on every libcurl fetch, with the redirect loop in the parent
  — otherwise `Set-Cookie` on 3xx hops is lost and BASE resolves to the pre-redirect
  origin.
- Proxied scripts and ES modules load as **data:** URLs, never blob: — an opaque
  frame cannot load a blob: URL minted by the parent ("Not allowed to load local
  resource"). Module specifiers stay real URLs and an import map maps real → data:,
  so data: URLs never nest.
- `<noscript>` handling: DOMParser makes `<noscript>` children live; strip
  `meta`/`script` from the placeholder or a noscript meta-refresh navigates the
  frame directly.
- CSP `frame-src blob: data: about:` injected into every proxied document, plus
  `proxyIframe()` — nothing loads directly, ever.
- The location proxy needs `ownKeys` and `getOwnPropertyDescriptor` traps, or
  `{...location}` yields `{}` and Svelte/React routers crash on `undefined.split`.
- Opaque-origin shims that must degrade instead of throwing: `localStorage` /
  `sessionStorage` (probe through a thunk), `indexedDB.open`/`deleteDatabase`
  (return an async-erroring request), `navigator.getGamepads()` (return `[]`),
  `createImageBitmap` on SVG (rasterise via canvas).
- Persistent state that must live in the **un-prefixed** storage namespace: the
  cookie jar, per-origin page localStorage, relay health, the boot marker.
- SVG sprite `<use>` proxying — inline the symbols and repoint at a local `#id`.

Drop `_shouldChunk` / `fetchChunked` entirely. Parallel/segmented downloading over
WISP was measured: no speedup, 15% slower warm, 13× worse on a stalled chunk, and it
amplifies relay flakiness. `libcurl.set_websocket` is fetch-time-global, so
multi-relay chunking is not achievable without Epoxy. Do not rebuild it.
</preserve_verbatim>

<engineering_standards>
- Structure the file so a human can navigate it: a clear region order, one banner
  comment per subsystem, and no function over ~150 lines. `go()` is currently 1380
  lines doing routing, internal pages, error pages, file-type interception, HTML
  rewriting, CSS rewriting, module-graph walking and history. Split it along those seams.
- The injected page runtime is currently a 2177-line **template literal**, so every
  regex escape must be doubled and a single `\s` written instead of `\\s` ships a
  silent bug. Put it in `<script type="text/plain" id="gust-runtime">` as real
  JavaScript and inject config by replacing one `"__GUST_CONFIG__"` token. This
  removes an entire class of bug and makes the runtime lintable.
- Remove `[REQDIAG-OUT]` / `[REQDIAG-IN]` / `[REQDIAG-FETCH-ENTRY]` — shipped debug
  logging that fires on every request in every proxied page.
- `FormData` bodies are currently stringified through `URLSearchParams`, which
  silently breaks every file upload. Send multipart properly.
- The WISP-drop classifier treats any error message containing `error`, `failed`,
  `connection`, `network` or `operation` as a dropped tunnel, so ordinary HTTP
  errors trigger a three-attempt reconnect storm. Classify on transport signals.
- Delete `currentDoc` and `cachedDoc`: assigned `null` at twelve sites between them,
  read at zero.
- Prefer the platform. `btoa`/`atob`, `structuredClone`, `URL`, `AbortSignal.timeout`,
  `CSS.escape`, `Intl` — the file hand-rolls several of these.
- No abstraction with one caller. No config for a value that never changes. The right
  amount of complexity is the minimum that does the job.
</engineering_standards>

<working_agreement>
This is a large task that will span multiple context windows. Work from the
filesystem and from git.

- Start by writing `/home/lane/GUST/tests.json` — the checks that define done, as
  structured state. Seed it from this brief: the zero-leak assertion, the new-tab
  boot test, one entry per site in the compatibility list, one per mask, one per
  preserved feature. Mark each `not_started` / `passing` / `failing` as you go.
  It is unacceptable to delete or weaken a test to make it pass; a test that no
  longer applies gets a note saying why.
- Keep `/home/lane/GUST/progress.md` as freeform notes: what is done, what is next,
  what surprised you. Write it as if the next session has no memory of this one,
  because it may not.
- Write `/home/lane/GUST/run.sh` early — launch the app in vanilla Chromium
  (`--no-sandbox` only), navigate, screenshot, and dump the leak counter. You will
  run it hundreds of times; make it one command.
- Commit at each working checkpoint on a branch. Git log is your state.
- `index.bck.html` and the current `index.html` are the reference for behaviour.
  Keep the current file on disk until the rewrite passes; do not delete it.
- Your context window compacts automatically, so do not wrap up early or narrow the
  work because you are running low. Save state and keep going. Never stop a task
  early because of remaining context.

On approach: when you are choosing between two designs, pick one and see it
through. Revisit only if you hit something that directly contradicts the reasoning.

On delegation: do not spawn subagents for this. It is one deeply interconnected
file, and parallel agents will overwrite each other. If you delegate at all, use a
single agent for one genuinely independent, read-only investigation, and never to
check your own work.

On scope: deliver this scope. Make routine judgment calls yourself. If part of it
turns out to be a bad idea, say so in a sentence and build it anyway as specified,
rather than quietly narrowing it — scaling the work down is not your call. If
something is genuinely blocked, finish everything else in full and say plainly what
you left out and why.

On reporting: when you finish, lead with the outcome — the leak count, the boot
time, the app-script size, and the pass/fail line from `tests.json`. Supporting
detail after that. Match the length of anything you write to disk to what the task
needs; no padding, no redundant summaries.
</working_agreement>

<deliverables>
1. `/home/lane/GUST/index.html` — the rewritten app.
2. `/home/lane/GUST/tests.json` — every check, with its status.
3. `/home/lane/GUST/run.sh` — one-command launch + screenshot + leak count.
4. `/home/lane/GUST/progress.md` — state notes.
5. Screenshots of all six masks and of every site in the compatibility list.
</deliverables>

Read `/home/lane/GUST/AUDIT.md` and the current `index.html`, then start.
