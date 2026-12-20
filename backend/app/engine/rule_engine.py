import re

from app.rules.rule_loader import reader
from app.text.preprocessor import align_tokens, preprocess
from app.engine.analysis import (
    get_pos_and_pattern_in_context,
    has_noun_reading,
    has_verb_reading,
)
from app.engine.tags import (
    ALIF_FORMS,
    BI_PREP,
    CARDINALS,
    EXISTENCE_FRAME_VERBS,
    NON_WAHID_GENITIVE_POS,
    NOUN,
    PRON_DEM,
    QUOTE_MARKS,
    SENTENCE_END,
    VERB,
    WAW_PROCLITICS,
)
from app.engine.rule import (
    complement_head_index,
    is_akthar_trigger,
    is_akthar_blocked,
    is_idafa_head,
    is_described_target,
    get_akthar_explanation,
    get_akthar_suggestion,
    get_akthar_tamyiz_explanation,
    get_akthar_tamyiz_suggestion,
    is_afal_head,
    is_ahad_trigger,
    is_tafdil_genitive,
    get_ahad_explanation,
    get_ahad_suggestion,
    is_wahid_trigger,
    is_non_afal_head,
    get_wahid_explanation,
    get_wahid_suggestion,
    is_hunak_place,
    is_hunak_framed,
    is_hunak_subject,
    seeks_subject,
    is_negated_event,
    is_relative_min,
    is_resumed_min,
    may_hide_a_verb,
    get_hunak_explanation,
    get_hunak_suggestion,
    is_qam_trigger,
    is_duty_noun,
    is_licensed_pair,
    is_result_noun,
    get_explanation,
    get_qam_explanation,
    get_qam_suggestion,
    get_suggestion,
    get_tam_explanation,
    get_tam_suggestion,
    describes_shakl,
    is_phrase_whitelisted,
    is_whitelisted_lemma,
    is_force_excluded,
    is_tam_trigger,
    is_qabl_trigger,
    has_qabl_genitive,
    get_qabl_explanation,
    get_qabl_suggestion,
    is_in_waw_chain,
    is_force_intransitive_masdar,
)
from app.engine.derivation import derive_base_verb, is_trusted_derivation
from app.engine.morphology import has_afal_form
from app.engine.dictionary import is_masdar, is_transitive_verb
from app.engine.match import build_match, build_response, spans_for

MAX_SKIP_TOKENS = 3
QAM_MAX_SKIP_TOKENS = 6
ASIDE_DELIMITERS = {"(": ")", "[": "]", "«": "»", "-": "-", "—": "—", "،": "،"}
ASIDE_MAX_TOKENS = 8


def _closing_index(tokens, opener_index, closer):
    limit = min(opener_index + 1 + ASIDE_MAX_TOKENS, len(tokens))
    for index in range(opener_index + 1, limit):
        if tokens[index][1] == closer:
            return index
    return None


def next_target_index(tokens, index):
    position = index + 1
    skipped = 0

    while position < len(tokens) and skipped < MAX_SKIP_TOKENS:
        word = tokens[position][1]

        closer = ASIDE_DELIMITERS.get(word)
        if closer is not None:
            closing = _closing_index(tokens, position, closer)
            if closing is not None:
                position = closing + 1
                skipped += 1
                continue

        if word.isalpha():
            return position

        position += 1
        skipped += 1

    return None


def qam_complement_index(
    tokens, index, disambiguated, max_skip=QAM_MAX_SKIP_TOKENS, proclitic=BI_PREP
):
    limit = min(index + 1 + max_skip, len(tokens))
    for position in range(index + 1, limit):
        if tokens[position][1] in SENTENCE_END:
            return None
        if disambiguated[position].get("prc1") == proclitic:
            return position

    return None


