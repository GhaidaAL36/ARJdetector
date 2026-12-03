# -*- coding: utf-8 -*-
"""v6.1 — GH002، «الأكثر + صفة»: the fifth rule.

Arabic builds أفعل straight from the bare triliteral, so «الأكثر وضوحا» is
حشو for «الأوضح». But «الأكثر تطورا» is correct Arabic, because تطوّر is form V
and has no أفعل at all — so the rule turns on the **measure** of the described
word, which is a question about its shape and not about what it means.

Design C, ratified by Ghaida 2026-11-24 after four designs were scored over
2,608 corpus occurrences:

    trigger      lex أكثر + prc0 Al_det
    left check   a preceding على  ->  silent («على الأكثر» = *at most*)
    target       the adjacent token
    pos gate     NON_DESCRIBED_POS deny-list; `verb` goes THROUGH
    measure      raw context pattern: I -> FLAG, II-X -> pass

Three of those steps are counter-intuitive and each one is a measured result,
so each has its own test below:

* the measure must be read from `raw_pattern`, never `pattern` — on a
  dediacritized pattern `classify_measure` falls through to "I" and the rule
  flags everything, which is his regex with extra steps;
* `verb` is NOT in the deny-list, because 76 occurrences of real تمييز are
  tagged verb in context (فقرا 58، فتكا 8);
* a preceding على is 38.5% of the trigger and 206 false flags.

No test in this file reads anything from `doc/`.
"""
import inspect

import pytest

from app.config import rules_path, whitelist_path
from app.engine.analysis import UNANALYSED
from app.engine.morphology import (
    TAMYIZ_ENDINGS,
    classify_measure,
    has_afal_form,
)
from app.engine.rule import (
    is_akthar_blocked,
    is_akthar_trigger,
    is_described_target,
)
from app.engine.rule_engine import (
    analyze,
    find_akthar_matches,
    has_akthar_candidate,
)
from app.engine.tags import AL_DET
from app.rules.rule_loader import reader

RULES = reader(rules_path)
WHITELIST = reader(whitelist_path)
SPEC = RULES["akthar"]
RULE_ID = SPEC["rule_id"]
TRIGGER_LEXES = SPEC["trigger_lex"]
PROCLITIC = SPEC["trigger_proclitic"]
BLOCKING = SPEC["blocking_prev_lex"]


def info(pos="noun", lex="", prc0="0", raw_pattern="", pattern=""):
    return {
        "pos": pos,
        "lex": lex,
        "prc0": prc0,
        "prc1": "0",
        "prc2": "0",
        "pattern": pattern,
        "raw_pattern": raw_pattern,
    }


def akthar_matches(text):
    result = analyze(rules_path, whitelist_path, text)
    return [m for m in result["matches"] if m["rule"] == RULE_ID]


""" the trigger — lemma plus the article, never a surface list """


def test_the_trigger_fires_on_the_lemma_with_the_article():
    assert is_akthar_trigger(info(lex="أكثر", prc0=PROCLITIC), TRIGGER_LEXES, PROCLITIC)


def test_aqall_is_out_of_scope():
    """أقلّ was dropped from the trigger — Ghaida's ruling, 2026-11-30.

    أفعل التفضيل builds only UPWARD: «أجمل» means *more* beautiful, never
    *less*. So «أكثر + مصدر» competes with a direct form and is حشو, while
    «أقل + مصدر منصوب» IS the native way to say the diminished degree and has
    nothing to collapse to. Worse than nothing, in fact — the same-root أفعل
    inverts the sense, so the rule's own suggestion would advise «الأخطر» for
    «الأقل خطورة».

    Measured on 300K before the ruling: أقل was 48 of 606 flags across 33
    distinct targets and **not one of them collapses**. Six words — ضعفا،
    شهرة، صعوبة، ثراء، دقة، خطورة — are confirmed حشو on the أكثر side and
    appear on the أقل side with the opposite verdict, decided only by which
    trigger precedes them. No shape test can separate those, which is why this
    is a scope decision and not a patch.
    """
    assert not is_akthar_trigger(
        info(lex="أقل", prc0=PROCLITIC), TRIGGER_LEXES, PROCLITIC
    )


def test_a_bare_comparative_is_not_the_trigger():
    """«زار المدينة أكثر من مرة» — no article, so no تفضيل construction. This
    is why the test reads prc0 and not the surface spelling."""
    assert not is_akthar_trigger(info(lex="أكثر", prc0="0"), TRIGGER_LEXES, PROCLITIC)


def test_another_lemma_sharing_the_spelling_is_not_the_trigger():
    """«الأكثرية صوتت» reads lex=أكثرية, so the lemma test excludes it without
    anyone listing the word."""
    assert not is_akthar_trigger(
        info(lex="أكثرية", prc0=PROCLITIC), TRIGGER_LEXES, PROCLITIC
    )


