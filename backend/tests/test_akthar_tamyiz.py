# -*- coding: utf-8 -*-
"""v6.2 — GH003، «أكثر + تمييز»: the sixth rule's CONFIG ONLY (V62-7).

There is no finder yet. This file holds what the config block can be held to on
its own, and it is where V62-8/9/10's tests belong when they arrive.

The block is deliberately **smaller than the draft on the v6.2 page**, and both
omissions are measurements rather than preferences:

* no `blocking_next_lex` — «أكثر من» is 6,340 of 10,184 trigger occurrences
  (62.3%, a bigger share than GH002's «على الأقل» at 38.5%), and the inherited
  `NON_DESCRIBED_POS` deny-list already stops every one of them, because «من»
  is a `prep`. The gate stops 7,201 occurrences (70.7%) with no new key. V62-4.
* no `blocking_prev_lex` — the token *before* the trigger is flat here
  (`،` 3.1% · من 2.7% · إلى 2.6% · منذ 2.4%). GH002 needed a left check because
  one preceding lemma decided 38.5% of its trigger; GH003 has no such
  concentration, so copying that key would be mechanism for a problem this rule
  does not have. V62-3.

**There is no `whitelist.json["akthar_tamyiz"]` block, and that is deliberate.**
Whether GH003 shares v6.1's `no_afal_lemmas` or gets its own capped list is
Ghaida's call, still open on the v6.2 page. The inherited discipline says the
rule must behave correctly with the block absent, so absent is the right
starting state — not an oversight.

No test in this file reads anything from `doc/`.
"""
import pytest

from app.config import rules_path, whitelist_path
from app.rules.rule_loader import reader

RULES = reader(rules_path)
SPEC = RULES["akthar_tamyiz"]

#: The whole block. A new key cannot appear without being added here first,
#: which is the moment to ask "parameter or answer?" — v4's V4-8 rule, and the
#: reason GH002's own block has the same test.
ALLOWED_SPEC_KEYS = {"rule_id", "trigger_lex", "trigger_proclitic"}


def test_the_block_holds_only_parameters():
    assert set(SPEC) == ALLOWED_SPEC_KEYS


def test_the_trigger_is_the_bare_lemma():
    """`prc0 == "0"` is what makes this the complement of v6.1 rather than a
    second rule competing for the same occurrences — see V62-5's partition
    guard, which starts enforcing that now this block exists."""
    assert SPEC["trigger_lex"] == ["أكثر"]
    assert SPEC["trigger_proclitic"] == "0"


def test_aqall_is_out_of_this_rule_too():
    """أقلّ left BOTH rules on Ghaida's 2026-11-30 ruling: أفعل builds only
    upward, so «أقل + مصدر» has nothing to collapse to. Writing it into GH003's
    trigger would also have re-imported the «وأقل» → `verb`/`قل` lemma gap that
    V62-2 found, which lives entirely on the أقل side."""
    assert "أقل" not in SPEC["trigger_lex"]


def test_the_rule_id_is_distinct_from_every_other():
    """A client tells the rules apart by this string alone (V5T-12), so a sixth
    id that collided with a fifth would be invisible in the response."""
    ids = [spec["rule_id"] for spec in RULES.values()
           if isinstance(spec, dict) and "rule_id" in spec]
    ids += [value for key, value in RULES.items() if key.endswith("rule_id")]
    assert len(ids) == len(set(ids)), ids
    assert SPEC["rule_id"] != RULES["akthar"]["rule_id"]


def test_the_measured_omissions_stay_omitted():
    """The two keys the draft proposed and the corpus removed. If either comes
    back it should come back with a measurement, not by being copied from
    GH002's block — so this test names them rather than only the allow-list."""
    assert "blocking_next_lex" not in SPEC, "«أكثر من» is the pos gate's job — V62-4"
    assert "blocking_prev_lex" not in SPEC, "no left-context concentration — V62-3"


def test_no_override_block_exists_yet():
    """Still absent, and now for a sharper reason — Ghaida's 2026-12-02 ruling.

    The forced list is **shared with v6.1** (read from the `akthar` block), so
    GH003 needs no block for it. The silencing list is **not** shared, and GH003
    has none of its own, so it silences nothing by hand. Giving it one is a
    decision, not a routine edit, which is why this test still stands.
    """
    assert "akthar_tamyiz" not in reader(whitelist_path)