#: Where the إضافة's genitive sits after an أفعل head — not always i+1. Two
#: shapes put it one token further on, and both were silent misses while the
#: scan read the adjacent token only (V63-6):
#:
#:     أحد أهم «وأبرز» قيم رياضة الجوجيتسو     a coordinated أفعل head
#:     أحد أهم «أربع» جزرٍ في العالم            a cardinal numeral
#:     وأحد أبرز «هذه» الفنادق في الولايات      a demonstrative
#:
#: Measured over 300K on 2026-12-06, scoring both scans on ONE pass so the
#: comparison is not two runs apart: the scan moves 11 occurrences, **fixes 8
#: misses, creates 0 new misses and 0 new false flags**. The broken-plural
#: class is byte-identical either way, because neither shape occurs in it.
#: It steps over at most ONE token, because that is what the corpus shows;
#: widening it further is a separate measurement on its own pass.
#:
#: 🔴 `prc2` identifies the coordinated head, never `pos`. «وأبرز» comes back
#: `verb` and «وأخطر» comes back `noun` in the same construction, so a pos
#: test would catch one and miss the other. `WAW_PROCLITICS` already
#: enumerates all three values CAMeL uses for one و — v2's own و-chain lesson
#: arriving in a different rule.
#:
#: The DEMONSTRATIVE member shipped later, 2026-12-07, and it was found the
#: hard way: by Nawwaf's regex catching «وأحد أبرز هذه الفنادق» on V63-14's
#: natural draw, where our rule passed it. Scored on its own pass against the
#: shipped scan as the baseline — **2 real misses fixed, 0 new misses**, and
#: 1 correct pass turned into a flag (a broken-plural head whose word at i+3
#: reads `na`), which is the tolerated direction. His-list misses 18 -> 16.
#:
#: 🔧 It also corrected the record rather than only the code: both rows it
#: fixes had been filed as yardstick noise in the hand classification of
#: V63-6's misses, which is why the gap was recorded as 2.7% instead of 3.3%.
#: A cause can hide inside a misclassification — see CLAUDE.md's header.
def ahad_genitive_index(tokens, head_index, disambiguated):
    at = head_index + 1
    if at >= len(tokens):
        return None

    info = disambiguated[at]
    lex = info["lex"]
    coordinated = info.get("prc2") in WAW_PROCLITICS and lex.startswith(ALIF_FORMS)
    if coordinated or lex in CARDINALS or info["pos"] == PRON_DEM:
        at += 1

    return at if at < len(tokens) else None


def find_bshakl_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    trigger_word = rules["trigger_word"]
    rule_id = rules.get("bshakl_rule_id", trigger_word)
    matches = []

    for index, word in tokens:
        if not word.endswith(trigger_word):
            continue

        target_idx = next_target_index(tokens, index)
        if target_idx is None:
            continue

        is_phrase, _ = is_phrase_whitelisted(
            tokens, target_idx, whitelist["whitelisted_phrases"]
        )
        if is_phrase:
            continue

        info = disambiguated[target_idx]

        if is_whitelisted_lemma(info["lex"], whitelist["whitelisted_lemmas"]):
            continue

        if is_force_excluded(info["lex"], whitelist["force_excluded_lemmas"]):
            continue

        if not describes_shakl(info):
            continue

        matches.append(
                (
                    index,
                    build_match(
                        word,
                        tokens[target_idx][1],
                        rule_id,
                        get_explanation(),
                        get_suggestion(),
                        spans_for(token_spans, [index, target_idx]),
                    ),
                )
            )

    return matches


def masdar_target_index(tokens, index, disambiguated):
    fallback = None
    position = index + 1
    seen = 0

    while position < len(tokens) and seen < MAX_SKIP_TOKENS:
        word = tokens[position][1]

        if word in SENTENCE_END:
            break
        if disambiguated[position].get("pos") == VERB:
            break

        if word.isalpha():
            if disambiguated[position].get("pos") == NOUN:
                return position
            if fallback is None:
                fallback = position
            seen += 1
        else:
            seen += 1

        position += 1

    return fallback


def find_tam_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    trigger_lex = rules.get("tam_trigger_lex")
    if not trigger_lex:
        return []

    rule_id = rules.get("tam_rule_id", trigger_lex)
    force_derived = whitelist.get("force_derived_verbs", {})
    force_intransitive = whitelist.get("force_intransitive_verbs", [])
    force_not_masdar = whitelist.get("force_not_masdar", [])
    force_intransitive_masdars = whitelist.get("force_intransitive_masdars", [])
    matches = []

    for index, word in tokens:
        if not is_tam_trigger(disambiguated[index], trigger_lex):
            continue

        target_idx = masdar_target_index(tokens, index, disambiguated)
        if target_idx is None:
            continue

        if is_in_waw_chain(tokens, target_idx, disambiguated):
            continue

        target = tokens[target_idx][1]

        if is_masdar(target, force_not_masdar) is False:
            continue

        if is_force_intransitive_masdar(target, force_intransitive_masdars):
            continue

        verb, status = derive_base_verb(target, force_derived)

        if not is_trusted_derivation(status):
            continue

        if is_transitive_verb(verb, force_intransitive):
            matches.append(
                (
                    index,
                    build_match(
                        word,
                        target,
                        rule_id,
                        get_tam_explanation(),
                        get_tam_suggestion(),
                        spans_for(token_spans, [index, target_idx]),
                    ),
                )
            )

    return matches


