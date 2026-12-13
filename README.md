# olmamahk.com — 職場媽媽與毛孩童 Mama & Tofu Family

Astro static site built for **GitHub + Cloudflare Pages**, combining:
- The warm cream / sage / blush brand layout for **職場媽媽與毛孩童**
- **Auto-synced Facebook Reels feed** (`@mama.tofu.family`)
- **Traffic-driving DATA.GOV.HK utility subpages** (`/tools/price-watch/` and `/tools/sspa-schools/`) with **1-Tap Copy-to-Gemini** prompts
- **Piece-by-piece product launch switches** (`src/data/products.ts`) so you only launch 1 product at a time

---

## 1. Deploy to Cloudflare Pages (`olmamahk.com`) in 5 Minutes

1. Create a new GitHub repository (e.g., `olmamahk-site`) and upload/push everything inside the `olmamahk-site/` folder.
2. Log in to **Cloudflare Dashboard** → **Workers & Pages** → **Create** → **Pages** → **Connect to Git**.
3. Select your `olmamahk-site` repo and set:
   - **Framework preset:** `Astro`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
4. Click **Save and Deploy**.
5. Once deployed, open the project's **Custom domains** tab → add `olmamahk.com` (and `www.olmamahk.com`). Since your domain is registered, point its nameservers to Cloudflare for free SSL & CDN.

---

## 2. Turn On Automatic Daily & Instant Updates

### A. Daily DATA.GOV.HK Sync (Zero Setup Needed!)
Once pushed to GitHub, `.github/workflows/auto-sync.yml` automatically runs every morning at **07:30 HKT** to pull:
- Consumer Council Online Price Watch (`pricewatch.json`) → `src/data/price-watch.json`
- EDB SSPA School Nets (`SSPA_SchServingNet_tc.csv`) → `src/data/sspa-schools.json`

To test it immediately after pushing: go to your GitHub repo → **Actions** tab → **Auto-Sync Facebook & DATA.GOV.HK** → click **Run workflow**. Every commit automatically triggers a ~25-second Cloudflare Pages rebuild!

### B. Instant Facebook Feed Sync (`@mama.tofu.family`)
1. In GitHub repo → **Settings → Secrets and variables → Actions**, add:
   - `FB_PAGE_ID`
   - `FB_PAGE_ACCESS_TOKEN` (long-lived Page Access Token from Meta for Developers)
2. **For instant updates the minute you publish a Reel:** In **Make.com** (free tier), create a 2-step scenario:
   - Trigger: **Facebook Pages → Watch Posts** (`@mama.tofu.family`)
   - Action: **HTTP → Make a request** (`POST https://api.github.com/repos/<YOUR_GITHUB_USER>/olmamahk-site/dispatches` with header `Authorization: Bearer <GITHUB_PAT>` and body `{"event_type":"facebook-new-post"}`).
   - GitHub Actions runs `scripts/sync-facebook.mjs`, filters out any off-brand promo posts automatically, commits `src/data/facebook-feed.json`, and Cloudflare Pages deploys automatically!

---

## 3. Flip Products Live Piece by Piece

Edit **only one file** (`src/data/products.ts`) when a product is ready:
- Change `stage: 'coming-soon'` → `'waitlist'` (with your Google Form URL) or `'live'` (with your Payhip / Gumroad URL).
- Paste your link into `ctaUrl: 'https://payhip.com/...'`.
- Commit to GitHub → `olmamahk.com` updates automatically in ~25 seconds.

To connect your Google Form waitlist, newsletter, WhatsApp, or email globally, edit `src/data/site.ts`.
