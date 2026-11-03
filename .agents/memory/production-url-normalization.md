---
name: Production URL normalization
description: Live hosting URL behavior that is not visible in the static source filenames.
---

The production host was observed on 2026-11-04 redirecting subpage `.html` URLs with HTTP 308 to extensionless URLs. `/index.html` redirects to `/`.

**Why:** Physical HTML filenames are not necessarily the final public URLs. Generating canonical and sitemap URLs directly from filenames can conflict with the host's permanent redirects.

**How to apply:** Check the live redirect destination before choosing canonical URLs. Keep sitemap entries, canonical metadata, and internal links consistent with the final HTTP 200 URLs. Recheck this behavior if the hosting configuration changes.
