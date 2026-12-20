# -*- coding: utf-8 -*-
"""v6.5 — GH112، «هناك» meaning "there is": the ninth rule.

CAMeL reads every «هناك» the same way, so the words on each side decide. The
sentences below are real ones from the 300K corpus, trimmed. Which of them mean
"there is" is Claude's reading, except where a ruling of Ghaida's is named.

No test in this file reads anything from `doc/`.
"""
import pytest

from app.config import rules_path, whitelist_path
from app.engine.rule_engine import (
    LEMMA_RULE_KEYS,
    analyze,
    find_hunak_matches,
    has_hunak_candidate,
)
from app.engine.analysis import get_pos_and_pattern_in_context, has_noun_reading
from app.rules.rule_loader import reader
from app.text.preprocessor import preprocess

RULES = reader(rules_path)
WHITELIST = reader(whitelist_path)
SPEC = RULES["hunak"]


def hunak_matches(text):
    result = analyze(rules_path, whitelist_path, text)
    return [m for m in result["matches"] if m["rule"] == SPEC["rule_id"]]


# --- the config --------------------------------------------------------------


def test_the_block_holds_only_parameters():
    assert set(SPEC) == {
        "rule_id", "trigger_lex", "place_pair_surface", "relative_lex",
    }


def test_the_override_block_holds_two_capped_mistag_lists():
    """One measured CAMeL mistag each: «وليس» read as a noun, «بعض» read as
    بـ + عض. They correct tags; they are not where the rule is decided."""
    block = WHITELIST["hunak"]
    assert set(block) == {"mistagged_frame_surfaces", "mistagged_subject_surfaces"}
    assert all(len(surfaces) <= 3 for surfaces in block.values())


def test_the_rule_works_with_both_lists_empty():
    tokens = preprocess("هناك مشكلة في النظام")
    info = get_pos_and_pattern_in_context(tokens)
    assert len(find_hunak_matches(RULES, {}, tokens, info)) == 1


def test_no_config_block_means_no_matches():
    assert find_hunak_matches({}, WHITELIST, [(0, "هناك")], [{"lex": "هناك"}]) == []


def test_hunak_is_surface_gated():
    assert "hunak" not in LEMMA_RULE_KEYS
    for word in ("هناك", "وهناك", "هنالك", "فهنالك"):
        assert has_hunak_candidate(RULES, [(0, word)])
    assert not has_hunak_candidate(RULES, [(0, "الباب")])


# --- "there is": flags -------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "هناك مشكلة في النظام",
        "وهناك أسباب كثيرة لذلك",
        "هنالك مؤشرات إيجابية حول الموضوع",
        "كانت هناك ضحية واحدة للهجوم",
        "أكد الوزير أن هناك حاجة إلى إصلاحات",
        "هل هناك بديل لهذا القرار ؟",
        "لكن هناك خلافات بين الطرفين",
        #: a noun before, but «هناك» still opens the clause
        "وفي فرنسا هناك انتشار واسع جدا",
    ],
)
def test_there_is_flags(text):
    assert len(hunak_matches(text)) == 1


@pytest.mark.parametrize(
    "text",
    ["هناك من يقول إن القرار خاطئ", "اليوم هناك من يسارع لإسقاط الحكومة",
     "أيضا هناك من لم يؤمن بالمشروع"],
)
def test_hunak_man_yaqul_flags(text):
    """Ghaida's ruling, 2026-12-18."""
    assert len(hunak_matches(text)) == 1


@pytest.mark.parametrize(
    "text",
    ["هناك في العراق مخالفات مالية كبيرة", "كان هناك في إسرائيل آلاف العاطلين عن العمل",
     "الأزمة مستمرة وهناك في مقاطعة كيبيك حالات جديدة"],
)
def test_hunak_plus_a_preposition_flags_in_a_frame(text):
    """Ghaida's ruling, 2026-12-20."""
    assert len(hunak_matches(text)) == 1


@pytest.mark.parametrize("text", ["في الواقع هناك تواصل دائم بين الطرفين",
                                  "هناك تناقض في الإفادة"])
def test_a_noun_tagged_as_a_verb_still_flags(text):
    assert len(hunak_matches(text)) == 1


@pytest.mark.parametrize(
    "text",
    [
        "قال التقرير إن هناك ، غير ظاهر ، خلافا بين الطرفين",
        "من المؤيدين ، خصوصا أن هناك تعثرا في المواقف",
        "وليس هناك من حقيبة وزارية يمكن أن تكون حكرا لطائفة",
    ],
)
def test_after_a_word_that_needs_a_subject_anything_flags(text):
    """أن / إن / ليس must have a subject, so «هناك» cannot be the place."""
    assert len(hunak_matches(text)) == 1


