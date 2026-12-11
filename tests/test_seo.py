"""Regression tests for crawlability without running JavaScript."""

import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.robotparser import RobotFileParser

import generate_seo
from seo_html import (
    DocumentPolicy, canonical_path, discover_public_pages, normalize_links,
    promote_primary_heading, render_shared_components,
)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.h1 = 0
        self.headings = []
        self.headers = 0
        self.links = []
        self.canonical = []
        self.description = []
        self.preconnects = []
        self.preloads = []
        self.icons = []
        self.imgs = []
        self.title = ""
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))
        if tag == "h1":
            self.h1 += 1
        if tag == "header":
            self.headers += 1
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img" and a.get("src"):
            self.imgs.append(a["src"])
        if tag == "title":
            self.in_title = True
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        if tag == "link" and a.get("rel") == "preconnect":
            self.preconnects.append(a.get("href"))
        if tag == "link" and a.get("rel") == "preload":
            self.preloads.append(a.get("href"))
        if tag == "link" and a.get("rel") == "icon":
            self.icons.append(a.get("href"))
        if tag == "meta" and a.get("name") == "description":
            self.description.append(a.get("content"))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


class DiscoveryTests(unittest.TestCase):
    def test_noindex_attribute_order_case_and_bot_specific_directives(self):
        for meta in [
            '<meta name="robots" content="noindex, follow">',
            '<meta content="NOINDEX" name="ROBOTS">',
            "<META CONTENT=none NAME=Googlebot>",
            '<meta name="Yeti" content="follow noindex">',
        ]:
            with self.subTest(meta=meta):
                policy = DocumentPolicy()
                policy.feed("<html><head>" + meta + "</head><body>Private</body></html>")
                self.assertFalse(policy.is_public_document)

    def test_discovery_adds_new_public_pages_but_not_private_documents_or_fragments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document = "<html><head><title>Page</title></head><body>Content</body></html>"
            for name in [
                "index.html", "new-public-page.html", "class/new-course.html",
                "admin.html", "login.html", "private-info.html", "account/index.html",
                "admin/reports.html", ".hidden/public.html", "attached_assets/sample.html",
                "tests/fixture.html", "head.html",
            ]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(document)
            (root / "fragment.html").write_text("<div>Not a full public page</div>")
            (root / "unlisted.html").write_text(document.replace("</head>", '<meta content="noindex" name="robots"></head>'))
            found = {p.relative_to(root).as_posix() for p in discover_public_pages(root)}
            self.assertEqual(found, {"index.html", "new-public-page.html", "class/new-course.html"})

    def test_clean_canonical_paths(self):
        self.assertEqual(canonical_path(Path("index.html")), "/")
        self.assertEqual(canonical_path(Path("class/clinic.html")), "/class/clinic")
        self.assertEqual(canonical_path(Path("section/index.html")), "/section/")

    def test_link_normalization_preserves_queries_fragments_and_external_links(self):
        source = """<a href="../class/clinic.html?from=home#details">Class</a>
<a href="https://outside.example/page.html">External</a>
<button onclick="location.href='/index.html'">Home</button><a href="#here">Here</a>"""
        updated = normalize_links(source, Path("learn/book.html"), {
            "/class/clinic.html": "/class/clinic", "/index.html": "/",
        }, generate_seo.SITE_URL)
        self.assertIn('href="/class/clinic?from=home#details"', updated)
        self.assertIn("location.href='/'", updated)
        self.assertIn('href="https://outside.example/page.html"', updated)
        self.assertIn('href="#here"', updated)
        self.assertEqual(updated, normalize_links(updated, Path("learn/book.html"), {
            "/class/clinic.html": "/class/clinic", "/index.html": "/",
        }, generate_seo.SITE_URL))

    def test_primary_heading_promotion_is_idempotent(self):
        source = '<!-- 컨텐츠 --><h2>Page title</h2><h2>Section</h2>'
        updated = promote_primary_heading(source)
        self.assertEqual(updated, '<!-- 컨텐츠 --><h1>Page title</h1><h2>Section</h2>')
        self.assertEqual(updated, promote_primary_heading(updated))

    def test_shared_components_are_updated_without_duplication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "head.html").write_text("<header>Menu</header>")
            (root / "footer.html").write_text("<footer>Footer</footer>")
            source = '<div class="head"></div><main>Body</main><div class="footer"></div>'
            updated = render_shared_components(source, root)
            self.assertIn("<header>Menu</header>", updated)
            self.assertEqual(updated, render_shared_components(updated, root))
            (root / "head.html").write_text("<header>New menu</header>")
            refreshed = render_shared_components(updated, root)
            self.assertEqual(refreshed.count("<header>"), 1)
            self.assertIn("New menu", refreshed)


