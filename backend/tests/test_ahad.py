# -*- coding: utf-8 -*-
"""v6.3 — GH120، «أحد / إحدى أهمّ»: the seventh rule's CONFIG ONLY (V63-8).

There is no finder yet. This file holds what the two config blocks can be held
to on their own, and it is where V63-9/10/11's tests belong when they arrive.

**This rule does NOT reuse `has_afal_form`, and the block's shape says so.**
v6.1 and v6.2 ask *does an أفعل exist for this word*; GH120's أفعل is already
there and the question is whether أحد is redundant before it. So there is no
`trigger_proclitic`, no forced/silencing lemma list, and nothing shared with
`whitelist.json["akthar"]` — what carries over is the registry pattern, the
surface-gate half and the capped-list discipline, not the decision layer.

**The block is deliberately small, and every omission is a measurement:**

* no `head_lex` / `head_surfaces` list, although his own `GH120` regex *is*
  eleven head words. V63-3 measured the alternative and it works: the
  **genitive** separates التفضيل from a broken plural where the head's own
  analysis cannot — «أحد أهم الأسباب» governs a plural, «أحد أعضاء المجلس» a
  singular. A head list would also be an open class, since أفعل builds from
  any adjectival root, which is the anti-pattern this project rejects as a
  primary mechanism.
* no `blocking_prev_lex`. v6.1 needs one because a single preceding lemma, على,
  decides 38.5% of its trigger. Nothing like that was measured here.
* no cardinal list. «أحد أهم **أربع** جزرٍ» needs one for the i+3 scan, and
  Arabic's cardinals are a closed class the grammar fixes — so by this
  project's own three-category rule they are a *fact about Arabic*, like
  `WEAK_LETTERS` and `PRONOUN_SUFFIXES`, and they belong in `tags.py` with
  their consumer rather than in `data/`. Recorded here because the v6.3 page
  provisionally called it «a capped list», and that is the one place this
  block departs from the page.

No test in this file reads anything from `doc/`.
"""
import pytest

from app.config import rules_path, whitelist_path
from app.engine.rule_engine import LEMMA_RULE_KEYS
from app.rules.rule_loader import reader

RULES = reader(rules_path)
WHITELIST = reader(whitelist_path)
SPEC = RULES["ahad"]
OVER = WHITELIST["ahad"]

#: The whole block. A new key cannot appear without being added here first,
#: which is the moment to ask "parameter or answer?" — v4's V4-8 rule.
ALLOWED_SPEC_KEYS = {"rule_id", "trigger_lex", "passing_genitive_num"}
ALLOWED_OVERRIDE_KEYS = {"mistagged_surfaces"}

#: The nineteen أفعل heads: his eleven plus the eight CLAUDE.md records him
#: missing. None of them may appear in either data file — see the guard below.
AFAL_HEADS = (
    "أهم", "أبرز", "أكبر", "أعظم", "أفضل", "أشهر", "أكثر", "أقدم", "أجمل",
    "أخطر", "أسوأ", "أعلى", "أقوى", "أنجح", "أحدث", "أصعب", "أطول", "أغنى",
)


def test_the_block_holds_only_parameters():
    assert set(SPEC) == ALLOWED_SPEC_KEYS


def test_the_override_block_holds_only_the_measured_mistag():
    assert set(OVER) == ALLOWED_OVERRIDE_KEYS


def test_one_lemma_covers_the_whole_paradigm():
    """V63-2, 300K: أحد، إحدى، أحدهم، إحداها، لأحد، بإحدى and twenty more all
    read `lex=أحد`. v4's قام probe found THREE lemmas covering thirty surface
    forms after a task that assumed one, so this was worth measuring rather
    than assuming — and here one lemma really does it."""
    assert SPEC["trigger_lex"] == ["أحد"]


