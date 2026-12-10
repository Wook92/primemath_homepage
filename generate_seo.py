#!/usr/bin/env python3
"""Apply SEO metadata and generate the sitemap for the public static pages."""

from __future__ import annotations

import html
import json
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from seo_html import (
    HELPER_FILES, PRIVATE_NAMES, canonical_path, discover_public_pages, normalize_links,
    promote_primary_heading, render_shared_components,
)


ROOT = Path(__file__).resolve().parent
SITE_URL = "https://prime-mathematics.com"
OG_IMAGE = "/images/index01.png"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
CATEGORY_LABELS = {
    "introduce": "학원안내",
    "learn": "학(學)",
    "sep": "습(習)",
    "class": "수업구성",
    "entrance": "입학",
    "roadmap": "로드맵",
}
PRECONNECT_ORIGINS = [
    "https://cdn.jsdelivr.net",
    "https://cdnjs.cloudflare.com",
    "https://code.jquery.com",
    "https://code.iconify.design",
]

PAGE_SEO = {
    "index.html": (
        "프라임수학 | 개념부터 문제 해결력까지 키우는 수학학원",
        "프라임수학은 개념의 뿌리를 이해하고 반복 학습으로 응용력과 문제 해결력을 키우는 수학학원입니다. DMC·목동센터 상담 안내를 확인하세요.",
    ),
    "introduce/method.html": (
        "프라임수학 교습법 | 학습과 반복의 균형",
        "프라임수학의 교습법과 학습 철학을 소개합니다. 개념을 배우는 학과 반복해 익히는 습의 균형으로 깊이 있는 수학 학습을 지원합니다.",
    ),
    "introduce/director.html": (
        "프라임수학 대표원장 소개 | 한상욱 원장",
        "프라임수학 한상욱 대표원장의 교육 철학과 이력을 소개합니다. 개념 이해부터 문제 해결력까지 체계적인 수학 학습을 안내합니다.",
    ),
    "introduce/teacher.html": (
        "프라임수학 임원진 소개 | 수학 교육진",
        "프라임수학 임원진과 교육진을 소개합니다. 학생의 개념 이해와 성장을 함께하는 프라임수학의 교육진 정보를 확인하세요.",
    ),
    "introduce/academy.html": (
        "프라임수학 지점 안내 | DMC·목동센터 오시는 길",
        "프라임수학 DMC센터와 목동센터의 지점 정보와 오시는 길을 확인하세요. 방문 상담 전 전화 문의와 상담 안내를 확인할 수 있습니다.",
    ),
    "learn/content.html": (
        "프라임수학 프리미엄 콘텐츠 | 수학 학습 노하우",
        "프라임수학의 수업 자료와 학습 콘텐츠를 소개합니다. 대표원장의 공부 노하우와 학생들의 수학 학습 사례를 확인하세요.",
    ),
    "learn/book.html": (
        "프라임수학 교재연구소 | 자체 제작 수학 교재",
        "프라임수학 교재연구소의 자체 제작 교재와 부교재를 소개합니다. 개념 이해와 반복 학습을 돕는 수학 학습 자료를 확인하세요.",
    ),
    "sep/studyroom.html": (
        "프라임수학 관리형 독서실 | 집중 학습 공간",
        "프라임수학 관리형 독서실의 학습 환경과 운영 방식을 소개합니다. 배우고 익히는 과정에 집중할 수 있는 공간을 확인하세요.",
    ),
    "sep/system.html": (
        "프라임수학 관리시스템 | 학습·출결 관리 안내",
        "프라임수학의 학습 관리시스템을 소개합니다. 전용 앱을 통한 과제와 출결 안내 등 학원과 가정을 연결하는 관리 방식을 확인하세요.",
    ),
    "sep/wrongnote.html": (
        "프라임수학 오답노트 | 반복 학습 관리",
        "프라임수학의 오답노트 시스템을 소개합니다. 틀린 문제의 유형을 확인하고 반복 학습으로 수학 개념과 문제 해결력을 다집니다.",
    ),
    "sep/blanknote.html": (
        "프라임수학 백지복습 | 개념을 내 것으로 만드는 학습",
        "백지에 개념을 직접 써보며 이해도를 확인하는 프라임수학 백지복습을 소개합니다. 수학 개념을 장기 기억으로 연결하는 학습법입니다.",
    ),
    "sep/video.html": (
        "프라임수학 공부법 영상 | 올바른 학습 방법",
        "프라임수학이 소개하는 공부법 영상과 학습 자료를 확인하세요. 중·고등학생의 수학 공부와 학습 습관 형성에 도움이 되는 콘텐츠입니다.",
    ),
    "class/concept.html": (
        "프라임수학 개념수업 | 개념 이해 중심 수학 수업",
        "대표원장이 직접 만든 개념서와 체계적인 설명으로 수학의 원리를 익히는 프라임수학 개념수업을 소개합니다.",
    ),
    "class/solving.html": (
        "프라임수학 문제풀이 수업 | 수학 문제 해결력 향상",
        "학생이 직접 풀고 익히는 프라임수학 문제풀이 수업을 소개합니다. 풀이 과정과 과제 점검을 통해 논리적 사고와 문제 해결력을 키웁니다.",
    ),
    "class/clinic.html": (
        "프라임수학 클리닉 | 맞춤형 학습 관리",
        "오답 유형과 주간 평가를 바탕으로 학습 과정을 점검하는 프라임수학 클리닉을 소개합니다. 학생별 맞춤 지도와 반복 학습을 지원합니다.",
    ),
    "class/exam.html": (
        "프라임수학 내신대비반 | 학교 시험 맞춤 수업",
        "기출 분석과 맞춤형 문제풀이로 준비하는 프라임수학 내신대비반을 소개합니다. 학교 시험 범위에 맞춘 수학 학습 정보를 확인하세요.",
    ),
    "class/csat.html": (
        "프라임수학 수능대비반 | 수능 수학 학습 안내",
        "수능 출제 경향과 기출문제를 바탕으로 학습하는 프라임수학 수능대비반을 소개합니다. 수능 수학 개념과 문제풀이 과정을 확인하세요.",
    ),
    "entrance/dmc.html": (
        "프라임수학 DMC센터 | 입학·상담 안내",
        "프라임수학 DMC센터의 입학 상담과 학원 위치 정보를 확인하세요. 방문 상담 및 레벨 테스트 절차는 센터에 문의해 주세요.",
    ),
    "entrance/mokdong.html": (
        "프라임수학 목동센터 | 입학·상담 안내",
        "프라임수학 목동센터의 입학 상담과 학원 위치 정보를 확인하세요. 방문 상담 및 레벨 테스트 절차는 센터에 문의해 주세요.",
    ),
    "roadmap/middle.html": (
        "프라임수학 중등 수학 로드맵 | 중학교 학습 안내",
        "프라임수학 중등 수학 로드맵을 소개합니다. 중학교 수학 학습 목표와 단계별 학습 내용을 확인하세요.",
    ),
    "roadmap/high.html": (
        "프라임수학 고등 수학 로드맵 | 고등학교 학습 안내",
        "프라임수학 고등 수학 로드맵을 소개합니다. 고등학교 수학 학습 목표와 단계별 학습 내용을 확인하세요.",
    ),
}

