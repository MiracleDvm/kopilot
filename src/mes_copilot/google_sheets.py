import os
from urllib.parse import quote

from .models import VisitRecord
from .storage import FIELDNAMES

_SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"
_SHEETS_API = "https://sheets.googleapis.com/v4/spreadsheets"


class GoogleSheetsError(RuntimeError):
    """A configuration or API error while syncing a visit to Google Sheets."""


def _create_authorized_session(credentials_file: str):
    try:
        from google.auth.exceptions import GoogleAuthError
        from google.auth.transport.requests import AuthorizedSession
        from google.oauth2.service_account import Credentials
    except ImportError as error:
        raise GoogleSheetsError(
            'La synchronisation Google Sheets nécessite l’installation de l’option [sheets].'
        ) from error

    try:
        credentials = Credentials.from_service_account_file(
            credentials_file, scopes=[_SHEETS_SCOPE]
        )
    except (OSError, ValueError, GoogleAuthError) as error:
        raise GoogleSheetsError(
            f"Impossible de charger les identifiants Google : {error}"
        ) from error
    return AuthorizedSession(credentials)


def _request(session, method: str, url: str, **kwargs):
    try:
        from google.auth.exceptions import GoogleAuthError
        from requests.exceptions import RequestException
    except ImportError as error:
        raise GoogleSheetsError(
            'La synchronisation Google Sheets nécessite l’installation de l’option [sheets].'
        ) from error
    try:
        response = getattr(session, method)(url, timeout=30, **kwargs)
    except (GoogleAuthError, RequestException) as error:
        raise GoogleSheetsError(f"Erreur de connexion à Google Sheets : {error}") from error
    if not response.ok:
        details = response.text[:500]
        raise GoogleSheetsError(
            f"Google Sheets a répondu HTTP {response.status_code} : {details}"
        )
    return response


def append_record_to_google_sheet(
    record: VisitRecord,
    spreadsheet_id: str,
    credentials_file: str,
    sheet_name: str = "Visites",
) -> None:
    """Ensure the expected header exists, then append one visit row."""
    if not spreadsheet_id.strip():
        raise ValueError("L'identifiant du tableur Google ne peut pas être vide.")
    if not sheet_name.strip():
        raise ValueError("Le nom de l'onglet Google Sheets ne peut pas être vide.")

    session = _create_authorized_session(credentials_file)
    spreadsheet_path = f"{_SHEETS_API}/{quote(spreadsheet_id, safe='')}/values"
    quoted_sheet = "'" + sheet_name.replace("'", "''") + "'"
    header_range = quote(f"{quoted_sheet}!A1:I1", safe="!:$")
    data_range = quote(f"{quoted_sheet}!A:I", safe="!:$")

    header_response = _request(
        session, "get", f"{spreadsheet_path}/{header_range}"
    ).json()
    existing_header = header_response.get("values", [])
    if existing_header:
        actual = [str(value) for value in existing_header[0]]
        if actual != FIELDNAMES:
            raise GoogleSheetsError(
                f"L'en-tête de l'onglet « {sheet_name} » ne correspond pas au schéma "
                f"attendu. Attendu : {', '.join(FIELDNAMES)}."
            )
    else:
        _request(
            session,
            "put",
            f"{spreadsheet_path}/{header_range}",
            params={"valueInputOption": "RAW"},
            json={"majorDimension": "ROWS", "values": [FIELDNAMES]},
        )

    values = record.to_dict()
    row = ["" if values[field] is None else values[field] for field in FIELDNAMES]
    _request(
        session,
        "post",
        f"{spreadsheet_path}/{data_range}:append",
        params={"valueInputOption": "RAW", "insertDataOption": "INSERT_ROWS"},
        json={"majorDimension": "ROWS", "values": [row]},
    )


def append_to_configured_google_sheet(record: VisitRecord) -> bool:
    """Append when configured; return False when Sheets sync is not enabled."""
    spreadsheet_id = os.getenv("MES_GOOGLE_SPREADSHEET_ID")
    credentials_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not spreadsheet_id and not credentials_file:
        return False
    if not spreadsheet_id or not credentials_file:
        raise GoogleSheetsError(
            "Configurez ensemble MES_GOOGLE_SPREADSHEET_ID et "
            "GOOGLE_APPLICATION_CREDENTIALS pour activer Google Sheets."
        )

    append_record_to_google_sheet(
        record,
        spreadsheet_id,
        credentials_file,
        os.getenv("MES_GOOGLE_SHEET_NAME", "Visites"),
    )
    return True