class GeneratedSiteTests(unittest.TestCase):
    def test_generated_public_html_and_sitemap(self):
        pages = generate_seo.public_pages()
        self.assertGreater(len(pages), 0)
        titles, descriptions = [], []
        routes = {generate_seo.page_url(p) for p in pages}
        sitemap = ET.parse(generate_seo.ROOT / "sitemap.xml")
        entries = [e.text for e in sitemap.iter() if e.tag.endswith("}loc")]
        lastmods = [e.text for e in sitemap.iter() if e.tag.endswith("}lastmod")]
        self.assertEqual(len(entries), len(set(entries)))
        self.assertEqual(set(entries), routes)
        self.assertEqual(len(lastmods), len(entries))
        self.assertTrue(all(re.match(r"^\d{4}-\d{2}-\d{2}$", d or "") for d in lastmods))
        for path in pages:
            with self.subTest(page=path.relative_to(generate_seo.ROOT)):
                source = path.read_text()
                page = Page()
                page.feed(source)
                self.assertEqual(page.h1, 1)
                self.assertEqual(page.headings[0], 1, f"Must start with H1, got {page.headings}")
                for prev, curr in zip(page.headings, page.headings[1:]):
                    self.assertLessEqual(curr - prev, 1, f"Skipped heading level in {page.headings}")
                self.assertEqual(page.headers, 1)
                self.assertGreaterEqual(len(page.preconnects), 1)
                self.assertGreaterEqual(len(page.icons), 1)
                if path.name == "index.html":
                    self.assertGreaterEqual(len(page.preloads), 1)
                non_webp = [src for src in page.imgs if src.startswith("/images/") and src.lower().endswith((".png", ".jpg", ".jpeg"))]
                self.assertEqual(non_webp, [], f"Expected WebP images, found {non_webp}")
                self.assertEqual(page.canonical, [generate_seo.page_url(path)])
                ld_match = re.search(
                    r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script\s*>',
                    source, re.I | re.S,
                )
                self.assertIsNotNone(ld_match)
                ld_data = json.loads(ld_match.group(1))
                for node in ld_data.get("@graph", []):
                    if node.get("@type") == "BreadcrumbList":
                        elements = node.get("itemListElement", [])
                        self.assertGreaterEqual(len(elements), 2)
                        for idx, elem in enumerate(elements, start=1):
                            self.assertEqual(elem.get("position"), idx)
                            self.assertTrue(elem.get("name"))
                            self.assertTrue(str(elem.get("item", "")).startswith("https://"))
                self.assertEqual(len(page.description), 1)
                self.assertTrue(page.description[0])
                self.assertIn("/roadmap/middle", page.links)
                self.assertIn("/roadmap/high", page.links)
                self.assertFalse(any(re.match(r"^/[^?#]*\.html(?:[?#]|$)", link) for link in page.links))
                self.assertEqual(source.count("seo:header:start"), 1)
                titles.append(page.title)
                descriptions.append(page.description[0])
        self.assertEqual(len(set(titles)), len(pages))
        self.assertEqual(len(set(descriptions)), len(pages))
        self.assertIn('name="naver-site-verification"', (generate_seo.ROOT / "index.html").read_text())

    def test_robots_applies_private_exclusions_to_googlebot_and_yeti(self):
        robots = RobotFileParser()
        robots.parse((generate_seo.ROOT / "robots.txt").read_text().splitlines())
        for bot in ["Googlebot", "Yeti", "OtherBot"]:
            for path in ["/", "/class/clinic", "/roadmap/middle"]:
                self.assertTrue(robots.can_fetch(bot, generate_seo.SITE_URL + path))
            for path in ["/admin", "/admin.html", "/admin/users", "/login", "/login.html", "/private/info", "/mypage"]:
                self.assertFalse(robots.can_fetch(bot, generate_seo.SITE_URL + path))


if __name__ == "__main__":
    unittest.main()
