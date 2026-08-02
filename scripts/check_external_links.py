#!/usr/bin/env python3
"""Check every external href rendered by the static site."""

from __future__ import annotations

import concurrent.futures
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 8
REACHABLE_HTTP_ERRORS = {401, 403, 405, 406, 409, 418, 429, 999}


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: set[str] = set()

    def handle_starttag(self, tag, attrs) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href", "")
        if href.startswith(("http://", "https://")):
            self.links.add(href)


def request(url: str, method: str) -> tuple[str, int | str]:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; KaiyuYangSiteLinkCheck/1.0)"}
    if method == "GET":
        headers["Range"] = "bytes=0-0"
    req = urllib.request.Request(url, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            return "ok", int(response.status)
    except urllib.error.HTTPError as error:
        if error.code in REACHABLE_HTTP_ERRORS:
            return "reachable", error.code
        if method == "HEAD" and error.code in {400, 404, 501}:
            return request(url, "GET")
        return "broken", error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return "network", str(getattr(error, "reason", error))


def check(url: str) -> tuple[str, str, int | str]:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return url, "invalid", "invalid URL"
    status, detail = request(url, "HEAD")
    return url, status, detail


def main() -> None:
    parser = LinkParser()
    for path in (ROOT / "index.html", ROOT / "archive.html"):
        parser.feed(path.read_text())
    links = sorted(parser.links)
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        results = list(pool.map(check, links))

    broken = [item for item in results if item[1] in {"broken", "invalid"}]
    transient = [item for item in results if item[1] == "network"]
    print(f"External links checked: {len(results)}")
    print(f"Reachable: {len(results) - len(broken) - len(transient)}")
    if transient:
        print(f"Transient/unverifiable: {len(transient)}")
        for url, _, detail in transient:
            print(f"? {url} ({detail})")
    if broken:
        print(f"Broken: {len(broken)}")
        for url, _, detail in broken:
            print(f"! {url} ({detail})")
        sys.exit(1)


if __name__ == "__main__":
    main()
