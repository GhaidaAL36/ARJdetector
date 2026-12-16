# -*- coding: utf-8 -*-
"""v6.4 — AR012، «واحد / واحدة من أهمّ»: the eighth rule.

GH120 with «واحد من» in front of the أفعل instead of «أحد». The trigger is
new; everything after it is v6.3's shipped code, called unchanged with the
head two tokens on (i+2). So this file tests the trigger, the wiring and the
config, and leans on `tests/test_ahad.py` for the head, the genitive scan and
the deny-list polarity themselves.

Measured before it was written (scripts/v6/probe_wahid_trigger.py and
probe_wahid_decision.py, 300K, 2026-12-13):

* one lemma, واحد, on every form — 965 of 965 — so there is no override list;
* the «من» after it reads `prep` 955 of 965 times;
* 377 flags, against 249 for Nawwaf's regex, 239 shared, 10 his only — and
  those 10 are v6.3's known broken-plural gap, inherited.

No test in this file reads anything from `doc/`.
"""
import pytest

from app.config import rules_path, whitelist_path
from app.engine.analysis import get_pos_and_pattern_in_context
from app.engine.rule import is_wahid_trigger
from app.engine.rule_engine import (
    LEMMA_RULE_KEYS,
    analyze,
    find_wahid_matches,
    has_wahid_candidate,
)
from app.rules.rule_loader import reader
from app.text.preprocessor import preprocess

RULES = reader(rules_path)
WHITELIST = reader(whitelist_path)
SPEC = RULES["wahid"]

#: The whole block. A new key cannot appear without being added here first —
#: the moment to ask "parameter or answer?" (v4's V4-8 rule).
ALLOWED_SPEC_KEYS = {
    "rule_id", "trigger_lex", "partitive_prep_lex", "passing_genitive_num",
}


def analysed(text):
    tokens = preprocess(text)
    return tokens, get_pos_and_pattern_in_context(tokens)


def wahid_matches(text):
    result = analyze(rules_path, whitelist_path, text)
    return [m for m in result["matches"] if m["rule"] == SPEC["rule_id"]]


# --- the config --------------------------------------------------------------


def test_the_block_holds_only_parameters():
    assert set(SPEC) == ALLOWED_SPEC_KEYS


def test_there_is_no_override_block():
    """One lemma covers every surface form (965 of 965 in 300K), so — unlike
    v6.3's «وإحدى» — there is no measured mistag to recover. Growing a block
    must be a decision, not an edit."""
    assert "wahid" not in WHITELIST


def test_the_polarity_is_v63s_deny_list():
    """Pass only on a CLEARLY singular genitive — Ghaida's 2026-12-05 ruling
    for GH120, inherited because the decision layer is the same code."""
    assert SPEC["passing_genitive_num"] == "s"
    assert SPEC["passing_genitive_num"] == RULES["ahad"]["passing_genitive_num"]


def test_wahid_is_surface_gated_not_lemma_gated():
    assert "wahid" not in LEMMA_RULE_KEYS


def test_the_rule_id_is_distinct_from_v63():
    assert SPEC["rule_id"] != RULES["ahad"]["rule_id"]


# --- the trigger, real CAMeL in sentence context -----------------------------


@pytest.mark.parametrize(
    "text, surface",
    [
        ("يعد هذا الكتاب واحدا من أهم الكتب", "واحدا"),
        ("وهي واحدة من أكبر الشركات في البلاد", "واحدة"),
        ("هو واحد من أبرز اللاعبين في الفريق", "واحد"),
        #: proclitics keep the lemma (كواحد ×12, كواحدة ×10 in 300K)
        ("فرض نفسه كواحد من أفضل اللاعبين", "كواحد"),
    ],
)
def test_one_lemma_with_a_following_min_fires_the_trigger(text, surface):
    tokens, info = analysed(text)
    index = next(i for i, word in tokens if word == surface)
    assert is_wahid_trigger(
        tokens, index, info, SPEC["trigger_lex"], SPEC["partitive_prep_lex"]
    )