def test_the_inert_entry_matches_no_akthar_predicate():
    assert is_akthar_trigger(UNANALYSED, TRIGGER_LEXES, PROCLITIC) is False
    assert has_afal_form(UNANALYSED["raw_pattern"], UNANALYSED["lex"]) is False


""" the left check — «على الأقل» is not this construction """


def test_a_preceding_ala_blocks_the_occurrence():
    """Written on «على الأكثر», not «على الأقل». Since أقل left the trigger
    (2026-11-30) an أقل sentence never reaches this check, so testing the block
    with one would assert nothing — the right verdict for the wrong reason,
    which is the trap V6T-2 #2 and V6T-3 #35 both fell into."""
    disambiguated = [info(pos="prep", lex="على"), info(lex="أكثر", prc0=PROCLITIC)]
    assert is_akthar_blocked(disambiguated, 1, BLOCKING)


def test_the_block_reads_the_lemma_so_it_covers_the_prefixed_forms():
    """على، وعلى، فعلى all return lex=على with pos=prep, the و/ف riding in
    prc2 — verified against CAMeL, which is why one key covers three forms."""
    disambiguated = [
        info(pos="prep", lex="على"),
        info(lex="أكثر", prc0=PROCLITIC),
    ]
    assert is_akthar_blocked(disambiguated, 1, BLOCKING)


def test_a_trigger_at_the_start_of_the_text_is_not_blocked():
    assert not is_akthar_blocked([info(lex="أكثر", prc0=PROCLITIC)], 0, BLOCKING)


def test_ala_after_the_construction_does_not_block_it():
    """«الأكثر قدرة على الصمود» — the على is on the far side and irrelevant."""
    disambiguated = [
        info(lex="أكثر", prc0=PROCLITIC),
        info(lex="قدرة"),
        info(pos="prep", lex="على"),
    ]
    assert not is_akthar_blocked(disambiguated, 0, BLOCKING)


""" the pos gate — a DENY-list, and `verb` is deliberately outside it """


@pytest.mark.parametrize(
    "pos", ["prep", "conj", "conj_sub", "pron", "pron_rel", "part_neg", "digit", "adv"]
)
def test_a_function_word_cannot_be_the_described_target(pos):
    assert not is_described_target(info(pos=pos))


@pytest.mark.parametrize("pos", ["noun", "adj", "noun_prop", "verb"])
def test_a_descriptor_or_a_verb_tagged_token_reaches_the_measure_test(pos):
    """`verb` passes the gate on purpose: فقرا، فتكا، لفتا are real تمييز that
    CAMeL tags as verbs, and silencing them would be missed عرنجية."""
    assert is_described_target(info(pos=pos))


def test_an_unfamiliar_tag_reaches_the_measure_test():
    """THE POLARITY TEST. A tag CAMeL invents later must not silence the rule.
    An allow-list would default to silence, and silence is the error this
    project forbids."""
    assert is_described_target(info(pos="pos_camel_has_not_invented_yet"))


""" the measure — and it must come from the RAW pattern """


@pytest.mark.parametrize(
    "raw_pattern",
    ["1َ2ِ3ه", "1ِ2ْ3َةِ", "1ا2ِ3ِيَّةٍ", "1َ2ا3َةٍ"],
)
def test_measure_one_has_an_afal_form(raw_pattern):
    assert has_afal_form(raw_pattern)


@pytest.mark.parametrize(
    "raw_pattern",
    ["تَ1َوُّ3اً", "ٱِ1ْتِ2ا3اً", "ٱِسْتِ1ْ2ا3ا", "تَ1ْ2ِي3اً", "تَ1اوُ3ا"],
)
def test_measures_two_to_ten_have_none(raw_pattern):
    assert not has_afal_form(raw_pattern)


def test_the_forced_lemma_adds_a_flag_it_would_otherwise_miss():
    """أهمية is the مصدر of أهمَّ, so measure IV is CORRECT — but أهمّ is an
    attested تفضيل anyway. The list only ever adds a flag."""
    pattern = "أَ1َ2ِّيَّةً"
    assert not has_afal_form(pattern, "أهمية")
    assert has_afal_form(pattern, "أهمية", ["أهمية"])


def test_a_dediacritized_pattern_would_flag_everything():
    """THE GUARD FOR THE WHOLE RULE. `classify_measure` keys on kasra, sukun
    and shadda, and its fallback is "I". Feed it the dediacritized pattern and
    every form VIII/X word answers yes, i.e. the rule degrades to «flag
    anything after الأكثر» — silently, which is why this is a test."""
    assert not has_afal_form("ٱِ1ْتِ2ا3اً")
    assert has_afal_form("ا1ت2ا3")


