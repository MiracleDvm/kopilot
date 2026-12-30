import argparse
import json
import sys

from .extractor import extract_visit
from .google_sheets import GoogleSheetsError, append_to_configured_google_sheet
from .storage import append_record


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extraire des indicateurs M&E d'un compte-rendu de visite."
    )
    parser.add_argument("text", help="Compte-rendu dicté ou écrit, entre guillemets.")
    parser.add_argument("--csv", default="data/visits.csv", help="Fichier CSV de sortie.")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.05,
        help="Seuil d'alerte mortalité en fraction (défaut : 0.05 = 5%%).",
    )
    args = parser.parse_args()

    try:
        record = extract_visit(args.text, mortality_threshold=args.threshold)
    except ValueError as error:
        parser.error(str(error))
    append_record(args.csv, record)
    print(json.dumps(record.to_dict(), ensure_ascii=False, indent=2))
    try:
        if append_to_configured_google_sheet(record):
            print("Visite synchronisée avec Google Sheets.")
    except GoogleSheetsError as error:
        print(f"CSV enregistré, mais échec de synchronisation Google Sheets : {error}", file=sys.stderr)
        raise SystemExit(1) from error
    if record.alert:
        print(record.alert, file=sys.stderr)


if __name__ == "__main__":
    main()
