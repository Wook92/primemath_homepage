"""HTML-only SEO transforms shared by the build and its tests."""

from __future__ import annotations

import os
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit

PRIVATE_NAMES = {
    "admin", "administrator", "auth", "account", "accounts", "dashboard",
    "login", "logout", "signin", "signup", "register", "member", "members",
    "mypage", "my-page", "private", "profile", "profiles", "user", "users",
    "settings", "payment", "payments", "checkout", "api",
}
NON_CONTENT_DIRS = {
    "node_modules", "tests", "scripts", "attached_assets", "generated-artifacts",
    "__pycache__", "images", "font", "css", "js",
}
HELPER_FILES = {"head.html", "footer.html"}


def is_private_name(name: str) -> bool:
    stem = Path(name.lower()).stem
    return stem in PRIVATE_NAMES or bool(set(re.split(r"[-_]", stem)) & PRIVATE_NAMES)


class DocumentPolicy(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.elements: set[str] = set()
        self.noindex = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.add(tag)
        attributes = {key.lower(): (value or "").lower() for key, value in attrs}
        if tag == "meta" and attributes.get("name") in {"robots", "googlebot", "yeti", "naverbot"}:
            directives = set(re.split(r"[\s,]+", attributes.get("content", "")))
            self.noindex |= bool(directives & {"noindex", "none"})

    @property
    def is_public_document(self) -> bool:
        return {"html", "head", "body"} <= self.elements and not self.noindex


def discover_public_pages(root: Path) -> list[Path]:
    pages = []
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [
            name for name in dirs
            if not name.startswith(".")
            and name not in NON_CONTENT_DIRS
            and not is_private_name(name)
            and not (Path(directory) / name).is_symlink()
        ]
        for filename in files:
            if not filename.lower().endswith(".html") or filename.lower() in HELPER_FILES:
                continue
            if filename.startswith(".") or is_private_name(filename):
                continue
            path = Path(directory) / filename
            if path.is_symlink():
                continue
            policy = DocumentPolicy()
            policy.feed(path.read_text(encoding="utf-8"))
            if policy.is_public_document:
                pages.append(path)
    return sorted(pages)


def canonical_path(relative: Path) -> str:
    if relative.name.lower() == "index.html":
        parent = relative.parent.as_posix()
        return "/" if parent == "." else "/" + quote(parent, safe="/") + "/"
    return "/" + quote(relative.with_suffix("").as_posix(), safe="/")


def normalize_links(source: str, relative: Path, routes: dict[str, str], site_url: str) -> str:
    base = site_url + "/" + relative.as_posix()
    host = urlsplit(site_url).netloc

    def clean(value: str) -> str:
        if not value or value.startswith("#"):
            return value
        original = urlsplit(value)
        resolved = urlsplit(urljoin(base, value))
        if resolved.netloc != host or resolved.scheme not in {"http", "https"}:
            return value
        destination = routes.get(unquote(resolved.path))
        if destination is None:
            return value
        return urlunsplit((
            resolved.scheme if original.netloc else "",
            resolved.netloc if original.netloc else "",
            destination, resolved.query, resolved.fragment,
        ))

    def replace(match: re.Match[str]) -> str:
        prefix, quote_char, value = match.groups()
        return prefix + quote_char + clean(value) + quote_char

    source = re.sub(r"(\bhref\s*=\s*)([\"'])(.*?)\2", replace, source, flags=re.I)
    return re.sub(r"(\blocation(?:\.href)?\s*=\s*)([\"'])(.*?)\2", replace, source, flags=re.I)


def promote_primary_heading(source: str) -> str:
    marker = re.search(
        r"<!--\s*컨텐츠\s*-->|<div\b[^>]*\bclass=[\"'][^\"']*\bcontentWrap\b[^\"']*[\"'][^>]*>",
        source, re.I,
    )
    if marker is None:
        return source
    before, content = source[:marker.end()], source[marker.end():]
    if not re.search(r"<h1\b", content, re.I):
        content = re.sub(r"<h2\b([^>]*)>(.*?)</h2\s*>", r"<h1\1>\2</h1>", content, count=1, flags=re.I | re.S)
    # Replace banner subtitle <h4> inside .bannertextDiv only (never crossing </div>).
    content = re.sub(
        r'(<div\b[^>]*\bclass=["\'][^"\']*\bbannertextDiv\b[^"\']*["\'][^>]*>(?:(?!</div>).)*?)<h4\b([^>]*)>(.*?)</h4\s*>',
        r'\1<div class="banner-sub"\2>\3</div>',
        content,
        count=1,
        flags=re.I | re.S,
    )
    # If content has <h1> and <h3> but skips <h2>, shift h3..h5 up by one level so heading hierarchy never skips levels.
    if re.search(r"<h1\b", content, re.I) and not re.search(r"<h2\b", content, re.I) and re.search(r"<h3\b", content, re.I):
        def shift_tag(match: re.Match[str]) -> str:
            slash, level, rest = match.groups()
            return f"<{slash}h{int(level) - 1}{rest}>"
        content = re.sub(r"<(/?)h([345])(\b[^>]*)>", shift_tag, content, flags=re.I)
    return before + content


def render_shared_components(source: str, root: Path) -> str:
    for name, container in (("header", "head"), ("footer", "footer")):
        fragment = "\n".join(
            line.rstrip()
            for line in (root / f"{container}.html").read_text(encoding="utf-8").strip().splitlines()
        )
        start, end = f"<!-- seo:{name}:start -->", f"<!-- seo:{name}:end -->"
        rendered = f"{start}\n{fragment}\n{end}"
        pattern = re.escape(start) + r".*?" + re.escape(end)
        if re.search(pattern, source, re.S):
            source = re.sub(pattern, lambda _: rendered, source, flags=re.S)
        else:
            empty_container = rf'(<div\b[^>]*\bclass=["\']{container}["\'][^>]*>)\s*(</div>)'
            source = re.sub(empty_container, lambda m: m[1] + rendered + m[2], source, count=1, flags=re.I)
    return source
