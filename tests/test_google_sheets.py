import pytest

from mes_copilot import google_sheets
from mes_copilot.extractor import extract_visit
from mes_copilot.google_sheets import (
    GoogleSheetsError,
    append_record_to_google_sheet,
    append_to_configured_google_sheet,
)
from mes_copilot.storage import FIELDNAMES


class FakeResponse:
    def __init__(self, payload=None, ok=True, status_code=200):
        self.payload = payload or {}
        self.ok = ok
        self.status_code = status_code
        self.text = "simulated API response"

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(("get", url, kwargs))
        return next(self.responses)

    def put(self, url, **kwargs):
        self.calls.append(("put", url, kwargs))
        return next(self.responses)

    def post(self, url, **kwargs):
        self.calls.append(("post", url, kwargs))
        return next(self.responses)


def test_initializes_header_and_appends_visit(monkeypatch):
    session = FakeSession([FakeResponse(), FakeResponse(), FakeResponse()])
    monkeypatch.setattr(google_sheets, "_create_authorized_session", lambda _: session)
    record = extract_visit("élevage de 100 poulets, perte de 5 sujets")

    append_record_to_google_sheet(record, "spreadsheet-id", "credentials.json")

    assert [call[0] for call in session.calls] == ["get", "put", "post"]
    assert session.calls[1][2]["json"]["values"] == [FIELDNAMES]
    appended_row = session.calls[2][2]["json"]["values"][0]
    assert appended_row[3:7] == [100, 5, "", 0.05]
    assert session.calls[2][1].endswith("%27Visites%27!A:I:append")


def test_rejects_sheet_with_incompatible_header(monkeypatch):
    session = FakeSession([FakeResponse({"values": [["wrong header"]]})])
    monkeypatch.setattr(google_sheets, "_create_authorized_session", lambda _: session)

    with pytest.raises(GoogleSheetsError, match="ne correspond pas"):
        append_record_to_google_sheet(
            extract_visit("visite"), "spreadsheet-id", "credentials.json"
        )
    assert len(session.calls) == 1


def test_reports_api_failure(monkeypatch):
    session = FakeSession([FakeResponse(ok=False, status_code=403)])
    monkeypatch.setattr(google_sheets, "_create_authorized_session", lambda _: session)

    with pytest.raises(GoogleSheetsError, match="HTTP 403"):
        append_record_to_google_sheet(
            extract_visit("visite"), "spreadsheet-id", "credentials.json"
        )


def test_sheets_sync_is_disabled_without_configuration(monkeypatch):
    monkeypatch.delenv("MES_GOOGLE_SPREADSHEET_ID", raising=False)
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)

    assert append_to_configured_google_sheet(extract_visit("visite")) is False


def test_requires_both_configuration_values(monkeypatch):
    monkeypatch.setenv("MES_GOOGLE_SPREADSHEET_ID", "spreadsheet-id")
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)

    with pytest.raises(GoogleSheetsError, match="Configurez ensemble"):
        append_to_configured_google_sheet(extract_visit("visite"))
