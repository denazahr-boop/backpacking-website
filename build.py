#!/usr/bin/env python3
"""Build the static Backpack.ing website.

Reads the page sources in src/pages/*.dc.html, rewrites links and asset paths,
and writes a ready-to-host site into site/ (one folder per page, so every page
has a clean URL such as /western-sichuan/).

Run:  python3 build.py
"""
import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'site')
DOMAIN = 'https://backpack-ing.netlify.app'  # change here when a custom domain is added

# source page -> (url path, title, description)
PAGES = {
    'Main': ('/', 'Backpack.ing · Small-group trips abroad with your own photographer',
             'Small-group open trips and private trips to China, Central Asia and Japan. Every group has its own photographer. Come as strangers, leave as friends.'),
    'TripYunnanSR': ('/yunnan-shangri-la/', 'Amazing Roadtrip Yunnan + Shangri-La · Backpack.ing',
                     'A winter roadtrip through Yunnan: cafe hopping in Dali, the Impression Lijiang show, the ancient city of Shangri-La and a good chance of snow.'),
    'TripShanghai': ('/shanghai/', 'Spring in Shanghai · Backpack.ing',
                     'A city trip in full bloom: spring flowers, street food and a futuristic skyline. Infant friendly, with Disneyland as an optional extra.'),
    'TripYunnan': ('/spring-in-yunnan/', 'Spring in Yunnan · Backpack.ing',
                   'Snow peaks, the Impression Lijiang show and Jade Dragon Snow Mountain, in a small group with your own photographer.'),
    'TripStan': ('/central-asia-roadtrip/', 'Amazing Roadtrip Central Asia · Backpack.ing',
                 'Kyrgyzstan, Uzbekistan and Kazakhstan in 12 days: canyons, mountain lakes, yurts and horse riding. Land tour, small group, own photographer.'),
    'TripKazakhstan': ('/wandering-kazakhstan/', 'Wandering Kazakhstan · Backpack.ing',
                       'A week in Kazakhstan: canyons, turquoise lakes, snowy peaks and horse riding. Land tour, small group, own photographer.'),
    'TripDetail': ('/western-sichuan/', 'Western Sichuan · Backpack.ing',
                   'Golden grassland, yaks and glacial lakes below the snow peaks. The Exclusive Western Sichuan Roadtrip or the budget-friendly Western Sichuan Only.'),
    'TripJapan': ('/golden-route-japan/', 'Golden Route Japan · Backpack.ing',
                  'Tokyo, Mount Fuji, Osaka and Kyoto in 9 days, backpacking style, with your own photographer.'),
}

LINKS = {name: path for name, (path, _, _) in PAGES.items()}
# the mockup also had mobile copies of each page; they all point to the same URL now
for name in list(LINKS):
    LINKS['Mobile' if name == 'Main' else name + 'Mobile'] = LINKS[name]

BLOB = re.compile(r'/_blob/([0-9a-f]{32})')
assets = {os.path.splitext(f)[0]: f for f in os.listdir(os.path.join(SRC, 'assets'))}


def rewrite(text, used):
    def blob(m):
        f = assets.get(m.group(1))
        if not f:
            raise SystemExit('Missing asset ' + m.group(1))
        used.add(f)
        return '/assets/' + f
    text = BLOB.sub(blob, text)

    def link(m):
        return LINKS[m.group(1)] + (m.group(2) or '')
    return re.sub(r'\b([A-Za-z]+)\.dc\.html(#[\w-]+)?', link, text)


def between(text, start, end):
    i = text.index(start) + len(start)
    return text[i:text.index(end, i)]


def build_page(name, used):
    path, title, desc = PAGES[name]
    src = open(os.path.join(SRC, 'pages', name + '.dc.html'), encoding='utf-8').read()
    helmet = between(src, '<helmet>', '</helmet>')
    body = between(src, '</helmet>', '</x-dc>')
    script = src[src.index('<script type="text/x-dc"'):]
    script = between(script, '>', '</script>')
    helmet, body, script = (rewrite(t, used) for t in (helmet, body, script))
    # load photos only when they scroll into view (saves bandwidth); keep the first two eager
    n = [0]
    def lazy(m):
        n[0] += 1
        return m.group(0) if n[0] <= 2 else '<img loading="lazy" decoding="async" '
    body = re.sub(r'<img (?!loading=)', lazy, body)
    og_img = re.search(r'/assets/[0-9a-f]{32}\.jpg', body)
    og = DOMAIN + og_img.group(0) if og_img else ''
    url = DOMAIN + path
    doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Backpack.ing">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
{f'<meta property="og:image" content="{og}">' if og else ''}
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#34376b">
<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
{helmet.strip()}
<style>#app:empty{{min-height:100vh}}</style>
</head>
<body>
<div id="app"></div>
<noscript><p style="font-family:sans-serif;padding:24px">This site needs JavaScript. You can also reach us on WhatsApp: <a href="https://wa.me/6281125199900">+62 811-2519-9900</a>.</p></noscript>
<template id="page">{body}</template>
<script src="/dc.js"></script>
<script>
{script.strip()}
DCMount(document.getElementById('app'), document.getElementById('page'), Component, {{ home: '/' }});
</script>
</body>
</html>
'''
    dest = os.path.join(OUT, path.strip('/'), 'index.html') if path != '/' else os.path.join(OUT, 'index.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(doc)
    return path


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'assets'))
    used = set()
    paths = [build_page(n, used) for n in PAGES]
    for f in sorted(used):
        shutil.copy(os.path.join(SRC, 'assets', f), os.path.join(OUT, 'assets', f))
    for f in os.listdir(os.path.join(SRC, 'static')):
        shutil.copy(os.path.join(SRC, 'static', f), os.path.join(OUT, f))
    shutil.copy(os.path.join(ROOT, 'runtime', 'dc.js'), os.path.join(OUT, 'dc.js'))
    sitemap = ''.join(f'<url><loc>{DOMAIN}{p}</loc></url>' for p in paths)
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sitemap}</urlset>\n')
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n')
    print(f'Built {len(paths)} pages and {len(used)} assets into site/')


if __name__ == '__main__':
    main()