def test_waahid_is_not_a_trigger_lemma():
    """واحد is 4,242 occurrences in 300K and its own lemma — that is AR012's
    rule, «واحد من أهمّ», scoped out of v6.3 (Ghaida, 2026-12-04). Widening
    the lemma set to reach the «وإحدى» mistag below would pull in all of
    them, which is why that gap is a surface entry instead."""
    assert "واحد" not in SPEC["trigger_lex"]


def test_the_mistag_list_is_one_measured_surface_and_capped():
    """«وإحدى» reads `lex=واحد`, not أحد, so a trigger written on the lemma
    alone misses it silently — 21 occurrences, the forbidden direction.

    Measured 2026-12-06 over all of 300K: the gap is **exactly one surface
    form**, 21 occurrences, every one `lex=واحد`/`pos=noun`. «فإحدى» and
    «واحدى» do not occur at all, so the cap has one slot of room for the ف
    spelling and no more. Same class as v4's `qam.mistagged_surfaces` — a
    bounded surface list correcting a measured CAMeL mistag, not a mechanism.
    """
    assert OVER["mistagged_surfaces"] == ["وإحدى"]
    assert len(OVER["mistagged_surfaces"]) <= 2


def test_the_mistag_is_keyed_on_the_SURFACE_not_the_lemma():
    """The whole point: its lemma is واحد, which is a different word. A
    lemma-keyed entry would either never match or admit AR012 wholesale —
    v6.1's `حراسة` lesson in the other direction."""
    assert all(entry.startswith(("و", "ف")) for entry in OVER["mistagged_surfaces"])


def test_the_genitive_polarity_is_the_deny_list_as_ruled():
    """Ghaida's ruling, 2026-12-05: pass ONLY when the genitive is clearly
    singular; flag otherwise. So the config names the one passing value, and
    an unreadable genitive (`num` = "na" or "-") FLAGS.

    Pinned because getting it wrong is easy and silent in the forbidden
    direction either way: a probe written on 2026-12-06 read «not clearly
    plural» as `{p, d, ?}` and reported 65 misses where there are 39, the 26
    difference being exactly the unreadable ones. In the rule rather than a
    probe, the same slip would silence them."""
    assert SPEC["passing_genitive_num"] == "s"