""" the shared forced list — Ghaida's ruling, 2026-12-02 """


def test_the_forced_list_is_shared_with_v61():
    """One list, one cap, one edit. The two rules ask the identical question of
    the identical words, so a duplicate would be a second thing to keep in step
    and a source of drift — دراية was added to v6.1's list on 2026-11-28 and
    must reach GH003 without anyone remembering to copy it."""
    from app.engine.analysis import get_pos_and_pattern_in_context
    from app.engine.rule_engine import find_akthar_tamyiz_matches
    from app.text.preprocessor import preprocess

    overrides = reader(whitelist_path)
    assert "أهمية" in overrides["akthar"]["forced_afal_lemmas"]

    text = "هذا الأمر أكثر أهمية من ذاك"
    tokens = preprocess(text)
    disambiguated = get_pos_and_pattern_in_context(tokens)
    found = find_akthar_tamyiz_matches(RULES, overrides, tokens, disambiguated)
    assert [m["flagged_phrase"] for _, m in found] == ["أكثر أهمية"]

    #: and emptying v6.1's forced list is what silences it — so the flag really
    #: does come from the shared list, not from the measure test
    emptied = dict(overrides)
    emptied["akthar"] = dict(overrides["akthar"], forced_afal_lemmas=[])
    assert find_akthar_tamyiz_matches(RULES, emptied, tokens, disambiguated) == []


def test_nawwafs_own_bad_examples_both_flag():
    """GH003's acceptance floor: his two `examples.bad` from the 222 file.
    «أكثر أهمية» passed before the forced list was shared — a missed عرنجية on
    the rule's own headline example, which is the forbidden direction."""
    from app.engine.rule_engine import analyze

    for text in ["هي أكثر جمالا من أختها.", "هذا الأمر أكثر أهمية من ذاك."]:
        result = analyze(rules_path, whitelist_path, text)
        assert [m["rule"] for m in result["matches"]] == [SPEC["rule_id"]], text


def test_the_silencing_list_is_shared_too():
    """Ghaida's second ruling of 2026-12-02, and it took a draw row to settle.

    This list SILENCES, so a wrong entry is a missed عرنجية — the forbidden
    direction — which is why it was withheld when the forced list was shared.
    What settled it was core draw #23: «المرضى … أكثر عرضة للإصابة», which she
    judged **فصيح** with the note that عرضة does not mean أعرض — the same word
    and the same answer as «الأكثر عرضة». A verdict about a word holds
    whichever trigger precedes it.

    Before this, «أكثر عرضة» flagged while «الأكثر عرضة» was silenced: one
    word, opposite behaviour, because only one rule had a verdict for it.
    """
    from app.engine.analysis import get_pos_and_pattern_in_context
    from app.engine.rule_engine import find_akthar_tamyiz_matches
    from app.text.preprocessor import preprocess

    overrides = reader(whitelist_path)
    assert "عرضة" in overrides["akthar"]["no_afal_lemmas"]

    tokens = preprocess("المرضى أكثر عرضة للإصابة بمضاعفات الربو")
    disambiguated = get_pos_and_pattern_in_context(tokens)
    assert find_akthar_tamyiz_matches(RULES, overrides, tokens, disambiguated) == []

    #: and it is the LIST doing it, not a shape test — empty the list and the
    #: same sentence flags again
    emptied = dict(overrides)
    emptied["akthar"] = dict(overrides["akthar"], no_afal_lemmas=[])
    found = find_akthar_tamyiz_matches(RULES, emptied, tokens, disambiguated)
    assert [m["flagged_phrase"] for _, m in found] == ["أكثر عرضة"]


def test_an_unlisted_word_of_the_same_shape_still_flags():
    """THE POINT OF SHARING A LIST RATHER THAN WIDENING A TEST. عرضة and شهرة
    carry the identical pattern `1ُ2ْ3َةً`; only one is listed, so only one is
    silenced — here as in v6.1."""
    from app.engine.analysis import get_pos_and_pattern_in_context
    from app.engine.rule_engine import find_akthar_tamyiz_matches
    from app.text.preprocessor import preprocess

    tokens = preprocess("هو أكثر شهرة من غيره")
    disambiguated = get_pos_and_pattern_in_context(tokens)
    found = find_akthar_tamyiz_matches(
        RULES, reader(whitelist_path), tokens, disambiguated
    )
    assert [m["flagged_phrase"] for _, m in found] == ["أكثر شهرة"]


