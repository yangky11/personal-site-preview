#!/usr/bin/env python3
"""Static migration, accessibility, and preview-safety checks."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
HTML_FILES = [ROOT / "index.html", ROOT / "archive.html"]


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.refs: list[tuple[str, str]] = []
        self.hrefs: set[str] = set()
        self.images: list[dict[str, str | None]] = []
        self.headings: list[int] = []
        self.h1_count = 0
        self.publication_count = 0
        self.system_count = 0
        self.robots_noindex = False
        self.preview_body = False

    def handle_starttag(self, tag, attrs) -> None:
        data = dict(attrs)
        if data.get("id"):
            self.ids.append(data["id"])
        for attr in ("href", "src"):
            if data.get(attr):
                self.refs.append((attr, data[attr]))
        if data.get("href"):
            self.hrefs.add(data["href"])
        if tag == "img":
            self.images.append(data)
        if re.fullmatch(r"h[1-6]", tag):
            level = int(tag[1])
            self.headings.append(level)
            if level == 1:
                self.h1_count += 1
        classes = set((data.get("class") or "").split())
        if "publication" in classes:
            self.publication_count += 1
        if "system-row" in classes:
            self.system_count += 1
        if tag == "meta" and data.get("name") == "robots" and "noindex" in (data.get("content") or ""):
            self.robots_noindex = True
        if tag == "body" and data.get("data-preview") == "true":
            self.preview_body = True


errors: list[str] = []
pages: dict[Path, PageParser] = {}
tracked_result = subprocess.run(
    ["git", "-C", str(ROOT), "ls-files"],
    capture_output=True,
    text=True,
    check=False,
)
tracked_files = set(tracked_result.stdout.splitlines()) if tracked_result.returncode == 0 else None
for path in HTML_FILES:
    parser = PageParser()
    parser.feed(path.read_text())
    pages[path] = parser
    duplicate_ids = {item for item in parser.ids if parser.ids.count(item) > 1}
    if duplicate_ids:
        errors.append(f"{path.name}: duplicate IDs {sorted(duplicate_ids)}")
    if parser.h1_count != 1:
        errors.append(f"{path.name}: expected one H1, found {parser.h1_count}")
    for previous, current in zip(parser.headings, parser.headings[1:]):
        if current > previous + 1:
            errors.append(f"{path.name}: heading level skips from H{previous} to H{current}")
    for image in parser.images:
        if image.get("alt") is None:
            errors.append(f"{path.name}: image missing alt: {image.get('src')}")
    if not parser.robots_noindex or not parser.preview_body:
        errors.append(f"{path.name}: preview noindex/body guard missing")

for source, parser in pages.items():
    for _, ref in parser.refs:
        parsed = urlparse(ref)
        if parsed.scheme or ref.startswith(("mailto:", "tel:", "//")):
            continue
        target_name = parsed.path or source.name
        target = (source.parent / target_name).resolve()
        if not target.exists():
            errors.append(f"{source.name}: missing local target {ref}")
            continue
        if tracked_files is not None and target.is_file():
            relative_target = target.relative_to(ROOT).as_posix()
            if relative_target not in tracked_files:
                errors.append(f"{source.name}: local target is not tracked for deployment: {ref}")
        if parsed.fragment and target.suffix in {".html", ""}:
            target_html = target if target.suffix == ".html" else target / "index.html"
            target_parser = pages.get(target_html)
            if target_parser and parsed.fragment not in target_parser.ids:
                errors.append(f"{source.name}: missing fragment target {ref}")

publications = json.loads((ROOT / "data/publications.json").read_text())
if len(publications) != 29:
    errors.append(f"structured record: expected 29 publications, found {len(publications)}")
ids = [item["id"] for item in publications]
if len(ids) != len(set(ids)):
    errors.append("structured record: duplicate publication IDs")
if sum(bool(item["featured"]) for item in publications) != 6:
    errors.append("structured record: expected six featured works")
expected_featured = ["leandojo", "goedel", "goedel2", "verina", "leaneuclid", "coqgym"]
actual_featured = [
    item["id"]
    for item in sorted(
        (publication for publication in publications if publication["featured"]),
        key=lambda publication: publication["featured_detail"]["order"],
    )
]
if actual_featured != expected_featured:
    errors.append(f"structured record: featured priority mismatch: {actual_featured}")
for publication in (item for item in publications if item["featured"]):
    detail = publication.get("featured_detail", {})
    missing_detail = {"order", "title", "citation", "summary"} - set(detail)
    if missing_detail:
        errors.append(f"{publication['id']}: featured detail missing {sorted(missing_detail)}")
if pages[ROOT / "archive.html"].publication_count != 29:
    errors.append(f"archive.html: expected 29 publication rows, found {pages[ROOT / 'archive.html'].publication_count}")
if pages[ROOT / "index.html"].system_count != 6:
    errors.append(f"index.html: expected six system rows, found {pages[ROOT / 'index.html'].system_count}")

for publication in publications:
    for media in publication["media"]:
        for key in ("src", "hover_src"):
            if media.get(key) and not (ROOT / media[key]).exists():
                errors.append(f"{publication['id']}: missing media {media[key]}")
    for artifact in publication["artifacts"]:
        parsed = urlparse(artifact["url"])
        if not parsed.scheme and not (ROOT / parsed.path).exists():
            errors.append(f"{publication['id']}: missing local artifact {artifact['url']}")

production_urls = set(json.loads((ROOT / "data/production_publication_urls.json").read_text()))
url_redirects = json.loads((ROOT / "data/url_redirects.json").read_text())
archive_hrefs = pages[ROOT / "archive.html"].hrefs
missing_urls = sorted(
    url for url in production_urls
    if url not in archive_hrefs and url_redirects.get(url) not in archive_hrefs
)
if missing_urls:
    errors.append(f"archive.html: {len(missing_urls)} production publication URLs missing: {missing_urls}")

required = {
    "data/Kaiyu_Yang_Resume.pdf",
    "data/Kaiyu_Yang_Academic_CV.pdf",
    "data/CV___Kaiyu_Yang.pdf",
    "images/favicon.svg",
    "images/favicon-16x16.png",
    "images/favicon-32x32.png",
    "images/apple-touch-icon.png",
    "data/publications.json",
    "data/production_publication_urls.json",
    "data/url_redirects.json",
}
for rel in required:
    if not (ROOT / rel).exists():
        errors.append(f"missing required artifact: {rel}")

for path in ROOT.glob("*.html"):
    text = path.read_text().lower()
    if any(token in text for token in ("meta-logo", "favicon.ico", "googletagmanager", "gtag(")):
        errors.append(f"{path.name}: stale favicon or production analytics reference")

home_text = (ROOT / "index.html").read_text()
for discarded_label in (
    ">Problem<",
    ">System<",
    ">Evidence<",
    "evidence-line",
    ">KY<",
    "Professional résumé",
    ">Lead Scientist, Verifiable AI Lab at",
    "<nav",
):
    if discarded_label in home_text:
        errors.append(f"index.html: discarded interface text remains: {discarded_label}")

for forbidden in ("favicon.ico", "android-chrome-192x192.png", "android-chrome-512x512.png"):
    if (ROOT / "images" / forbidden).exists():
        errors.append(f"stale favicon asset remains: images/{forbidden}")

css = (ROOT / "stylesheet.css").read_text()
for forbidden in ("linear-gradient", "radial-gradient", "box-shadow", "@keyframes"):
    if forbidden in css:
        errors.append(f"stylesheet.css: forbidden decorative effect {forbidden}")
if "grid-template-columns: minmax(0, 1fr) 176px" not in css:
    errors.append("stylesheet.css: desktop portrait column is not fixed at 176px")
if "width: 104px" not in css or "height: 130px" not in css:
    errors.append("stylesheet.css: mobile portrait size is not 104×130px")
for size in re.findall(r"font-size:\s*([0-9.]+)px", css):
    if float(size) < 13:
        errors.append(f"stylesheet.css: font size below 13px ({size}px)")

if errors:
    print("SITE CHECK FAILED")
    print("\n".join(f"- {error}" for error in errors))
    sys.exit(1)

print("SITE CHECK PASSED")
print(f"Pages: {len(HTML_FILES)}")
print(f"Publications: {len(publications)}")
print(f"Featured systems: {sum(bool(item['featured']) for item in publications)}")
print(f"Production publication URLs preserved: {len(production_urls)}")
print(f"Local/external references parsed: {sum(len(page.refs) for page in pages.values())}")