""" the finder, with no CAMeL: absent config, and the overrides empty """


def test_the_finder_returns_nothing_when_the_block_is_absent():
    """A v1/v2/v4/v5-only config keeps working, exactly like its siblings."""
    assert find_akthar_matches({}, {}, [(0, "الأكثر"), (1, "وضوحا")], [], None) == []


def test_the_finder_works_with_the_forced_list_empty():
    """The rule must behave correctly with the override list absent, losing
    only أهمية. Required of every list in this repo."""
    tokens = [(0, "الأكثر"), (1, "أهمية")]
    disambiguated = [
        info(lex="أكثر", prc0=PROCLITIC),
        info(lex="أهمية", raw_pattern="أَ1َ2ِّيَّةً"),
    ]
    assert find_akthar_matches(RULES, {}, tokens, disambiguated) == []
    assert find_akthar_matches(RULES, WHITELIST, tokens, disambiguated)


""" end to end, real CAMeL """


@pytest.mark.parametrize(
    "text, phrase",
    [
        ("هذا هو الحل الأكثر وضوحا", "الأكثر وضوحا"),
        ("هو الأكثر رحمة بالناس", "الأكثر رحمة"),
        ("هي الأكثر جمالا بين أخواتها", "الأكثر جمالا"),
        ("فالأكثر حكمة أن نصمت", "فالأكثر حكمة"),
        ("يحتاج المشروع للأكثر خبرة من المهندسين", "للأكثر خبرة"),
    ],
)
def test_real_analyze_flags_a_measure_one_tamyiz(text, phrase):
    """«هذا هو الحل الأكثر وضوحا» is the suite's canonical flagging sentence and
    **Ghaida confirmed it a correct flag on 2026-11-30** — six tests lean on it,
    so that verdict is worth having on record rather than assumed.

    It became canonical only because the ـية ruling broke the previous one
    («الأكثر فاعلية»), so it has already been swapped once. Do not swap it again
    without a verdict on the replacement: a canonical example that nobody has
    ruled on is a test asserting Claude's own guess.

    The same day she noted that «الأكثر وضوحا» *in the abstract* depends on the
    full sentence. That was about a bare fragment Claude had put to her —
    «الأكثر وضوحا في الأمر» — not about this sentence. Worth remembering as a
    method point: check behaviour with whole sentences, because a fragment can
    produce a verdict that is genuinely unanswerable.
    """
    assert [m["flagged_phrase"] for m in akthar_matches(text)] == [phrase]


@pytest.mark.parametrize(
    "text",
    [
        "الأكثر تطورا من الأنظمة يحتاج صيانة",
        "المرض الأكثر انتشارا في المنطقة",
        "التطبيق الأكثر استخداما في العالم",
        "السهم الأكثر تداولا في السوق",
        "الشخصية الأكثر تأثيرا هذا العام",
        "المناطق الأكثر تضررا من الحرب",
    ],
)
def test_real_analyze_passes_a_word_with_no_afal_form(text):
    """Measures II-X are correct Arabic and this is the precision the rule
    buys over a «الأكثر + any word» regex."""
    assert akthar_matches(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "قتل على الأقل خمسة أشخاص",
        "افترض أن ذلك صار على الأقل بعد تفجير المرفأ",
        "وعلى الأقل بينهم ثلاثة أطفال",
        "المدينة الأقل تلوثا ليست هنا",
        "الدول الأقل نموا تحتاج دعما",
        "الخيار الأقل كلفة هو الأفضل",
        "وستكون النسخة الأقل غير المدمجة بقارئ إسطوانات",
    ],
)
def test_real_analyze_passes_every_aqall_sentence(text):
    """أقلّ is out of scope entirely (2026-11-30), so these pass on the trigger
    and never reach a later check. «على الأقل» was 1,008 of 2,608 corpus
    occurrences and 206 of the false flags before the left check existed; it is
    now excluded one step earlier, by the lemma."""
    assert akthar_matches(text) == []


def test_real_analyze_passes_the_fixed_adverbial_on_the_akthar_side():
    """The left check still has work to do, and this is the sentence that
    proves it. Dropping أقل removed most of «على الأقل» from the trigger, but
    it did NOT make `blocking_prev_lex` redundant.

    Checked rather than assumed: here الأكثر fires the trigger, the target is
    `أسبوعا`, and `has_afal_form("أُ1ْ2ُو3ا", ..., "أسبوعا")` is **True** — so
    the block is the only thing standing between this sentence and a flag.
    The first draft of this test used «…أسبوعا على الأكثر», where الأكثر is
    sentence-final and the target is None, so it passed without the block
    doing anything. That is the wrong-reason trap, caught by printing the path.
    """
    assert akthar_matches("يستغرق على الأكثر أسبوعا واحدا") == []


