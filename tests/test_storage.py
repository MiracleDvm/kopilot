import csv

from mes_copilot.extractor import extract_visit
from mes_copilot.storage import append_record


def test_appends_records_with_a_single_header(tmp_path):
    path = tmp_path / "nested" / "visits.csv"
    record = extract_visit("élevage de 20 poulets")

    append_record(path, record)
    append_record(path, record)

    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 2
    assert rows[0]["livestock_count"] == "20"