def _entries(value):
    """Every string that appears as a value or list item, at any depth."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _entries(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _entries(item)


def test_this_rule_carries_no_afal_head_list():
    """His `GH120` IS an eleven-word head list, and that is what bounds his
    recall — CLAUDE.md records eight أفعل heads he misses, and V63-4 found 77
    occurrences on neither list. The genitive test is what replaces it, so a
    head word appearing in this rule's own blocks would mean the mechanism had
    quietly become his, with a longer list. The same guard v4 carries for its
    light nouns and v5 for its الجهة words.

    🔴 **Scoped to this rule's blocks, and it has to be.** The first cut
    searched both whole data files as text and failed on two false positives:
    `أكثر` is v6.2's own trigger lemma, which is legitimate and has nothing to
    do with GH120, and `أهم` matched as a SUBSTRING of `أهمية` in v6.1's
    `forced_afal_lemmas`. Hence entries rather than substrings, and this
    rule's blocks rather than the files — a guard that cannot pass for the
    right reason is worse than no guard.
    """
    mine = set(_entries(SPEC)) | set(_entries(OVER))
    assert [head for head in AFAL_HEADS if head in mine] == []


def test_ahad_is_surface_gated_not_lemma_gated():
    """«أحد» is an ordinary token, so the raw text decides whether the model
    runs. The rule needs the model for the genitive's `num`, exactly as v6.1
    needs it for the target's measure — and that does not make either one
    lemma-gated. `LEMMA_RULE_KEYS` means «cannot know whether a candidate
    exists without the model», which is false here."""
    assert "ahad" not in LEMMA_RULE_KEYS


@pytest.mark.parametrize("key", sorted(ALLOWED_SPEC_KEYS))
def test_every_parameter_is_non_empty(key):
    assert SPEC[key]


# --- V63-9: the trigger, the head and the genitive scan ---------------------
#
# Real CAMeL, in sentence context, because every fact these tests rest on was
# measured that way and an isolated analysis is a different question — the
# repeated lesson behind v2's `تبني` and v6.1's `تضررا`.

from app.engine.analysis import get_pos_and_pattern_in_context  # noqa: E402
from app.engine.rule import is_afal_head, is_ahad_trigger  # noqa: E402
from app.engine.rule_engine import ahad_genitive_index  # noqa: E402
from app.text.preprocessor import preprocess  # noqa: E402

TRIGGER_LEX = SPEC["trigger_lex"]
MISTAGGED = OVER["mistagged_surfaces"]


def analysed(text):
    tokens = preprocess(text)
    return tokens, get_pos_and_pattern_in_context(tokens)


def trigger_at(text, surface, mistagged=MISTAGGED):
    """Does the trigger fire on `surface` in this sentence?"""
    tokens, info = analysed(text)
    hits = [
        index
        for index, word in tokens
        if word == surface
        and is_ahad_trigger(tokens, index, info, TRIGGER_LEX, mistagged)
    ]
    assert any(word == surface for _, word in tokens), f"{surface} not tokenised"
    return bool(hits)


@pytest.mark.parametrize(
    "text, surface",
    [
        ("هذا أحد أهم الكتب في المكتبة", "أحد"),
        ("هي إحدى أكبر الشركات في البلاد", "إحدى"),
        #: the enclitic forms keep the lemma — أحدهم is 197 occurrences in
        #: 300K, so this is not a corner case (V63-2)
        ("قال أحدهم إن الأمر انتهى", "أحدهم"),
        ("زارت إحداها المدينة أمس", "إحداها"),
        #: and the proclitics ride in prc1/prc2 — including `la_emph` on
        #: لإحدى, which V63-2 found and the plan had not expected
        ("لم يحضر لأحد من الضيوف", "لأحد"),
        ("التقى بإحدى الشركات الكبرى", "بإحدى"),
    ],
)
def test_one_lemma_covers_the_trigger_in_context(text, surface):
    assert trigger_at(text, surface) is True


def test_the_waw_ihda_mistag_is_recovered_and_the_list_is_load_bearing():
    """«وإحدى» reads `lex=واحد`, not أحد — 21 occurrences in 300K, every one
    this spelling, and a lemma-only trigger misses all of them silently.

    Both directions are asserted, so the entry cannot become dead weight
    unnoticed and the rule is shown to behave correctly with the list EMPTY,
    losing only the form it recovers — the discipline every override list in
    this project carries."""
    text = "وإحدى أكبر المشكلات هي الطاقة"
    assert trigger_at(text, "وإحدى", MISTAGGED) is True
    assert trigger_at(text, "وإحدى", []) is False


@pytest.mark.parametrize(
    "text, surface",
    [
        #: واحد is its own lemma and 4,242 occurrences — AR012's rule, scoped
        #: out, and the reason the mistag above is a SURFACE entry
        ("جاء رجل واحد فقط إلى الاجتماع", "واحد"),
        ("حضرت امرأة واحدة من القرية", "واحدة"),
        #: the junk the lemma excludes with no list at all — over 1,400
        #: occurrences across the top 40 أحد-shaped forms (V63-2)
        ("تسارعت أحداث المدينة في ذلك اليوم", "أحداث"),
        ("استخدم أحدث الأجهزة في المعمل", "أحدث"),
        ("يسعى إلى إحداث تغيير في النظام", "إحداث"),
    ],
)
def test_the_trigger_excludes_other_lemmas_with_no_word_list(text, surface):
    assert trigger_at(text, surface) is False


def head_of(text, surface):
    tokens, info = analysed(text)
    index = next(i for i, word in tokens if word == surface)
    return is_afal_head(tokens[index][1], info[index])


@pytest.mark.parametrize(
    "text, surface, expected",
    [
        ("هذا أحد أهم الكتب في المكتبة", "أهم", True),
        ("هي إحدى أكبر الشركات في البلاد", "أكبر", True),
        #: أشهر reads as the PLURAL «months» — `lex=شهر`, `num=p` — in all 22
        #: corpus occurrences, every one of them the تفضيل reading (V63-3).
        #: The head test must not look at that, and does not: it reads the
        #: shape, and the genitive is what decides.
        ("وراشد تعد أحد أشهر كتاب الأطفال في البلاد", "أشهر", True),
        #: a definite head is not this construction — أحد governs it directly
        ("زار أحد المستشفيات في المدينة", "المستشفيات", False),
        #: not أفعل-shaped at all — 2,275 of 7,106 occurrences leave here
        ("التقى أحد سكان الحي بالوزير", "سكان", False),
    ],
)
def test_the_head_slot(text, surface, expected):
    assert head_of(text, surface) is expected


def test_an_alif_initial_function_word_is_stopped_by_the_pos_gate():
    """The shape test cannot see these — «أن»، «إلى»، «أو» all open with an
    alif — so the pos deny-list is what stops them, 671 of 7,106 trigger
    occurrences (9.4%). This is why both gates exist."""
    assert head_of("لم يقل أحد أن الأمر انتهى", "أن") is False


def genitive_of(text, head_surface):
    tokens, info = analysed(text)
    head = next(i for i, word in tokens if word == head_surface)
    at = ahad_genitive_index(tokens, head, info)
    return None if at is None else tokens[at][1]


@pytest.mark.parametrize(
    "text, head, expected",
    [
        #: the ordinary case — the genitive is adjacent
        ("هذا أحد أهم الكتب في المكتبة", "أهم", "الكتب"),
        #: a coordinated أفعل head: the genitive is at index+3. `وأبرز` reads
        #: `pos=verb` and `وأخطر` reads `pos=noun` in the same construction,
        #: so these two together are what pin that the scan reads `prc2`.
        ("أحد أهم وأبرز قيم رياضة الجوجيتسو هو الصبر", "أهم", "قيم"),
        ("وهو إحدى أكبر وأخطر الأزمات الاقتصادية في العصر الحديث", "أكبر",
         "الأزمات"),
        #: a cardinal numeral does the same thing, and no `pos` marks it —
        #: أربع comes back `noun_prop` and عشرة comes back `noun`
        ("تعد أحد أهم أربع جزر في العالم من حيث التنوع", "أهم", "جزر"),
        ("يملك أحد أفضل عشرة أندية في القارة", "أفضل", "أندية"),
    ],
)
def test_the_genitive_scan_steps_over_one_token_when_it_must(text, head, expected):
    assert genitive_of(text, head) == expected


def test_the_scan_steps_over_at_most_one_token():
    """Measured: one token is what the corpus shows. Widening it is a rule
    change needing its own pass, so a second coordinated أفعل is NOT skipped
    — «أحد أشهر وأقدم أسواق» is in 300K and stops at the first step."""
    tokens, info = analysed("زار أحد أهم وأبرز وأقدم أسواق المدينة")
    head = next(i for i, word in tokens if word == "أهم")
    assert tokens[ahad_genitive_index(tokens, head, info)][1] == "وأقدم"


# --- V63-10: the decision ---------------------------------------------------


def verdict(text, head_surface, passing_num=SPEC["passing_genitive_num"]):
    """Head -> genitive -> verdict, the way the finder will run it."""
    from app.engine.rule import is_tafdil_genitive

    tokens, info = analysed(text)
    head = next(i for i, word in tokens if word == head_surface)
    at = ahad_genitive_index(tokens, head, info)
    if at is None:
        return None
    return is_tafdil_genitive(info[at], passing_num), tokens[at][1]


@pytest.mark.parametrize(
    "text, head, genitive",
    [
        #: التفضيل governs a plural, so these are the construction — حشو
        ("هذا أحد أهم الأسباب في القضية", "أهم", "الأسباب"),
        ("هي إحدى أكبر الشركات في البلاد", "أكبر", "الشركات"),
        #: 🔑 and the genitive need NOT be definite. V63-3 measured أهم's
        #: genitive bare 58 times against 56 with ال, so requiring the
        #: article would lose about half the real cases — the page's original
        #: «definite plural» framing, corrected on measurement.
        ("يعد أحد أهم أسباب الأزمة الاقتصادية", "أهم", "أسباب"),
        #: reached through the i+3 scan, so the decision and the scan are
        #: wired to each other and not just individually correct
        ("أحد أهم وأبرز قيم رياضة الجوجيتسو هو الصبر", "أهم", "قيم"),
        ("تعد أحد أهم أربع جزر في العالم من حيث التنوع", "أهم", "جزر"),
    ],
)
def test_a_plural_genitive_is_the_tafdil_construction(text, head, genitive):
    assert verdict(text, head) == (True, genitive)


def test_a_singular_genitive_is_an_ordinary_partitive():
    """«أحد أعضاء المجلس» — أعضاء is itself the partitive set, so the إضافة is
    the ordinary *one of the members* and فصيح. This is the one thing that
    passes, and 464 of 7,106 trigger occurrences leave here."""
    assert verdict("التقى أحد أعضاء المجلس بالوزير", "أعضاء") == (False, "المجلس")


@pytest.mark.parametrize("num", ["na", "-", ""])
def test_an_unreadable_genitive_FLAGS(num):
    """Ghaida's ruling, 2026-12-05: pass only when the genitive is CLEARLY
    singular. So "na", "-" and an unanalysed "" all flag.

    This is the polarity v5 chose for `NON_GENITIVE_POS` on the same
    reasoning — an allow-list defaults to silence, and a silent miss is the
    one error this project does not tolerate. It is worth 161 occurrences in
    300K: the deny-list raises 701 flags against the allow-list's 540.

    Pinned with synthetic info because the corpus cannot produce all three
    values on demand, and because reading any of them as singular is the
    exact slip a probe made on 2026-12-06 — it reported 65 misses where
    there are 39, the difference being these."""
    from app.engine.rule import is_tafdil_genitive

    assert is_tafdil_genitive({"num": num}, "s") is True


def test_the_passing_value_comes_from_data_not_from_python():
    """Flip the config and the verdict flips with it, so nothing is hardcoded
    — the behavioural form of v5's V5T-12 proof. A rule that ignored
    `passing_genitive_num` would pass this file's other tests unchanged."""
    text = "التقى أحد أعضاء المجلس بالوزير"
    assert verdict(text, "أعضاء", "s") == (False, "المجلس")
    #: with "p" as the passing value the same sentence flags instead
    assert verdict(text, "أعضاء", "p") == (True, "المجلس")


