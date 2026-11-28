"""Verify every DOI in the final manuscript against publisher-deposited Crossref metadata.

The input list is generated from the actual R2 manuscript during package assembly.
It is not a manually maintained list from an earlier revision.
"""

from __future__ import annotations

import csv
import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


REPO = Path(__file__).resolve().parents[2]
INPUT = REPO / "data" / "references" / "final_manuscript_doi_references.csv"
OUTPUT = REPO / "outputs" / "results" / "12_doi_verification.csv"
USER_AGENT = "AmroussEtAl-R2-reference-audit/2.0 (mailto:yassine.amrouss@usms.ma)"


def normalized(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return "".join(character for character in value if character.isalnum() and not unicodedata.combining(character))


def crossref(doi: str) -> dict:
    request = Request(
        "https://api.crossref.org/works/" + quote(doi, safe=""),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                return json.load(response)["message"]
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except URLError:
            if attempt == 2:
                raise
        time.sleep(1.0 + attempt)
    raise AssertionError("Crossref retry loop exited unexpectedly")


def published_years(metadata: dict) -> list[int]:
    years = set()
    for key in ("published", "published-online", "published-print", "issued"):
        date_parts = metadata.get(key, {}).get("date-parts", [])
        if date_parts and date_parts[0]:
            years.add(int(date_parts[0][0]))
    return sorted(years)


def verify(reference: str, doi_url: str) -> dict:
    doi = doi_url.split("doi.org/", 1)[-1]
    first_author = reference.split(",", 1)[0]
    year_match = re.search(r"\((\d{4})(?:[ab])?\)", reference)
    if not year_match:
        raise ValueError(f"No author-year citation found: {reference[:100]}")
    citation_year = int(year_match.group(1))
    row = {
        "first_author": first_author,
        "citation_year": citation_year,
        "doi": doi,
        "resolved": False,
        "crossref_first_author": "",
        "crossref_years": "",
        "issue": "",
        "title_matches": False,
        "author_matches": False,
        "year_consistent": False,
        "year_note": "",
        "crossref_title": "",
        "error": "",
    }
    try:
        metadata = crossref(doi)
        title = (metadata.get("title") or [""])[0]
        authors = metadata.get("author") or []
        crossref_author = authors[0].get("family", "") if authors else ""
        years = published_years(metadata)
        issue = str(metadata.get("issue", ""))
        volume = str(metadata.get("volume", ""))
        row.update(
            resolved=True,
            crossref_first_author=crossref_author,
            crossref_years="/".join(map(str, years)),
            issue=issue,
            title_matches=bool(title and normalized(title) in normalized(reference)),
            author_matches=bool(crossref_author and normalized(first_author) == normalized(crossref_author)),
            crossref_title=title,
        )
        if citation_year in years:
            row["year_consistent"] = True
            row["year_note"] = "Crossref publication year"
        elif years and citation_year == max(years) + 1 and str(citation_year) in issue:
            row["year_consistent"] = True
            row["year_note"] = "Issue year; published online in previous year"
        elif years and citation_year == max(years) + 1 and volume and issue:
            row["year_consistent"] = True
            row["year_note"] = f"Issue year (vol. {volume}({issue})); published online in previous year"
        else:
            row["year_note"] = "Check publication and issue dates"
        if not crossref_author:
            row["author_matches"] = "metadata unavailable"
    except Exception as error:
        row["error"] = f"{type(error).__name__}: {error}"
    return row


def main() -> None:
    with INPUT.open(encoding="utf-8-sig", newline="") as handle:
        references = list(csv.DictReader(handle))
    rows = [verify(item["Reference"], item["DOI"]) for item in references]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    problems = [row for row in rows if not row["resolved"] or not row["title_matches"]
                or row["author_matches"] is False or not row["year_consistent"]]
    print(f"DOIs checked: {len(rows)}; resolved: {sum(row['resolved'] for row in rows)}; "
          f"metadata problems: {len(problems)}")
    for row in problems:
        print(row["first_author"], row["doi"], row["error"] or row["year_note"])
    print(OUTPUT)
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
