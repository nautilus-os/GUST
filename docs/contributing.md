# Contributing to GUST

Thank you for wanting to contribute! This document explains how you can help improve GUST.

> Upstream repository: [https://github.com/nautilus-os/GUST](https://github.com/nautilus-os/GUST)

---

## Ways to Contribute

You don’t have to write code to help:

- Report bugs
- Suggest features or improvements
- Improve documentation
- Test on different browsers / networks
- Help other users in Discord or issues
- Submit pull requests for fixes and features

---

## Reporting Bugs

Before opening an issue:

1. Make sure you are using the latest `index.html`.
2. Check existing issues to avoid duplicates.
3. Try a full reset in Settings if the problem seems local.

When you open an issue, include:

- Browser and version
- How you are running GUST (`file://`, hosted URL, SVG, etc.)
- WISP server type (public pool / custom)
- Clear steps to reproduce
- What you expected vs what happened
- Screenshots or console errors if relevant

Good bug reports make fixes much faster.

---

## Suggesting Features

Open an issue and describe:

- The problem you are trying to solve
- Your proposed solution (if any)
- Why it would benefit other users

Keep suggestions focused and realistic for a single-file proxy.

---

## Making Code Contributions

### 1. Fork & Branch

```bash
git clone https://github.com/YOUR_USERNAME/GUST.git
cd GUST
git checkout -b fix/short-description
```

Use a clear branch name (`fix/...`, `feat/...`, `docs/...`).

### 2. Make Your Changes

- Prefer small, focused commits
- Test thoroughly with different sites and WISP servers
- If you change `index.html`, consider regenerating alts:

```bash
python3 alts/build_alts.py
```

- Update documentation if needed

### 3. Commit Messages

Write clear commit messages, for example:

```
fix: prevent crash when WISP server returns empty response
feat: add option to disable tab caching by default
docs: improve WISP server setup instructions
```

### 4. Open a Pull Request

1. Push your branch to your fork
2. Open a Pull Request against the upstream `main` branch
3. Fill in the PR template (if any) and describe:
   - What the change does
   - Why it’s needed
   - How you tested it

Maintainers may request changes. Be patient and responsive.

---

## Code Style & Guidelines

- GUST is mostly a single large HTML file with inlined CSS/JS. Keep changes consistent with the existing style.
- Avoid introducing heavy external dependencies.
- Prefer progressive enhancement and graceful degradation.
- Privacy and resistance to network filtering are core goals — don’t weaken them.
- Keep the single-file nature intact unless there is a strong reason not to.

---

## Documentation Contributions

Docs improvements are always welcome:

- Fix typos or unclear wording
- Add missing steps
- Improve the guides in the `docs/` folder
- Translate (if the project accepts translations)

Just open a PR with your documentation changes.

---

## Community

- Join the Discord linked in the main README
- Be respectful and constructive
- Help other users when you can

---

## License

By contributing, you agree that your contributions will be licensed under the same **AGPL-3.0** license that covers the project.

---

Thanks for helping make GUST better!