""" V62-8 — the trigger and the target: VERIFIED, NOT REBUILT

No new predicate was written, and that is the result rather than a shortcut.
`is_akthar_trigger(pos_pattern_info, trigger_lexes, proclitic)` already takes
the proclitic as a PARAMETER, so v6.1 passes `Al_det` and GH003 passes `"0"`
and the one function serves both. `is_described_target` was already generic.
Writing a second near-identical trigger would have been duplication of the kind
v4's V4-7 and v5's V5T-12 both avoided.

What is left for V62-10 is the finder and its own raw-token pre-check — v6.1's
`AKTHAR_SURFACE` requires ا+ل, so it cannot serve this rule.

These are real-CAMeL tests, because the claim is about what CAMeL returns for
each surface form, not about dict plumbing.
"""

AL_SPEC = RULES["akthar"]


def trigger_hits(text, spec):
    """Every token in `text` that fires `spec`'s trigger, with its target."""
    from app.engine.analysis import get_pos_and_pattern_in_context
    from app.engine.rule import is_akthar_trigger
    from app.text.preprocessor import preprocess

    tokens = preprocess(text)
    words = [word for _, word in tokens]
    disambiguated = get_pos_and_pattern_in_context(tokens)
    hits = []
    for index, word in tokens:
        if is_akthar_trigger(
            disambiguated[index], spec["trigger_lex"], spec["trigger_proclitic"]
        ):
            target = words[index + 1] if index + 1 < len(words) else None
            hits.append((word, target, disambiguated[index + 1]
                         if index + 1 < len(words) else None))
    return hits


@pytest.mark.parametrize(
    "text, trigger, target",
    [
        ("هي أكثر جمالا من أختها", "أكثر", "جمالا"),
        ("وأقل أعداداً وأكثر عفوية", "وأكثر", "عفوية"),
        ("هو أكثرهم شهرة في المجال", "أكثرهم", "شهرة"),
        ("يحتاج بأكثر دقة من ذلك", "بأكثر", "دقة"),
    ],
)
def test_the_trigger_fires_on_every_bare_form(text, trigger, target):
    """One lemma test covers the bare form, its و/ف conjunction, its ب/ل/ك
    preposition and its possessive — because CAMeL puts those in prc2, prc1 and
    enc0, leaving prc0 at "0". Measured over 300K in V62-2; checked here on the
    pipeline's own path.

    `أكثرهم` matters: the possessive forms are ~125 corpus occurrences and most
    are real حشو («أكثرهم شهرة» → «أشهرهم»), so a `$`-anchored surface trigger
    would have thrown them away.
    """
    hits = trigger_hits(text, SPEC)
    assert [(t, g) for t, g, _ in hits] == [(trigger, target)]


@pytest.mark.parametrize("text", ["الحل الأكثر وضوحا", "الأكثرية صوتت لصالح القرار"])
def test_the_trigger_does_not_fire_on_v61s_forms_or_the_other_lemma(text):
    """«الأكثر» carries prc0 = Al_det, so the proclitic test excludes it;
    «الأكثرية» has lex = أكثرية, so the lemma test does. Two independent
    guards, which is why neither rule needs a word list."""
    assert trigger_hits(text, SPEC) == []


def test_the_two_rules_fire_on_disjoint_tokens_in_one_sentence():
    """The partition V62-5 guards, exercised on a real sentence rather than on
    config: the same function, two proclitics, no token answering to both."""
    text = "الحل الأكثر وضوحا يحتاج أكثر من محاولة"
    bare = [t for t, _, _ in trigger_hits(text, SPEC)]
    al = [t for t, _, _ in trigger_hits(text, AL_SPEC)]
    assert bare == ["أكثر"]
    assert al == ["الأكثر"]
    assert set(bare) & set(al) == set()


