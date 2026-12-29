import re

from app.engine.rule import (
    follows_bare_preposition,
    split_joined_preposition,
)
from app.engine.tags import (
    ADJ,
    AHAD_BARE_FORMS,
    COPULA_LEXES,
    COPULA_TAUDD_SURFACES,
    NOUN,
    NOUN_PROP,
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


def leaves_a_pronoun(words, disambiguated, index, first, last):
    """«هذا هو واحد من…» and «كان واحدا من…، هو…»: the «هو» must go too."""
    after_this_is = (
        index - 2 >= first
        and disambiguated[index - 1]["pos"] == PRON
        and disambiguated[index - 2]["pos"] == PRON_DEM
    )
    return after_this_is or any(
        words[k] in ("،", ",") and words[k + 1] in ("هو", "هي")
        for k in range(index, last - 1)
    )


def token_window(text, token_spans, index):
    """First and last+1 token of the sentence that holds this token."""
    start, end = sentence_bounds(text, token_spans[index][0])
    inside = [k for k, (a, _) in enumerate(token_spans) if start <= a < end]
    return inside[0], inside[-1] + 1


def is_predicate(words, disambiguated, index, first):
    """«هي / يعد / كان + واحد من أهمّ» or «+ أحد أهمّ», where «من أهمّ» fits."""
    if index == first:
        return False
    previous = disambiguated[index - 1]["pos"]
    if words[index - 1] in WAHID_BLOCKING_PREV or previous == PREP:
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


def may_own_ahad(word, info):
    """«على رأس أحد أكبر الصناديق»، «لديها أحد أعلى المعدلات»: «أحد» is not
    the predicate here, so «من» would break the sentence."""
    if word.startswith("لدي"):
        return True
    return info["pos"] == NOUN and info["prc0"] == "0" and not word.endswith("ا")


def propose_ahad(text, tokens, disambiguated, token_spans, index, noun_index):
    """«هذا أحد أهم الكتب» -> «هذا من أهم الكتب». (pattern, None) keeps the advice."""
    start, end = sentence_bounds(text, token_spans[index][0])
    first, last = token_window(text, token_spans, index)
    words = [word for _, word in tokens]

    if words[index] not in AHAD_BARE_FORMS or not is_predicate(
        words, disambiguated, index, first
    ):
        return None, None
    if (
        disambiguated[noun_index]["pos"] not in (NOUN, ADJ, NOUN_PROP)
        or may_own_ahad(words[index - 1], disambiguated[index - 1])
        or leaves_a_pronoun(words, disambiguated, index, first, last)
    ):
        return "ahad_predicate", None

    word_start, word_end = token_spans[index]
    return "ahad_predicate", (text[start:word_start] + "من" + text[word_end:end]).strip()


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
    first, last = token_window(text, token_spans, index)
    words = [word for _, word in tokens]
    word, noun = words[index], disambiguated[noun_index]

    if word in WAHID_BARE_FORMS and is_predicate(words, disambiguated, index, first):
        if leaves_a_pronoun(words, disambiguated, index, first, last):
            return "wahid_predicate", None
        sentence = text[start:word_start] + text[word_end:end].lstrip()
        return "wahid_predicate", sentence.strip()

    prefix, bare = split_joined_preposition(word, WAHID_BARE_FORMS)
    if prefix:
        pattern = "wahid_joined_ka" if prefix[-1] == "ك" else "wahid_joined_prep"
    elif follows_bare_preposition(tokens, index, disambiguated):
        pattern, prefix, bare = "wahid_after_prep", "", word
    else:
        pattern = "wahid_other"
        prefix = word[0] if word[1:] in WAHID_BARE_FORMS and word[0] in "وف" else ""
        bare = word[len(prefix):]
        if leaves_a_pronoun(words, disambiguated, index, first, last):
            return None, None

    new_word = ahad_for(bare, noun) if bare in WAHID_BARE_FORMS else None
    if new_word is None:
        return None, None

    after_min = token_spans[index + 1][1]
    sentence = (
        text[start:word_start] + prefix + new_word + " " + text[after_min:end].lstrip()
    )
    return pattern, sentence.strip()
