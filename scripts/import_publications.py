#!/usr/bin/env python3
"""One-time migration helper for the production publication record.

The generated JSON is the maintainable source used by build_site.py. This
importer is retained so a future production snapshot can be audited against
the structured record without copying old table markup by hand.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from lxml import etree, html


ID_BY_TITLE = {
    "Infinite Photorealistic Worlds using Procedural Generation": "infinigen",
    "A Study of Face Obfuscation in ImageNet": "imagenet-privacy",
    "Strongly Incremental Constituency Parsing with Graph Neural Networks": "attach-juxtapose",
    "Rel3D: A Minimally Contrastive Benchmark for Grounding Spatial Relations in 3D": "rel3d",
    "Filtering and Balancing the Distribution of the People Subtree in the ImageNet Hierarchy": "imagenet-fairness",
    "SpatialSense: An Adversarially Crowdsourced Benchmark for Spatial Relation Recognition": "spatialsense",
    "Stacked Hourglass Networks for Human Pose Estimation": "hourglass",
}

ID_NORMALIZATION = {"ntp_survey": "ntp-survey"}

URL_REPLACEMENTS = {
    "http://tensorlab.cms.caltech.edu/users/anima/index.html": "https://neuroscience.caltech.edu/people/anima-anandkumar",
    "https://ic-hub.github.io/": "https://www.linkedin.com/in/jiayun-wu-4aa86323a",
    "https://lyubh.cn/": "https://bohanlyu.com/",
    "https://scholar.google.com/citations?user=_dF0fX4AAAAJ": "https://faabian.github.io/",
    "https://www.cs.princeton.edu/~mingzhew/": "https://wmzhere.github.io/",
}

FEATURED = {
    "goedel-code-prover": {
        "order": 1,
        "title": "Goedel-Code-Prover",
        "citation": "2026 · COLM",
        "summary": "Decomposes code-verification goals into simpler subgoals, then uses one policy for decomposition and proof completion.",
    },
    "goedel2": {
        "order": 2,
        "title": "Goedel-Prover-V2",
        "citation": "2026 · ICLR",
        "summary": "Trains open theorem provers through progressively harder synthetic problems, compiler-guided self-correction, and model averaging.",
    },
    "verina": {
        "order": 3,
        "title": "Verina",
        "citation": "2026 · ICLR",
        "summary": "Provides 189 manually curated Lean tasks for evaluating code, specification, and proof generation—separately and together.",
    },
    "leandojo": {
        "order": 4,
        "title": "LeanDojo",
        "citation": "2023 · NeurIPS oral",
        "summary": "Opened Lean repositories to programmatic interaction, premise retrieval, training, and reproducible evaluation.",
    },
    "formal-mathematical-reasoning": {
        "order": 5,
        "title": "Formal Mathematical Reasoning",
        "citation": "2025 · ICML spotlight / CACM",
        "summary": "Makes the case for proof assistants as both correctness guarantees and automatic feedback for AI in mathematics.",
    },
    "proofoptimizer": {
        "order": 6,
        "title": "ProofOptimizer",
        "citation": "2026 · ICLR",
        "summary": "Trains a Lean proof simplifier with expert iteration and reinforcement learning, using the verifier as the training signal.",
    },
}

PROGRAMS = {
    "verification": {
        "goedel-code-prover",
        "verify0",
        "p3",
        "verina",
        "proofoptimizer",
        "leancopilot",
        "leandojo",
        "coqgym",
    },
    "mathematical-capabilities": {
        "lean-refactor",
        "leanfinder",
        "goedel2",
        "formal-mathematical-reasoning",
        "euclid-omni",
        "pyeuclid",
        "lips",
        "goedel",
        "ntp-survey",
        "leaneuclid",
        "metaqnl",
        "nlproofs",
    },
}


def clean_text(value: str) -> str:
    return " ".join(value.split())


def inner_html(element) -> str:
    return "".join(
        etree.tostring(child, encoding="unicode", method="html", with_tail=True)
        for child in element
    )


def inline_html(element) -> str:
    value = (element.text or "") + inner_html(element)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def parse_authors(fragment: str) -> list[dict[str, object]]:
    wrapper = html.fragment_fromstring(f"<div>{fragment}</div>")
    authors: list[dict[str, object]] = []
    for node in wrapper:
        if node.tag not in {"a", "strong"}:
            continue
        name = clean_text(node.text_content())
        if not name:
            continue
        tail = node.tail or ""
        note = ""
        if re.match(r"\s*\*", tail):
            note = "*"
        elif re.match(r"\s*†", tail):
            note = "†"
        author: dict[str, object] = {"name": name}
        if node.get("href"):
            original_url = node.get("href").rstrip('"')
            author["url"] = URL_REPLACEMENTS.get(original_url, original_url)
        if node.tag == "strong" or name == "Kaiyu Yang":
            author["self"] = True
        if note:
            author["note"] = note
        authors.append(author)
    return authors


def parse_production(path: Path) -> list[dict[str, object]]:
    document = html.fromstring(path.read_text())
    publications: list[dict[str, object]] = []

    for title_node in document.xpath("//papertitle"):
        row = title_node.xpath("ancestor::tr[1]")[0]
        cells = row.xpath("./td")
        content_cell = cells[-1]
        title = clean_text(title_node.text_content())
        stable_id = row.get("id") or ID_BY_TITLE[title]
        stable_id = ID_NORMALIZATION.get(stable_id, stable_id)
        aliases = []
        if row.get("id") and row.get("id") != stable_id:
            aliases.append(row.get("id"))

        serialized = inner_html(content_cell)
        segments = re.split(r"<br\s*/?>", serialized, flags=re.I)
        if len(segments) < 4:
            raise ValueError(f"Unexpected publication markup for {stable_id}")

        venue_fragment = html.fragment_fromstring(f"<div>{segments[2]}</div>")
        venue_nodes = venue_fragment.xpath(".//em")
        venue = clean_text(venue_nodes[0].text_content()) if venue_nodes else ""
        venue_text = clean_text(venue_fragment.text_content())
        year_match = re.search(r"\b(20\d{2})\b", venue_text)
        if not year_match:
            raise ValueError(f"Missing year for {stable_id}")
        year = int(year_match.group(1))
        distinction = venue_text[year_match.end() :].strip(" ,")

        artifacts_fragment = html.fragment_fromstring(f"<div>{''.join(segments[3:])}</div>")
        artifacts = [
            {"label": clean_text(link.text_content()).lower(), "url": link.get("href")}
            for link in artifacts_fragment.xpath(".//a[not(ancestor::p)]")
            if link.get("href") and clean_text(link.text_content())
        ]
        if stable_id == "formal-mathematical-reasoning":
            distinction = "; ".join(
                part for part in (distinction, "Separate version accepted to Communications of the ACM") if part
            )

        summaries = [node for node in content_cell.xpath("./p") if clean_text(node.text_content())]
        summary_html = inline_html(summaries[-1]) if summaries else ""

        media_nodes = cells[0].xpath(".//img | .//source") if len(cells) > 1 else []
        media_sources = [node.get("src") for node in media_nodes if node.get("src")]
        media: list[dict[str, str]] = []
        if media_sources:
            if media_sources[-1].lower().endswith(".mp4"):
                media.append({"kind": "video", "src": media_sources[-1], "alt": f"Video preview for {title}"})
            else:
                item = {"kind": "image", "src": media_sources[-1], "alt": f"Project image for {title}"}
                if len(media_sources) > 1:
                    item["hover_src"] = media_sources[0]
                media.append(item)

        title_parent = title_node.getparent()
        title_url = title_parent.get("href") if title_parent is not None and title_parent.tag == "a" else ""
        tags = [name for name, ids in PROGRAMS.items() if stable_id in ids]
        if not tags:
            tags = ["earlier-research"]

        record: dict[str, object] = {
            "id": stable_id,
            "aliases": aliases,
            "year": year,
            "title": title,
            "title_url": title_url,
            "authors": parse_authors(segments[1]),
            "venue": venue,
            "distinctions": [distinction] if distinction else [],
            "summary_html": summary_html,
            "media": media,
            "artifacts": artifacts,
            "programs": tags,
            "featured": stable_id in FEATURED,
        }
        if stable_id in FEATURED:
            record["featured_detail"] = FEATURED[stable_id]
        publications.append(record)

    return publications


def parse_new_preview(path: Path, existing: set[str]) -> list[dict[str, object]]:
    document = html.fromstring(path.read_text())
    publications: list[dict[str, object]] = []
    for item in document.xpath("//li[contains(concat(' ', normalize-space(@class), ' '), ' pub ')]"):
        stable_id = item.get("id")
        stable_id = ID_NORMALIZATION.get(stable_id, stable_id)
        if not stable_id or stable_id in existing:
            continue
        title_node = item.xpath("./h4")[0]
        title_link = title_node.xpath(".//a")
        authors_text = clean_text(item.xpath("./p[contains(@class,'authors')]")[0].text_content()).rstrip(".")
        authors = []
        for name in [part.strip() for part in authors_text.split(",") if part.strip()]:
            note = ""
            if name.endswith("*"):
                name, note = name[:-1], "*"
            author: dict[str, object] = {"name": name}
            if name == "Kaiyu Yang":
                author["self"] = True
            if note:
                author["note"] = note
            authors.append(author)
        meta = clean_text(item.xpath("./p[contains(@class,'meta')]")[0].text_content())
        year_match = re.search(r"\b(20\d{2})\b", meta)
        if not year_match:
            raise ValueError(f"Missing year for {stable_id}")
        year = int(year_match.group(1))
        venue = clean_text(meta[: year_match.start()].strip(" ·"))
        tags = [name for name, ids in PROGRAMS.items() if stable_id in ids] or ["earlier-research"]
        record: dict[str, object] = {
            "id": stable_id,
            "aliases": [],
            "year": year,
            "title": clean_text(title_node.text_content()),
            "title_url": title_link[0].get("href") if title_link else "",
            "authors": authors,
            "venue": venue,
            "distinctions": [],
            "summary_html": "",
            "media": [],
            "artifacts": ([{"label": "paper", "url": title_link[0].get("href")}] if title_link else []),
            "programs": tags,
            "featured": stable_id in FEATURED,
        }
        if stable_id in FEATURED:
            record["featured_detail"] = FEATURED[stable_id]
        publications.append(record)
    return publications


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("production_index", type=Path)
    parser.add_argument("preview_archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    publications = parse_production(args.production_index)
    production_ids = {item["id"] for item in publications}
    if args.output.exists():
        previous = json.loads(args.output.read_text())
        publications.extend(item for item in previous if item["id"] not in production_ids)
    else:
        publications.extend(parse_new_preview(args.preview_archive, production_ids))
    publications.sort(key=lambda item: (-int(item["year"]), str(item["id"])))
    if len(publications) != 29:
        raise ValueError(f"Expected 29 publications, found {len(publications)}")
    if sum(bool(item["featured"]) for item in publications) != 6:
        raise ValueError("Expected exactly six featured publications")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(publications, indent=2, ensure_ascii=False) + "\n")
    production_document = html.fromstring(args.production_index.read_text())
    production_urls = sorted(
        {
            link.get("href").rstrip('"')
            for title_node in production_document.xpath("//papertitle")
            for link in title_node.xpath("ancestor::tr[1]//a[@href]")
            if link.get("href")
        }
    )
    url_manifest = args.output.with_name("production_publication_urls.json")
    url_manifest.write_text(json.dumps(production_urls, indent=2, ensure_ascii=False) + "\n")
    redirect_manifest = args.output.with_name("url_redirects.json")
    redirect_manifest.write_text(json.dumps(URL_REPLACEMENTS, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {len(publications)} publications to {args.output}")
    print(f"Wrote {len(production_urls)} production URLs to {url_manifest}")
    print(f"Wrote {len(URL_REPLACEMENTS)} repaired URLs to {redirect_manifest}")


if __name__ == "__main__":
    main()
