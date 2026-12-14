"""Build the ARIS at home site from the design canvas.

Reads canvas/*.dc.html (the design source, exported from the Claude design canvas)
and writes a static site to dist/, ready for Cloudflare (build output directory: dist).

    python3 scripts/build.py              # preview build: concept banner, noindex, forms that don't send
    ARIS_PREVIEW=0 python3 scripts/build.py   # production build (wire the form to a real endpoint first)
"""
import hashlib
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CANVAS, STATIC, DIST = ROOT / 'canvas', ROOT / 'static', ROOT / 'dist'
PREVIEW = os.environ.get('ARIS_PREVIEW', '1') != '0'
PHONE_HREF = 'tel:+17089344676'

# canvas file -> output file, route, header tab, title, meta description
PAGES = {
    'Main.dc.html': ('index.html', '/', 'home',
                     'In-home care in Cook, DuPage and Lake Counties | ARIS at home',
                     'Family-owned, non-medical in-home care from Hillside, IL since 2011: companion, personal and memory care, '
                     'by the hour or around the clock. Call (708) 934-4676.'),
    'Services.dc.html': ('services.html', '/services', 'services', 'Care services | ARIS at home',
                         'Companion, personal, Alzheimer’s and dementia, respite, veteran, and hospital discharge and end-of-life '
                         'care at home across Cook, DuPage and Lake Counties.'),
    'About.dc.html': ('about-us.html', '/about-us', 'story', 'Our story | ARIS at home',
                      'Family-owned in Hillside since 2011. Meet the people who lead ARIS at home and the values behind our name.'),
    'Reviews.dc.html': ('testimonials.html', '/testimonials', 'reviews', 'Reviews | ARIS at home',
                        'What clients, families and caregivers say about ARIS at home.'),
    'Careers.dc.html': ('careers.html', '/careers', 'careers', 'Caregiver jobs | ARIS at home',
                        'Paid every Friday, choose your clients and up to 40 hours of paid time off. Join a family-owned home care team.'),
    'Contact.dc.html': ('contact.html', '/contact', 'contact', 'Contact | ARIS at home',
                        'Request care options or call (708) 934-4676. Serving Cook, DuPage and Lake Counties from Hillside, IL.'),
    'Offer.dc.html': ('specialoffer.html', '/specialoffer', 'offer', '20% off your first week | ARIS at home',
                      'Try ARIS for a week at 20% off, with no obligation to continue. See the terms and who qualifies.'),
}
ROUTE = {name.split('.')[0]: spec[1] for name, spec in PAGES.items()}
BLOBS = {'977caa5413980202b33029639d4f2f8b': '/assets/img/aris-logo.png',
         'dc22dd9a1d13f38a35ec1c1dacb10bfb': '/assets/img/hero-caregiver.jpg',
         '2960ddc66eca566eb5d2040aa1bb3e17': '/assets/img/story-hands.jpg'}
# Responsive WebP versions, with a content hash in each name so assets can be cached for a year.
# name -> widths to generate, the sizes attribute, extra attributes for the <img>
IMAGES = {
    'aris-logo.png': ([192], None, ''),
    'hero-caregiver.jpg': ([640, 960, 1400], '(min-width: 1080px) 440px, 100vw', ' fetchpriority="high" decoding="async"'),
    'story-hands.jpg': ([640, 960, 1400], '(min-width: 1080px) 600px, 100vw', ' loading="lazy" decoding="async"'),
}
# Old Wix addresses that move (the six main pages keep their Wix addresses).
REDIRECTS = [('/copy-of-contact', '/contact'), ('/companion-care-service', '/services#companion'),
             ('/personal-care-service', '/services#personal'), ('/memory-care', '/services#memory'),
             ('/respite-care', '/services#respite'), ('/veterancare', '/services#veterans')]

MENU_ICON = ('<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="12" x2="21" y2="12"></line>'
             '<line x1="3" y1="18" x2="21" y2="18"></line></svg>')
PHONE_ICON = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
              'stroke-linejoin="round" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 '
              '19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 '
              '6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>')


