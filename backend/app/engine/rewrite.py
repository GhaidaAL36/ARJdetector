import re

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


def is_wahid_after_prep(words, disambiguated, index, first):
    """«في واحد من أكبر المهرجانات» -> «في أكبر المهرجانات»."""
    return (
        index > first
        and words[index] in WAHID_BARE_FORMS
        and disambiguated[index - 1]["pos"] == PREP
    )


def propose_wahid(text, tokens, disambiguated, token_spans, index):
    """(pattern, new sentence), or (None, None) when no pattern fits."""
    word_start, word_end = token_spans[index]
    start, end = sentence_bounds(text, word_start)
    inside = [k for k, (a, _) in enumerate(token_spans) if start <= a < end]
    words = [word for _, word in tokens]

    if is_wahid_predicate(words, disambiguated, index, inside[0], inside[-1] + 1):
        pattern = "wahid_predicate"
    elif is_wahid_after_prep(words, disambiguated, index, inside[0]):
        pattern = "wahid_after_prep"
        word_end = token_spans[index + 1][1]
    else:
        return None, None

    return pattern, (text[start:word_start] + text[word_end:end].lstrip()).strip()


def rewrite_wahid(text, tokens, disambiguated, token_spans, index, rewrites):
    """The new sentence if its pattern reached the limit, else None."""
    pattern, sentence = propose_wahid(
        text, tokens, disambiguated, token_spans, index
    )
    return sentence if is_accurate(rewrites, pattern) else None
