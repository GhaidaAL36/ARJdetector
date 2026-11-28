import re

from app.rules.rule_loader import reader
from app.text.preprocessor import align_tokens, preprocess
from app.engine.analysis import get_pos_and_pattern_in_context
from app.engine.tags import BI_PREP, NOUN, SENTENCE_END, VERB
from app.engine.rule import (
    complement_head_index,
    is_akthar_trigger,
    is_akthar_blocked,
    is_described_target,
    get_akthar_explanation,
    get_akthar_suggestion,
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
    ):
        return build_response([])

    disambiguated = get_pos_and_pattern_in_context(tokens)
    token_spans = align_tokens(text, tokens)

    found = find_bshakl_matches(rules, whitelist, tokens, disambiguated, token_spans)
    found.extend(find_tam_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_qam_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_qabl_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.extend(find_akthar_matches(rules, whitelist, tokens, disambiguated, token_spans))
    found.sort(key=lambda pair: pair[0])

    return build_response([match for _, match in found])
