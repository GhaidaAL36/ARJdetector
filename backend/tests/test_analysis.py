from unittest.mock import patch, MagicMock
from app.engine.analysis import get_pos_and_pattern_in_context
from app.text.preprocessor import preprocess

""" pos, pattern, lex check tests """


def make_fake_disambiguated_word(word, pos, pattern, lex):
    fake_entry = MagicMock()
    fake_entry.analyses = [
        MagicMock(analysis={"pos": pos, "pattern": pattern, "lex": lex})
    ]
    return fake_entry


def test_extracts_pos_pattern_lex_for_single_word():
    tokens = [(0, "مصنع")]
    fake_result = [make_fake_disambiguated_word("مصنع", "noun", "مَ1ْ2َ3ٍ", "مَصْنَع")]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = fake_result
        results = get_pos_and_pattern_in_context(tokens)

    assert results == [
        {
            "pos": "noun",
            "pattern": "م123",
            "raw_pattern": "مَ1ْ2َ3ٍ",
            "lex": "مصنع",
            #: v6.3 reads `num` on the genitive after an أفعل head. The fake
            #: analysis carries no `num` key, and "" is the right answer for
            #: that — it is not "s", so a deny-list genitive test flags rather
            #: than silencing, which is the safe direction.
            "num": "",
            "prc0": "",
            "prc1": "",
            "prc2": "",
        }
    ]


def test_dediacritizes_pattern_and_lex():
    tokens = [(0, "مستمر")]
    fake_result = [
        make_fake_disambiguated_word("مستمر", "adj", "مُسْتَمِر", "مُسْتَمِر")
    ]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = fake_result
        results = get_pos_and_pattern_in_context(tokens)

    assert results[0]["pattern"] == "مستمر"
    assert results[0]["lex"] == "مستمر"


def test_preserves_order_across_multiple_words():
    tokens = [(0, "الجو"), (1, "جميل"), (2, "بشكل"), (3, "رائع")]
    fake_result = [
        make_fake_disambiguated_word("الجو", "noun", "ال123", "جو"),
        make_fake_disambiguated_word("جميل", "adj", "12ي3", "جميل"),
        make_fake_disambiguated_word("بشكل", "noun", "1234", "شكل"),
        make_fake_disambiguated_word("رائع", "adj", "فاعل", "رائع"),
    ]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = fake_result
        results = get_pos_and_pattern_in_context(tokens)

    assert len(results) == 4
    assert results[3]["pos"] == "adj"
    assert results[3]["lex"] == "رائع"


def test_picks_top_scored_analysis_when_multiple_exist():
    tokens = [(0, "مصنع")]
    fake_entry = MagicMock()
    fake_entry.analyses = [
        MagicMock(analysis={"pos": "noun", "pattern": "م123", "lex": "مصنع"}),
        MagicMock(analysis={"pos": "adj", "pattern": "م1ا23", "lex": "مصنوع"}),
    ]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = [fake_entry]
        results = get_pos_and_pattern_in_context(tokens)

    assert results[0]["pos"] == "noun"
    assert results[0]["lex"] == "مصنع"


def test_calls_disambiguate_with_words_only_not_index_pairs():
    tokens = [(0, "كتب"), (1, "بشكل")]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = [
            make_fake_disambiguated_word("كتب", "verb", "12َ3", "كتب"),
            make_fake_disambiguated_word("بشكل", "noun", "1234", "شكل"),
        ]
        get_pos_and_pattern_in_context(tokens)

    mock_mle.disambiguate.assert_called_once_with(["كتب", "بشكل"])


def test_real_disambiguation_مصنع_as_noun():
    tokens = list(enumerate(["مصنع", "الأدوية", "بشكل", "مستمر"]))

    results = get_pos_and_pattern_in_context(tokens)

    assert results[0]["pos"] == "noun"
    assert results[0]["lex"] == "مصنع"