def test_wahid_without_min_is_not_the_trigger():
    tokens, info = analysed("جاء رجل واحد فقط إلى الاجتماع")
    index = next(i for i, word in tokens if word == "واحد")
    assert not is_wahid_trigger(
        tokens, index, info, SPEC["trigger_lex"], SPEC["partitive_prep_lex"]
    )


def test_a_min_shaped_word_that_is_not_the_preposition_is_not_the_trigger():
    """«ضمن» ends in من and reads `noun` — the probe's surface test let it in
    on purpose and the shipped trigger reads the lemma and pos instead."""
    tokens, info = analysed("المصري في مجموعة واحد ضمن كأس الكاف")
    index = next(i for i, word in tokens if word == "واحد")
    assert not is_wahid_trigger(
        tokens, index, info, SPEC["trigger_lex"], SPEC["partitive_prep_lex"]
    )


@pytest.mark.parametrize(
    "text, surface",
    [
        ("كل واحد منهم ارتكب أخطاء قاتلة", "واحد"),
        ("يتنافس في كل واحدة منها أربعة منتخبات", "واحدة"),
        ("كل واحد منكم أنقذ أرواحا", "واحد"),
    ],
)
def test_min_carrying_a_pronoun_is_not_the_trigger(text, surface):
    """«منهم / منها / منكم» read lex=من, pos=prep — so a lemma-only trigger
    fires, and the token two on is a verb or a number, never an أفعل head.
    Found by verify_wahid_shipped.py: the shipped finder flagged these 4
    sentences in 300K where the probe (which tested the surface) did not.
    A pronoun is written AFTER «من», so a bare «من» is one whose surface
    still ends in «من» — `enc0` is not exposed by the pipeline, and this is
    a fact about spelling, not a word list. «ممن» and «ومن» still pass."""
    tokens, info = analysed(text)
    index = next(i for i, word in tokens if word == surface)
    assert not is_wahid_trigger(
        tokens, index, info, SPEC["trigger_lex"], SPEC["partitive_prep_lex"]
    )


def test_the_surface_precheck_is_wider_than_the_trigger():
    """«وإحدى» carries lex=واحد (v6.3's measured mistag), so a pre-check keyed
    on the letters «واحد» would be narrower than the lemma test it gates."""
    assert has_wahid_candidate(RULES, [(0, "وإحدى"), (1, "من")])
    assert has_wahid_candidate(RULES, [(0, "واحدة")])
    assert not has_wahid_candidate(RULES, [(0, "الجو"), (1, "جميل")])
    assert not has_wahid_candidate({}, [(0, "واحدة")])


# --- end to end --------------------------------------------------------------


@pytest.mark.parametrize(
    "text, phrase",
    [
        #: Nawwaf's own bad example
        ("يعد هذا الكتاب واحدا من أهم الكتب.", "واحدا من أهم الكتب"),
        ("وهي واحدة من أكثر المدن اكتظاظا بالسكان", "واحدة من أكثر المدن"),
        #: a head his ten-word list lacks
        ("الحرائق واحدة من أسوأ الكوارث البيئية", "واحدة من أسوأ الكوارث"),
        #: the i+3 step, reused from v6.3: a coordinated أفعل
        ("هو واحد من أهم وأبرز رموز الفن", "واحد من أهم وأبرز رموز"),
    ],
)
def test_the_whole_construction_is_quoted(text, phrase):
    found = wahid_matches(text)
    assert [m["flagged_phrase"] for m in found] == [phrase]
    assert len(found[0]["spans"]) == 1


@pytest.mark.parametrize(
    "text",
    [
        #: «واحد» as a number, no partitive
        "قبل يوم واحد من الاحتفال بعيد ميلاده",
        #: an ordinary partitive with a definite genitive
        "واحد من الناس حضر الاجتماع",
        #: a broken-plural head with a singular genitive
        "واحد من أعضاء المجلس حضر الاجتماع",
        #: Nawwaf's own good example
        "يعد هذا الكتاب من أهم الكتب.",
        #: v6.3's trigger, not this rule's
        "هذا أحد أهم الكتب في المكتبة",
    ],
)
def test_what_the_rule_leaves_alone(text):
    assert wahid_matches(text) == []