def read(name):
    return (CANVAS / name).read_text(encoding='utf-8')


def split(src):
    """Return (page style, body markup) of a .dc.html file."""
    helmet = src[src.index('<helmet>'):src.index('</helmet>')]
    m = re.search(r'<style>(.*?)</style>', helmet, re.S)
    body = src[src.index('</helmet>') + len('</helmet>'):src.index('</x-dc>')]
    return (m.group(1).strip() if m else ''), body.strip()


def component(name, active):
    _, body = split(read(f'{name}.dc.html'))
    if name == 'Header':
        keys = {'Services': 'services', 'Story': 'story', 'Reviews': 'reviews', 'Offer': 'offer', 'Careers': 'careers', 'Contact': 'contact'}
        for word, key in keys.items():
            body = body.replace(f' aria-current="{{{{ cur{word} }}}}"', ' aria-current="page"' if active == key else '')
            body = body.replace(f'{{{{ bar{word} }}}}', '#F5A624' if active == key else 'transparent')
        body = mobile_header(body)
    return body


def mobile_header(markup):
    """Phone header from the design's mobile board: logo and a menu button; caregiver links move into the menu."""
    util = '<div style="background: #03172A; color: #D5DEE8; font-size: 15px; line-height: 1.4;">'
    assert markup.count(util) == 1, 'utility bar'
    markup = markup.replace(util, util.replace('<div ', '<div class="ar-util" '))
    h0 = markup.index('<header')
    h1 = markup.index('</header>', h0)
    head = markup[h0:h1]
    head = head.replace('<header ', '<header class="ar-hdr" ', 1)
    head, n = re.subn(r'<nav ((?:class="ar-nav" )?)aria-label="Main"', r'<nav id="main-nav" \1aria-label="Main"', head, count=1)
    assert n == 1, 'main nav'
    tel = head.index(f'<a href="{PHONE_HREF}"')
    div = head.rindex('<div ', 0, tel)
    head = head[:div] + '<div class="ar-hdr-cta" ' + head[div + len('<div '):]
    logo_end = head.index('</a>') + len('</a>')
    button = ('\n<button type="button" class="ar-menu" aria-expanded="false" aria-controls="main-nav" aria-label="Menu" '
              'style="width: 48px; height: 48px; align-items: center; justify-content: center; padding: 0; border: 0; '
              f'border-radius: 8px; background: transparent; color: #03172A; cursor: pointer;">{MENU_ICON}</button>')
    head = head[:logo_end] + button + head[logo_end:]
    extra = ''.join(f'<a class="ar-mob-only" href="{href}" style="display: inline-flex; align-items: center; min-height: 44px; '
                    f'color: #03172A; text-decoration: none;">{label}</a>'
                    for href, label in [('/careers', 'Careers'), ('/careers', 'Caregiver portal')])
    nav_end = head.index('</nav>')
    head = head[:nav_end] + extra + head[nav_end:]
    return markup[:h0] + head + markup[h1:]


def callbar(home):
    get = '#contact' if home else '/contact'
    return (f'<div class="ar-callbar" style="grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; '
            'padding: 12px 16px calc(12px + env(safe-area-inset-bottom)); background: #FFFFFF; border-top: 1px solid #D6DEE6; '
            'box-shadow: 0 -12px 24px -16px rgba(3, 23, 42, 0.35); font-family: \'Atkinson Hyperlegible\', Verdana, sans-serif;">'
            f'<a href="{PHONE_HREF}" style="display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 52px; '
            'border-radius: 8px; background: #F5A624; color: #03172A; font-size: 17px; font-weight: 700; text-decoration: none;">'
            f'{PHONE_ICON}Call now</a>'
            f'<a href="{get}" style="display: flex; align-items: center; justify-content: center; min-height: 52px; border-radius: 8px; '
            'background: #03172A; color: #FFFFFF; font-size: 17px; font-weight: 700; text-decoration: none;">Get care options</a></div>')


