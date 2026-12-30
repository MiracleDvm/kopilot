import csv
from pathlib import Path

from .models import VisitRecord

FIELDNAMES = [
    "client_name",
    "commune",
    "activity",
    "livestock_count",
    "mortality_count",
    "financing_need_fcfa",
    "mortality_rate",
    "alert",
    "original_text",
]


def append_record(path: str | Path, record: VisitRecord) -> None:
    """Append one visit to a local CSV, creating its parent directory as needed."""
    csv_path = Path(path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not csv_path.exists() or csv_path.stat().st_size == 0
    with csv_path.open("a", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDNAMES)
        if write_header:
            writer.writeheader()
        writer.writerow(record.to_dict())