def find_qam_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    spec = rules.get("qam") or {}
    trigger_lexes = spec.get("trigger_lex")
    if not trigger_lexes:
        return []

    proclitic = spec.get("complement_proclitic", BI_PREP)
    max_skip = spec.get("complement_max_skip", QAM_MAX_SKIP_TOKENS)

    rule_id = spec.get("rule_id", trigger_lexes[0])

    overrides = whitelist.get("qam") or {}
    mistagged = overrides.get("mistagged_surfaces", [])
    result_nouns = overrides.get("result_nouns", [])
    licensed_pairs = overrides.get("licensed_pairs", {})
    duty_nouns = overrides.get("duty_nouns", [])
    matches = []

    for index, _ in tokens:
        if not is_qam_trigger(tokens, index, disambiguated, trigger_lexes, mistagged):
            continue

        complement = qam_complement_index(
            tokens, index, disambiguated, max_skip, proclitic
        )
        if complement is None:
            continue

        if is_in_waw_chain(tokens, complement, disambiguated):
            continue

        head = complement_head_index(disambiguated, complement)

        if is_result_noun(disambiguated, head, result_nouns):
            continue

        if is_licensed_pair(disambiguated, head, licensed_pairs):
            continue

        if is_duty_noun(disambiguated, head, duty_nouns):
            continue

        matches.append(
            (
                index,
                build_match(
                    tokens[index][1],
                    tokens[complement][1],
                    rule_id,
                    get_qam_explanation(),
                    get_qam_suggestion(),
                    spans_for(token_spans, [index, complement]),
                ),
            )
        )

    return matches


def find_qabl_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    spec = rules.get("qabl") or {}
    prep_lex = spec.get("trigger_prep_lex")
    head_surface = spec.get("trigger_head_surface")
    if not prep_lex or not head_surface:
        return []

    rule_id = spec.get("rule_id", prep_lex + " " + head_surface)
    matches = []

    for index, word in tokens:
        if not is_qabl_trigger(tokens, index, disambiguated, prep_lex, head_surface):
            continue

        if not has_qabl_genitive(tokens, index + 1, disambiguated, head_surface):
            continue

        head = tokens[index + 1][1]
        if head == head_surface:
            trigger, target = word + " " + head, tokens[index + 2][1]
            covered = [index, index + 1, index + 2]
        else:
            trigger, target = word, head
            covered = [index, index + 1]

        matches.append(
            (
                index,
                build_match(
                    trigger,
                    target,
                    rule_id,
                    get_qabl_explanation(),
                    get_qabl_suggestion(),
                    spans_for(token_spans, covered),
                ),
            )
        )

    return matches


LEMMA_RULE_KEYS = ("tam_trigger_lex", "qam")

#: Deliberately WIDER than `is_akthar_trigger`: it keeps the ال/لل spellings
#: and the و ف ب ل ك prefixes but does not anchor the end, so «الأكثرية» also
#: reaches the lemma test instead of being dropped before the model runs. A
#: cheap pre-check that is narrower than the thing it gates fails invisibly.
AKTHAR_SURFACE = re.compile(r"^[وف]?(?:[بلك]?ال|لل)[اأ](?:كثر|قل)")


def has_akthar_candidate(rules, tokens):
    spec = rules.get("akthar") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(AKTHAR_SURFACE.match(word) for _, word in tokens)


