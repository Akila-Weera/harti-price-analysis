"""Reconstruct the historical HARTI market panel from English daily bulletins."""

import csv
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pdfplumber
import requests

MARKETS = (
    "Peliyagoda", "Kandy", "Dambulla", "Meegoda", "Norochchole",
    "Thambuththegama", "Keppetipola", "Nuwaraeliya", "Bandarawela", "Veyangoda",
)
COLUMNS = ("date", "variety", "market", "price_min", "price_max", "price_mid", "raw_value")
# The earlier backup and the final master differ by exactly these 11 labels.
EXCLUDED = {
    "- Karathak", "- Karathakol", "- Karathakolo", "- Karathakolom",
    "- Karathakolomb", "- Small", "- Medium",
    "22/1/2024", "23/1/2024", "24/1/2024", "26/1/2024",
}
PREFIX = "https://www.harti.gov.lk/assets/pdf/food_price/daily/eng/"


def bulletin_date(path):
    """The historical panel used only dates in DD-MM-YYYY filenames."""
    match = re.search(r"\d{2}-\d{2}-\d{4}", path.name)
    if not match:
        raise ValueError("unsupported filename date")
    return datetime.strptime(match[0], "%d-%m-%Y").date().isoformat()


def parse_price(raw):
    """Parse one complete positive quote or range. Reversed bounds stay auditable."""
    match = re.fullmatch(r"(\d+\.?\d*)(?:\s*[-–]\s*(\d+\.?\d*))?", raw.strip())
    if not match:
        return None, None, None
    low = float(match[1])
    high = float(match[2] or match[1])
    return low, high, round((low + high) / 2, 2)


def download(manifest, output, limit):
    """Fetch a bounded selection, one file per second. Existing files are skipped."""
    output.mkdir(parents=True, exist_ok=True)
    failures = 0
    for index, url in enumerate(manifest.read_text().splitlines()[:limit]):
        name = unquote(urlsplit(url).path.split("/")[-1])
        if not url.startswith(PREFIX) or "/" in name or "\\" in name or not name.endswith(".pdf"):
            raise ValueError(f"Unexpected HARTI URL: {url}")
        dest = output / name
        if dest.exists():
            continue
        if index:
            time.sleep(1)
        try:
            response = requests.get(url, timeout=30, allow_redirects=False)
            if response.status_code in (401, 403, 429):
                raise SystemExit(f"HARTI returned {response.status_code}. Stopping. "
                                 "Use local PDFs or run the offline sample instead.")
            response.raise_for_status()
            if not response.content.startswith(b"%PDF-"):
                raise ValueError("response is not a PDF")
            temp = dest.with_suffix(".part")
            temp.write_bytes(response.content)
            temp.replace(dest)
        except (requests.RequestException, ValueError) as error:
            print(f"{name}: {error}")
            failures += 1
    if failures:
        raise SystemExit(f"{failures} downloads failed. Re-run to retry missing files.")


def clean(cell):
    return str(cell or "").strip().replace("\n", " ")


def table_rows(table, day):
    header = next((i for i, row in enumerate(table)
                   if any("market" in clean(v).lower() for v in row)), None)
    if header is None:
        raise ValueError("no market header")
    names = [clean(cell) or f"Market_{i}" for i, cell in enumerate(table[header][1:], 1)]
    if len(set(names)) != len(names):
        raise ValueError("duplicate market header")
    yield ["Date", "Variety", *names]
    for row in table[header + 1:]:
        if row and clean(row[0]):
            yield [day, clean(row[0]), *[clean(row[i]) if i < len(row) else ""
                                        for i in range(1, len(names) + 1)]]


def extract(source, output):
    output.mkdir(parents=True, exist_ok=True)
    written = 0
    with (output / "extraction.log").open("w") as log:
        for path in sorted(source.rglob("*.pdf")):
            try:
                day = bulletin_date(path)
                dest = output / day[:4] / day[5:7] / (path.stem + ".csv")
                with pdfplumber.open(path) as pdf:
                    if len(pdf.pages) < 2:
                        raise ValueError("missing second page")
                    tables = pdf.pages[1].extract_tables()
                    if not tables:
                        raise ValueError("no page-two table")
                    rows = list(table_rows(tables[0], day))
                    if len(rows) < 2:
                        raise ValueError("empty table")
            except Exception as error:  # One damaged bulletin must not stop an archive run.
                print(path.name, error, sep="\t", file=log)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("w", newline="") as file:
                csv.writer(file).writerows(rows)
            written += 1
    print(f"{written} daily tables written. See {output / 'extraction.log'} for skips.")
    if not written:
        raise SystemExit("No tables extracted")


def panel_rows(path):
    day = bulletin_date(path)
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        markets = [m for m in MARKETS if m + " Market" in (reader.fieldnames or [])]
        for row in reader:
            label = (row.get("Variety") or "").strip()
            if label.lower() in ("", "variety", "nan") or label in EXCLUDED:
                continue
            for market in markets:
                raw = (row.get(market + " Market") or "").strip()
                yield (day, label, market, *parse_price(raw), raw)


def build(source, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in source.rglob("*.csv") if p.resolve() != output.resolve())
    total = 0
    temporary = output.with_suffix(".partial")
    with temporary.open("w", newline="") as file, output.with_suffix(".log").open("w") as log:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        for path in paths:
            try:
                rows = list(panel_rows(path))
            except ValueError as error:
                print(path.name, error, sep="\t", file=log)
                continue
            if not rows:
                print(path.name, "no matching rows", sep="\t", file=log)
            writer.writerows(rows)
            total += len(rows)
    if not total:
        raise SystemExit("No matching rows. Check the daily CSV directory and log.")
    temporary.replace(output)
    print(f"{total:,} rows from {len(paths):,} candidate tables. See {output.with_suffix('.log')}.")