def test_real_analyze_flags_a_verb_tagged_tamyiz():
    """«الفئات الأكثر فقرا» → «الأفقر». CAMeL tags فقرا a verb in context, so
    a descriptor-only gate would silence it — 59 times in 300K."""
    assert [m["flagged_phrase"] for m in akthar_matches("الفئات الأكثر فقرا في البلاد")] == [
        "الأكثر فقرا"
    ]


def test_real_analyze_flags_the_forced_lemma():
    assert akthar_matches("وهذا هو الخيار الأكثر أهمية")


def test_real_analyze_passes_a_bare_comparative():
    assert akthar_matches("زار المدينة أكثر من مرة") == []


def test_real_analyze_passes_the_other_lemma():
    assert akthar_matches("الأكثرية صوتت لصالح القرار") == []


""" the response shape, same contract as the other four """


def test_the_match_carries_the_rule_id_from_data():
    found = akthar_matches("هذا هو الحل الأكثر وضوحا")
    assert found and found[0]["rule"] == RULE_ID


def test_the_spans_quote_the_flagged_text():
    text = "هذا هو الحل الأكثر وضوحا"
    found = akthar_matches(text)
    quoted = " ".join(text[s["start"] : s["end"]] for s in found[0]["spans"])
    assert quoted == found[0]["flagged_phrase"]


def test_trigger_and_target_merge_into_one_span():
    """They are adjacent by construction, so the highlight is one run."""
    found = akthar_matches("هذا هو الحل الأكثر وضوحا")
    assert len(found[0]["spans"]) == 1


""" the short-circuit """


def test_the_pre_check_is_wider_than_the_trigger():
    """A cheap pre-check that is narrower than the thing it gates fails
    invisibly, because the guarded code simply never runs. «الأكثرية» must
    reach the lemma test and be rejected there, not be dropped here.

    «الأقل» stays in this list deliberately, even though أقل left the trigger
    on 2026-11-30. The pre-check is a surface regex and the trigger is a lemma
    test, so narrowing the regex to match the new scope would couple the two
    and reintroduce exactly the failure this test exists to prevent."""
    for word in ["الأكثر", "الأقل", "فالأكثر", "للأكثر", "بالأكثر", "الأكثرية"]:
        assert has_akthar_candidate(RULES, [(0, word)]), word


def test_the_pre_check_says_no_on_ordinary_text():
    assert not has_akthar_candidate(RULES, [(0, "الجو"), (1, "جميل")])


def test_the_pre_check_says_no_when_the_block_is_absent():
    assert not has_akthar_candidate({}, [(0, "الأكثر")])


""" the strings """


def test_the_messages_take_no_input():
    from app.engine.rule import get_akthar_explanation, get_akthar_suggestion

    assert inspect.signature(get_akthar_suggestion).parameters == {}
    assert inspect.signature(get_akthar_explanation).parameters == {}


""" the ـية test — Ghaida's ruling, 2026-11-28 """


@pytest.mark.parametrize("surface", ["شعبية", "نموذجية", "جاذبية", "فعالية", "يسارية"])
def test_an_abstract_noun_in_ya_has_no_afal_form(surface):
    """Measured over every word judged so far: 14 of 14 correct, 0 real flags
    lost, 104 of 839 corpus flags silenced. «الأكثر شعبية» has no «أشعب»."""
    assert not has_afal_form("1َ2ْ3ِيَّةٍ", "شعبي", (), surface)


def test_the_ya_test_reads_the_surface_not_the_lex():
    """THE REASON IT TAKES A SURFACE. شعبية lemmatises to `شعبي`, which does not
    end in ـية, so a lex-based test would miss exactly the words this is for."""
    assert has_afal_form("1َ2ْ3َةٍ", "شعبي", ())           # no surface -> measure I
    assert not has_afal_form("1َ2ْ3َةٍ", "شعبي", (), "شعبية")


@pytest.mark.parametrize("lex", ["أهمية", "دراية"])
def test_the_forced_list_outranks_the_ya_test(lex):
    """Both exceptions end in ـية, so the order inside `has_afal_form` is what
    keeps them flagging: forced list first, shape tests after."""
    assert has_afal_form("تَ1ْ2ِي3اً", lex, [lex], lex)


def test_a_word_not_in_ya_is_unaffected():
    assert has_afal_form("1َ2ِ3ه", "وضوح", (), "وضوحا")


@pytest.mark.parametrize(
    "text",
    [
        "الولايات المتحدة هي الأكثر نموذجية",
        "هو العنصر الأكثر فعالية في توفير الأمن",
        "وبرز قطاع النفط كالأكثر جاذبية لأولئك",
        "الحزب الأكثر يسارية في البرلمان",
    ],
)
def test_real_analyze_passes_an_abstract_noun_in_ya(text):
    assert akthar_matches(text) == []