def find_akthar_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    spec = rules.get("akthar") or {}
    trigger_lexes = spec.get("trigger_lex")
    proclitic = spec.get("trigger_proclitic")
    if not trigger_lexes or not proclitic:
        return []

    rule_id = spec.get("rule_id", trigger_lexes[0])
    blocking_lex = spec.get("blocking_prev_lex")
    overrides = whitelist.get("akthar") or {}
    forced_lemmas = overrides.get("forced_afal_lemmas", [])
    no_afal_lemmas = overrides.get("no_afal_lemmas", [])
    matches = []

    for index, word in tokens:
        if not is_akthar_trigger(disambiguated[index], trigger_lexes, proclitic):
            continue

        # «على الأقل» is the fixed adverbial *at least*, not this construction
        if blocking_lex and is_akthar_blocked(disambiguated, index, blocking_lex):
            continue

        target_index = index + 1
        if target_index >= len(tokens):
            continue

        target_info = disambiguated[target_index]
        if not is_described_target(target_info):
            continue

        if not has_afal_form(
            target_info["raw_pattern"],
            target_info["lex"],
            forced_lemmas,
            tokens[target_index][1],
            no_afal_lemmas,
            target_info["prc1"],
            target_info["prc0"],
            target_info["pos"],
        ):
            continue

        matches.append(
            (
                index,
                build_match(
                    word,
                    tokens[target_index][1],
                    rule_id,
                    get_akthar_explanation(),
                    get_akthar_suggestion(),
                    spans_for(token_spans, [index, target_index]),
                ),
            )
        )

    return matches


#: GH003's bare trigger. v6.1's AKTHAR_SURFACE requires ا+ل, so it cannot serve
#: this rule — one proclitic letter is all this shape allows, which is exactly
#: what keeps the two rules' surface sets disjoint (0 of 12,299 overlap in 300K,
#: V62-2). Deliberately WIDER than the lemma test it gates: no trailing anchor,
#: so «أكثرية» and «أكثرها» reach `is_akthar_tamyiz` and are rejected there on
#: the lemma rather than dropped here. A pre-check narrower than the thing it
#: gates fails invisibly, because the guarded code never runs.
AKTHAR_TAMYIZ_SURFACE = re.compile(r"^[وفبلك]?[اأ]كثر")


def has_akthar_tamyiz_candidate(rules, tokens):
    spec = rules.get("akthar_tamyiz") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(AKTHAR_TAMYIZ_SURFACE.match(word) for _, word in tokens)