def test_a_quote_mark_is_stepped_over_in_a_frame():
    """About 130 cases in 300K. The highlight skips the mark itself."""
    (match,) = hunak_matches('أكدت الأمم المتحدة أن هناك " أدلة معقولة " على ذلك')
    assert match["flagged_phrase"] == "هناك أدلة"
    assert len(match["spans"]) == 2


# --- a place: silent ---------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "يعيش أخي هناك",
        "ذهبت إلى هناك أمس",
        "عاد المسافرون من هناك ليلا",
        "تنتشر المجموعات هنا وهناك بين الحين والآخر",
        "يجمعونها من هنا أو هناك بعد الحرب",
        "الحكومة هناك تسير ببطء في إجراءات رفع الإغلاق",
        "بدأ القتال هناك في نوفمبر الماضي",
        "كان الإسرائيليون هناك من قبل",
        "مواطنون عالقون هناك بعد تعليق الرحلات",
        "وذهبوا إلى الإمارات ، وهناك التقينا المطران لأول مرة",
        "من خلال ممارسة التعذيب والاغتيالات هناك وإدارة الحصار",
        #: after a noun a quote mark closes the quotation
        "سيكون لنا اختصاصيون رائعون هناك \" .",
    ],
)
def test_a_place_is_silent(text):
    assert hunak_matches(text) == []


def test_a_preposition_with_its_own_pronoun_does_not_make_a_place():
    """«منها هناك 7 حالات»: من governs the ها, not «هناك»."""
    assert len(hunak_matches("منذ بداية الجائحة ، منها هناك 583 حالة نشطة")) == 1


# --- the three fixes after the blind scoring, 2026-12-20 ---------------------


def test_a_verb_tagged_as_a_noun_after_man_flags():
    assert len(hunak_matches("اليوم في مأرب هناك من شذ عن كل تلك العراقة")) == 1


@pytest.mark.parametrize(
    "text",
    [
        "كان الإسرائيليون هناك من قبل في زيارة رسمية",
        "وحذرنا الأهالي هناك من التستر عليهم",
        "يعملون في البلاد والموجودين هناك من أجل مساعدة الشعب",
    ],
)
def test_an_ordinary_min_phrase_stays_silent(text):
    assert hunak_matches(text) == []


def test_a_negated_verb_after_an_opening_hunak_is_a_place():
    assert hunak_matches("هناك لم تبدأ الدروس ، المدرس لا يقوى على الحضور") == []


@pytest.mark.parametrize(
    "text",
    ["لأسباب فنية ، هناك لا يزال لديه نقاش داخل هذه المؤسسة",
     "ولن تكون هناك لا مساومة ولا استثناء"],
)
def test_other_negations_after_hunak_still_flag(text):
    assert len(hunak_matches(text)) == 1


def test_fa_man_is_a_question_word():
    assert hunak_matches("فر إلى طرابلس لقتل هناك فمن هو ؟") == []


@pytest.mark.parametrize(
    "text",
    [
        "اليوم هناك من الزملاء من يواصل المشوار في هذه المسيرة",
        "اليوم هناك من الفنانين الكبار من يتصل بأصدقائه",
        "بالطبع هناك من القيادات التي تستوجب إحالتها للتقاعد",
    ],
)
def test_a_relative_after_the_noun_flags(text):
    assert len(hunak_matches(text)) == 1


def test_the_min_of_an_ordinary_verb_stays_silent():
    assert hunak_matches("الأطفال يعانون هناك من المشاكل التي سببتها الحرب") == []


def test_known_false_flag_a_min_owned_by_an_earlier_verb():
    """من belongs to يعاني, but only a noun stands before «هناك». Not seen in
    1M sentences."""
    assert len(hunak_matches("يعاني السكان هناك من المشاكل التي سببتها الحرب")) == 1


# --- the noun reading --------------------------------------------------------


def test_the_noun_reading_separates_tanaqud_from_tasir():
    assert has_noun_reading("تناقض")
    assert not has_noun_reading("تسير")


# --- the message ------------------------------------------------------------


def test_the_message_is_the_ruled_wording():
    """Ghaida's ruling, 2026-12-20."""
    (match,) = hunak_matches("هناك مشكلة في النظام")
    assert match["explanation"] == "«هناك» للدلالة على الوجود لا على المكان"
    assert match["suggestion"] == "يمكن حذف «هناك» وتقديم الخبر، أو استعمال «ثمّة»"


# --- recorded limits ---------------------------------------------------------


def test_known_miss_a_mistag_with_no_noun_reading():
    """«تفلت» (a noun here) has only verb analyses, so it passes."""
    assert hunak_matches("البلد يواجه تحديات استثنائية وهناك تفلت سلاح") == []


def test_known_false_flag_a_clause_opening_place():
    """«هناك في ساحة الشهداء» points at a real place; a clause start plus a
    preposition cannot tell it from «هناك في العراق مخالفات»."""
    assert len(hunak_matches("هناك في ساحة الشهداء توحدت رايات الأحزاب")) == 1