def test_the_known_gap_is_a_plural_read_singular():
    """🔴 The 2.7% v6.3 ships with, as a sentence rather than a percentage.

    «أحد أبرز فلاسفة ألمانيا» is the construction and must flag; CAMeL reads
    فلاسفة as singular, so the deny-list passes it. 16 of 481 his-list
    occurrences in 300K are this *(13 as first recorded on 2026-12-06 — see
    CLAUDE.md's header for the two errors in that figure)*, and the words carry
    NO plural marker —
    فلاسفة، دور، معارض، كتاب، قيادي، المشتبه — so no surface test can reach
    them. V63-6 already ruled out the ـات/ـين rescue at zero benefit and four
    new false flags.

    Asserted as it behaves, not as it should behave, so the gap is visible in
    the suite instead of only on the page. If an instrument is ever found,
    this test fails and that is the signal."""
    assert verdict("أما مارتن هيدجر أحد أبرز فلاسفة ألمانيا فقد قدم", "أبرز") \
        == (False, "فلاسفة")


# --- V63-11: the seventh rule, wired ----------------------------------------


def ahad_matches(text):
    from app.engine.rule_engine import analyze

    result = analyze(rules_path, whitelist_path, text)
    return [m for m in result["matches"] if m["rule"] == SPEC["rule_id"]]


