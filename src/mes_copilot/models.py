from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class VisitRecord:
    client_name: str | None = None
    commune: str | None = None
    activity: str | None = None
    livestock_count: int | None = None
    mortality_count: int | None = None
    financing_need_fcfa: int | None = None
    mortality_rate: float | None = None
    alert: str | None = None
    original_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
