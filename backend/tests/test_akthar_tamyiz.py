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
    draw — «أكثر الأعضاء إسهاما» is an إضافة, and the rule read index+1, so it
    quoted «أكثر الأعضاء». 522 occurrences of the bare trigger against 0 of
    v6.1's, which is why it surfaced here and is wired in both.

    🔻 **Ghaida ruled 2026-12-05 that the definite إضافة flags**, so the
    determiner test no longer decides this sentence: the target MOVES to
    index+2 and the decision runs there. This sentence is still silent, and the
    reason has changed — `إسهاما` is measure IV, so it has no أفعل of its own.
    Worth stating plainly, because the sentence this file has used as the
    determiner test's example was never a حشو case: the 37 flags that gate was
    recorded as removing were the HEAD word flagging under the wrong quote, not
    a تمييز being judged. `test_the_definite_idafa_is_judged_at_the_tamyiz`
    below is what pins the ruling."""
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


# --- the إضافة head the determiner test cannot see (2026-12-05) ---


@pytest.mark.parametrize(
    "text, phrase",
    [
        #: Ghaida's verdicts, 2026-12-05. All three are حشو, so the fix
        #: re-quotes rather than silencing — silencing would turn three false
        #: flags into three missed عرنجية.
        ("يُعدّ من أكثر قادتها دهاء في تاريخها", "أكثر قادتها دهاء"),      # من أدهى قادتها
        ("كانت من أكثر سنواتها حرا على الإطلاق", "أكثر سنواتها حرا"),      # أحر سنواتها
        ("وهو أكثر جنرالاتها مهارة في الميدان", "أكثر جنرالاتها مهارة"),   # أمهر جنرالاتها
    ],
)
def test_an_idafa_head_moves_the_target_to_the_tamyiz(text, phrase):
    """«أكثر قادتها دهاء» — أكثر heads an إضافة, so the تمييز sits at index+2.

    The rule used to quote «أكثر قادتها», leaving the word it objects to
    outside the highlight. Neither of the two tests that exist for this shape
    can see it: a possessive pronoun makes a noun definite WITHOUT the article,
    so `prc0` is "0" and the determiner test passes it, and the 3fs ـها ends in
    ا — the same letter an accusative tanwin is written with — so the
    `TAMYIZ_ENDINGS` test passes it too.

    3 of 985 flags on 300K, measured; v6.1 is 0 of 558, because الأكثر carries
    the article and cannot head an إضافة in this construction."""
    from app.engine.rule_engine import analyze

    matches = [
        m for m in analyze(rules_path, whitelist_path, text)["matches"]
        if m["rule"] == "أكثر"
    ]
    assert [m["flagged_phrase"] for m in matches] == [phrase]
    #: one span over all three tokens, not two with a hole at the مضاف إليه
    assert len(matches[0]["spans"]) == 1
    span = matches[0]["spans"][0]
    assert text[span["start"]:span["end"]] == phrase


def test_the_requote_still_obeys_the_decision_layer():
    """Moving the target does not bypass any test — it relocates them.

    «أكثر حركاتها المعادية» is the fifth corpus occurrence of the shape, and
    the word at index+2 is DEFINITE, so the determiner test silences it where
    before the rule flagged «أكثر حركاتها». The re-quote therefore removes a
    false flag as well as correcting three spans."""
    from app.engine.rule_engine import analyze

    assert [
        m for m in analyze(
            rules_path, whitelist_path, "ارتكبت أكثر حركاتها المعادية للإنسانية"
        )["matches"] if m["rule"] == "أكثر"
    ] == []


@pytest.mark.parametrize(
    "word",
    #: an accusative تمييز writes its tanwin as ا, so these END in a pronoun
    #: suffix by coincidence — which is why the surface pronoun paradigm alone
    #: was unusable and the PLURAL MARKER is the load-bearing half.
    ["حرمانا", "جنونا", "عنفوانا", "حزنا", "يمينا", "رفاها",
     #: and a singular ـة noun with a real clitic is not a plural إضافة head
     "قوتها", "أختها",
     #: ordinary targets, judged on both sides
     "شهرة", "عرضة", "دولة", "مهارة", "دهاء", "حرا"],
)
def test_the_idafa_test_does_not_fire_on_a_real_tamyiz(word):
    """Measured over the 1,543 flags both أفعل rules raise on 300K: the shape
    matches exactly 5 targets and no real تمييز. The three principled fields
    were tried first and all three are unusable — `stt` fires on a third of
    all flags, `enc0` reads `3ms_poss` on ordinary ـة-final تمييز and `0` on
    رهاناتها, and `PRONOUN_SUFFIXES` alone hits the ـاً-final words above."""
    from app.engine.rule import is_idafa_head

    assert is_idafa_head(word, {"prc0": "0", "prc1": "0"}) is False


def test_the_idafa_test_reads_the_surface_plural_marker():
    from app.engine.rule import is_idafa_head

    bare = {"prc0": "0", "prc1": "0"}
    assert all(is_idafa_head(w, bare) for w in
               ("قادتها", "سنواتها", "جنرالاتها", "رهاناتها", "حركاتها"))
    #: and the article is the other spelling of the same thing
    assert is_idafa_head("الأعضاء", {"prc0": "Al_det", "prc1": "0"}) is True


def test_a_prepositional_head_is_not_an_idafa_head():
    """«تمسّكوا أكثر بسلميتهم وصوابية» — أكثر is adverbial, and the بـ phrase
    is its own complement, not a مضاف إليه. The surface shape matches
    (سلميت+هم), so without the `prc1` guard the re-quote would step past the
    very test that silences it and judge the next word instead.

    3 of the 13 corpus occurrences of the shape are this — بكوني، بسلميتهم،
    لتخزينه — all inert today, excluded deliberately rather than by luck."""
    from app.engine.rule import is_idafa_head
    from app.engine.rule_engine import analyze

    #: the surface shape alone does match, which is why the guard is needed
    assert is_idafa_head("بسلميتهم", {"prc0": "0", "prc1": "0"}) is True
    #: but the real token carries the preposition, so the predicate says no
    assert is_idafa_head("بسلميتهم", {"prc0": "0", "prc1": "bi_prep"}) is False
    assert [
        m for m in analyze(
            rules_path, whitelist_path, "يحثهم على التمسك أكثر بسلميتهم وصوابية خياراتهم"
        )["matches"] if m["rule"] == "أكثر"
    ] == []


@pytest.mark.parametrize(
    "text, expected",
    [
        #: Ghaida's ruling, 2026-12-05: the definite إضافة flags, judged at the
        #: تمييز. Every flagging word here is one she has already confirmed
        #: حشو on v6.1's or v6.2's own review — فقرا، شهرة، وضوحا، غباء.
        ("هم أكثر الناس فقرا في المنطقة", "أكثر الناس فقرا"),
        ("وهو أكثر الكتاب شهرة في مصر", "أكثر الكتاب شهرة"),
        #: the بـ rides on the TRIGGER here, not on the مضاف إليه, so the
        #: quote keeps it — a real corpus sentence, not a constructed one
        ("أريد أن أقول بأكثر الطرق وضوحا ولا لبس فيها", "بأكثر الطرق وضوحا"),
        ("أحد أكثر الناس غباء في واشنطن", "أكثر الناس غباء"),
        #: and the decision layer still runs at the new position, so a تمييز
        #: with no أفعل of its own keeps passing — measures IV and VIII here
        ("أكثر الأعضاء إسهاما في العمل", None),
        ("كان أكثر الطلاب اجتهادا في الصف", None),
        #: «في أكثر الأحيان كان…» — أكثر is not heading a تفضيل at all, and the
        #: accusative-ending test catches it at index+2 with no new mechanism
        ("في أكثر الأحيان كان الأمر صعبا", None),
    ],
)
def test_the_definite_idafa_is_judged_at_the_tamyiz(text, expected):
    from app.engine.rule_engine import analyze

    phrases = [
        m["flagged_phrase"]
        for m in analyze(rules_path, whitelist_path, text)["matches"]
        if m["rule"] == "أكثر"
    ]
    assert phrases == ([expected] if expected else [])


def test_the_article_and_the_pronoun_are_one_question():
    """One entry point, so a caller cannot ask half of it. The two spellings of
    a definite مضاف إليه reached the rule on opposite days and are the same
    construction, which is why `is_idafa_head` carries both rather than the
    finder testing `prc0` beside it."""
    from app.engine.rule import is_idafa_head

    assert is_idafa_head("الأعضاء", {"prc0": "Al_det", "prc1": "0"}) is True
    assert is_idafa_head("قادتها", {"prc0": "0", "prc1": "0"}) is True
    #: a preposition means أكثر is not heading the إضافة at all, either way
    assert is_idafa_head("بالأعضاء", {"prc0": "Al_det", "prc1": "bi_prep"}) is False


def test_a_plural_verb_at_the_target_is_not_a_tamyiz():
    """«أكثر العلماء ذهبوا إلى أن الحدود كفارة» — *most scholars held that…*,
    an ordinary Arabic sentence and not this construction. Ghaida judged it a
    false flag on 2026-12-06, in the 103-row إضافة re-quote review.

    The accusative-ending test cannot reach it on its own: a 3mp perfect ends
    in وا and `TAMYIZ_ENDINGS` reads that ا as a tanwīn fatḥ. So this is the
    one place `has_afal_form` consults `pos`, and the condition is what keeps
    the test from taking real تمييز — see the test below."""
    from app.engine.morphology import has_afal_form
    from app.engine.rule_engine import analyze

    assert has_afal_form("1َ2َ3ُوا", "ذهب", surface="ذهبوا", pos="verb") is False
    assert [
        m for m in analyze(
            rules_path, whitelist_path,
            "قال القاضي عياض: أكثر العلماء ذهبوا إلى أن الحدود كفارة",
        )["matches"] if m["rule"] == "أكثر"
    ] == []


def test_the_plural_verb_test_is_gated_on_pos_because_a_tamyiz_can_end_that_way():
    """`نموا` and `صحوا` are real تمييز of a weak-final root, and they end in
    وا exactly like a 3mp perfect — so the bare ending test would silence
    them. `pos` separates the two cases, and it is the whole reason the test
    is safe: measured 2026-12-06 over all 1,543 flags both أفعل rules raise on
    300K plus the 103 re-quote rows, six targets end in وا — five read `verb`
    and are false flags, while نموا reads `noun` and keeps its flag.

    «الأكثر صحواً» is the fifth, and it reads `verb` although it is a real
    تمييز. Ghaida ruled it valid on 2026-12-06 — «الأصحّ» does not mean صحوا —
    so silencing it costs nothing, which is what makes the whole test free
    rather than a trade against the invariant."""
    from app.engine.morphology import has_afal_form
    from app.engine.rule_engine import analyze

    #: the same ending, read as a noun, still answers yes
    assert has_afal_form("1ُ2ُوّاً", "نمو", surface="نموا", pos="noun") is True
    assert [
        m["flagged_phrase"] for m in analyze(
            rules_path, whitelist_path, "الدول الأكثر نموا في العالم"
        )["matches"] if m["rule"] == "الأكثر"
    ] == ["الأكثر نموا"]
    #: and v6.1's own side of it goes silent
    assert [
        m for m in analyze(
            rules_path, whitelist_path,
            "كنت في هذه المجموعة نبتة نشاز لأني الأكثر صحواً بسبب قدومي المتأخر",
        )["matches"] if m["rule"] == "الأكثر"
    ] == []
