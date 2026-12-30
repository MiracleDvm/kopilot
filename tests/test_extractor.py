import pytest

from mes_copilot.extractor import extract_visit


EXAMPLE = (
    "Visite chez Mme Koffi à Abomey-Calavi, élevage de 500 poulets de chair, "
    "perte de 10 sujets cette semaine, besoin d'un crédit de 300 000 FCFA pour l'aliment"
)


def test_extracts_example_and_does_not_raise_alert_below_threshold():
    record = extract_visit(EXAMPLE)

    assert record.client_name == "Koffi"
    assert record.commune == "Abomey-Calavi"
    assert record.activity == "élevage de poulets de chair"
    assert record.livestock_count == 500
    assert record.mortality_count == 10
    assert record.financing_need_fcfa == 300000
    assert record.mortality_rate == pytest.approx(0.02)
    assert record.alert is None


def test_alerts_at_threshold_and_handles_zero_stock():
    alert = extract_visit(
        "élevage de 100 poulets, perte de 5 sujets", mortality_threshold=0.05
    )
    no_rate = extract_visit("élevage de 0 poulets, perte de 5 sujets")

    assert alert.alert == "Alerte mortalité : 5.0% (seuil 5.0%)."
    assert no_rate.mortality_rate is None
    assert no_rate.alert is None


@pytest.mark.parametrize("text", ["", "   "])
def test_rejects_empty_notes(text):
    with pytest.raises(ValueError, match="vide"):
        extract_visit(text)


def test_rejects_invalid_threshold():
    with pytest.raises(ValueError, match="compris entre 0 et 1"):
        extract_visit("visite", mortality_threshold=1.1)
