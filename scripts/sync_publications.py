#!/usr/bin/env python3
"""Sync `_publications/` from InspireHEP.

Usage:
  python3 scripts/sync_publications.py              # dry run: list papers missing from the site
  python3 scripts/sync_publications.py --write      # create the markdown files
  python3 scripts/sync_publications.py --self-check # run the renderer's assertions
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBS = ROOT / "_publications"
API = "https://inspirehep.net/api"
AUTHOR_ID = "1712090"
FIELDS = ",".join(
    [
        "titles.title",
        "abstracts.value",
        "authors.full_name",
        "arxiv_eprints.value",
        "preprint_date",
        "earliest_date",
    ]
)
UA = "qiuyucheng-site-publication-sync/2.0"


def get_json(url: str) -> dict:
    request = urllib.request.Request(
        url, headers={"Accept": "application/json", "User-Agent": UA}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def clean_id(value: str) -> str:
    value = re.sub(r"^arxiv:\s*", "", str(value).strip(), flags=re.IGNORECASE)
    return re.sub(r"v\d+$", "", value.strip(" '\""))


def local_ids() -> set[str]:
    ids = set()
    for path in PUBS.glob("*.md"):
        match = re.search(r"^arXiv:\s*(.+)$", path.read_text(encoding="utf-8"), re.MULTILINE)
        if match:
            ids.add(clean_id(match.group(1)))
    return ids


def bai_for(author_id: str) -> str:
    metadata = get_json(f"{API}/authors/{author_id}?fields=ids").get("metadata", {})
    for identifier in metadata.get("ids") or []:
        if identifier.get("schema") == "INSPIRE BAI" and identifier.get("value"):
            return str(identifier["value"]).strip()
    raise SystemExit(f"No INSPIRE BAI on author record {author_id}")


def display_name(full_name: str) -> str:
    """"Qiu, Yu-Cheng" -> "Yu-Cheng Qiu", the style already used in _publications/."""
    family, _, given = full_name.partition(",")
    return f"{given.strip()} {family.strip()}".strip() if given.strip() else full_name.strip()


def fetch(author_id: str, limit: int) -> list[dict]:
    query = urllib.parse.urlencode(
        {
            "q": f'author:"{bai_for(author_id)}"',
            "sort": "mostrecent",
            "size": str(limit),
            "fields": FIELDS,
        }
    )
    papers = []
    for hit in get_json(f"{API}/literature?{query}").get("hits", {}).get("hits", []):
        metadata = hit.get("metadata", {})
        eprints = metadata.get("arxiv_eprints") or []
        title = ((metadata.get("titles") or [{}])[0].get("title") or "").strip()
        arxiv_id = clean_id(eprints[0].get("value", "")) if eprints else ""
        if not arxiv_id or not title:
            continue
        papers.append(
            {
                "arxiv": arxiv_id,
                "title": title,
                "authors": ", ".join(
                    display_name(author["full_name"].strip())
                    for author in metadata.get("authors") or []
                    if author.get("full_name")
                ),
                "date": metadata.get("preprint_date")
                or metadata.get("earliest_date")
                or date.today().isoformat(),
                "abstract": ((metadata.get("abstracts") or [{}])[0].get("value") or "").strip(),
            }
        )
    return papers


def one_line(value: str) -> str:
    return " ".join(str(value).split())


def quoted(value: str) -> str:
    return '"' + one_line(value).replace("\\", "\\\\").replace('"', '\\"') + '"'


def render(paper: dict) -> str:
    """Front matter must start at column 0; any indentation makes Jekyll treat it as body text."""
    return (
        "---\n"
        f"title: {quoted(paper['title'])}\n"
        f"authors: {quoted(paper['authors'])}\n"
        f"arXiv: {quoted(paper['arxiv'])}\n"
        f"date: {paper['date']}\n"
        "---\n"
        f"{one_line(paper['abstract']) or 'Abstract unavailable.'}\n"
    )


def filename(number: int, title: str) -> str:
    stem = one_line(title).replace("&mdash;", "--")
    for old, new in (("/", "-"), (":", " -"), ("?", ""), ('"', ""), ("'", "")):
        stem = stem.replace(old, new)
    return f"{number:02d}_{one_line(stem)}.md"


def write(papers: list[dict]) -> list[Path]:
    numbers = [
        int(match.group(1))
        for path in PUBS.glob("*.md")
        if (match := re.match(r"^(\d+)_", path.name))
    ]
    number = max(numbers, default=0) + 1
    written = []
    for paper in sorted(papers, key=lambda paper: paper["date"]):
        path = PUBS / filename(number, paper["title"])
        path.write_text(render(paper), encoding="utf-8")
        written.append(path)
        number += 1
    return written


def self_check() -> int:
    messy = {
        "arxiv": "2601.00001v2",
        "title": "A\nmulti-line title",
        "authors": "A, B",
        "date": "2026-01-01",
        "abstract": "First line.\nSecond line.",
    }
    out = render(messy)
    assert out.startswith("---\n"), "front matter must start at column 0"
    assert out.count("\n---\n") == 1, "front matter must be closed"
    assert "\nmulti-line" not in out, "newlines must be folded, not left in the YAML"
    assert clean_id("arXiv: 2601.00001v2") == "2601.00001"
    assert display_name("Qiu, Yu-Cheng") == "Yu-Cheng Qiu"
    assert filename(24, "A/B: c?") == "24_A-B - c.md"
    print("self-check ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check InspireHEP for new publications and optionally write Jekyll markdown files."
    )
    parser.add_argument(
        "--author-id",
        default=AUTHOR_ID,
        help=f"InspireHEP author record ID (default: {AUTHOR_ID})",
    )
    parser.add_argument("--write", action="store_true", help="Create markdown files for missing publications.")
    parser.add_argument("--limit", type=int, default=250, help="Maximum InspireHEP records to fetch (default: 250).")
    parser.add_argument("--self-check", action="store_true", help="Run the renderer's assertions and exit.")
    args = parser.parse_args()

    if args.self_check:
        return self_check()

    if not PUBS.is_dir():
        print(f"Missing publications directory: {PUBS}")
        return 1

    known = local_ids()
    try:
        papers = fetch(args.author_id, args.limit)
    except urllib.error.URLError as exc:
        print(f"Failed to reach InspireHEP: {exc}")
        return 1

    missing = [paper for paper in papers if paper["arxiv"] not in known]
    if not missing:
        print("No new InspireHEP arXiv publications found.")
        return 0

    print(f"Found {len(missing)} new publication(s):")
    for paper in missing:
        print(f"- {paper['arxiv']} | {paper['title']}")

    if not args.write:
        print("\nDry run only. Re-run with --write to create markdown files.")
        return 0

    print("\nCreated files:")
    for path in write(missing):
        print(f"- {path.relative_to(ROOT)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
