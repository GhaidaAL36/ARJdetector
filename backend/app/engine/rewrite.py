import re

from app.engine.rule import follows_bare_preposition, split_joined_preposition
from app.engine.tags import (
    COPULA_LEXES,
    COPULA_TAUDD_SURFACES,
    PREP,
    PRON,
    PRON_DEM,
    VERB,
    WAHID_BARE_FORMS,
    WAHID_BLOCKING_PREV,
)

SENTENCE_BREAK = re.compile(r"\n+|[.!?؟۔]+[\"»”')\]]*(?=\s|$)")
#: «د. أحمد»: a dot after a single letter does not end the sentence
INITIAL = re.compile(r"(?:^|\W)[^\W\d]$")


def is_accurate(rewrites, pattern):
    """A pattern is shown only when Ghaida's verdicts reach the limit."""
    score = rewrites.get("patterns", {}).get(pattern)
    if not score or not score["judged"]:
        return False
    return score["correct"] / score["judged"] >= rewrites["min_rate"]


def sentence_bounds(text, position):
    start = 0
    for found in SENTENCE_BREAK.finditer(text):
        if found.group().startswith(".") and INITIAL.search(text[: found.start()]):
            continue
        if found.end() > position:
            return start, found.end()
        start = found.end()
    return start, len(text)


def is_wahid_predicate(words, disambiguated, index, first, last):
    """«هي / يعد / كان + واحد من أهمّ», looking only inside words[first:last]."""
    if index == first or words[index] not in WAHID_BARE_FORMS:
        return False
    previous = disambiguated[index - 1]["pos"]
    if words[index - 1] in WAHID_BLOCKING_PREV or previous == PREP:
        return False

    # the two shapes judged wrong: a «هو» is left behind and must go too
    if (
        previous == PRON
        and index - 2 >= first
        and disambiguated[index - 2]["pos"] == PRON_DEM
    ):
        return False
    if any(
        words[k] in ("،", ",") and words[k + 1] in ("هو", "هي")
        for k in range(index, last - 1)
    ):
        return False

    if previous in (PRON, PRON_DEM):
        return True
    for k in range(index - 1, first - 1, -1):
        if disambiguated[k]["pos"] in (VERB, "verb_pseudo"):
            return (
                disambiguated[k]["lex"] in COPULA_LEXES
                or words[k] in COPULA_TAUDD_SURFACES
            )
    return False


def ahad_for(word, noun):
    """«أحد» or «إحدى», or None when the noun's singular disagrees with
    the word the user wrote («واحدة من أحدث تحركاتها»)."""
    feminine = word == "واحدة"
    if feminine != noun["lex"].endswith("ة"):
        return None
    return "إحدى" if feminine else "أحد"


def propose_wahid(text, tokens, disambiguated, token_spans, index, noun_index):
    """(pattern, new sentence), or (None, None) when no pattern fits."""
    word_start, word_end = token_spans[index]
    start, end = sentence_bounds(text, word_start)
    inside = [k for k, (a, _) in enumerate(token_spans) if start <= a < end]
    words = [word for _, word in tokens]
    first = inside[0]
    prefix, joined = split_joined_preposition(words[index], WAHID_BARE_FORMS)

    if is_wahid_predicate(words, disambiguated, index, first, inside[-1] + 1):
        pattern, new_word = "wahid_predicate", ""
    elif (
        index > first
        and words[index] in WAHID_BARE_FORMS
        and follows_bare_preposition(tokens, index, disambiguated)
    ):
        new_word = ahad_for(words[index], disambiguated[noun_index])
        if new_word is None:
            return None, None
        pattern, new_word = "wahid_after_prep", new_word + " "
        word_end = token_spans[index + 1][1]
    elif prefix:
        new_word = ahad_for(joined, disambiguated[noun_index])
        if new_word is None:
            return None, None
        pattern, new_word = "wahid_joined_prep", prefix + new_word + " "
        word_end = token_spans[index + 1][1]
    else:
        return None, None

    sentence = text[start:word_start] + new_word + text[word_end:end].lstrip()
    return pattern, sentence.strip()


def rewrite_wahid(
    text, tokens, disambiguated, token_spans, index, noun_index, rewrites
):
    """The new sentence if its pattern reached the limit, else None."""
    pattern, sentence = propose_wahid(
        text, tokens, disambiguated, token_spans, index, noun_index
    )
    return sentence if is_accurate(rewrites, pattern) else None
