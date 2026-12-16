# Forking and Modifying Wizsper

This guide explains how to fork Wizsper, make changes, and create custom builds.

> Repository: [https://github.com/3124791/Wizsper](https://github.com/3124791/Wizsper)

Wizsper is licensed under **AGPL-3.0**. If you modify and redistribute it (especially over a network), you must follow the license requirements.

---

## 1. Fork the Repository

1. Go to the [Wizsper repository](https://github.com/3124791/Wizsper).
2. Click the **Fork** button (top right).
3. Choose your account / organization.
4. Optionally rename the repository.

You now have your own copy under `https://github.com/YOUR_USERNAME/Wizsper`.

---

## 2. Clone Your Fork Locally

```bash
git clone https://github.com/YOUR_USERNAME/Wizsper.git
cd Wizsper
```

Create a branch for your changes:

```bash
git checkout -b my-custom-changes
```

---

## 3. Understanding the Structure

| Path | Purpose |
|------|---------|
| `index.html` | The main single-file Wizsper browser (everything is inlined) |
| `Wizsper-Patcher.html` | Tool for creating customized / stripped builds without editing the huge HTML by hand |
| `svg/` | SVG distribution + related assets |
| `alts/` | 30+ alternative distribution formats + build script |
| `LICENSE` | AGPL-3.0 license text (must be kept) |
| `README.md` | Project documentation |

Almost all of the proxy logic and UI lives inside `index.html`.

---

## 4. Easy Customization: Use the Wizsper Patcher

Editing the giant `index.html` by hand is painful. The included **Wizsper-Patcher.html** is designed for this.

### What the Patcher can do
- Download the latest source automatically
- Create a “Wizsper Lite” build
- Remove specific features (AI assistant, language picker, WISP input, etc.)
- Inject custom configuration / pre-seeded settings
- Produce a ready-to-use HTML file

### How to use it
1. Open `Wizsper-Patcher.html` in a browser.
2. Let it fetch the source (or paste your own).
3. Select the features you want to keep / remove.
4. Generate and download the patched file.

This is the recommended way for most personal modifications.

---

## 5. Manual Modifications

If you need deeper changes:

1. Open `index.html` in a good code editor (VS Code, etc.).
2. Search for the relevant section (UI strings, settings defaults, feature flags, etc.).
3. Make your changes carefully — the file is large and minification/inlining can make it dense.
4. Test thoroughly by opening the modified `index.html` in a browser.

After editing `index.html`, regenerate alternative formats if you use them:

```bash
python3 alts/build_alts.py
```

---

## 6. Hosting Your Modified Version

You can host your fork the same way as the original:

- **GitHub Pages** – enable Pages on the `main` (or `docs`) branch
- **Cloudflare Pages** – connect the GitHub repo
- **Vercel / Netlify** – import the repo
- Any other static file host

Just make sure `index.html` (or your patched version) is served.

---

## 7. License Requirements (Important)

Because Wizsper is under **AGPL-3.0**:

- Keep the `LICENSE` file
- Keep copyright / attribution notices
- If you distribute a modified version **over a network**, you must offer the corresponding source to users
- Adding a clear “Modified from Wizsper / Nautilus Labs” notice is good practice

Non-compliant public forks can be reported.

---

## 8. Keeping Your Fork Up to Date

```bash
# Add the upstream remote (once)
git remote add upstream https://github.com/3124791/Wizsper.git

# Fetch and merge updates
git fetch upstream
git checkout main
git merge upstream/main
```

Resolve any conflicts, then push to your fork.

---

## Tips

- Prefer the Patcher for feature stripping and config injection.
- Test on both desktop and mobile browsers.
- Keep a clean branch for upstream syncing.
- Document your changes in the README of your fork.

Happy forking!