@pytest.mark.parametrize("text", ["هو الأكثر دراية بالملف", "الخيار الأكثر أهمية"])
def test_real_analyze_still_flags_the_two_exceptions(text):
    assert akthar_matches(text)


""" V62-5 — GH002 and GH003 must never both fire on one occurrence """


def test_the_proclitic_partitions_any_rules_that_share_a_lemma():
    """The guard GH003 will need, written so it starts working on its own.

    v6.1 fires on `prc0 == Al_det`; GH003 is planned to fire on the SAME lemma
    with `prc0 == "0"`, i.e. exactly the occurrences v6.1 throws away. A token
    carries one `prc0` value, so equality against two different constants
    cannot both hold — the partition is structural, not a coincidence of the
    data.

    What can still go wrong is drift: someone widens one trigger, or swaps a
    proclitic test for a surface regex. So this reads `data/rules.json` rather
    than a list in Python, and checks every pair of blocks that share a
    `trigger_lex` member.

    **Today only `akthar` has a `trigger_proclitic`, so this passes trivially.
    It becomes load-bearing the moment GH003's block lands (V62-7), with no
    edit here** — the same shape as `test_every_rule_in_data_is_classified`,
    which is checked against `data/` for the same reason.
    """
    blocks = {
        name: spec
        for name, spec in RULES.items()
        if isinstance(spec, dict) and "trigger_proclitic" in spec
    }
    names = sorted(blocks)
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            shared = set(blocks[first]["trigger_lex"]) & set(
                blocks[second]["trigger_lex"]
            )
            if not shared:
                continue
            assert (
                blocks[first]["trigger_proclitic"]
                != blocks[second]["trigger_proclitic"]
            ), (
                f"{first} and {second} share {shared} AND the same proclitic, "
                f"so one occurrence would fire both rules"
            )


#: every surface form of the trigger, by which side it belongs to. The bare
#: column is GH003's; it has no finder yet, so this tests the half that exists —
#: that v6.1's pre-check cannot reach a bare form.
AL_FORMS = ["الأكثر", "الاكثر", "فالأكثر", "للأكثر", "بالأكثر"]
BARE_FORMS = ["أكثر", "اكثر", "وأكثر", "فأكثر", "بأكثر", "لأكثر", "كأكثر"]


@pytest.mark.parametrize("word", AL_FORMS)
def test_the_pre_check_reaches_every_al_form(word):
    assert has_akthar_candidate(RULES, [(0, word)]), word


@pytest.mark.parametrize("word", BARE_FORMS)
def test_the_pre_check_cannot_reach_a_bare_form(word):
    """v6.1's surface regex requires ا+ل before the أ, so one proclitic letter
    is never enough. Measured on 300K (V62-2): **0 of 12,299** bare-shaped
    occurrences also match v6.1's shape, so the two sets are disjoint in real
    text as well as by construction."""
    assert not has_akthar_candidate(RULES, [(0, word)]), word


@pytest.mark.parametrize(
    "text, phrase",
    [
        ("الحل الأكثر وضوحا يحتاج أكثر من محاولة", "الأكثر وضوحا"),
        ("المنطقة الأكثر خطورة تضم أكثر من مليون نسمة", "الأكثر خطورة"),
    ],
)
def test_the_al_rule_claims_only_its_own_occurrence(text, phrase):
    """v6.1's finder sees only the ال occurrence. The bare «أكثر من» in each of
    these is GH003's, and it is passed by the pos gate rather than by v6.1
    ignoring it — which is why the next test exists."""
    found = akthar_matches(text)
    assert [m["flagged_phrase"] for m in found] == [phrase]


def test_both_rules_fire_on_one_sentence_with_distinct_ids():
    """V62-5's carried-forward assertion, landed with the finder (V62-10).

    🔴 The test this replaces asserted ONE match on «…الأكثر وضوحا يحتاج أكثر
    **من** محاولة», written when GH003 had no finder. It kept passing after the
    finder shipped — but for a different reason: the bare occurrence there is
    «أكثر من», which the pos gate stops. A count alone had quietly stopped
    testing what it was written to test, which is the wrong-reason trap this
    project keeps meeting (V6T-2 #2, V6T-3 #35, and the «على الأقل» tests when
    أقلّ left the trigger).

    So the sentence now carries a bare occurrence that genuinely flags, and the
    assertion is on the ids rather than the count.
    """
    result = analyze(rules_path, whitelist_path, "الحل الأكثر وضوحا يحتاج أكثر دقة")
    pairs = [(m["rule"], m["flagged_phrase"]) for m in result["matches"]]
    assert pairs == [("الأكثر", "الأكثر وضوحا"), ("أكثر", "أكثر دقة")]
    #: two rules, two ids, and reading order — not one rule firing twice
    assert len({rule for rule, _ in pairs}) == 2


