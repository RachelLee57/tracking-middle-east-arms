"""Read SIPRI single and combined exports and check their rounded totals."""
import csv
import hashlib
import io
import json
import re
from tempfile import TemporaryDirectory

import pandas as pd

FIELDS = ["recipient", "supplier", "year", "tiv_millions", "status", "source_file"]
CHECKS = ["source_file", "recipient", "scope", "label", "observations",
          "calculated", "reported", "difference", "result"]


def number(cell, location):
    cell = cell.strip()
    if cell == "":
        return None
    if not re.fullmatch(r"[0-9]+", cell):
        raise ValueError(f"{location}: expected whole TIV millions, got {cell!r}")
    return int(cell)


def sections(path, years):
    raw = path.read_bytes()
    lines = raw.decode("utf-8-sig").splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.strip() == "Volume of transfers of major arms"]
    if not starts or starts[0] != 0:
        starts.insert(0, 0)
    for index, start in enumerate(starts, 1):
        end = starts[index] if index < len(starts) else len(lines)
        try:
            yield parse_section(path, years, lines[start:end], index, hashlib.sha256(raw).hexdigest())
        except ValueError as error:
            raise ValueError(f"{path.name}, section {index}: {error}") from error


def parse_section(path, years, lines, index, digest):
    start = next((i for i, line in enumerate(lines)
                  if line.startswith(("Supplier,", '"Supplier",'))), None)
    if start is None or "millions of SIPRI trend-indicator values" not in "".join(lines[:start]):
        raise ValueError("Expected SIPRI TIV notes and a Supplier header")
    try:
        header, *rows = [r for r in csv.reader(io.StringIO("".join(lines[start:])),
                                              strict=True) if r]
    except csv.Error as error:
        raise ValueError(str(error)) from error
    period = f"{years[0]}-{years[-1]}"
    expected = ["Supplier", *map(str, years), period, "Percentage",
                "Sum total years", "Percentage of total"]
    if header != expected:
        raise ValueError(f"Unexpected columns or year range. Expected {period} annual supplier export")
    info = dict(source_file=path.name, section=index, sha256=digest,
                preamble="".join(lines[:start]), columns=header)
    if not rows:
        return [], [], dict(info, recipient=None, disposition="empty")
    if len(rows) < 2 or any(len(r) != len(header) for r in rows):
        raise ValueError("Missing rows or incorrect column count")
    prefix = "Total exports to "
    if [i for i, r in enumerate(rows) if r[0].startswith(prefix)] != [len(rows)-1]:
        raise ValueError("Expected one final recipient total")
    recipient = rows[-1][0][len(prefix):].strip()
    if not recipient:
        raise ValueError("Missing recipient")
    records, checks, matrix, supplier_totals = [], [], [], []

    def check(scope, label, values, reported):
        known = [v for v in values if v is not None]
        if bool(known) != (reported is not None):
            raise ValueError(f"{scope} {label}: total and observation coverage disagree")
        calculated = sum(known) if known else None
        diff = calculated - reported if known else None
        # Each displayed integer and the independently rounded total can
        # differ from the underlying value by up to half a unit.
        if known and (abs(diff) > (len(known)+1)/2 or
                      diff > (sum(v > 0 for v in known)+1)/2):
            raise ValueError(f"{scope} {label}: calculated {calculated}, reported {reported}")
        result = "missing" if not known else ("rounding_possible" if diff else "exact")
        checks.append([path.name, recipient, scope, label, len(known),
                       calculated, reported, diff, result])

    for i, row in enumerate(rows):
        name = row[0].strip()
        if not name:
            raise ValueError("Empty supplier")
        annual = [number(cell, f"{name} {year}") for year, cell in zip(years, row[1:-4])]
        total = number(row[-4], name)
        if total is None or total != number(row[-2], name):
            raise ValueError(f"{name}: missing or inconsistent period totals")
        if i == len(rows)-1:
            for year, column, reported in zip(years, zip(*matrix), annual):
                check("year", year, column, reported)
            check("period", "annual totals", annual, total)
            check("period", "supplier totals", supplier_totals, total)
            check("period", "bilateral cells", [v for line in matrix for v in line], total)
            break
        check("supplier", name, annual, total)
        matrix.append(annual)
        supplier_totals.append(total)
        for year, value in zip(years, annual):
            status = "missing" if value is None else ("zero" if value == 0 else "positive")
            records.append([recipient, name, year, value, status, path.name])

    info.update(recipient=recipient, summaries=[[r[0], *r[-4:]] for r in rows])
    return records, checks, info