def test_real_disambiguation_مستمر_as_adj():
    tokens = list(enumerate(["مصنع", "الأدوية", "بشكل", "مستمر"]))

    results = get_pos_and_pattern_in_context(tokens)

    assert results[3]["pos"] == "adj"


def test_real_disambiguation_returns_correct_length():
    tokens = list(enumerate(["الجو", "جميل", "بشكل", "رائع"]))

    results = get_pos_and_pattern_in_context(tokens)

    assert len(results) == 4


def test_real_pattern_and_lex_are_dediacritized():
    tokens = list(enumerate(["مصنع"]))

    results = get_pos_and_pattern_in_context(tokens)

    diacritics = "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652"
    assert not any(ch in diacritics for ch in results[0]["pattern"])
    assert not any(ch in diacritics for ch in results[0]["lex"])




""" prc2 (conjunction proclitic) tests """


def test_extracts_prc2_conjunction_proclitic():
    tokens = [(0, "والمراجعة")]
    fake_entry = MagicMock()
    fake_entry.analyses = [
        MagicMock(
            analysis={
                "pos": "noun",
                "pattern": "م1ا23",
                "lex": "مراجعة",
                "prc2": "wa_part",
            }
        )
    ]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = [fake_entry]
        results = get_pos_and_pattern_in_context(tokens)

    assert results[0]["prc2"] == "wa_part"


def test_prc2_defaults_to_empty_when_absent():
    tokens = [(0, "مصنع")]
    fake_entry = MagicMock()
    fake_entry.analyses = [MagicMock(analysis={"pos": "noun"})]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = [fake_entry]
        results = get_pos_and_pattern_in_context(tokens)

    assert results[0]["prc2"] == ""


def test_real_prc2_marks_conjunction_but_not_root_waw():
    """وصول begins with a root و, والمراجعة with a conjunction — the spelling
    cannot tell them apart, prc2 can."""
    tokens = list(enumerate(["تم", "التدقيق", "والمراجعة"]))
    results = get_pos_and_pattern_in_context(tokens)
    assert results[2]["prc2"] == "wa_part"

    tokens = list(enumerate(["تم", "وصول", "الطلب"]))
    results = get_pos_and_pattern_in_context(tokens)
    assert results[1]["prc2"] != "wa_part"


def test_real_prc1_marks_a_preposition_proclitic():
    """«وبشكل» is و + بـ + شكل — the preposition is what separates it from a
    real و-chain member like «وتدقيق»."""
    tokens = list(enumerate(["تم", "إغلاق", "الباب", "وبشكل", "رائع"]))
    results = get_pos_and_pattern_in_context(tokens)
    assert results[3]["prc1"] == "bi_prep"

    tokens = list(enumerate(["تم", "مراجعة", "التقارير", "وتدقيق"]))
    results = get_pos_and_pattern_in_context(tokens)
    assert results[3]["prc1"] == "0"


def test_real_prc0_marks_the_definite_article():
    """«بشكل الهرم» is the genitive shape-of reading; «بشكل كبير» is the
    adverbial one, and only the article separates them."""
    tokens = list(enumerate(["بني", "بشكل", "الهرم"]))
    assert get_pos_and_pattern_in_context(tokens)[2]["prc0"] == "Al_det"

    tokens = list(enumerate(["تغير", "بشكل", "كبير"]))
    assert get_pos_and_pattern_in_context(tokens)[2]["prc0"] == "0"


def test_lex_is_folded_to_plain_alif():
    """CAMeL spells every connecting-alif lexeme with ٱ (U+0671); Arramooz never
    stores that character, so the lemma is folded before anything looks it up."""
    tokens = [(0, "اكتشاف")]
    fake_result = [
        make_fake_disambiguated_word("اكتشاف", "noun", "ٱِ1ْتِ2ا3", "ٱِكْتِشاف")
    ]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = fake_result
        results = get_pos_and_pattern_in_context(tokens)

    assert results[0]["lex"] == "اكتشاف"