def test_the_two_one_of_rules_do_not_claim_each_others_sentences():
    """GH120 fires on «أحد أهم», AR012 on «واحد من أهم». Each sentence gets one
    match, from its own rule."""
    ahad_id, wahid_id = RULES["ahad"]["rule_id"], SPEC["rule_id"]
    a = analyze(rules_path, whitelist_path, "هذا أحد أهم الكتب في المكتبة")
    w = analyze(rules_path, whitelist_path, "هذا واحد من أهم الكتب في المكتبة")
    assert [m["rule"] for m in a["matches"]] == [ahad_id]
    assert [m["rule"] for m in w["matches"]] == [wahid_id]


def test_the_double_flag_with_v62_is_recorded_not_resolved():
    """🔶 OPEN, for Ghaida: «واحدة من أكثر زعماء العالم شهرة» is flagged by
    BOTH this rule and v6.2 «أكثر» — 9 such sentences in 300K. Pinned as it
    stands so a change to either rule shows up here, not silently.

    Note v6.2 quotes «أكثر زعماء», taking the broken plural زعماء as the
    تمييز when the real one is شهرة — v6.2's wrong-quote class in a spelling
    `is_idafa_head` cannot see (no ال, no plural marker)."""
    text = "أصبحت واحدة من أكثر زعماء العالم شهرة"
    found = analyze(rules_path, whitelist_path, text)["matches"]
    assert sorted((m["rule"], m["flagged_phrase"]) for m in found) == sorted([
        (SPEC["rule_id"], "واحدة من أكثر زعماء"),
        (RULES["akthar_tamyiz"]["rule_id"], "أكثر زعماء"),
    ])


def test_the_inherited_gap_is_a_plural_read_singular():
    """🔴 KNOWN SILENT MISS, inherited from v6.3: «أكبر معارض» is a broken
    plural CAMeL reads singular, so the deny-list passes it. Nawwaf's regex
    catches it. Pinned as a pass so the suite records the gap — if this
    starts flagging, the gap closed and CLAUDE.md should say so."""
    assert wahid_matches("يعتبر معرض أرميا واحدا من أكبر معارض الأسلحة") == []


def test_the_finder_returns_nothing_when_its_block_is_absent():
    tokens, info = analysed("يعد هذا الكتاب واحدا من أهم الكتب")
    assert find_wahid_matches({}, {}, tokens, info) == []
    assert find_wahid_matches({"wahid": {}}, {}, tokens, info) == []


def test_the_span_slices_back_to_the_flagged_phrase():
    from camel_tools.utils.dediac import dediac_ar

    text = "يعدّ هذا الكتابُ واحدًا من أهمِّ الكتبِ"
    match = wahid_matches(text)[0]
    span = match["spans"][0]
    assert dediac_ar(text[span["start"]:span["end"]]) == match["flagged_phrase"]


def test_the_draft_message_strings():
    """🔶 DRAFT, not yet ruled by Ghaida. Pinned exactly so a change is a
    decision: v6.1's suggestion named أقلّ for six days after أقلّ left its
    trigger because nothing held the string."""
    from app.engine.rule import get_wahid_explanation, get_wahid_suggestion

    assert get_wahid_explanation() == "حشو في «واحد / واحدة» قبل «من» وأفعل التفضيل"
    assert get_wahid_suggestion() == "يمكن حذف «واحد / واحدة» والاكتفاء بـ«من + أفعل»"


# --- Ghaida's ruling, 2026-12-13: heads that are not أفعل PASS ---------------
#
# She reviewed doc/v64_review.csv and ruled groups A–D pass: numbers, «من
# أصل», أوائل/أول/آخر, and other non-أفعل heads. `is_non_afal_head` carries
# it with six shape tests, scored on all 377 corpus flags before it shipped:
# 44 of 44 ruled-pass heads silenced, 0 real أفعل heads lost. The sentences
# below are real 300K rows, one per shape.