def reconcile(blocks):
    """Only collapse complete, matching tables. Never combine conflicting releases."""
    records, checks, metadata, seen = [], [], [], {}
    for data, audit, info in blocks:
        metadata.append(info)
        if not data:
            continue
        name = info["recipient"]
        location = f'{info["source_file"]} section {info["section"]}'
        cells = {(row[1], row[2]): row[3] for row in data}
        if len(cells) != len(data):
            raise ValueError(f"Duplicate supplier within {location}")
        totals = {(r[2], r[3]): r[6] for r in audit}
        if name in seen:
            old, reported, origin = seen[name]
            if old != cells or reported != totals:
                key = next((k for k in old.keys() | cells.keys()
                            if old.get(k, "absent") != cells.get(k, "absent")), "reported totals")
                raise ValueError(f"Conflict for {name} at {key}: {origin} vs {location}. Keep one release.")
            info.update(disposition="duplicate", duplicate_of=origin)
            continue
        seen[name] = cells, totals, location
        info["disposition"] = "included"
        records.extend(data)
        checks.extend(audit)
    return records, checks, metadata


def clean(root, config):
    source = (root / config["raw"]).resolve()
    output = (root / config["processed"]).resolve()
    if source == output or source in output.parents or output in source.parents:
        raise ValueError("Use separate raw and processed directories")
    years = range(config["start_year"], config["end_year"]+1)
    if not years:
        raise ValueError("Invalid year range")
    files = [p for p in sorted(source.iterdir()) if p.is_file() and p.suffix.lower() == ".csv"]
    records, checks, metadata = reconcile(block for p in files for block in sections(p, years))
    for item in metadata:
        if item["disposition"] != "included":
            print(item["disposition"], item["recipient"], "section", item["section"], item["source_file"])
    if files and not records:
        raise ValueError("No populated SIPRI sections found")
    frame = pd.DataFrame(records, columns=FIELDS).astype({"tiv_millions": "Int64"})
    duplicates = frame.duplicated(FIELDS[:3], keep=False)
    if duplicates.any():
        raise ValueError(f"Duplicate bilateral observations: {frame[duplicates].iloc[0].to_dict()}")
    audit = pd.DataFrame(checks, columns=CHECKS).astype(
        {key: "Int64" for key in CHECKS[5:8]})
    output.mkdir(parents=True, exist_ok=True)
    # Replace only generated files after validation and serialization.
    with TemporaryDirectory(dir=output) as folder:
        staging = output / folder
        # One row per source section, including skipped sections.
        with (staging / "dataset_index.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["recipient", "disposition", "section", "years", "source_file", "duplicate_of"])
            for info in metadata:
                writer.writerow([info["recipient"] or "Unidentified", info["disposition"],
                                 info["section"], info["columns"][-4], info["source_file"],
                                 info.get("duplicate_of", "")])
        frame.to_csv(staging / "transfers.csv", index=False)
        audit.to_csv(staging / "validation.csv", index=False)
        (staging / "sources.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False),
                                              encoding="utf-8")
        for file in staging.iterdir():
            file.replace(output / file.name)
    print(f"{len(files)} files, {len(metadata)} sections, {len(frame)} rows", frame.status.value_counts().to_dict())
    print("Checks", audit.result.value_counts().to_dict())
    return frame