def public_pages() -> list[Path]:
    return discover_public_pages(ROOT)


def page_url(path: Path) -> str:
    return SITE_URL + canonical_path(path.relative_to(ROOT))


def rewrite_internal_links(pages: list[Path]) -> None:
    routes = {
        "/" + page.relative_to(ROOT).as_posix(): canonical_path(page.relative_to(ROOT))
        for page in pages
    }
    for page in pages + [ROOT / name for name in sorted(HELPER_FILES)]:
        source = page.read_text(encoding="utf-8")
        updated = normalize_links(source, page.relative_to(ROOT), routes, SITE_URL)
        if updated != source:
            page.write_text(updated, encoding="utf-8")


def fallback_metadata(path: Path, source: str) -> tuple[str, str]:
    h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", source, re.I | re.S)
    heading = re.sub(r"<[^>]+>", " ", h1.group(1)) if h1 else path.stem.replace("-", " ").replace("_", " ")
    heading = re.sub(r"\s+", " ", html.unescape(heading)).strip()
    title = f"{heading} | 프라임수학"
    first_paragraph = re.search(r"<p\b[^>]*>(.*?)</p>", source, re.I | re.S)
    description = re.sub(r"<[^>]+>", " ", first_paragraph.group(1)) if first_paragraph else ""
    description = re.sub(r"\s+", " ", html.unescape(description)).strip()
    description = description or f"프라임수학의 {heading} 안내와 수학 학습 정보를 확인하세요."
    return title[:65], description[:160]