def find_akthar_tamyiz_matches(
    rules, whitelist, tokens, disambiguated, token_spans=None
):
    """GH003 — «أكثر + تمييز», the sixth rule.

    The same shape as `find_akthar_matches` with two steps absent, each because
    a corpus pass said so rather than to save code:

    * **no blocking check.** The token before the trigger is flat here
      (`،` 3.1% · من 2.7% · إلى 2.6%), so there is no «على الأقل» equivalent to
      exclude. GH002 needs one because a single preceding lemma decides 38.5%
      of its trigger. V62-3.
    * **no «من» exclusion.** «أكثر من» is 62.3% of this trigger, and the pos
      gate already denies it because «من» is a `prep`. V62-4.

    **Both override lists are shared with v6.1**, read from the `akthar` block.
    Ghaida ruled them one at a time on 2026-12-02 and they went the same way in
    the end, but for different reasons worth keeping apart:

    * `forced_afal_lemmas` only ever ADDS a flag, so a wrong entry is a false
      flag — the tolerated direction. Without it this rule missed «أكثر أهمية»,
      one of Nawwaf's own two canonical bad examples: أهمية reads measure IV,
      so only the forced list rescues it.
    * `no_afal_lemmas` SILENCES, so a wrong entry is a missed عرنجية — the
      forbidden direction, which is why it was withheld until she ruled on it
      separately. Her GH003 draw verdict settled it: «أكثر عرضة» is فصيح, the
      same word and the same answer as «الأكثر عرضة», so a verdict about a word
      holds whichever trigger precedes it.

    Shared rather than duplicated because both rules ask the **identical
    question of the identical words**. Two copies would be two things to keep in
    step, two caps, and one source of drift — `دراية` was added on 2026-11-28
    and reaches this rule without anyone remembering to copy it.

    One consequence to state rather than discover: the cap on `no_afal_lemmas`
    now governs **both** rules, so filling it is a finding about the shared أفعل
    premise rather than about one construction. That follows from the lists
    answering one question, which is the same reason sharing them is right.
    """
    spec = rules.get("akthar_tamyiz") or {}
    trigger_lexes = spec.get("trigger_lex")
    proclitic = spec.get("trigger_proclitic")
    #: `proclitic is None`, not `not proclitic` — this rule's value is the
    #: STRING "0", and a falsy test would be a coin-flip away from disabling
    #: the whole rule silently if it were ever written as 0 or "".
    if not trigger_lexes or proclitic is None:
        return []

    rule_id = spec.get("rule_id", trigger_lexes[0])
    #: both lists shared with v6.1 — see the docstring. One list, one cap, one
    #: edit, because both rules ask the identical question of the same words.
    shared = whitelist.get("akthar") or {}
    forced_lemmas = shared.get("forced_afal_lemmas", [])
    no_afal_lemmas = shared.get("no_afal_lemmas", [])
    matches = []

    for index, word in tokens:
        if not is_akthar_trigger(disambiguated[index], trigger_lexes, proclitic):
            continue

        target_index = index + 1
        if target_index >= len(tokens):
            continue

        #: «أكثر قادتها دهاء» — أكثر heads an إضافة, so the تمييز is one token
        #: further on and the adjacent token is the مضاف إليه. The determiner
        #: test inside `has_afal_form` exists for this shape and cannot see it:
        #: a possessive pronoun makes a noun definite WITHOUT the article, so
        #: `prc0` is still "0", and the accusative-ending test is satisfied
        #: because the 3fs ـها ends in the same letter as the tanwin ـاً.
        #:
        #: Ghaida judged all three real cases حشو (2026-12-05) — «من أدهى
        #: قادتها»، «أحر سنواتها»، «أمهر جنرالاتها» — so this RE-QUOTES rather
        #: than silencing: going silent would turn three false flags into three
        #: missed عرنجية, the one direction the tool may not fail in. The span
        #: then covers all three tokens.
        #: أكثر heads an إضافة, so the تمييز is one token further on and the
        #: adjacent token is the مضاف إليه. Two spellings, and the rule reached
        #: them on opposite days:
        #:
        #: * DEFINITE BY THE ARTICLE — «أكثر الأعضاء إسهاما». Silenced since
        #:   2026-12-02, which stopped the wrong quote but left 37 flags in
        #:   300K unraised. **Ghaida ruled 2026-12-05 that they flag**, so the
        #:   target moves instead of the sentence going quiet.
        #: * DEFINITE BY A PRONOUN — «أكثر قادتها دهاء». `prc0` is "0" here,
        #:   because a possessive makes a noun definite without the article,
        #:   and the accusative-ending test passes it too since the 3fs ـها
        #:   ends in the same letter as the tanwin ـاً. Her verdicts on all
        #:   three real cases are حشو, so this re-quotes rather than silencing:
        #:   going quiet would turn three false flags into three missed
        #:   عرنجية, the one direction the tool may not fail in.
        #:
        #: Both are inside `is_idafa_head`, one entry point, so a caller cannot
        #: ask half the question. The decision layer then runs at the NEW
        #: position and its determiner test still applies there — «أكثر
        #: حركاتها المعادية» stays silent because المعادية is definite too.
        quoted = word
        if is_idafa_head(tokens[target_index][1], disambiguated[target_index]):
            quoted = word + " " + tokens[target_index][1]
            target_index += 1
            if target_index >= len(tokens):
                continue

        target_info = disambiguated[target_index]
        if not is_described_target(target_info):
            continue

        if not has_afal_form(
            target_info["raw_pattern"],
            target_info["lex"],
            forced_lemmas,
            tokens[target_index][1],
            no_afal_lemmas,
            target_info["prc1"],
            target_info["prc0"],
            target_info["pos"],
        ):
            continue

        matches.append(
            (
                index,
                build_match(
                    quoted,
                    tokens[target_index][1],
                    rule_id,
                    get_akthar_tamyiz_explanation(),
                    get_akthar_tamyiz_suggestion(),
                    spans_for(token_spans, range(index, target_index + 1)),
                ),
            )
        )

    return matches


def has_qabl_candidate(rules, tokens):
    spec = rules.get("qabl") or {}
    prep_lex = spec.get("trigger_prep_lex")
    head_surface = spec.get("trigger_head_surface")
    if not prep_lex or not head_surface:
        return False

    return any(
        tokens[index][1].endswith(prep_lex)
        and tokens[index + 1][1].startswith(head_surface)
        for index in range(len(tokens) - 1)
    )


