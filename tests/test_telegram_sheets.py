import asyncio

from mes_copilot import telegram_bot
from mes_copilot.google_sheets import GoogleSheetsError


def test_bot_reports_successful_sheets_sync(tmp_path, monkeypatch):
    monkeypatch.setattr(telegram_bot, "CSV_PATH", tmp_path / "visits.csv")
    monkeypatch.setattr(
        telegram_bot, "append_to_configured_google_sheet", lambda _: True
    )

    response = asyncio.run(telegram_bot._record_text("élevage de 10 poulets"))

    assert "Synchronisé avec Google Sheets." in response
    assert (tmp_path / "visits.csv").exists()


def test_bot_reports_sync_failure_but_keeps_local_record(tmp_path, monkeypatch):
    csv_path = tmp_path / "visits.csv"
    monkeypatch.setattr(telegram_bot, "CSV_PATH", csv_path)

    def fail_sync(_):
        raise GoogleSheetsError("API indisponible")

    monkeypatch.setattr(telegram_bot, "append_to_configured_google_sheet", fail_sync)

    response = asyncio.run(telegram_bot._record_text("élevage de 10 poulets"))

    assert "CSV enregistré, mais échec Google Sheets" in response
    assert "API indisponible" in response
    assert csv_path.exists()