def test_lex_keeps_the_other_hamza_carriers():
    tokens = [(0, "إصلاح")]
    fake_result = [make_fake_disambiguated_word("إصلاح", "noun", "إِ1ْ2ا3", "إِصْلاح")]

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = fake_result
        results = get_pos_and_pattern_in_context(tokens)

    assert results[0]["lex"] == "إصلاح"


""" tokens CAMeL cannot analyse at all """


def test_a_token_with_no_analyses_gets_an_inert_entry():
    """CAMeL returns zero analyses for a standalone tatweel run. Reading
    analyses[0] raised IndexError, which reached /analyze as a 500."""
    from app.engine.analysis import UNANALYSED

    entry = MagicMock()
    entry.analyses = []

    with patch("app.engine.analysis._mle") as mock_mle:
        mock_mle.disambiguate.return_value = [entry]
        results = get_pos_and_pattern_in_context([(0, "ـ")])

    assert results == [UNANALYSED]


def test_the_inert_entry_matches_no_rule_predicate():
    """It must be skipped, not misread — every predicate tests a specific
    value, and the placeholder matches none of them."""
    from app.engine.analysis import UNANALYSED
    from app.engine.rule import describes_shakl, is_qam_trigger, is_tam_trigger

    assert describes_shakl(UNANALYSED) is False
    assert is_tam_trigger(UNANALYSED, "تم") is False
    assert is_qam_trigger([(0, "ـ")], 0, [UNANALYSED], ["قام"], ["نقم"]) is False


def test_the_raw_pattern_keeps_the_diacritics_the_measure_test_needs():
    """v6.1's guard. `classify_measure` reads kasra, sukun and shadda, and its
    fallback is "I" — so the dediacritized `pattern` answers "measure I" for a
    form VIII word and GH002 would flag everything. The raw pattern is the only
    usable read, and nothing else in the pipeline consumes it."""
    from app.engine.morphology import classify_measure

    tokens = preprocess("المرض الأكثر انتشارا في المنطقة")
    target = get_pos_and_pattern_in_context(tokens)[2]

    assert classify_measure(target["pattern"]) == "I"
    assert classify_measure(target["raw_pattern"]) == "VIII"


def test_num_is_read_from_the_real_analysis_and_separates_the_two_idafas():
    """v6.3's whole verdict rests on this one field, so it is pinned against
    real CAMeL rather than a fake: التفضيل governs a PLURAL genitive while an
    ordinary partitive إضافة governs a singular, and the head's own analysis
    cannot tell them apart (V63-3 — أشهر comes back as the plural *months* in
    all 22 corpus occurrences of the تفضيل reading).

    This is the guard for the entire rule, the same role
    `test_...raw_pattern...` plays for v6.1's measure test. Without `num` on
    the pipeline's dict the decision layer has nothing to read.
    """
    from app.text.preprocessor import preprocess

    def num_of(text, surface):
        tokens = preprocess(text)
        info = get_pos_and_pattern_in_context(tokens)
        index = next(i for i, word in tokens if word == surface)
        return info[index]["num"]

    #: التفضيل — «أحد أهم الأسباب», the genitive is plural, so this flags
    assert num_of("هذا أحد أهم الأسباب في القضية", "الأسباب") == "p"
    #: the partitive — «أحد أعضاء المجلس», the genitive is singular and
    #: أعضاء is itself the plural doing the partitive's work, so this passes
    assert num_of("التقى أحد أعضاء المجلس بالوزير", "المجلس") == "s"
    assert num_of("التقى أحد أعضاء المجلس بالوزير", "أعضاء") == "p"
    #: and a preposition reads "na" — not "s", so a deny-list genitive test
    #: flags on it rather than silencing, which is the safe direction
    assert num_of("هذا أحد أهم الأسباب في القضية", "في") == "na"
