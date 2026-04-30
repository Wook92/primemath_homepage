# Prime Math (프라임수학) Website

## Project Overview

A static promotional website for Prime Math (프라임수학), a mathematics academy with locations in DMC and Mokdong, South Korea. The site is in Korean and provides information about the academy's teaching methods, instructors, curriculum, and classroom facilities.

## Tech Stack

- **Type:** Pure static HTML/CSS/JS website (no build step required)
- **CSS:** SCSS (pre-compiled to CSS, source maps included)
- **JavaScript:** Vanilla JS + jQuery 1.12.4
- **Libraries (CDN):** FullPage.js, Swiper 11, Bootstrap 5.3.3, Iconify
- **Font:** Pretendard (CDN) + ChosunNm (local)

## Project Structure

- `index.html` — Homepage with FullPage.js vertical scrolling sections
- `head.html` / `footer.html` — Shared components loaded via jQuery `.load()`
- `css/` — SCSS source files and compiled CSS
- `js/script.js` — Custom JS, loads head/footer components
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
python3 -m http.server 5000 --bind 0.0.0.0
```

## Deployment

Configured as a **static** deployment with the root directory (`.`) as the public directory.
