# ARIS at home: website redesign preview

A working preview of the ARIS at home website redesign by Centerpoint Digital, built from the Claude design canvas.

This is **not the live ARIS website**. Preview builds carry a "design concept" bar, tell search engines not to index them (`noindex` meta tag and `X-Robots-Tag` header), and their care request forms show ARIS's phone number instead of sending anything. Their `robots.txt` allows crawling on purpose: a block there would stop search engines from reading the `noindex`, and a linked preview address could still be listed without its content.

## What's here

| Path | What it is |
| --- | --- |
| `canvas/` | The design source: the canvas pages (`*.dc.html`), shared header and footer, and `canvas.json` |
| `static/` | Files copied into the build as they are: images, self-hosted fonts, `site.css`, `site.js`, favicon |
| `scripts/build.py` | Turns the canvas pages into plain HTML in `dist/` |
| `dist/` | The built site that Cloudflare serves |

Pages keep the current Wix addresses: `/`, `/services`, `/about-us`, `/testimonials`, `/careers`, `/contact` and `/specialoffer`. `dist/_redirects` sends the old Wix service pages and `/copy-of-contact` to their new homes.

## Build

Python 3.9 or later. Pillow (`pip install pillow`) makes the resized WebP images; without it the original images are copied as they are.

```sh
python3 scripts/build.py                  # preview build
ARIS_PREVIEW=0 python3 scripts/build.py   # production build
```

The production build drops the concept bar and `noindex`, gives every page a canonical tag on `https://www.arisathome.com`, and writes `sitemap.xml` and a `robots.txt` that lists it. Set `ARIS_SITE_URL` to build for another address. Both builds put LocalBusiness structured data on the homepage, with the name, address and phone that the footer shows; edit `BUSINESS` and `SAME_AS` in `scripts/build.py` to change it.

To pick up design changes, replace the files in `canvas/` with the current canvas files, run the build, and commit `dist/`.

## Deploy on Cloudflare

The site runs as a Cloudflare Worker with static assets (`wrangler.jsonc`): every push to `main` redeploys `dist/` to https://aris.centerpointdigital.cc/ (a custom domain on Centerpoint Digital's Cloudflare zone; the older https://aris-at-home.wramirez1980.workers.dev/ address still works). Unknown URLs get `dist/404.html`, and `/services` is served from `services.html`.

`dist/_headers` sets the noindex header on preview builds and caches `/assets/` for a year. Images carry a content hash in their names and `site.js` a version query, so a changed file always gets a new URL.

For extra privacy, put the preview behind Cloudflare Access (Zero Trust → Access → Applications) so only invited emails can open it.

## Going live on www.arisathome.com

1. **Finish the content.** Connect the care request forms to a real endpoint, such as a small Worker or a form service, that sends requests to an inbox ARIS chooses. Replace the stock photos (Unsplash), the "Photo:" slots and the bracketed placeholders (Google rating, reviews, towns served), and paste reviews only with permission.
2. **Finish the redirects.** Export the current site's pages with clicks and impressions from Search Console, and give every old address with traffic or links a 301 in `REDIRECTS` in `scripts/build.py`. Old Wix pages such as `/referral`, `/docrequest`, the caregiver portal and the training pages have none yet.
3. **Move DNS to Cloudflare.** Workers custom domains need Cloudflare nameservers. Copy every existing record first, including email (MX, SPF, DKIM), so the current site and ARIS's email keep working.
4. **Switch over in one sitting.** Delete the Wix record for `www`, then push one commit with the production build (`ARIS_PREVIEW=0`) and the launch settings in `wrangler.jsonc` uncommented. That attaches `www.arisathome.com` and stops serving the workers.dev address and version URLs.
5. **Send the bare domain to www.** Replace the Wix records for `arisathome.com` with a proxied `A` record to `192.0.2.0`, and add a redirect rule (Rules → Redirect Rules): `http*://arisathome.com/*` to `https://www.arisathome.com/${2}`, 301, keep the query string.
6. **Check, then tell Google.** Open a few old addresses to confirm they load or redirect, and check that `robots.txt` lists the sitemap and no page carries `noindex`. With access to ARIS's Search Console property, submit `https://www.arisathome.com/sitemap.xml`, inspect the homepage with URL Inspection, and run the homepage through the Rich Results Test. Make sure the name, address and phone match ARIS's Google Business Profile.

The proposal is to host this build on Cloudflare once ARIS approves it, with a Wix Studio rebuild as an option if ARIS wants to edit the site themselves.

Fonts: Zilla Slab and Atkinson Hyperlegible, SIL Open Font License.