""" the data blocks — parameters only, and the list is capped """


ALLOWED_SPEC_KEYS = {
    "rule_id",
    "trigger_lex",
    "trigger_proclitic",
    "blocking_prev_lex",
}
ALLOWED_OVERRIDE_KEYS = {"forced_afal_lemmas", "no_afal_lemmas"}

#: CLAUDE.md's rule: every override list carries a hard numeric cap enforced by
#: a failing test. Reaching it is a finding about the mechanism, not a reason to
#: raise the number — the أفعل question must be answered by shape, not by a
#: lexicon of words someone met.
FORCED_LIST_CAP = 10

#: The silencing list's cap. It is the one list here whose errors are MISSED
#: عرنجية, so it may only ever hold a word Ghaida judged فصيح on a real
#: sentence — never a word someone expects to be wrong. Eight of twenty are
#: used; reaching twenty is a finding about the mechanism, the same rule v4's
#: duty_nouns carries.
NO_AFAL_LIST_CAP = 20


def test_the_rule_block_holds_only_parameters():
    """A new key cannot appear without being added here first, which is the
    moment to ask whether it is a parameter or an answer."""
    assert set(SPEC) == ALLOWED_SPEC_KEYS


def test_the_override_block_holds_only_the_forced_list():
    assert set(WHITELIST["akthar"]) == ALLOWED_OVERRIDE_KEYS


def test_the_forced_list_is_capped():
    forced = WHITELIST["akthar"]["forced_afal_lemmas"]
    assert len(forced) <= FORCED_LIST_CAP, forced


def test_the_forced_list_is_lex_keyed_and_carries_no_duplicates():
    """Keyed by lex so one entry covers both spellings — أهمية / اهمية fold to
    the same lemma, so a second row would be dead weight."""
    forced = WHITELIST["akthar"]["forced_afal_lemmas"]
    assert len(set(forced)) == len(forced)


""" the م-shape test — Ghaida's ruling, 2026-11-28 """


@pytest.mark.parametrize(
    "raw_pattern, what",
    [
        ("مَ1ِي3ا", "اسم مفعول — مبيعا"),
        ("مَوْ2ِ3َةَ", "an ordinary م-noun — موهبة"),
        ("مُوا2اَة", "مفاعلة with a weak first radical — موالاة"),
        ("مُ1َ2َّ3", "اسم مفعول of form II"),
    ],
)
def test_a_mim_shaped_pattern_has_no_afal_form(raw_pattern, what):
    """None of these is a measure-I مصدر, so none has an أفعل. Measured over
    the corpus: 16 flags carry a م-shaped target across 3 words and not one is
    judged عرنجي."""
    assert not has_afal_form(raw_pattern), what


def test_a_literal_mim_in_a_pattern_can_only_be_a_prefix():
    """WHY THE TEST READS THE PATTERN, NOT THE SURFACE. Radicals appear in a
    CAMeL pattern as digits, so a literal م there is never a first radical — the
    same argument that lets v2 strip a literal ال from a pattern but never from
    a surface spelling. A م-initial WORD whose م is a radical (ملء) keeps its
    digit in the pattern and is unaffected."""
    assert has_afal_form("1َ2ْ3")        # م as radical 1 -> still a مصدر
    assert not has_afal_form("مَ1ْ2َ3")  # literal م -> a prefix


@pytest.mark.parametrize(
    "text", ["الكتاب الأكثر مبيعا في العالم", "الحزب الأكثر موالاة للنظام"]
)
def test_real_analyze_passes_a_mim_shaped_target(text):
    assert akthar_matches(text) == []


""" the accusative-ending test — Ghaida's ruling, 2026-11-28 """


@pytest.mark.parametrize("surface", ["ضعفا", "شهرة", "ثراء", "غنى"])
def test_an_accusative_tamyiz_is_kept(surface):
    """ا for the tanwīn fatḥ, plus ة, ء, ى — every target the rule flags
    correctly ends in one of the four."""
    assert has_afal_form("1ُ2ْ3اً", "", (), surface)


@pytest.mark.parametrize("surface", ["غير", "وعدم", "بفيروس", "نشاطابالصور"])
def test_a_target_that_is_not_accusative_has_no_tamyiz(surface):
    """«النسخة الأقل غير المدمجة» is *the cheaper version* — الأقل is an
    ordinary comparative adjective and غير opens the next phrase, so there is
    no تمييز for an أفعل to replace. Measured: this drops 7 flags in 300K and
    1 in the core draw, all of them already judged false, and 0 real ones."""
    assert not has_afal_form("1ُ2ْ3اً", "", (), surface)


