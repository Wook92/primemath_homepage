---
name: SEO generation with file watchers
description: Avoid restart loops when generating SEO files in this static site.
---

The development workflow watches HTML and restarts the Python server when pages change. A startup script that rewrites SEO metadata across HTML pages can trigger repeated restarts and temporary port conflicts.

**Why:** The watcher treats generated page edits as new source edits, so bulk SEO generation overlaps with process restarts.

**How to apply:** Run full metadata and asset-reference generation during the static publish build. At server startup, generate only the sitemap from existing pages and avoid writing watched HTML files.
