# ARIS at home: website redesign preview

A working preview of the ARIS at home website redesign by Center Point Digital, built from the Claude design canvas.

This is **not the live ARIS website**. Preview builds carry a "design concept" bar, tell search engines not to index them (`noindex` meta tag, `X-Robots-Tag` header and `robots.txt`), and their care request forms show ARIS's phone number instead of sending anything.

## What's here

| Path | What it is |
| --- | --- |
| `canvas/` | The design source: the canvas pages (`*.dc.html`), shared header and footer, and `canvas.json` |
| `static/` | Files copied into the build as they are: images, self-hosted fonts, `site.css`, `site.js`, favicon |
| `scripts/build.py` | Turns the canvas pages into plain HTML in `dist/` |
| `dist/` | The built site that Cloudflare serves |

Pages keep the current Wix addresses: `/`, `/services`, `/about-us`, `/testimonials`, `/careers`, `/contact` and `/specialoffer`. `dist/_redirects` sends the old Wix service pages and `/copy-of-contact` to their new homes.

## Build

Python 3.9 or later, no packages needed:

```sh
python3 scripts/build.py
```

To pick up design changes, replace the files in `canvas/` with the current canvas files, run the build, and commit `dist/`.

## Deploy on Cloudflare

Cloudflare dashboard → **Workers & Pages** → **Create** → **Pages** → **Connect to Git** → choose this repo, then:

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Framework preset | None |
| Build command | *(leave empty; `dist/` is committed)* |
| Build output directory | `dist` |

Every push to `main` then redeploys the site to `<project>.pages.dev`. To rebuild from `canvas/` on Cloudflare instead, set the build command to `python3 scripts/build.py`.

For extra privacy, put the preview behind Cloudflare Access (Zero Trust → Access → Applications) so only invited emails can open it.

## Before this could ever serve as a real site

- Build with `ARIS_PREVIEW=0 python3 scripts/build.py` to drop the concept bar and `noindex`.
- Connect the care request forms to a real endpoint, such as a Cloudflare Pages Function or a form service, and send requests to an inbox ARIS chooses.
- Replace the stock photos (Unsplash) and the "Photo:" placeholders with ARIS's own photos, and paste reviews only with permission.

The approved plan is to rebuild the site in Wix Studio so ARIS can edit it; this repo is the clickable preview for that proposal.

Fonts: Zilla Slab and Atkinson Hyperlegible, SIL Open Font License.