@pytest.mark.parametrize(
    "text, phrase",
    [
        ("هذا أحد أهم الكتب في المكتبة", "أحد أهم الكتب"),
        ("هي إحدى أكبر الشركات في البلاد", "إحدى أكبر الشركات"),
        #: a bare genitive, which V63-3 measured as half the real cases
        ("يعد أحد أهم أسباب الأزمة الاقتصادية", "أحد أهم أسباب"),
        #: the i+3 scan, so the quote spans FOUR tokens and still has to
        #: slice back to itself out of the original text
        ("أحد أهم وأبرز قيم رياضة الجوجيتسو هو الصبر", "أحد أهم وأبرز قيم"),
        ("تعد أحد أهم أربع جزر في العالم من حيث التنوع", "أحد أهم أربع جزر"),
        #: the «وإحدى» mistag, end to end through the override list
        ("وإحدى أكبر المشكلات هي الطاقة", "وإحدى أكبر المشكلات"),
    ],
)
def test_the_whole_construction_is_quoted(text, phrase):
    """The correction is a DELETION — «أحد أهم الكتب» -> «من أهمّ الكتب» — so
    the genitive belongs in the quote: it is what shows this is التفضيل and
    not an ordinary partitive. The tokens are consecutive even when the scan
    stepped over one, so the highlight is a single span."""
    found = ahad_matches(text)
    assert [m["flagged_phrase"] for m in found] == [phrase]
    assert len(found[0]["spans"]) == 1