#: GH120's trigger on the surface. Deliberately WIDER than `is_ahad_trigger`:
#: it keeps the و ف ب ل ك proclitics and does not anchor the end, so أحداث،
#: أحدث، إحداث and أحدهم all reach the lemma test and are rejected THERE
#: rather than dropped before the model runs. A cheap pre-check narrower than
#: the thing it gates fails invisibly, because the guarded code never runs.
#:
#: It must also admit «وإحدى», whose lemma is واحد — the measured mistag the
#: override recovers. The leading [وف] is what does that.
AHAD_SURFACE = re.compile(r"^[وف]?[بلك]?[اأإ]حد")


def has_ahad_candidate(rules, tokens):
    spec = rules.get("ahad") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(AHAD_SURFACE.match(word) for _, word in tokens)


def find_ahad_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    """GH120 — «أحد / إحدى أهمّ», the seventh rule.

    Not the أفعل mechanism its two siblings share: the أفعل is already in the
    sentence and the question is whether أحد is redundant before it. So
    nothing here calls `has_afal_form`, and the decision is a construction
    test on the GENITIVE — التفضيل governs a plural, an ordinary partitive
    إضافة governs a singular.

        is_ahad_trigger       lemma + the «وإحدى» mistag
        is_afal_head          pos deny-list, not definite, أفعل-shaped
        ahad_genitive_index   i+1, or i+2 past a coordinated أفعل / a cardinal
        is_tafdil_genitive    flag unless the genitive is CLEARLY singular

    🔴 **It ships with a measured gap of 13 of 481 occurrences (2.7%)** — a
    plural genitive CAMeL reads singular, carrying no plural marker Arabic
    writes (فلاسفة، دور، معارض، كتاب). That is a silent miss, the one
    direction this project's invariant forbids, and it is pinned as a passing
    test in `tests/test_ahad.py` so the suite records it rather than only
    this docstring.
    """
    spec = rules.get("ahad") or {}
    if not spec.get("trigger_lex"):
        return []

    rule_id = spec.get("rule_id", "أحد")
    passing_num = spec["passing_genitive_num"]
    mistagged = (whitelist.get("ahad") or {}).get("mistagged_surfaces", [])
    matches = []

    for index, word in tokens:
        if not is_ahad_trigger(tokens, index, disambiguated, spec["trigger_lex"],
                               mistagged):
            continue

        head_index = index + 1
        if head_index >= len(tokens):
            continue
        if not is_afal_head(tokens[head_index][1], disambiguated[head_index]):
            continue

        genitive_index = ahad_genitive_index(tokens, head_index, disambiguated)
        if genitive_index is None:
            continue
        if not is_tafdil_genitive(disambiguated[genitive_index], passing_num):
            continue

        #: the whole construction is quoted, trigger through genitive, because
        #: the correction is «أحد أهم الكتب» -> «من أهمّ الكتب» and the
        #: genitive is what shows it IS the construction. The tokens are
        #: consecutive even when the scan stepped over one, so `spans_for`
        #: merges them into a single highlight.
        quoted = " ".join(
            tokens[position][1] for position in range(index, genitive_index)
        )
        matches.append(
            (
                index,
                build_match(
                    quoted,
                    tokens[genitive_index][1],
                    rule_id,
                    get_ahad_explanation(),
                    get_ahad_suggestion(),
                    spans_for(token_spans, range(index, genitive_index + 1)),
                ),
            )
        )

    return matches


#: AR012's trigger on the surface. Deliberately WIDER than `is_wahid_trigger`:
#: any token carrying «حد» reaches the lemma test, because the lemma واحد is
#: also what CAMeL gives «وإحدى» (v6.3's measured mistag), and a pre-check
#: narrower than the thing it gates fails invisibly — lesson 5.
WAHID_SURFACE = "حد"


def has_wahid_candidate(rules, tokens):
    spec = rules.get("wahid") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(WAHID_SURFACE in word for _, word in tokens)