@pytest.mark.parametrize(
    "text, shape",
    [
        ("قال إن الفيروس تم اكتشافه في واحد من أصل 81 شخصا تم اختبارهم",
         "root-letter أ"),
        ("تعتبر السرية الثانية واحدة من أربع سرايا تابعة لقيادة القوات الخاصة",
         "cardinal"),
        ("روسيا واحدة من أوائل الدول التي تقدمت بطلب إلى منظمة الصحة العالمية",
         "ordinal"),
        ("ومن المرجح أن تكون مدينة نيويورك واحدة من آخر مناطق البلاد التي يعيد فتحها",
         "ordinal"),
        ("وهو واحد من اثنين من الجمهوريين في مجلس الولاية", "ٱ-initial"),
        ("أن واحدة من أهداف الهندسات المالية في عام 2016 كان مساعدة المصارف",
         "أفعال plural"),
        ("تحول إلى واحد من أصحاب مليارات الليرات السورية", "أفعال plural"),
        ("قال المؤلف : واحدة من أكبرها ، إن لم تكن أكبر سلحفاة موجودة",
         "pronoun after the root"),
        ("ويستخدم في ذلك مكيال واحد من الكلور ( 5 % ) يضاف إلى الماء",
         "ال-spelled"),
        # 2026-12-16, both from the 1M blind draws: a proper noun is no أفعل.
        ("وكان قد أعلن احتجاز سفينة على متنها مواطنون من روسيا وأوكرانيا وواحد من أذربيجان .",
         "proper noun"),
        ("رحلة واحدة من اسرائيل الى ابوظبي يقول اردوغان كيف يقبلون في ابوظبي ذلك",
         "proper noun"),
    ],
)
def test_a_head_that_is_not_afal_passes(text, shape):
    assert wahid_matches(text) == [], shape


@pytest.mark.parametrize(
    "text",
    [
        # Ghaida's core-draw verdicts, 2026-12-16 (#5, #8, #16).
        "وهو واحد من أكثر من 100 مليون شخص تلقوا اللقاح",
        "كان واحد من أكثر من 1400 شخص على متن السفينة",
        "لكنه الآن، واحد من أغنى 100 شخص في العالم",
    ],
)
def test_a_preposition_or_digit_in_the_genitive_slot_passes(text):
    """A preposition or a written number has no singular/plural reading, so
    the deny-list polarity flagged it. Ghaida ruled all three false flags."""
    assert wahid_matches(text) == []


def test_a_quote_mark_in_the_genitive_slot_is_not_silenced():
    """Punctuation is deliberately left out of the genitive check: a quote
    mark often stands before the real plural, as in 4 of 300K's flags."""
    from app.engine.tags import NON_WAHID_GENITIVE_POS, PUNC

    assert PUNC not in NON_WAHID_GENITIVE_POS


def test_the_genitive_check_does_not_touch_v63():
    from app.engine.rule_engine import find_ahad_matches
    import inspect

    assert "NON_WAHID_GENITIVE_POS" not in inspect.getsource(find_ahad_matches)


def test_a_verb_misreading_keeps_the_root_letter_test_from_silencing_a_real_afal():
    """«أدنى» comes back pos=verb, pattern «أَ2َّنِي» — CAMeL reads «أدّني».
    The root-letter-أ shape would silence it, but in a VERB pattern the أ is
    the first-person prefix, so the pattern is no evidence the أ is a root
    letter. Without the exemption this real AR012 sentence is a silent miss —
    the one corpus flag the shape tests would otherwise have cost."""
    text = "فإن تكلفة الطائرة الصينية هي واحدة من أدنى المعدلات في العالم"
    assert [m["flagged_phrase"] for m in wahid_matches(text)] == [
        "واحدة من أدنى المعدلات"
    ]


def test_the_ruling_does_not_touch_v63():
    """The ruling was for AR012. v6.3 still calls `is_afal_head` alone, so
    whether «أحد أوائل الدول» should pass is an open question for GH120, not
    something this change decided by sharing code."""
    from app.engine.rule_engine import find_ahad_matches
    import inspect

    assert "is_non_afal_head" not in inspect.getsource(find_ahad_matches)
