import re
from dataclasses import dataclass


@dataclass(frozen=True)
class AnonymizedText:
    text: str
    replacements: dict[str, str]

    def restore(self, text: str) -> str:
        for token, original in self.replacements.items():
            text = text.replace(token, original)
        return text


_PHONE_RE = re.compile(r"(?<!\w)(?:\+?229[\s.-]?)?(?:\d[\s.-]?){8,10}(?!\w)")
_NAME_PATTERNS = (
    re.compile(
        r"\b(?P<title>Mme|Mlle|M\.|Monsieur|Madame)\s+"
        r"(?P<name>[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ'-]+)",
        re.IGNORECASE,
    ),
)


def anonymize_text(text: str) -> AnonymizedText:
    """Mask common phone and honorific-plus-name patterns before external use."""
    replacements: dict[str, str] = {}

    def replace_match(match: re.Match[str], label: str) -> str:
        token = f"[{label}_{len(replacements) + 1}]"
        replacements[token] = match.group(0)
        return token

    text = _PHONE_RE.sub(lambda match: replace_match(match, "TELEPHONE"), text)
    for pattern in _NAME_PATTERNS:
        text = pattern.sub(lambda match: replace_match(match, "NOM"), text)
    return AnonymizedText(text=text, replacements=replacements)