def find_wahid_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    """AR012 — «واحد / واحدة من أهمّ», the eighth rule (v6.4).

    GH120 with «واحد من» in front of the أفعل instead of «أحد». So the
    trigger is new and everything after it is v6.3's, called unchanged with
    the head at i+2 instead of i+1:

        is_wahid_trigger      lex واحد, then «من» read as a preposition
                              and carrying no pronoun («منهم» is out)
        is_afal_head          pos deny-list, not definite, alif-initial
        is_non_afal_head      AR012 only: ال-spelled, a proper noun, a
                              number or ordinal, a derived مصدر (ٱ/إ), a
                              أفعال plural, a pronoun after the root, or a
                              root-letter أ                        -> silent
        ahad_genitive_index   the next token, or one further past a
                              coordinated أفعل / a cardinal / a demonstrative
        genitive pos          AR012 only: a preposition or a digit  -> silent
        is_tafdil_genitive    flag unless the genitive is CLEARLY singular

    Measured before it was written (scripts/v6/probe_wahid_decision.py,
    300K, 2026-12-13): 377 flags, 239 shared with Nawwaf's AR012 regex, 138
    ours only, 10 his only. The 10 are v6.3's own known gap — a broken
    plural CAMeL reads singular («أكبر معارض», «أكثر كتاب») — so this rule
    inherits that silent-miss class rather than adding a new one.

    No override list: one lemma covers every form (V64 probe, 965 of 965).
    """
    spec = rules.get("wahid") or {}
    if not spec.get("trigger_lex"):
        return []

    rule_id = spec.get("rule_id", "واحد من")
    prep_lex = spec["partitive_prep_lex"]
    passing_num = spec["passing_genitive_num"]
    matches = []

    for index, word in tokens:
        if not is_wahid_trigger(tokens, index, disambiguated, spec["trigger_lex"],
                                prep_lex):
            continue

        head_index = index + 2
        if head_index >= len(tokens):
            continue
        if not is_afal_head(tokens[head_index][1], disambiguated[head_index]):
            continue
        #: Ghaida's ruling, 2026-12-13: numbers, «من أصل», أوائل/أول/آخر and
        #: other heads that are not أفعل PASS. Six spelling/shape tests, each
        #: a fact about Arabic rather than a word list — see is_non_afal_head.
        #: Scored on all 377 corpus flags: 44 of 44 ruled-pass heads silenced,
        #: 0 of the real أفعل heads lost.
        if is_non_afal_head(tokens[head_index][1], disambiguated[head_index]):
            continue

        genitive_index = ahad_genitive_index(tokens, head_index, disambiguated)
        if genitive_index is None:
            continue
        #: Ghaida's core-draw verdicts, 2026-12-16: «أكثر من 100 مليون»,
        #: «أخطر في», «أغنى 100 شخص» are false flags. A preposition or digit
        #: has no number of its own, so the deny-list polarity below would
        #: flag it. 4 of 331 flags in 300K, none of them real.
        if disambiguated[genitive_index]["pos"] in NON_WAHID_GENITIVE_POS:
            continue
        if not is_tafdil_genitive(disambiguated[genitive_index], passing_num):
            continue

        #: quoted trigger through genitive, as v6.3 does: the correction is a
        #: deletion of «واحد», and the genitive is what shows it is التفضيل.
        quoted = " ".join(
            tokens[position][1] for position in range(index, genitive_index)
        )
        matches.append(
            (
                index,
                build_match(
                    quoted,
                    tokens[genitive_index][1],
                    rule_id,
                    get_wahid_explanation(),
                    get_wahid_suggestion(),
                    spans_for(token_spans, range(index, genitive_index + 1)),
                ),
            )
        )

    return matches


#: GH112's trigger on the surface: every form of هناك and هنالك carries «هنا».
#: Wider than the lemma test it gates — «هنا» alone reaches it and stops there.
HUNAK_SURFACE = "هنا"


def has_hunak_candidate(rules, tokens):
    spec = rules.get("hunak") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(HUNAK_SURFACE in word for _, word in tokens)


