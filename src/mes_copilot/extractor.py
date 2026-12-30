import re
import unicodedata

from .models import VisitRecord

_NUMBER = r"(?P<value>\d[\d .]*)"
_STOCK_RE = re.compile(
    rf"\b(?:élevage|effectif|cheptel|parc)\s+(?:de\s+)?{_NUMBER}\s*"
    r"(?:poulets?|volailles?|sujets|têtes|bovins?|caprins?|ovins?)?\b",
    re.IGNORECASE,
)
_MORTALITY_RE = re.compile(
    rf"\b(?:pertes?|mortalité|décès|perdu(?:e)?s?)\s+(?:de\s+)?{_NUMBER}\s*"
    r"(?:sujets?|poulets?|volailles?|têtes)?\b",
    re.IGNORECASE,
)
_CREDIT_RE = re.compile(
    rf"\b(?:besoin\s+(?:d['’]un?\s+|de\s+|en\s+)?|demande\s+(?:de\s+)?)"
    rf"(?:crédit|financement|fonds|prêt)\s+(?:de\s+)?{_NUMBER}\s*"
    r"(?:fcfa|f\s*cfa|francs?)?\b",
    re.IGNORECASE,
)
_NAME_RE = re.compile(
    r"\bchez\s+(?:(?:mme?|madame|monsieur|mademoiselle)\s+)?"
    r"(?P<name>[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ'-]+)",
    re.IGNORECASE,
)
_COMMUNE_RE = re.compile(
    r"\b(?:à|dans la commune de|commune de)\s+"
    r"(?P<commune>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ'-]*(?:[\s-]+[A-ZÀ-ÖØ-Þ][\wÀ-ÿ'-]*)*)",
)
_ACTIVITY_TERMS = (
    "élevage de poulets de chair",
    "élevage de poulets",
    "aviculture",
    "maraîchage",
    "élevage",
    "agriculture",
    "commerce",
)


def _integer(raw: str) -> int:
    return int(re.sub(r"[ .]", "", raw))


def _without_accents(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    ).casefold()


def extract_visit(text: str, mortality_threshold: float = 0.05) -> VisitRecord:
    """Extract the supported M&E fields from a French field note.

    This deterministic baseline favors transparent, reviewable extraction over
    sending beneficiary data to an external model.
    """
    if not text or not text.strip():
        raise ValueError("Le compte-rendu ne peut pas être vide.")
    if not 0 <= mortality_threshold <= 1:
        raise ValueError("Le seuil de mortalité doit être compris entre 0 et 1.")

    stock_match = _STOCK_RE.search(text)
    mortality_match = _MORTALITY_RE.search(text)
    credit_match = _CREDIT_RE.search(text)
    name_match = _NAME_RE.search(text)
    commune_match = _COMMUNE_RE.search(text)
    normalized_text = _without_accents(text)
    normalized_text = re.sub(
        r"\belevage de \d[\d .]* (?=poulets? de chair\b)",
        "elevage de ",
        normalized_text,
    )
    activity = next(
        (term for term in _ACTIVITY_TERMS if _without_accents(term) in normalized_text),
        None,
    )

    stock = _integer(stock_match.group("value")) if stock_match else None
    mortality = _integer(mortality_match.group("value")) if mortality_match else None
    rate = mortality / stock if stock and mortality is not None else None
    alert = None
    if rate is not None and rate >= mortality_threshold:
        alert = (
            f"Alerte mortalité : {rate:.1%} (seuil {mortality_threshold:.1%})."
        )

    return VisitRecord(
        client_name=name_match.group("name") if name_match else None,
        commune=commune_match.group("commune").strip(" .,!?:;") if commune_match else None,
        activity=activity,
        livestock_count=stock,
        mortality_count=mortality,
        financing_need_fcfa=_integer(credit_match.group("value")) if credit_match else None,
        mortality_rate=rate,
        alert=alert,
        original_text=text.strip(),
    )
