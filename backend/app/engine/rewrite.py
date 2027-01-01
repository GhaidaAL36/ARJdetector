import re

from app.engine.analysis import has_adjective_reading
from app.engine.dictionary import is_masdar
from app.engine.morphology import TAMYIZ_ENDINGS, has_afal_form
from app.engine.rule import (
    follows_bare_preposition,
    split_joined_preposition,
)
from app.engine.tags import (
    ADJ,
    AFAL_ADVERBS,
    AFAL_SAFE_NEXT,
    AHAD_BARE_FORMS,
    AL_DET,
    BSHAKL_TRIGGERS,
    CHAIN_WORDS,
    COPULA_LEXES,
    COPULA_TAUDD_SURFACES,
    DEGREE_WORDS,
    DESCRIPTOR_POS,
    DIGIT,
    IDAFA_ADJECTIVES,
    NON_NISBA,
    NO_PROCLITIC,
    NOUN,
    NOUN_PROP,
    NOUN_QUANT,
    PREP,
    PRON,
    PRON_DEM,
    PUNC,
    VERB,
    WAHID_BARE_FORMS,
    WAHID_BLOCKING_PREV,
    WAW_PROCLITICS,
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


def adverb_for(word, adverbs):
    """(pattern, adverb) for one adjective, or (None, None)."""
    for group in ("general", "manner"):
        if word in adverbs.get(group, {}):
            return "bshakl_" + group, adverbs[group][word]
    if word.endswith("ي") and len(word) > 2 and word not in NON_NISBA:
        return "bshakl_nisba", word + "ا"
    return None, None


def is_second_adjective(word, info, adverbs):
    """«رسمي وعلني»: a word that belongs to «بشكل» too. When unsure, True:
    the advice stays."""
    if info["prc0"] == AL_DET or word.endswith(("ا", "ة", "ه")):
        return False
    if word in ("غير", "شبه") or info["pos"] == ADJ:
        return True
    # «بشكل يومي ويغطي…»: a verb can end in ي too
    if info["pos"] == VERB:
        return has_adjective_reading(word)
    if info["pos"] not in DESCRIPTOR_POS:
        return False
    if adverb_for(word, adverbs)[0]:
        return True
    return info["prc1"] == "0" and (
        has_adjective_reading(word) or is_masdar(word) is not True
    )


def chained_adjective(words, disambiguated, at, last, adverbs):
    """(index, prefix, adjective) of a second adjective after «بشكل رسمي»."""
    if at >= last:
        return None
    word, info = words[at], disambiguated[at]
    if info["prc2"] in WAW_PROCLITICS and word[0] == "و" and len(word) > 2:
        if is_second_adjective(word[1:], info, adverbs):
            return at, "و", word[1:]
    elif word in CHAIN_WORDS and at + 1 < last:
        second, info = words[at + 1], disambiguated[at + 1]
        if word in ("،", ",") and info["pos"] != ADJ:
            return None
        if is_second_adjective(second, info, adverbs):
            return at + 1, "", second
    return None


def blocks_nisba(prefix, word, before, after, adverbs):
    """«بشكل رسمي» shapes where «رسميا» does not fit."""
    # «مثاليا», «كافيا»: only the words Ghaida approved
    if word not in adverbs.get("nisba", ()):
        return True
    # «الإدارة وبشكل احترازي ستقوم»: fine only when it opens the clause
    if prefix and before and before["pos"] != PUNC:
        return True
    # «إلكتروني سلس»: a second adjective tagged as a noun
    return bool(
        after
        and after["pos"] in (NOUN, NOUN_PROP)
        and after["prc0"] != AL_DET
        and after["prc1"] == "0"
        and (after["raw_pattern"].endswith("ٍ") or after["raw_pattern"].startswith("مُ"))
    )


def propose_bshakl(text, tokens, disambiguated, token_spans, index, target, adverbs):
    """«أعلن بشكل رسمي» -> «أعلن رسميا». (pattern, None) keeps the advice."""
    first, last = token_window(text, token_spans, index)
    start, end = sentence_bounds(text, token_spans[index][0])
    words = [word for _, word in tokens]
    word = words[target]

    if words[index] not in BSHAKL_TRIGGERS or target != index + 1:
        return None, None
    prefix = words[index][: -len("بشكل")]
    before = disambiguated[index - 1] if index > first else None
    following = words[target + 1] if target + 1 < last else ""
    after = disambiguated[target + 1] if following else None

    if word == "كبير":
        pattern, adverb = "bshakl_kabir", "كثيرا"
        # «وبشكل كبير ظل»: «كثيرا» cannot open the clause
        if prefix or before is None or before["pos"] in (PRON, PRON_DEM):
            return pattern, None
        # «أموالا كثيرا»: it would describe the noun before it
        if before["pos"] in (NOUN, ADJ) and words[index - 1].endswith("ا"):
            return pattern, None
    elif word in ("أكبر", "أكثر") or word in AFAL_ADVERBS:
        pattern, adverb = "bshakl_afal", "أكثر" if word == "أكبر" else word
        after_verb = before is not None and before["pos"] == VERB
        if word in AFAL_ADVERBS and not after_verb:
            return pattern, None
        # «أفضل المتطلبات», «أكثر فعالية»: it would join the noun after it,
        # which is often tagged as a verb
        if after and after["prc1"] in NO_PROCLITIC and (
            after["pos"] in DESCRIPTOR_POS
            or following.endswith(("ا", "ة", "ء"))
        ):
            return pattern, None
    else:
        pattern, adverb = adverb_for(word, adverbs)
        if pattern is None:
            return None, None
        if pattern == "bshakl_nisba" and blocks_nisba(
            prefix, word, before, after, adverbs
        ):
            return pattern, None

    # «طلب وبشكل رسمي من»: «ورسميا» would hang after the verb
    if prefix and before and before["pos"] == VERB:
        return pattern, None
    if after:
        if word in IDAFA_ADJECTIVES and after["prc0"] == AL_DET:
            return pattern, None
        if following in DEGREE_WORDS and not adverb.endswith("ا"):
            return pattern, None
        if (
            after["pos"] == ADJ
            and after["prc2"] not in WAW_PROCLITICS
            and is_second_adjective(following, after, adverbs)
        ):
            return pattern, None

    head_start, head_end = token_spans[index][0], token_spans[target][1]
    chained = chained_adjective(words, disambiguated, target + 1, last, adverbs)
    if chained is None:
        sentence = text[start:head_start] + prefix + adverb + text[head_end:end]
        return pattern, sentence.strip()

    at, joint, second = chained
    second_pattern, second_adverb = adverb_for(second, adverbs)
    if pattern == second_pattern == "bshakl_nisba" and second not in adverbs["nisba"]:
        second_adverb = None
    # «استثنائي وخاص»: «خصوصا» would mean something else here
    if second in ("عام", "خاص"):
        second_adverb = None
    third = disambiguated[at + 1] if at + 1 < last else None
    if second_adverb is None or (
        third
        and third["prc2"] in WAW_PROCLITICS
        and third["pos"] in DESCRIPTOR_POS
        and third["prc0"] != AL_DET
        and third["prc1"] == "0"
    ):
        return pattern, None
    second_start, second_end = token_spans[at]
    sentence = (
        text[start:head_start] + prefix + adverb + text[head_end:second_start]
        + joint + second_adverb + text[second_end:end]
    )
    return pattern, sentence.strip()


#: prefix, article, «أكثر», attached pronoun: «وأكثرها», «كالأكثر»
AKTHAR_WORD = re.compile(r"([وف]?[بلك]?(?:ال)?)[أا]كثر(ها|هم|هن|ه|هما|نا)?")


def afal_for(word, table):
    if word.startswith("ا"):
        word = "أ" + word[1:]
    return table.get(word)


def joins_the_afal(word, info, definite):
    """A word after the تمييز that would attach to «أصعب» once it is gone:
    «أكثر قوة عسكرية», «أكثرها أهمية التأثير»."""
    if (
        word in AFAL_SAFE_NEXT
        or info["prc1"] not in NO_PROCLITIC
        or info["prc2"] in WAW_PROCLITICS
    ):
        return False
    if info["prc0"] == AL_DET:
        return not definite
    if info["pos"] == VERB:
        return word.endswith(("ا", "ة")) and not word.endswith("ها")
    return info["pos"] in DESCRIPTOR_POS or info["pos"] in (NOUN_QUANT, DIGIT, "noun_num")


def is_joined_tamyiz(word, info):
    """«وتطرفا» after «أكثر قوة». None when it may be something else."""
    if info["prc2"] not in WAW_PROCLITICS or word[0] != "و":
        return False
    if info["prc0"] == AL_DET or info["prc1"] not in NO_PROCLITIC:
        return False
    if info["pos"] == VERB and not word.endswith(("ا", "ة")):
        return False
    if not word.endswith(TAMYIZ_ENDINGS) or AKTHAR_WORD.fullmatch(word):
        return False
    if info["pos"] == NOUN:
        return True
    return None if info["pos"] in (ADJ, NOUN_PROP, VERB) else False


def joined_tamyiz_words(words, disambiguated, at, last):
    """Token indexes of «ومرونة وسرعة», or None when the end is unclear."""
    found = []
    while at < last:
        joined = is_joined_tamyiz(words[at], disambiguated[at])
        if joined is None:
            return None
        if not joined:
            break
        found.append(at)
        at += 1
    return found


def has_a_late_tamyiz(words, disambiguated, at, last):
    """«أكثر خطورة في العالم وتأثيرا»: «وتأثيرا» would lose its «أكثر»."""
    for k in range(at, min(last, at + 8)):
        if disambiguated[k]["pos"] == VERB:
            return False
        if words[k].endswith(("ا", "اء")) and not words[k].endswith("ها"):
            if is_joined_tamyiz(words[k], disambiguated[k]) is not False:
                return True
    return False


def propose_akthar(text, tokens, disambiguated, token_spans, index, target, table):
    """«الأكثر وضوحا» -> «الأوضح», «أكثر الناس قدرة» -> «أقدر الناس».
    (pattern, None) keeps the advice."""
    _, last = token_window(text, token_spans, index)
    start, end = sentence_bounds(text, token_spans[index][0])
    words = [word for _, word in tokens]
    trigger = AKTHAR_WORD.fullmatch(words[index])
    if not trigger or target >= last:
        return None, None
    prefix, pronoun = trigger.group(1), trigger.group(2) or ""
    definite = prefix.endswith("ال")

    at = target + 1
    joined = joined_tamyiz_words(words, disambiguated, at, last)
    if target - index == 2:
        pattern = "akthar_idafa"
    elif joined or joined is None:
        pattern = "akthar_chain"
    else:
        pattern = "akthar_al" if definite else "akthar_bare"

    afal = afal_for(words[target], table)
    # «أجرأ + ها» is written أجرأها, أجرؤها or أجرئها by its case
    if afal is None or joined is None or (pronoun and afal.endswith("أ")):
        return pattern, None
    # «أكثر الصهاينة قسوة وعنفا»: the second word has nothing to hold on to
    if pattern == "akthar_idafa" and (joined or pronoun):
        return pattern, None

    at += len(joined)
    if at < last:
        if words[at] in ("أو", "او") or joins_the_afal(
            # «الأكثر ضعفا وإعادة الحياة»: a new phrase, not a joined word
            words[at], disambiguated[at], definite and not joined
        ):
            return pattern, None
        if words[at] in ("،", ",") and at + 1 < last:
            after = disambiguated[at + 1]
            if (
                after["pos"] in (NOUN, ADJ)
                and words[at + 1] not in AFAL_SAFE_NEXT
                and words[at + 1] not in ("خاصة", "وخاصة")
                and not words[at + 1].endswith("ها")
                and after["prc0"] != AL_DET
                and after["prc1"] in NO_PROCLITIC
                and words[at + 1].endswith(("ا", "ة"))
            ):
                return pattern, None
    if has_a_late_tamyiz(words, disambiguated, at, last):
        return pattern, None

    new_word = prefix + (afal.replace("ى", "ا") if pronoun else afal) + pronoun
    if pattern == "akthar_idafa":
        head_start, head_end = token_spans[index + 1]
        sentence = (
            text[start:token_spans[index][0]] + new_word + " "
            + text[head_start:head_end] + text[token_spans[target][1]:end]
        )
        return pattern, sentence.strip()

    pieces, needs_akthar = [new_word], True
    article = "ال" if definite else ""
    for k in joined:
        word, info = words[k][1:], disambiguated[k]
        member = afal_for(word, table)
        if member is None:
            raw = re.sub("^وَ?", "", info["raw_pattern"])
            # «وأكثر نفوذا» would be flagged again
            if has_afal_form(raw, info["lex"], surface=word):
                return pattern, None
            pieces.append("و" + (article + "أكثر" + pronoun + " " if needs_akthar else "") + word)
            needs_akthar = False
        elif pronoun and member.endswith("أ"):
            return pattern, None
        else:
            if pronoun:
                member = member.replace("ى", "ا")
            pieces.append("و" + article + member + pronoun)
            needs_akthar = True
    stop = token_spans[joined[-1] if joined else target][1]
    sentence = text[start:token_spans[index][0]] + " ".join(pieces) + text[stop:end]
    return pattern, sentence.strip()
