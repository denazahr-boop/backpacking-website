# Backpack.ing website

The public website for Backpack.ing: small-group open trips and private trips.
It is a static site: no database, no login, no payments. Bookings go to the
admin on WhatsApp (wa.me/6281125199900) with a prefilled message.

## Folders

| Folder | What it is |
|---|---|
| `src/pages/` | Page sources, one per page (homepage + 7 trip pages). Trip data, prices and dates live in the script at the bottom of each file. |
| `src/assets/` | Photos and videos. |
| `src/static/` | Favicon and the 404 page. |
| `runtime/dc.js` | The small script that draws each page and makes the forms and buttons work. |
| `build.py` | Turns `src/` into the finished website. |
| `site/` | The finished website. Netlify publishes this folder. Don't edit it by hand. |

## Updating the site

1. Change a page in `src/pages/` (or ask Claude to).
2. Run `python3 build.py`.
3. Commit and push. Netlify publishes the new version within a minute or two.

## Pages

- `/` homepage
- `/yunnan-shangri-la/`
- `/shanghai/`
- `/spring-in-yunnan/`
- `/central-asia-roadtrip/`
- `/wandering-kazakhstan/`
- `/western-sichuan/`
- `/golden-route-japan/`