def replace_meta(source: str, key: str, value: str, attr: str = "name") -> str:
    escaped = html.escape(value, quote=True)
    pattern = re.compile(
        rf'<meta\b(?=[^>]*\b{attr}=["\']{re.escape(key)}["\'])[^>]*>',
        re.I,
    )
    tag = f'<meta {attr}="{key}" content="{escaped}">'
    if pattern.search(source):
        return pattern.sub(tag, source)
    return re.sub(r"</head\s*>", f"    {tag}\n</head>", source, count=1, flags=re.I)


def replace_link(source: str, rel: str, href: str) -> str:
    escaped = html.escape(href, quote=True)
    pattern = re.compile(
        rf'<link\b(?=[^>]*\brel=["\']{re.escape(rel)}["\'])[^>]*>',
        re.I,
    )
    tag = f'<link rel="{rel}" href="{escaped}">'
    if pattern.search(source):
        return pattern.sub(tag, source)
    return re.sub(r"</head\s*>", f"    {tag}\n</head>", source, count=1, flags=re.I)


def image_dimensions(image_path: Path) -> tuple[int, int] | None:
    try:
        with image_path.open("rb") as image:
            header = image.read(32)
        if header.startswith(b"\x89PNG\r\n\x1a\n") and len(header) >= 24:
            return struct.unpack(">II", header[16:24])
        if header[:2] == b"\xff\xd8":
            data = image_path.read_bytes()
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                i += 2
                if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                    continue
                segment_length = int.from_bytes(data[i:i + 2], "big")
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    height, width = struct.unpack(">HH", data[i + 3:i + 7])
                    return width, height
                i += segment_length
        if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
            chunk = header[12:16]
            if chunk == b"VP8X" and len(header) >= 30:
                w = 1 + int.from_bytes(header[24:27], "little")
                h = 1 + int.from_bytes(header[27:30], "little")
                return w, h
            if chunk == b"VP8 " and len(header) >= 30:
                w, h = struct.unpack("<HH", header[26:30])
                return w & 0x3FFF, h & 0x3FFF
            if chunk == b"VP8L" and len(header) >= 25:
                bits = int.from_bytes(header[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    except (OSError, struct.error):
        return None
    return None


def apply_resource_hints(source: str, relative: str) -> str:
    start, end = "<!-- seo:hints:start -->", "<!-- seo:hints:end -->"
    lines = [
        start,
        '    <link rel="icon" href="/images/favicon.ico" type="image/x-icon">',
    ]
    for origin in PRECONNECT_ORIGINS:
        lines.append(f'    <link rel="preconnect" href="{origin}" crossorigin>')
    if relative == "index.html":
        lines.append('    <link rel="preload" as="image" href="/images/index01.webp" fetchpriority="high">')
    lines.append("    " + end)
    block = "\n".join(lines)
    pattern = re.escape(start) + r".*?" + re.escape(end)
    if re.search(pattern, source, re.S):
        return re.sub(pattern, lambda _: block, source, flags=re.S)
    viewport = re.search(r'<meta\b[^>]*\bname=["\']viewport["\'][^>]*>', source, re.I)
    if viewport:
        return source[:viewport.end()] + "\n    " + block + source[viewport.end():]
    return re.sub(r"<head\b[^>]*>", lambda m: m.group(0) + "\n    " + block, source, count=1, flags=re.I)


def build_structured_data(relative: str, title: str, description: str, canonical: str) -> dict:
    short_name = title.split("|")[0].strip()
    graph: list[dict] = [
        {
            "@type": "EducationalOrganization",
            "@id": SITE_URL + "/#organization",
            "name": "프라임수학",
            "url": SITE_URL + "/",
            "logo": SITE_URL + "/images/logo.png",
            "telephone": "+82-2-2646-4525",
            "sameAs": [
                "https://youtube.com/@doctorhan-y4f?si=BXS-TlI3Ximi6fU-",
                "https://www.instagram.com/primemathematics/profilecard/?igsh=MXI2NzFmbXV4eWVwaA==",
                "https://cafe.naver.com/primemathtutor",
                "https://blog.naver.com/primemath_deep_edu",
            ],
            "department": [
                {
                    "@type": "EducationalOrganization",
                    "name": "프라임수학 DMC센터",
                    "telephone": "+82-2-307-4525",
                    "address": {
                        "@type": "PostalAddress",
                        "addressCountry": "KR",
                        "addressLocality": "서울특별시",
                        "streetAddress": "서대문구 가재울로 59 2층",
                    },
                },
                {
                    "@type": "EducationalOrganization",
                    "name": "프라임수학 목동센터",
                    "telephone": "+82-2-2646-4525",
                    "address": {
                        "@type": "PostalAddress",
                        "addressCountry": "KR",
                        "addressLocality": "서울특별시",
                        "streetAddress": "양천구 목동서로 49 광장종합상가3차 5층 504호",
                    },
                },
            ],
        },
        {
            "@type": "WebSite",
            "@id": SITE_URL + "/#website",
            "url": SITE_URL + "/",
            "name": "프라임수학",
            "inLanguage": "ko-KR",
            "publisher": {"@id": SITE_URL + "/#organization"},
        },
        {
            "@type": "WebPage",
            "@id": canonical + "#webpage",
            "url": canonical,
            "name": title,
            "description": description,
            "inLanguage": "ko-KR",
            "isPartOf": {"@id": SITE_URL + "/#website"},
            "about": {"@id": SITE_URL + "/#organization"},
        },
    ]
    if relative != "index.html":
        parts = relative.split("/")
        items = [
            {"@type": "ListItem", "position": 1, "name": "프라임수학", "item": SITE_URL + "/"},
        ]
        if len(parts) > 1 and parts[0] in CATEGORY_LABELS:
            items.append({"@type": "ListItem", "position": 2, "name": CATEGORY_LABELS[parts[0]]})
            items.append({"@type": "ListItem", "position": 3, "name": short_name, "item": canonical})
        else:
            items.append({"@type": "ListItem", "position": 2, "name": short_name, "item": canonical})
        graph.append({
            "@type": "BreadcrumbList",
            "@id": canonical + "#breadcrumb",
            "itemListElement": items,
        })
    return {"@context": "https://schema.org", "@graph": graph}


def page_lastmod(path: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cs", "--", str(path.relative_to(ROOT))],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if out:
            return out
    except (OSError, subprocess.SubprocessError):
        pass
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")


def optimize_img_tags(source: str) -> str:
    index = 0

    def update(match: re.Match[str]) -> str:
        nonlocal index
        tag = match.group(0)
        index += 1
        src_match = re.search(r'\bsrc=["\']([^"\']+)["\']', tag, re.I)
        if not src_match:
            return tag
        src = src_match.group(1)
        if src.startswith(("http://", "https://", "data:")):
            dimensions = None
        else:
            local_path = (ROOT / src.lstrip("/")) if src.startswith("/") else (ROOT / src)
            dimensions = image_dimensions(local_path.resolve()) if local_path.resolve().is_file() else None

        additions = []
        if not re.search(r"\bloading\s*=", tag, re.I):
            additions.append('loading="eager" fetchpriority="high"' if index == 1 else 'loading="lazy"')
        if not re.search(r"\bdecoding\s*=", tag, re.I):
            additions.append('decoding="async"')
        if dimensions and not re.search(r"\bwidth\s*=", tag, re.I) and not re.search(r"\bheight\s*=", tag, re.I):
            additions.append(f'width="{dimensions[0]}" height="{dimensions[1]}"')
        return tag[:-1].rstrip() + (" " + " ".join(additions) if additions else "") + ">"

    return re.sub(r"<img\b[^>]*>", update, source, flags=re.I)


def apply_metadata(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    original = source
    relative = path.relative_to(ROOT).as_posix()
    title, description = PAGE_SEO.get(relative, fallback_metadata(path, source))
    canonical = page_url(path)

    source = re.sub(
        r"<title\b[^>]*>.*?</title\s*>",
        f"<title>{html.escape(title)}</title>",
        source,
        count=1,
        flags=re.I | re.S,
    )
    if not re.search(r"<title\b", source, re.I):
        source = re.sub(r"</head\s*>", f"    <title>{html.escape(title)}</title>\n</head>", source, count=1, flags=re.I)
    source = replace_meta(source, "description", description)
    source = replace_meta(source, "og:title", title, attr="property")
    source = replace_meta(source, "og:description", description, attr="property")
    source = replace_meta(source, "og:image", SITE_URL + OG_IMAGE, attr="property")
    source = replace_meta(source, "og:url", canonical, attr="property")
    source = replace_meta(source, "og:type", "website", attr="property")
    source = replace_meta(source, "og:site_name", "프라임수학", attr="property")
    source = replace_meta(source, "og:locale", "ko_KR", attr="property")
    source = replace_meta(source, "twitter:card", "summary_large_image")
    source = replace_meta(source, "twitter:title", title)
    source = replace_meta(source, "twitter:description", description)
    source = replace_meta(source, "twitter:image", SITE_URL + OG_IMAGE)
    source = replace_link(source, "canonical", canonical)
    source = apply_resource_hints(source, relative)
    source = optimize_img_tags(source)
    source = promote_primary_heading(source)
    source = render_shared_components(source, ROOT)

    structured_data = build_structured_data(relative, title, description, canonical)
    json_ld = '<script type="application/ld+json">\n' + json.dumps(structured_data, ensure_ascii=False, separators=(",", ":")) + "\n</script>"
    ld_pattern = re.compile(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>.*?</script\s*>', re.I | re.S)
    if ld_pattern.search(source):
        source = ld_pattern.sub(json_ld, source, count=1)
    else:
        source = re.sub(r"</head\s*>", f"    {json_ld}\n</head>", source, count=1, flags=re.I)
    if source != original:
        path.write_text(source, encoding="utf-8")


def generate_sitemap(pages: list[Path]) -> None:
    ET.register_namespace("", SITEMAP_NS)
    urlset = ET.Element(f"{{{SITEMAP_NS}}}urlset")
    for page in pages:
        url = ET.SubElement(urlset, f"{{{SITEMAP_NS}}}url")
        ET.SubElement(url, f"{{{SITEMAP_NS}}}loc").text = page_url(page)
        ET.SubElement(url, f"{{{SITEMAP_NS}}}lastmod").text = page_lastmod(page)
    ET.indent(urlset, space="  ")
    xml = ET.tostring(urlset, encoding="utf-8", xml_declaration=True)
    (ROOT / "sitemap.xml").write_bytes(xml + b"\n")


def generate_robots() -> None:
    # A bot-specific group does not inherit the wildcard group's restrictions.
    # Put every agent in the same group so private routes stay excluded for all.
    lines = ["User-agent: Googlebot", "User-agent: Yeti", "User-agent: *"]
    lines.extend(f"Disallow: /{name}" for name in sorted(PRIVATE_NAMES))
    lines.extend(["Allow: /", "", f"Sitemap: {SITE_URL}/sitemap.xml", ""])
    (ROOT / "robots.txt").write_text("\n".join(lines), encoding="utf-8")


def rewrite_webp_references() -> int:
    replacements = 0
    for path in list(ROOT.rglob("*.html")) + list(ROOT.rglob("*.css")):
        if any(part.startswith(".") for part in path.relative_to(ROOT).parts):
            continue
        source = path.read_text(encoding="utf-8")

        def replace(match: re.Match[str]) -> str:
            nonlocal replacements
            reference = match.group(0)
            idx = reference.lower().find("images/")
            if idx == -1:
                return reference
            relative_asset = reference[idx:]
            asset = ROOT / relative_asset
            webp = asset.with_suffix(".webp")
            if asset.suffix.lower() in {".png", ".jpg", ".jpeg"} and webp.is_file():
                replacements += 1
                return reference[: -len(asset.suffix)] + ".webp"
            return reference

        updated = re.sub(r"(?<![A-Za-z0-9_./:-])(?:/|(?:\.\./)+)(?:images/)[A-Za-z0-9_./-]+\.(?:png|jpe?g)", replace, source, flags=re.I)
        if updated != source:
            path.write_text(updated, encoding="utf-8")
    return replacements


def main() -> None:
    pages = public_pages()
    sitemap_only = sys.argv[1:] == ["--sitemap-only"]
    if sitemap_only:
        rewritten = 0
    else:
        rewrite_internal_links(pages)
        for page in pages:
            apply_metadata(page)
        rewritten = rewrite_webp_references()
        generate_robots()
    generate_sitemap(pages)
    if sitemap_only:
        print(f"Sitemap generated with {len(pages)} public URLs.")
    else:
        print(f"SEO metadata applied to {len(pages)} public pages; sitemap generated with {len(pages)} URLs; WebP references updated: {rewritten}.")


if __name__ == "__main__":
    main()
