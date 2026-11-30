from automind.chat.dialog.phrases import t


def test_language_fallback_and_formatting():
    assert t("confirm_variants", "ru").startswith("Прежде")
    assert t("confirm_variants", "de") == t("confirm_variants", "en")
    assert "€0.42" in t("confirm_cost", "en", cars="A", depth="standard", eur="0.42", cap="")


def test_guess_language_from_the_users_words():
    from automind.chat.dialog.phrases import guess_language

    assert guess_language(["сравни RAV4 и CX-5"]) == "ru"
    assert guess_language(["¿qué coche es mejor?"]) == "es"
    assert guess_language(["compare the RAV4 and the CX-5"]) == "en"