@pytest.mark.parametrize(
    "text",
    [
        #: an ordinary partitive — the genitive is singular
        "التقى أحد أعضاء المجلس بالوزير",
        #: a definite head: أحد governs it directly
        "زار أحد المستشفيات في المدينة",
        #: not أفعل-shaped
        "التقى أحد سكان الحي بالوزير",
        #: أحد meaning *anyone*, with no إضافة at all
        "لم يحضر أحد إلى الاجتماع",
        #: واحد is AR012's trigger, not this rule's
        "جاء رجل واحد فقط إلى الاجتماع",
    ],
)
def test_what_the_rule_leaves_alone(text):
    assert ahad_matches(text) == []


def test_the_finder_returns_nothing_when_its_block_is_absent():
    """A config predating this rule keeps working — the same guard every rule
    from v2 onward carries, and the reason the block is read with `.get`."""
    from app.engine.rule_engine import find_ahad_matches

    tokens, info = analysed("هذا أحد أهم الكتب في المكتبة")
    assert find_ahad_matches({}, {}, tokens, info) == []
    assert find_ahad_matches({"ahad": {}}, {}, tokens, info) == []


def test_matches_come_back_in_reading_order_beside_another_rule():
    """`analyze` sorts on the token index before dropping it, so a sentence
    carrying two rules' constructions reports them left to right rather than
    rule by rule — the property v2 established and every rule since inherits."""
    from app.engine.rule_engine import analyze

    text = "كتب المقال بشكل رائع ثم صار أحد أهم الكتب في المكتبة"
    matches = analyze(rules_path, whitelist_path, text)["matches"]
    assert [m["rule"] for m in matches] == ["بشكل", SPEC["rule_id"]]


def test_the_span_slices_back_to_the_flagged_phrase_through_four_tokens():
    """The global guard asserts this for every rule, but the i+3 case is the
    first four-token phrase in the project and the only one where the quote
    is built across a token the scan stepped over — so it is worth its own
    case rather than relying on the parametrized sweep to cover it."""
    from camel_tools.utils.dediac import dediac_ar
    from app.engine.rule_engine import analyze

    text = "أحد أهم وأبرز قيم رياضة الجوجيتسو هو الصبر"
    match = analyze(rules_path, whitelist_path, text)["matches"][0]
    span = match["spans"][0]
    assert dediac_ar(text[span["start"]:span["end"]]) == match["flagged_phrase"]


# --- V63-12: the messages, ruled -------------------------------------------


