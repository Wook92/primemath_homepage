# Prime Math (프라임수학) Website

## Project Overview

A static promotional website for Prime Math (프라임수학), a mathematics academy with locations in DMC and Mokdong, South Korea. The site is in Korean and provides information about the academy's teaching methods, instructors, curriculum, and classroom facilities.

## Tech Stack

- **Type:** Static HTML/CSS/JS website; SEO build: `python3 generate_seo.py`
- **CSS:** SCSS (pre-compiled to CSS, source maps included)
- **JavaScript:** Vanilla JS + jQuery 1.12.4
- **Libraries (CDN):** FullPage.js, Swiper 11, Bootstrap 5.3.3, Iconify
- **Font:** Pretendard (CDN) + ChosunNm (local)

## Project Structure

- `index.html` — Homepage with FullPage.js vertical scrolling sections
- `head.html` / `footer.html` — Shared source components embedded into public HTML by the SEO build
- `css/` — SCSS source files and compiled CSS
- `js/script.js` — Fallback component loader for pages not yet built; does not reload prerendered components
- `images/` — All image assets
- `font/` — Local font files
- `class/` — Curriculum and class type pages
- `introduce/` — Academy background pages (director, teachers, academy)
- `learn/` — Research and content detail pages
- `roadmap/` — Educational path pages (middle/high school)
- `sep/` — Study room and management system pages
- `entrance/` — Location-specific registration pages (DMC, Mokdong)

## Running the App

The site is served via Python's built-in HTTP server:
```
python3 generate_seo.py
python3 server.py
```

## Deployment

Configured as a **static** deployment with the root directory (`.`) as the public directory.

- The production host uses extensionless URLs (`/class/clinic`); keep source filenames as `.html`. The development server also serves those clean URLs.
- Run `python3 generate_seo.py` before publishing. It embeds the unchanged shared menu/footer, normalizes public internal links, updates metadata/JSON-LD, and generates `sitemap.xml` and `robots.txt`.
- `.github/workflows/prepare-seo.yml` regenerates and tests these files on pushes to `main`, committing any generated changes for the existing external static-host deployment. GitHub Actions must be enabled and permitted to write repository contents.
- New complete public HTML documents are discovered automatically. Helpers, fragments, hidden/assets/test directories, private directory/file names, and documents with `robots`/`Googlebot`/`Yeti` `noindex` or `none` are excluded.
- Do not publish personal information or authenticated content as static HTML. Sitemap/robots exclusions are not access controls.
- The development watcher starts the server with sitemap-only generation. Never rewrite all HTML at server startup: this would retrigger the watcher.
- Regression checks: `python3 -m unittest discover -s tests -p 'test_*.py' -v`.
