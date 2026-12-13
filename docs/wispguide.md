# Hosting Your Own WISP Server for GUST

### Using GitHub + Cloudflare

A practical, beginner-friendly guide to deploying a WISP server with **GitHub** and **Cloudflare Workers**, then connecting it to **GUST**.

> \*\*GUST\*\* is a powerful single-file web proxy by \[Nautilus Labs](https://github.com/nautilus-os).  
> Official repo: \[https://github.com/nautilus-os/GUST](https://github.com/nautilus-os/GUST)

\---

## Why This Method?

You do **not** need a VPS or traditional server.

With this setup you get:

* Free (or very low-cost) hosting on Cloudflare’s global network
* Automatic HTTPS (`wss://`)
* Easy deployment from a GitHub repository
* A custom domain if you want one
* A WISP endpoint you can paste straight into GUST

This is one of the simplest ways to run your own WISP server for personal use.

\---

## What You’ll Need

* A free [Cloudflare](https://dash.cloudflare.com) account
* A free [GitHub](https://github.com) account
* (Optional) A domain you own (can be managed by Cloudflare)

That’s it.

\---

## Important Limitations

Cloudflare Workers are great for light/personal use, but they have constraints:

* Best suited for **small numbers of connections**
* Not ideal for heavy multi-tab browsing or many simultaneous users
* Some implementations explicitly warn: *“meant for small API clients… Do not try to use this for any other purpose.”*

For casual personal use with GUST it works well. For heavy usage you may eventually want a real VPS-based WISP server.

\---

## Option 1: Deploy Mercury Workshop’s Official Workers Server (Recommended Starting Point)

Mercury Workshop maintains a Cloudflare Workers implementation:

**Repository:**  
[https://github.com/MercuryWorkshop/wisp-server-workers](https://github.com/MercuryWorkshop/wisp-server-workers)

### Step-by-step

1. **Fork the repository**

   * Go to the link above
   * Click **Fork** (top right)
   * This creates a copy under your GitHub account
2. **Create a Cloudflare Worker from the repo**

   * Log into the [Cloudflare Dashboard](https://dash.cloudflare.com)
   * Go to **Workers \& Pages** → **Create**
   * Choose **Connect to Git** (or “Create via GitHub”)
   * Select your forked `wisp-server-workers` repository
   * Follow the prompts to deploy

   *Alternative (command line):*  
If you prefer the terminal, you can use [Wrangler](https://developers.cloudflare.com/workers/wrangler/):

```bash
   npm install -g wrangler
   git clone https://github.com/YOUR\_USERNAME/wisp-server-workers.git
   cd wisp-server-workers
   wrangler login
   wrangler deploy
   ```

3. **Get your Worker URL**

   * After deployment Cloudflare gives you a URL like:

```
     https://wisp-server-workers.YOUR\_SUBDOMAIN.workers.dev
     ```

   * The WISP WebSocket endpoint is usually:

```
     wss://wisp-server-workers.YOUR\_SUBDOMAIN.workers.dev/
     ```

     (or sometimes with a path such as `/wisp/`)

4. **Test it**

   * Open GUST
   * Go to **Settings → WISP server**
   * Paste the `wss://...` address
   * Try loading a simple site

\---

## Option 2: Use a More Modern Workers Implementation

There are newer community packages that also target Cloudflare Workers, for example:

* [`@cryosleep/wisp`](https://www.npmjs.com/package/@cryosleep/wisp) (supports Workers via `cloudflare:sockets`)

These usually involve:

1. Creating a new Worker project
2. Adding the package
3. Writing a small `fetch` handler that calls the WISP server code
4. Deploying with Wrangler

This path is slightly more advanced but often better maintained. Check the package’s documentation for the exact Workers example.

\---

## Adding a Custom Domain (Optional but Recommended)

A clean address is much nicer than a long `workers.dev` URL.

1. Add your domain to Cloudflare (if it isn’t already)
2. In the Worker settings, go to **Triggers** → **Custom Domains** (or Routes)
3. Add something like:

```
   wisp.yourdomain.com
   ```

4. Cloudflare will automatically issue an SSL certificate
5. Your new address becomes:

```
   wss://wisp.yourdomain.com/
   ```

You can now use this address in GUST.

\---

## Connecting the Server to GUST

1. Open GUST (`index.html` or any hosted version)
2. Open **Settings**
3. Find the **WISP server** section
4. Paste your address, for example:

```
   wss://wisp.yourdomain.com/
   ```

   or

```
   wss://your-worker.workers.dev/
   ```

5. Optionally:

   * Set a **fallback** server (public pool or another Worker)
   * Enable the rotating public pool as backup
6. Save and test

**Tips:**

* Prefer `wss://` (encrypted)
* Many servers expect a trailing `/`
* Only use servers you control or trust

\---

## Hosting GUST Itself on Cloudflare Pages (Bonus)

You can also host the GUST frontend on Cloudflare for free:

1. Fork [https://github.com/nautilus-os/GUST](https://github.com/nautilus-os/GUST)
2. In Cloudflare Dashboard → **Workers \& Pages** → **Create** → **Pages**
3. Connect the forked repository
4. Build settings can usually stay empty (it’s a static `index.html`)
5. Deploy

You now have:

* GUST running on your own Cloudflare Pages URL / custom domain
* Your own WISP Worker

This combination is very resilient and hard for network filters to block cleanly.

\---

## Security Notes

* Prefer `wss://` always
* Do not publicly advertise an unrestricted open relay
* Workers have request and CPU limits — monitor usage in the Cloudflare dashboard
* Consider adding authentication if the WISP implementation supports it
* Keep the Worker private if you only intend personal use

\---

## Quick Checklist

* \[ ] Create Cloudflare account
* \[ ] Fork `MercuryWorkshop/wisp-server-workers` (or use another Workers-compatible implementation)
* \[ ] Deploy the Worker (via dashboard or Wrangler)
* \[ ] Copy the `wss://` URL
* \[ ] (Optional) Attach a custom domain
* \[ ] Open GUST → Settings → WISP server → paste the address
* \[ ] Test browsing a few sites
* \[ ] (Optional) Host GUST itself on Cloudflare Pages

\---

## Useful Links

|Resource|Link|
|-|-|
|GUST|https://github.com/nautilus-os/GUST|
|Official WISP Workers server|https://github.com/MercuryWorkshop/wisp-server-workers|
|WISP Protocol|https://github.com/MercuryWorkshop/wisp-protocol|
|Cloudflare Workers Docs|https://developers.cloudflare.com/workers/|
|Wrangler CLI|https://developers.cloudflare.com/workers/wrangler/|
|Cloudflare Pages|https://developers.cloudflare.com/pages/|

\---

Made for the GUST community  
GUST by [Nautilus Labs](https://github.com/nautilus-os) · WISP by [Mercury Workshop](https://github.com/MercuryWorkshop)