#: No end-to-end case for the accusative test any more: the only natural
#: sentence for it was «النسخة الأقل غير المدمجة», and أقل now exits at the
#: trigger, so that sentence proves nothing about this test. It moved to
#: test_real_analyze_passes_every_aqall_sentence, and the mechanism keeps its
#: unit test above rather than being covered by a sentence that would pass
#: whatever the test did. Inventing an أكثر sentence with a non-accusative
#: target would mean writing Arabic no one says.


""" the silencing list — the one thing no shape test can replace """


NO_AFAL = WHITELIST["akthar"]["no_afal_lemmas"]


@pytest.mark.parametrize("lex", ["عرضة", "حظ", "سنى", "خلل", "ضرر", "لعب", "بحث", "صراحة"])
def test_a_listed_lemma_has_no_afal_form(lex):
    """عرضة and شهرة carry the IDENTICAL pattern `1ُ2ْ3َةً` and get opposite
    verdicts, so no shape test can separate them. Only a hand verdict can."""
    assert not has_afal_form("1ُ2ْ3َةً", lex, (), "عرضة", NO_AFAL)


def test_an_unlisted_lemma_with_the_same_pattern_still_flags():
    """THE POINT OF THE LIST. Same pattern, not listed -> still flagged."""
    assert has_afal_form("1ُ2ْ3َةً", "شهرة", (), "شهرة", NO_AFAL)


def test_the_two_lists_are_disjoint():
    """One adds a flag, the other removes one. A lemma in both would make the
    order inside `has_afal_form` the only thing deciding, which is how a
    bounded list turns into a muddle — v4 keeps result_nouns and duty_nouns
    apart for the same reason."""
    assert not set(NO_AFAL) & set(WHITELIST["akthar"]["forced_afal_lemmas"])


def test_the_silencing_list_is_capped():
    assert len(NO_AFAL) <= NO_AFAL_LIST_CAP, NO_AFAL


def test_sana_is_listed_on_an_akthar_side_verdict():
    """`سنى` is on the list, and the route it took there is worth keeping.

    It entered as a hand verdict on «الأقل سناً» (a natural-draw false flag).
    When أقلّ left the trigger on 2026-11-30 the entry looked unreachable, and
    Claude argued for removing it on the premise that «الأسنّ» is a genuine
    أفعل, so «الأكثر سنا» ought to flag. Ghaida approved the removal on that
    premise — **and then ruled the premise wrong the same day**: «هو الأكثر سنا
    بين أفراد الفريق» should PASS. So the entry is back, now justified by an
    أكثر-side verdict, which also makes it live rather than unreachable.

    Claude's reading of why — NOT her ruling, so treat it as a hypothesis: the
    root س.ن.ن has no usable تفضيل in this sense at all, and Arabic says
    «الأكبر سنًّا» / «الأصغر سنًّا» with a different root. That is the same
    lexical-antonym pattern the أقلّ analysis ran into, which would mean سنا is
    فصيح after BOTH triggers rather than after one.

    The transferable lesson, since it cost a wrong change: a polarity argument
    ("either way out is safe") justifies the DIRECTION of a change, never its
    reasoning. Both readings pointed at removal, so the removal passed review
    while the claim underneath it was false — and a false claim in the record
    is a cost of its own, which is why this docstring exists.
    """
    assert "سنى" in NO_AFAL
    assert not has_afal_form("1َ2اً", "سنى", (), "سنا", NO_AFAL)


def test_the_rule_works_with_the_silencing_list_empty():
    """It must behave correctly without the list, losing only the words it
    covers — required of every list in this repo."""
    tokens = [(0, "الأكثر"), (1, "عرضة")]
    disambiguated = [
        info(lex="أكثر", prc0=PROCLITIC),
        info(lex="عرضة", raw_pattern="1ُ2ْ3َةً"),
    ]
    bare = {k: v for k, v in WHITELIST.items() if k != "akthar"}
    assert find_akthar_matches(RULES, bare, tokens, disambiguated)
    assert find_akthar_matches(RULES, WHITELIST, tokens, disambiguated) == []


@pytest.mark.parametrize(
    "text",
    [
        "المرضى الأكثر عرضة لتلف الكلى",
        "هو الأكثر حظا من غيره",
        "هو الأكثر صراحة في مواقفه",
        "الكلمات الأكثر بحثا على الموقع",
    ],
)
def test_real_analyze_passes_a_listed_lemma(text):
    assert akthar_matches(text) == []


""" two more shape tests, from the third draw — Ghaida's ruling, 2026-11-28 """


def test_a_target_carrying_a_preposition_is_not_a_tamyiz():
    """«الأقل بنسبة» is بـ + نسبة. The pos gate cannot see it — `بنسبة` is an
    ordinary `noun` — so the test reads prc1. 1 flag in 300K, 0 real lost."""
    assert not has_afal_form("1ِ2ْ3َةِ", "نسبة", (), "بنسبة", (), "bi_prep")
    assert has_afal_form("1ِ2ْ3َةِ", "نسبة", (), "نسبة", (), "0")


