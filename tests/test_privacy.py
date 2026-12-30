from mes_copilot.privacy import anonymize_text


def test_masks_name_and_benin_phone_and_can_restore():
    original = "Visite chez Mme Koffi, téléphone +229 97 12 34 56"

    anonymized = anonymize_text(original)

    assert "Koffi" not in anonymized.text
    assert "97 12 34 56" not in anonymized.text
    assert anonymized.restore(anonymized.text) == original
