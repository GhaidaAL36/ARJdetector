import re

from app.rules.rule_loader import reader
from app.text.preprocessor import align_tokens, preprocess
from app.engine.analysis import (
    get_pos_and_pattern_in_context,
    has_noun_reading,
    has_verb_reading,
)
from app.engine.tags import (
    AHAD_BARE_FORMS,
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
    is_afila_plural,
    is_ahad_trigger,
    is_tafdil_genitive,
    get_ahad_explanation,
    get_ahad_suggestion,
    is_wahid_trigger,
    is_non_afal_head,
    get_wahid_explanation,
    get_wahid_suggestion,
    get_wahid_ahad_suggestion,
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
    is_yujad_trigger,
    get_yujad_explanation,
    get_yujad_suggestion,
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
from app.engine.rewrite import (
    is_accurate,
    is_predicate,
    propose_ahad,
    propose_akthar,
    propose_bshakl,
    propose_wahid,
    token_window,
)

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



AKTHAR_TAMYIZ_SURFACE = re.compile(r"^[وفبلك]?[اأ]كثر")


def has_akthar_tamyiz_candidate(rules, tokens):
    spec = rules.get("akthar_tamyiz") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(AKTHAR_TAMYIZ_SURFACE.match(word) for _, word in tokens)


def find_akthar_tamyiz_matches(
    rules, whitelist, tokens, disambiguated, token_spans=None
):
    
    spec = rules.get("akthar_tamyiz") or {}
    trigger_lexes = spec.get("trigger_lex")
    proclitic = spec.get("trigger_proclitic")

    if not trigger_lexes or proclitic is None:
        return []

    rule_id = spec.get("rule_id", trigger_lexes[0])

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


AHAD_SURFACE = re.compile(r"^[وف]?[بلك]?[اأإ]حد")


def has_ahad_candidate(rules, tokens):
    spec = rules.get("ahad") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(AHAD_SURFACE.match(word) for _, word in tokens)


def is_ahad_in_scope(text, tokens, disambiguated, token_spans, index):
    """«من أهمّ» can replace «أحد أهمّ» only in «هي / يعد / كان أحد أهمّ»."""
    if tokens[index][1] not in AHAD_BARE_FORMS:
        return False
    first = token_window(text, token_spans, index)[0] if text and token_spans else 0
    return is_predicate([w for _, w in tokens], disambiguated, index, first)


def find_ahad_matches(
    rules, whitelist, tokens, disambiguated, token_spans=None, text=None
):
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
        if not is_ahad_in_scope(text, tokens, disambiguated, token_spans, index):
            continue

        head_index = index + 1
        if head_index >= len(tokens):
            continue
        if not is_afal_head(tokens[head_index][1], disambiguated[head_index]):
            continue
        if is_non_afal_head(
            tokens[head_index][1], disambiguated[head_index]
        ) or is_afila_plural(disambiguated[head_index]):
            continue

        genitive_index = ahad_genitive_index(tokens, head_index, disambiguated)
        if genitive_index is None:
            continue
        if not is_tafdil_genitive(disambiguated[genitive_index], passing_num):
            continue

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
        if is_non_afal_head(tokens[head_index][1], disambiguated[head_index]):
            continue

        genitive_index = ahad_genitive_index(tokens, head_index, disambiguated)
        if genitive_index is None:
            continue

        if disambiguated[genitive_index]["pos"] in NON_WAHID_GENITIVE_POS:
            continue
        if not is_tafdil_genitive(disambiguated[genitive_index], passing_num):
            continue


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


HUNAK_SURFACE = "هنا"


def has_hunak_candidate(rules, tokens):
    spec = rules.get("hunak") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(HUNAK_SURFACE in word for _, word in tokens)


def find_hunak_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    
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
        if next_to_yujad(rules, whitelist, tokens, index, disambiguated):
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

        if not settled and is_negated_event(disambiguated, index, target):
            continue

        relative = is_relative_min(disambiguated, target, spec["relative_lex"]) or (
            may_hide_a_verb(disambiguated, target, spec["relative_lex"])
            and has_verb_reading(tokens[target + 1][1])
        )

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


YUJAD_SURFACE = "وجد"


def has_yujad_candidate(rules, tokens):
    spec = rules.get("yujad") or {}
    if not spec.get("trigger_lex"):
        return False
    return any(YUJAD_SURFACE in word for _, word in tokens)


def next_to_yujad(rules, whitelist, tokens, index, disambiguated):
    spec = rules.get("yujad") or {}
    if not spec.get("trigger_lex"):
        return False
    mistagged = (whitelist.get("yujad") or {}).get("mistagged_surfaces", [])
    return any(
        0 <= other < len(tokens)
        and is_yujad_trigger(tokens[other][1], disambiguated[other], spec["trigger_lex"], mistagged)
        for other in (index - 1, index + 1)
    )


def find_yujad_matches(rules, whitelist, tokens, disambiguated, token_spans=None):
    spec = rules.get("yujad") or {}
    if not spec.get("trigger_lex"):
        return []

    rule_id = spec.get("rule_id", "يوجد")
    mistagged = (whitelist.get("yujad") or {}).get("mistagged_surfaces", [])
    hunak_lex = (rules.get("hunak") or {}).get("trigger_lex", [])
    matches = []

    for index, word in tokens:
        if not is_yujad_trigger(word, disambiguated[index], spec["trigger_lex"], mistagged):
            continue
        quoted = (index,)
        if index > 0 and disambiguated[index - 1]["lex"] in hunak_lex:
            quoted = (index - 1, index)
        elif index + 1 < len(tokens) and disambiguated[index + 1]["lex"] in hunak_lex:
            quoted = (index, index + 1)
        matches.append(
            (
                quoted[0],
                build_match(
                    tokens[quoted[0]][1],
                    tokens[quoted[-1]][1] if len(quoted) == 2 else "",
                    rule_id,
                    get_yujad_explanation(),
                    get_yujad_suggestion(),
                    spans_for(token_spans, quoted),
                ),
            )
        )

    return matches


def analyze(path, whitelist_path, text, rewrites_path=None):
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
        and not has_yujad_candidate(rules, tokens)
    ):
        return build_response([])

    disambiguated = get_pos_and_pattern_in_context(tokens)
    token_spans = align_tokens(text, tokens)

    rewrites = reader(rewrites_path) if rewrites_path else {}

    found = find_bshakl_matches(rules, whitelist, tokens, disambiguated, token_spans)
    for index, match in found:
        pattern, sentence = propose_bshakl(
            text, tokens, disambiguated, token_spans, index,
            next_target_index(tokens, index), rewrites.get("bshakl_adverbs", {}),
        )
        if is_accurate(rewrites, pattern):
            match["rewrite"] = sentence
    found.extend(find_tam_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_qam_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_qabl_matches(rules, whitelist, tokens, disambiguated, token_spans))
    akthar = find_akthar_matches(rules, whitelist, tokens, disambiguated, token_spans)
    akthar.extend(
        find_akthar_tamyiz_matches(rules, whitelist, tokens, disambiguated, token_spans)
    )
    for index, match in akthar:
        target = index + len(match["flagged_phrase"].split()) - 1
        pattern, sentence = propose_akthar(
            text, tokens, disambiguated, token_spans, index, target,
            rewrites.get("akthar_afal", {}),
        )
        if is_accurate(rewrites, pattern):
            match["rewrite"] = sentence
    found.extend(akthar)
    ahad = find_ahad_matches(
        rules, whitelist, tokens, disambiguated, token_spans, text
    )
    wahid = find_wahid_matches(rules, whitelist, tokens, disambiguated, token_spans)
    if ahad or wahid:
        for index, match in ahad:
            noun_index = index + len(match["flagged_phrase"].split()) - 1
            pattern, sentence = propose_ahad(
                text, tokens, disambiguated, token_spans, index, noun_index
            )
            if is_accurate(rewrites, pattern):
                match["rewrite"] = sentence
        for index, match in wahid:
            noun_index = index + len(match["flagged_phrase"].split()) - 1
            pattern, sentence = propose_wahid(
                text, tokens, disambiguated, token_spans, index, noun_index
            )
            # «من» only fits a predicate: «خاضت من أطول المعارك» is broken
            if pattern != "wahid_predicate":
                match["suggestion"] = get_wahid_ahad_suggestion()
            if is_accurate(rewrites, pattern):
                match["rewrite"] = sentence
    found.extend(ahad)
    found.extend(wahid)
    found.extend(find_hunak_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_yujad_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.sort(key=lambda pair: pair[0])

    return build_response([match for _, match in found])