@pytest.mark.parametrize("prc1", ["0", "na", ""])
def test_no_proclitic_leaves_the_target_alone(prc1):
    assert has_afal_form("1ُ2ْ3اً", "ضعف", (), "ضعفا", (), prc1)


def test_a_misrendered_measure_two_is_not_measure_one():
    """تتويج IS measure II, but CAMeL returns `1َتْوِي3اً` — the root's own ت
    takes the radical-1 slot and the measure prefix is written literally, so
    `classify_measure`'s ت-branch never fires and it falls through to "I". The
    same shape as v2's `افتتاح` bug. Searched anywhere in the pattern, which is
    the whole point."""
    assert classify_measure("1َتْوِي3اً") == "I"       # the gap, still there
    assert not has_afal_form("1َتْوِي3اً")             # and guarded here
    assert not has_afal_form("تَ1ْوِي3")               # ordinary تطوير shape
    assert not has_afal_form("تَ1ْيِي3")               # ordinary تقييم shape


@pytest.mark.parametrize(
    "text",
    [
        "الدول الأكثر بنسبة من غيرها",
        "الفريق الأكثر تتويجا بالألقاب",
        "المنطقة الأكثر حراسة",
        "الحزب الأكثر حضورا",
    ],
)
def test_real_analyze_passes_the_third_draws_false_flags(text):
    assert akthar_matches(text) == []


def test_the_hirasa_entry_is_keyed_on_the_context_lex():
    """CLAUDE.md records from v4 that حراسة lemmatises to `حارس`. In THIS slot
    it does not — the context lex is `حراسة`, so an entry keyed `حارس` would
    silently never match. Pinned because the record says otherwise."""
    assert "حراسة" in WHITELIST["akthar"]["no_afal_lemmas"]
    assert "حارس" not in WHITELIST["akthar"]["no_afal_lemmas"]


""" the definite-target test — Ghaida's ruling, 2026-12-02 """


def test_a_definite_target_is_not_a_tamyiz():
    """A تمييز is منصوب نكرة, so a target carrying the article is not one.
    «أكثر الأعضاء إسهاما» is an إضافة — أكثر governs a genitive plural and the
    real تمييز sits one token further on — and the rule reads only index+1, so
    the flag it raised quoted «أكثر الأعضاء», which is not the construction.

    Grammatically categorical rather than a judgement, which is why this may
    silence without a hand verdict, unlike `no_afal_lemmas`."""
    assert not has_afal_form("1َ2ْ3اً", "عضو", (), "الأعضاء", (), "0", AL_DET)
    assert has_afal_form("1َ2ْ3اً", "عضو", (), "أعضاء", (), "0", "0")


@pytest.mark.parametrize("prc0", ["0", "na", ""])
def test_no_determiner_leaves_the_target_alone(prc0):
    assert has_afal_form("1ُ2ْ3اً", "ضعف", (), "ضعفا", (), "0", prc0)


def test_the_definite_test_is_not_the_accusative_test_in_disguise():
    """The two cannot substitute for each other, which is what makes this a
    separate test rather than a widening of the ending one: a definite noun
    still ends in one of the four accusative spellings — الأعضاء in ء,
    الشهرة in ة, الدنيا in ا — so the ending test waves all three through."""
    for surface in ["الأعضاء", "الشهرة", "الدنيا"]:
        assert surface.endswith(TAMYIZ_ENDINGS), surface
        assert has_afal_form("1َ2ْ3اً", "", (), surface, (), "0", "0")
        assert not has_afal_form("1َ2ْ3اً", "", (), surface, (), "0", AL_DET)


def test_v61_passes_the_determiner_to_the_decision_layer():
    """The fault was found on GH003's draw — «أكثر الأعضاء إسهاما», 37 of
    1,150 bare-trigger occurrences — and silences NOTHING on v6.1's side of
    300K: 558 flags before and after. So the corpus cannot prove v6.1's call
    site passes `prc0` at all, and a natural «الأكثر + معرّف» sentence is not
    Arabic anyone writes. Synthetic tokens instead, which is what pins the
    wiring: swap the target's `prc0` and nothing else, and the verdict moves.
    """
    tokens = [(0, "الأكثر"), (1, "الشهرة")]
    trigger = info(pos="adj", lex="أكثر", prc0=AL_DET)
    target = dict(info(pos="noun", lex="شهرة", raw_pattern="1ُ2ْ3َةً"), prc0=AL_DET)

    assert find_akthar_matches(RULES, WHITELIST, tokens, [trigger, target]) == []

    indefinite = dict(target, prc0="0")
    assert find_akthar_matches(RULES, WHITELIST, tokens, [trigger, indefinite])
