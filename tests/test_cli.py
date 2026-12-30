import csv
import json

from mes_copilot.cli import main


def test_cli_prints_json_and_saves_csv(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / "visits.csv"
    monkeypatch.setattr(
        "sys.argv",
        [
            "mes-copilot",
            "Visite chez Mme Koffi à Abomey-Calavi, élevage de 500 poulets, "
            "perte de 30 sujets",
            "--csv",
            str(csv_path),
        ],
    )

    main()

    output = capsys.readouterr()
    result = json.loads(output.out)
    with csv_path.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    assert result["mortality_rate"] == 0.06
    assert "Alerte mortalité" in output.err
    assert rows[0]["commune"] == "Abomey-Calavi"
