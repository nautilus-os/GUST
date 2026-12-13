# How to Use GUST

A practical guide to getting started with **GUST**, the single-file web proxy by Nautilus Labs.

> Official upstream: [https://github.com/nautilus-os/GUST](https://github.com/nautilus-os/GUST)

---

## Quick Start (30 seconds)

1. Download `index.html` from this repository (or the upstream repo).
2. Open the file in any modern browser (Chrome, Edge, Firefox, Safari, etc.).
3. That’s it. No installation, no server, no extensions required.

You can also:
- Host `index.html` on any static host (GitHub Pages, Cloudflare Pages, Vercel, Netlify, etc.)
- Open it from a USB drive
- Embed it in another page with an `<iframe>`
- Use one of the alternative formats in the `alts/` folder

---

## First Launch

When you open GUST you will see a browser-like interface:

- Address bar (omnibox)
- Tab bar
- Navigation buttons (back, forward, reload, home)
- New Tab page with favorites, clock, and wallpaper

Type a URL or search term into the address bar and press Enter.

---

## Essential Settings

Open **Settings** (gear icon) to configure GUST.

### WISP Server
All traffic goes through a WISP WebSocket server.

- Use the built-in public server pool (rotates automatically)
- Or enter a custom `wss://` address
- You can also set a fallback server

**Tip:** Prefer `wss://` (encrypted). Many servers expect a trailing `/`.

### Privacy & Blocking
- Ad / tracker blocker
- User-agent spoofing
- WebRTC blocking (off by default)
- Custom CSS filter rules

### Appearance
- Skins (Chrome, Opera GX, Firefox, Zen, or GUST+)
- Font size
- Bookmarks bar toggle
- Clock format (12h / 24h)
- Wallpaper (random, upload, or URL)

### Other Useful Options
- Keyboard shortcut editor
- Concurrent request limits
- Preferences backup / restore
- Full reset (if something breaks)

---

## Everyday Features

| Feature | How to use it |
|---------|---------------|
| **Tabs** | Click `+` or use Ctrl/Cmd + T. Drag to reorder. Right-click for mute / duplicate / close. |
| **Bookmarks** | Click the star or use the bookmarks bar. |
| **History** | Stored locally (up to ~2000 entries). |
| **Find in page** | Ctrl/Cmd + F |
| **Downloads** | Handled through GUST. Progress shows in the UI. |
| **PDF / Images / Video** | Opened with built-in viewers. |
| **Developer tools** | Request log, element inspector, metrics panels (resizable). |
| **AI Assistant** | Experimental. Asks permission before reading page content. |

---

## Alternative Formats

The `alts/` folder contains many distribution formats (SVG, polyglots, extensions, bookmarklets, etc.).

See `alts/README.md` for details. After editing `index.html` you can regenerate them with:

```bash
python3 alts/build_alts.py
```

---

## Tips for Restricted Networks

- Prefer opening the local `index.html` file (`file://`) when possible.
- Host on a generic static host or CDN rather than a known proxy domain.
- Use a custom or self-hosted WISP server if public ones are blocked.
- Try the SVG or other alternative formats if HTML is restricted.
- You can also load GUST into an `about:blank` page or blob URL.

---

## Known Limitations

- Native WebSockets from inside proxied pages are limited.
- WebRTC can be blocked for privacy (may break some video calls).
- Service workers inside proxied sites are not fully supported.
- Very complex SPAs may have occasional navigation edge cases.
- The language / spellcheck feature is currently marked as broken.

---

## Getting Help

- Check the main [README](../README.md)
- Join the Discord linked in the repository
- Open an issue on the upstream repo if you find a bug

Happy browsing!