BANNER = ('<div class="ar-preview" role="note" style="padding: 10px 16px; background: #F5A624; color: #03172A; text-align: center; '
          'font-family: \'Atkinson Hyperlegible\', Verdana, sans-serif; font-size: 15px; line-height: 1.45;">'
          '<strong>Design concept</strong> for ARIS at home, prepared by Center Point Digital. This is not the live ARIS website. '
          '<a href="https://www.arisathome.com/" style="color: #03172A; font-weight: 700;">Go to arisathome.com</a></div>')


def finish(body):
    def link(m):
        route = ROUTE[m.group(1)]
        frag = m.group(2) or ''
        return f'href="{route}{frag}"' if not (frag and route == '/') else f'href="/{frag}"'
    body = re.sub(r'href="(Main|Services|About|Reviews|Careers|Contact|Offer)\.dc\.html(#[^"]*)?"', link, body)
    body = re.sub(r'/_blob/(\w+)', lambda m: BLOBS[m.group(1)], body)
    body = body.replace(' onSubmit="{{ handleSubmit }}"', ' method="post"')
    return body


def short_hash(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()[:8]


def make_images():
    """Write resized WebP files to dist and return {original path: function that rewrites its <img> tag}."""
    try:
        from PIL import Image
    except ImportError:  # Pillow missing: keep the original files
        print('Pillow not installed: images are copied as they are')
        return {}
    rewrites = {}
    for name, (widths, sizes, extra) in IMAGES.items():
        src = STATIC / 'assets' / 'img' / name
        stem, h = src.stem, short_hash(src)
        im = Image.open(src)
        im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
        files = []
        for w in widths:
            out = f'{stem}.{h}.{w}.webp'
            resized = im if im.width <= w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            resized.save(DIST / 'assets' / 'img' / out, 'WEBP', quality=78, method=6)
            files.append((min(w, im.width), f'/assets/img/{out}'))
        (DIST / 'assets' / 'img' / name).unlink()
        default = files[1][1] if len(files) > 1 else files[0][1]
        srcset = ', '.join(f'{url} {w}w' for w, url in files) if len(files) > 1 else ''

        def rewrite(tag, default=default, srcset=srcset, sizes=sizes, extra=extra, name=name):
            tag = tag.replace(f'src="/assets/img/{name}"', f'src="{default}"' +
                              (f' srcset="{srcset}" sizes="{sizes}"' if srcset else '') + extra, 1)
            return tag
        rewrites[f'/assets/img/{name}'] = rewrite
    return rewrites


def responsive(body, rewrites):
    def fix(m):
        tag = m.group(0)
        for path, rewrite in rewrites.items():
            if f'src="{path}"' in tag:
                return rewrite(tag)
        return tag
    return re.sub(r'<img [^>]*>', fix, body)


HEAD_END, FOOT_START = '<!--/site-header-->', '<!--site-footer-->'


def placed(name, markup):
    """Mark where an imported header ends and an imported footer starts (they arrive wrapped in a <div>)."""
    return markup + HEAD_END if name == 'Header' else FOOT_START + markup if name == 'Footer' else markup


def landmarks(body):
    """Wrap everything between the site header and the footer in <main>."""
    assert body.count('</header>') == 1 and body.count('<footer') == 1, 'header/footer'
    i = body.index(HEAD_END) + len(HEAD_END) if HEAD_END in body else body.index('</header>') + len('</header>')
    j = body.index(FOOT_START) if FOOT_START in body else body.index('<footer')
    out = body[:i] + '\n<main id="main">\n' + body[i:j] + '</main>\n' + body[j:]
    return out.replace(HEAD_END, '').replace(FOOT_START, '')


SITE_CSS = (STATIC / 'assets' / 'site.css').read_text(encoding='utf-8')
JS_VERSION = short_hash(STATIC / 'assets' / 'site.js')


def page(title, desc, style, body):
    robots = '<meta name="robots" content="noindex, nofollow">\n' if PREVIEW else ''
    return f'''<!doctype html>
<html lang="en"{' data-preview="1"' if PREVIEW else ''}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="icon" href="/favicon.ico">
<link rel="preload" href="/assets/fonts/zilla-slab-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/atkinson-hyperlegible-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>
{SITE_CSS}
{style}
</style>
<script src="/assets/site.js?v={JS_VERSION}" defer></script>
</head>
<body>
<a class="ar-skip" href="#main">Skip to main content</a>
{BANNER if PREVIEW else ''}
{body}
</body>
</html>
'''


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(STATIC, DIST)
    (DIST / 'assets' / 'site.css').unlink()  # inlined into every page
    rewrites = make_images()
    for name, (out, route, active, title, desc) in PAGES.items():
        style, body = split(read(name))
        body = re.sub(r'<dc-import name="(\w+)"([^>]*)></dc-import>',
                      lambda m: placed(m.group(1), component(m.group(1), (re.search(r'active="(\w+)"', m.group(2)) or [None, active])[1])), body)
        if name == 'Main.dc.html':
            body = mobile_header(body)
        body = landmarks(responsive(finish(body), rewrites)) + '\n' + callbar(route == '/')
        (DIST / out).write_text(page(title, desc, style, body), encoding='utf-8')

    # 404 page: header, a short message and the footer, styled by the homepage's layer.
    style, _ = split(read('Main.dc.html'))
    nf = ('<div id="top" style="font-family: \'Atkinson Hyperlegible\', Verdana, \'Segoe UI\', sans-serif; font-size: 18px; line-height: 1.6; '
          'color: #03172A; background: #FFFFFF;">' + placed('Header', component('Header', None)) +
          '<section style="background: #EEF2F6;"><div style="max-width: 1240px; margin: 0 auto; padding: clamp(64px, 8vw, 120px) clamp(20px, 4vw, 40px); '
          'display: flex; flex-direction: column; align-items: flex-start; gap: 18px;">'
          '<h1 style="margin: 0; font-family: \'Zilla Slab\', Rockwell, Georgia, serif; font-weight: 700; font-size: clamp(40px, 4vw, 58px); '
          'line-height: 1.05; letter-spacing: -0.025em;">We can’t find that page.</h1>'
          '<p style="margin: 0; max-width: 36em; font-size: 20px; line-height: 1.55; color: #33445A;">It may have moved when the site was redesigned. '
          'Start from the homepage, or call us at (708) 934-4676.</p>'
          '<a href="/" style="display: inline-flex; align-items: center; justify-content: center; min-height: 56px; padding: 0 28px; '
          'border-radius: 8px; background: #F5A624; color: #03172A; font-size: 18px; font-weight: 700; text-decoration: none;">Go to the homepage</a>'
          '</div></section>' + placed('Footer', component('Footer', None)) + '</div>')
    (DIST / '404.html').write_text(page('Page not found | ARIS at home', 'This page has moved or no longer exists.', style,
                                        landmarks(responsive(finish(nf), rewrites)) + '\n' + callbar(False)), encoding='utf-8')

    (DIST / '_redirects').write_text(''.join(f'{a} {b} 301\n' for a, b in REDIRECTS), encoding='utf-8')
    headers = '/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n'
    if PREVIEW:
        headers += '  X-Robots-Tag: noindex, nofollow\n'
    # Images carry a content hash in their names and site.js a version query, so assets can be cached for a year.
    headers += '/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n'
    (DIST / '_headers').write_text(headers, encoding='utf-8')
    (DIST / 'robots.txt').write_text('User-agent: *\nDisallow: /\n' if PREVIEW else 'User-agent: *\nAllow: /\n', encoding='utf-8')

    for f in DIST.glob('*.html'):
        s = f.read_text(encoding='utf-8')
        for bad in ('.dc.html', '{{', '/_blob/', '<dc-import', 'x-dc'):
            assert bad not in s, f'{f.name}: leftover {bad}'
    print('built', sorted(p.name for p in DIST.glob('*.html')), 'preview' if PREVIEW else 'production')


if __name__ == '__main__':
    build()