def test_the_ruled_message_strings():
    """Ghaida's ruling, 2026-12-06: keep the draft as written.

    Pinned exactly, because v6.1's own suggestion string went on naming أقلّ
    for six days after أقلّ left its trigger — a scope change moves every
    sentence that describes the scope, and a message is one of them. With the
    strings pinned here, the next change to this rule's scope fails a test
    instead of leaving a user to read something untrue.

    🔴 **The recorded cost of the suggestion, measured before she ruled:**
    «من» cannot replace «أحد» in at least 17.7% of the flags this rule raises
    — 76 occurrences with a preposition before the trigger and 49 where the
    trigger carries its own بـ/لـ/كـ, out of 707 on 300K. «في أحد أكبر
    السجون» does not become «في من أكبر السجون». So the suggestion names a
    substitution that does not hold for about one flag in six, and that was
    put to her with the numbers. Her call, recorded with its cost rather than
    silently."""
    from app.engine.rule import get_ahad_explanation, get_ahad_suggestion

    assert get_ahad_explanation() == "حشو في «أحد» قبل أفعل التفضيل"
    assert get_ahad_suggestion() == "يمكن استبدال «أحد + أفعل» بـ«من + أفعل»"


# --- the demonstrative step, shipped 2026-12-07 -----------------------------


@pytest.mark.parametrize(
    "text, head, expected",
    [
        #: V63-14's own miss: his regex flagged this and ours passed it, which
        #: is the first ours-pass conflict any V6T-style comparison produced
        ("وأحد أبرز هذه الفنادق في الولايات المتحدة هو الأفضل", "أبرز",
         "الفنادق"),
        #: and the two rows the corpus pass fixes, both on his head list
        ("وقد تبعث رسائل بشأن أحد أبرز تلك الملفات العالقة", "أبرز", "الملفات"),
        ("يعرف الباحثون أحد أكثر هذه التعريفات انتشارا", "أكثر", "التعريفات"),
    ],
)
def test_the_scan_steps_over_a_demonstrative(text, head, expected):
    """«أحد أبرز هذه الفنادق» is the construction — «من أبرز هذه الفنادق» —
    and the plural sits at index+3 with a demonstrative in between, exactly
    as a coordinated أفعل or a cardinal does.

    Scored on its own corpus pass with the shipped scan as the baseline:
    **2 real misses fixed, 0 new misses**, 1 correct pass turned into a flag.
    Unlike the 14 misses that remain, this one had an instrument — `pron_dem`
    is what CAMeL returns — which is why it was fixable at all.

    ✅ **Ghaida's verdict, 2026-12-08: «وأحد أبرز هذه الفنادق» IS a correct
    flag.** Worth recording, because until then the whole change rested on
    Claude's reading of one row — the fix shipped on a diagnosis, and the
    sentence that motivated it had never been ruled on. It is the same gap the
    `سنى` round trip came from: a polarity argument licenses the direction of
    a change, never the claim underneath it."""
    assert genitive_of(text, head) == expected


def test_the_demonstrative_step_does_not_reach_a_singular_genitive():
    """The step moves the target; it does not change the verdict. «أحد أعضاء
    هذا المجلس» still passes, because the word at index+3 is singular too —
    so the scan cannot turn an ordinary partitive into a flag by itself."""
    assert ahad_matches("التقى أحد أعضاء هذا المجلس بالوزير") == []


def test_the_demonstrative_rows_were_misclassified_before_they_were_fixed():
    """🔧 Worth a test because the lesson is about the record, not the code.

    Both sentences the step fixes were filed as *yardstick noise* in the hand
    classification of V63-6's 39 misses — on the reading that a demonstrative
    genitive is not the plural construction. It is: the plural sits behind the
    demonstrative. So the real-miss count was 23 and not 21, and the gap was
    recorded as 2.7% when it was 3.3%.

    A cause can hide inside a misclassification. Had those two rows been read
    correctly, the demonstrative cause would have been visible in the
    decomposition instead of waiting for Nawwaf's regex to find it."""
    assert ahad_matches("وقد تبعث رسائل بشأن أحد أبرز تلك الملفات العالقة")