def test_the_inert_entry_is_rejected_by_the_LEMMA_not_the_proclitic():
    """🔴 An asymmetry worth pinning. `UNANALYSED` carries `prc0 == "0"`, which
    is exactly GH003's trigger proclitic — so for this rule the proclitic test
    says YES and only the lemma test rejects it. v6.1 is rejected by both.

    Consequence: if the lemma test were ever weakened or reordered, GH003 would
    fire on every token CAMeL failed to analyse, while v6.1 stayed safe. That
    is the kind of difference that does not show up until a corpus run.
    """
    from app.engine.analysis import UNANALYSED
    from app.engine.rule import is_akthar_trigger

    assert UNANALYSED["prc0"] == SPEC["trigger_proclitic"]
    assert not is_akthar_trigger(
        UNANALYSED, SPEC["trigger_lex"], SPEC["trigger_proclitic"]
    )
    #: and the proclitic alone would have let it through
    assert UNANALYSED["lex"] not in SPEC["trigger_lex"]


""" the target is the adjacent token, and the inherited gates already carry it """


def test_the_pos_gate_stops_akthar_min_with_no_new_key():
    """«أكثر من» is 62.3% of the trigger (V62-3) and needs no mechanism of its
    own: «من» is a `prep`, so `NON_DESCRIBED_POS` denies it. This is why the
    config block has no `blocking_next_lex` (V62-4)."""
    from app.engine.rule import is_described_target

    hits = trigger_hits("زار المدينة أكثر من مرة", SPEC)
    assert [(t, g) for t, g, _ in hits] == [("أكثر", "من")]
    assert not is_described_target(hits[0][2])


def test_the_accusative_test_already_stops_the_fixed_phrase():
    """«أكثر فأكثر» — 59 corpus occurrences — is NOT stopped by the pos gate,
    because CAMeL reads `فأكثر` as `adj`. It is stopped one step later by the
    inherited accusative-ending test: a تمييز is منصوب and writes its ending
    (ا ة ء ى), and `فأكثر` ends in ر.

    So the third fixed phrase costs GH003 nothing either, and it costs it
    nothing *by inheritance* — worth a test, because the next person to read
    «the pos gate handles the fixed phrases» would be wrong about this one.
    """
    from app.engine.morphology import has_afal_form
    from app.engine.rule import is_described_target

    hits = trigger_hits("يقضي وقتا أكثر فأكثر في العمل", SPEC)
    first = next(h for h in hits if h[0] == "أكثر")
    assert first[1] == "فأكثر"
    assert is_described_target(first[2]), "the pos gate does NOT stop it"
    assert not has_afal_form(
        first[2]["raw_pattern"], first[2]["lex"], (), "فأكثر", (), first[2]["prc1"]
    )


@pytest.mark.parametrize(
    "text, target, expected",
    [
        ("هي أكثر جمالا من أختها", "جمالا", True),
        ("هو أكثرهم شهرة في المجال", "شهرة", True),
        ("يحتاج بأكثر دقة من ذلك", "دقة", True),
        ("وأقل أعداداً وأكثر عفوية", "عفوية", False),
    ],
)
def test_has_afal_form_needs_no_change_for_this_rule(text, target, expected):
    """The decision layer is reused unchanged — `has_afal_form` with v6.1's own
    two lists. جمالا → أجمل، شهرة → أشهر، دقة → الأدقّ all read measure I;
    عفوية is silenced by the ـية test, matching Ghaida's 2026-11-28 ruling.
    """
    from app.engine.morphology import has_afal_form

    overrides = reader(whitelist_path)["akthar"]
    hits = trigger_hits(text, SPEC)
    info = hits[0][2]
    assert hits[0][1] == target
    assert (
        has_afal_form(
            info["raw_pattern"],
            info["lex"],
            overrides["forced_afal_lemmas"],
            target,
            overrides["no_afal_lemmas"],
            info["prc1"],
        )
        is expected
    )


def test_the_definite_target_test_reaches_this_rule_too():
    """Shared decision layer, shared fix. The fault was found on THIS rule's
    draw — «أكثر الأعضاء إسهاما» is an إضافة, and the rule reads index+1, so
    it quoted «أكثر الأعضاء». It is 3.2% of the bare trigger against 0.4% of
    v6.1's, which is why it surfaced here first and is fixed in both."""
    from app.engine.rule_engine import analyze

    assert analyze(rules_path, whitelist_path, "أكثر الأعضاء إسهاما في العمل")[
        "matches"
    ] == []
    #: the indefinite construction is untouched
    assert [
        m["flagged_phrase"]
        for m in analyze(rules_path, whitelist_path, "هي أكثر جمالا من أختها")[
            "matches"
        ]
    ] == ["أكثر جمالا"]
