from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HTML_FILES = [ROOT / "index.html", ROOT / "archive.html"]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids: list[str] = []
        self.refs: list[tuple[str, str]] = []
        self.images: list[dict[str, str | None]] = []
        self.headings: list[int] = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get("id"):
            self.ids.append(data["id"])
        for attr in ("href", "src"):
            if data.get(attr):
                self.refs.append((attr, data[attr]))
        if tag == "img":
            self.images.append(data)
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))


errors: list[str] = []
pages: dict[Path, PageParser] = {}
for path in HTML_FILES:
    parser = PageParser()
    parser.feed(path.read_text())
    pages[path] = parser
    duplicate_ids = {item for item in parser.ids if parser.ids.count(item) > 1}
    if duplicate_ids:
        errors.append(f"{path.name}: duplicate IDs {sorted(duplicate_ids)}")
    for image in parser.images:
        if image.get("alt") is None:
            errors.append(f"{path.name}: image missing alt: {image.get('src')}")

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
        if parsed.fragment and target.suffix in {".html", ""}:
            target_html = target if target.suffix == ".html" else target / "index.html"
            target_parser = pages.get(target_html)
            if target_parser and parsed.fragment not in target_parser.ids:
                errors.append(f"{source.name}: missing fragment target {ref}")

required = {
    "data/Kaiyu_Yang_Resume.pdf",
    "data/Kaiyu_Yang_Academic_CV.pdf",
    "data/CV___Kaiyu_Yang.pdf",
    "images/favicon.svg",
    "images/favicon-16x16.png",
    "images/favicon-32x32.png",
    "images/apple-touch-icon.png",
}
for rel in required:
    if not (ROOT / rel).exists():
        errors.append(f"missing required artifact: {rel}")

for path in ROOT.glob("*.html"):
    text = path.read_text().lower()
    if "meta-logo" in text or "favicon.ico" in text:
        errors.append(f"{path.name}: stale Meta/favicon reference")

if errors:
    print("SITE CHECK FAILED")
    print("\n".join(f"- {error}" for error in errors))
    sys.exit(1)

print("SITE CHECK PASSED")
print(f"Pages: {len(HTML_FILES)}")
print(f"Unique IDs: {sum(len(page.ids) for page in pages.values())}")
print(f"Local/external references parsed: {sum(len(page.refs) for page in pages.values())}")