def find_hunak_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    """GH112 — «هناك» meaning "there is", the ninth rule (v6.5).

    «هناك مشكلة في النظام» is flagged, «يعيش أخي هناك» is not. CAMeL gives
    both the same analysis, so the words on each side decide:

        is_hunak_place     after a preposition, or «هنا وهناك»      -> silent
        seeks_subject      after أن / ليس / يوجد: any word after     -> FLAG
        is_hunak_framed    a clause start, أن, هل, a conjunction, كان
                           and its sisters, or «وهناك / فهناك» itself
        the next word      none or punctuation                      -> silent
                           a quote mark is stepped over in a frame; after a
                           noun it closes the quote                  -> silent
        is_relative_min    «هناك من يقول» (Ghaida, 2026-12-18)       -> FLAG
        a verb             flags only if it can also be a noun
        is_hunak_subject   a preposition flags only in a frame
                           (Ghaida, 2026-12-20)

    Nawwaf has not ruled on whether every "there is" use is حشو.
    """
    spec = rules.get("hunak") or {}
    if not spec.get("trigger_lex"):
        return []

    rule_id = spec.get("rule_id", "هناك")
    overrides = whitelist.get("hunak") or {}
    mistagged = overrides.get("mistagged_frame_surfaces", [])
    subject_surfaces = overrides.get("mistagged_subject_surfaces", [])
    matches = []

    for index, word in tokens:
        if disambiguated[index]["lex"] not in spec["trigger_lex"]:
            continue
        if is_hunak_place(tokens, index, disambiguated, spec["place_pair_surface"]):
            continue

        seeks = seeks_subject(tokens, index, disambiguated, mistagged)
        framed = seeks or is_hunak_framed(tokens, index, disambiguated)
        target = index + 1
        while target < len(tokens) and (
            (framed and tokens[target][1] in QUOTE_MARKS)
            or (
                seeks
                and not any(ch.isalnum() for ch in tokens[target][1])
                and tokens[target][1] not in SENTENCE_END
            )
        ):
            target += 1
        if target >= len(tokens):
            continue

        info = disambiguated[target]
        if not any(ch.isalnum() for ch in tokens[target][1]):
            continue
        settled = seeks or tokens[target][1] in subject_surfaces
        #: «هناك لم تبدأ الدروس» is a place. «هناك لا يزال نقاش» is not, so زال
        #: is excepted inside the test.
        if not settled and is_negated_event(disambiguated, index, target):
            continue
        #: «هناك من شذ عن ذلك»: CAMeL tags the verb after من as a noun, so a
        #: noun there counts when it can be a verb and a preposition follows.
        relative = is_relative_min(disambiguated, target, spec["relative_lex"]) or (
            may_hide_a_verb(disambiguated, target, spec["relative_lex"])
            and has_verb_reading(tokens[target + 1][1])
        )
        #: «اليوم هناك من الزملاء من يواصل»: a second من, or التي / الذين, picks
        #: the subject up after the noun. Only with a noun before «هناك» — after
        #: a verb the من is the verb's own («يعانون هناك من المشاكل التي…»).
        relative = relative or is_resumed_min(
            disambiguated, index, target, spec["relative_lex"]
        )
        if not settled and not relative:
            if info["pos"] == VERB and (
                info["lex"] in EXISTENCE_FRAME_VERBS
                or not has_noun_reading(tokens[target][1])
            ):
                continue
            if not is_hunak_subject(info, framed):
                continue

        matches.append(
            (
                index,
                build_match(
                    word,
                    tokens[target][1],
                    rule_id,
                    get_hunak_explanation(),
                    get_hunak_suggestion(),
                    spans_for(token_spans, (index, target)),
                ),
            )
        )

    return matches


def analyze(path, whitelist_path, text):
    rules = reader(path)
    whitelist = reader(whitelist_path)

    tokens = preprocess(text)
    if not tokens:
        return build_response([])

    has_trigger = any(word.endswith(rules["trigger_word"]) for _, word in tokens)
    has_lemma_rule = any(rules.get(key) for key in LEMMA_RULE_KEYS)
    if (
        not has_trigger
        and not has_lemma_rule
        and not has_qabl_candidate(rules, tokens)
        and not has_akthar_candidate(rules, tokens)
        and not has_akthar_tamyiz_candidate(rules, tokens)
        and not has_ahad_candidate(rules, tokens)
        and not has_wahid_candidate(rules, tokens)
        and not has_hunak_candidate(rules, tokens)
    ):
        return build_response([])

    disambiguated = get_pos_and_pattern_in_context(tokens)
    token_spans = align_tokens(text, tokens)

    found = find_bshakl_matches(rules, whitelist, tokens, disambiguated, token_spans)
    found.extend(find_tam_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_qam_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_qabl_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_akthar_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(
        find_akthar_tamyiz_matches(rules, whitelist, tokens, disambiguated, token_spans)
    )
    found.extend(find_ahad_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_wahid_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_hunak_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.sort(key=lambda pair: pair[0])

    return build_response([match for _, match in found])
