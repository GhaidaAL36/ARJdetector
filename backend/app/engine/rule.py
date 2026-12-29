from app.engine.tags import (
    BARE_PREPOSITIONS,
    JOINED_PREP_PREFIXES,
    ALIF_FOLD,
    ADJ,
    PRON_REL,
    ALIF_FORMS,
    AL_DET,
    CARDINALS,
    CONJ,
    CONJ_SUB,
    HARAKAT,
    ORDINAL_HEADS,
    NOUN_PROP,
    DESCRIPTOR_POS,
    EXISTENCE_FRAME_VERBS,
    LOCATING_ADVERBS,
    SUBJECT_SEEKERS,
    NOMINAL_POS,
    NON_SUBJECT_POS,
    RELATIVE_MIN_NEXT_POS,
    NON_DESCRIBED_POS,
    NO_PROCLITIC,
    NOUN,
    NON_GENITIVE_POS,
    NON_HEAD_POS,
    NOUN_QUANT,
    PART_NEG,
    PLURAL_MARKERS,
    PREP,
    PRONOUN_SUFFIXES,
    SENTENCE_END,
    YUJAD_FUSED_FORMS, YUJAD_PRESENT_FORMS,
    VERB,
    WAW_PROCLITICS,
)


def describes_shakl(pos_pattern_info):
    if pos_pattern_info.get("prc0") == AL_DET:
        return False
    return pos_pattern_info["pos"] in DESCRIPTOR_POS


def is_tam_trigger(pos_pattern_info, trigger_lex):
    return (
        pos_pattern_info["lex"] == trigger_lex and pos_pattern_info["pos"] == VERB
    )


def is_qam_trigger(
    tokens,
    index,
    disambiguated,
    trigger_lexes,
    mistagged_surfaces=None,
):
    info = disambiguated[index]
    if info["lex"] in trigger_lexes and info["pos"] == VERB:
        return True
    return _is_negated_qam_mistag(tokens, index, disambiguated, mistagged_surfaces)


def _is_negated_qam_mistag(tokens, index, disambiguated, mistagged_surfaces):

    if not mistagged_surfaces or tokens[index][1] not in mistagged_surfaces:
        return False
    if index == 0:
        return False
    return disambiguated[index - 1]["pos"] == PART_NEG


def is_qabl_trigger(tokens, index, disambiguated, prep_lex, head_surface):
    if index + 1 >= len(tokens):
        return False
    info = disambiguated[index]
    if info["lex"] != prep_lex or info["pos"] != PREP:
        return False
    return _is_qabl_head(tokens[index + 1][1], head_surface)


def _is_qabl_head(word, head_surface, pronoun_suffixes=PRONOUN_SUFFIXES):
    if word == head_surface:
        return True
    return _carries_pronoun(word, head_surface, pronoun_suffixes)


def _carries_pronoun(word, head_surface, pronoun_suffixes=PRONOUN_SUFFIXES):
    if word == head_surface or not word.startswith(head_surface):
        return False
    return word[len(head_surface):] in pronoun_suffixes


def has_qabl_genitive(tokens, head_index, disambiguated, head_surface):
    if _carries_pronoun(tokens[head_index][1], head_surface):
        return True
    if head_index + 1 >= len(tokens):
        return False
    return disambiguated[head_index + 1]["pos"] not in NON_GENITIVE_POS


def is_result_noun(disambiguated, complement_index, result_nouns):
    if complement_index is None or not result_nouns:
        return False
    return disambiguated[complement_index].get("lex") in result_nouns


def is_duty_noun(disambiguated, head_index, duty_nouns):
    if head_index is None or not duty_nouns:
        return False
    return disambiguated[head_index].get("lex") in duty_nouns


def is_licensed_pair(disambiguated, head_index, licensed_pairs):
    if head_index is None or not licensed_pairs:
        return False
    licensed = licensed_pairs.get(disambiguated[head_index].get("lex"))
    if not licensed:
        return False
    following = head_index + 1
    if following >= len(disambiguated):
        return False
    return disambiguated[following].get("lex") in licensed


def complement_head_index(disambiguated, complement_index):
    if complement_index is None:
        return None
    nxt = complement_index + 1
    if disambiguated[complement_index].get("pos") == NOUN_QUANT and nxt < len(
        disambiguated
    ):
        return nxt
    return complement_index


def _waw_member_index(tokens, index, disambiguated):
    word = tokens[index][1]
    if word == "و":
        following = index + 1
        return following if following < len(disambiguated) else None

    info = disambiguated[index]
    if (
        info.get("prc2") in WAW_PROCLITICS
        and info.get("pos") == NOUN
        and info.get("prc1") in NO_PROCLITIC
    ):
        return index
    return None


def _first_alpha(tokens, disambiguated, start, stop):
    for index in range(start, stop):
        if tokens[index][1] in SENTENCE_END:
            return None
        if disambiguated[index].get("pos") == VERB:
            return None
        if tokens[index][1].isalpha():
            return index
    return None


def is_in_waw_chain(tokens, target_index, disambiguated):
    for index in range(target_index + 1, len(tokens)):
        word = tokens[index][1]
        if word in SENTENCE_END:
            return False
        if disambiguated[index].get("pos") == VERB:
            return False

        member = _waw_member_index(tokens, index, disambiguated)
        if member is None:
            continue

        head_has_object = _first_alpha(tokens, disambiguated, target_index + 1, index) is not None
        member_has_object = _first_alpha(
            tokens, disambiguated, member + 1, len(tokens)
        ) is not None
        return head_has_object == member_has_object

    return False


def is_force_intransitive_masdar(word, force_intransitive_masdars):
    if word in force_intransitive_masdars:
        return True
    if word.startswith("ال"):
        return word[2:] in force_intransitive_masdars
    return False


def is_whitelisted_lemma(lemma, whitelisted_lemmas):
    return lemma in whitelisted_lemmas


def is_phrase_whitelisted(tokens, start_index, whitelisted_phrases):
    for phrase in whitelisted_phrases:
        phrase_words = phrase.split()
        n = len(phrase_words)
        candidate = [w for _, w in tokens[start_index : start_index + n]]
        if candidate == phrase_words:
            return True, n
    return False, 1


def is_force_excluded(lex, force_excluded_lemmas):
    return lex in force_excluded_lemmas


def get_suggestion():
    return "يمكن حذف «بشكل» أو استبدالها بصياغة أكثر طبيعية"


def get_explanation():
    FIXED_EXPLANATION = "حشو أسلوبي"
    return FIXED_EXPLANATION


def get_tam_suggestion():
    return "يمكن استبدال «تم» بفعل مبني للمجهول مباشرة"


def get_tam_explanation():
    return "مبني للمجهول مُعرَّب"


def get_qam_suggestion():
    return "يمكن استبدال «قام بـ» بالفعل المباشر"


def get_qam_explanation():
    return "فعل مساعد زائد"


def get_qabl_suggestion():
    return "يمكن إسناد الفعل إلى فاعله مباشرة، أو حذف «من قبل»"


def is_akthar_trigger(pos_pattern_info, trigger_lexes, proclitic):
    if pos_pattern_info["lex"] not in trigger_lexes:
        return False
    return pos_pattern_info.get("prc0") == proclitic


def is_akthar_blocked(disambiguated, index, blocking_lex):
    if index == 0:
        return False
    previous = disambiguated[index - 1]
    return previous["lex"] == blocking_lex and previous["pos"] == PREP


def is_idafa_head(word, pos_pattern_info):
    if pos_pattern_info.get("prc1") not in NO_PROCLITIC:
        return False
    if pos_pattern_info.get("prc0") == AL_DET:
        return True
    for suffix in sorted(PRONOUN_SUFFIXES, key=len, reverse=True):
        if word.endswith(suffix) and len(word) > len(suffix) + 3:
            if word[: -len(suffix)].endswith(PLURAL_MARKERS):
                return True
    return False


def is_described_target(pos_pattern_info):
    return pos_pattern_info["pos"] not in NON_DESCRIBED_POS


def follows_bare_preposition(tokens, index, disambiguated):
    return (
        index > 0
        and disambiguated[index - 1]["pos"] == PREP
        and tokens[index - 1][1] in BARE_PREPOSITIONS
    )


def split_joined_preposition(word, bare_forms):
    """«لواحدة» -> («ل», «واحدة»); (None, None) when nothing is joined."""
    for prefix in JOINED_PREP_PREFIXES:
        if word.startswith(prefix) and word[len(prefix):] in bare_forms:
            return prefix, word[len(prefix):]
    return None, None


def is_ahad_trigger(tokens, index, disambiguated, trigger_lexes,
                    mistagged_surfaces=None):
    if disambiguated[index]["lex"] in trigger_lexes:
        return True
    return tokens[index][1] in (mistagged_surfaces or ())


def is_wahid_trigger(tokens, index, disambiguated, trigger_lexes, prep_lex):
    if disambiguated[index]["lex"] not in trigger_lexes:
        return False
    following = index + 1
    if following >= len(tokens):
        return False
    info = disambiguated[following]
    if info["pos"] != PREP or info["lex"] != prep_lex:
        return False
    return tokens[following][1].endswith(prep_lex)


def is_non_afal_head(word, pos_pattern_info):
    if word.startswith("ال"):
        return True
    if pos_pattern_info["pos"] == NOUN_PROP:
        return True
    lex = pos_pattern_info["lex"]
    if lex in CARDINALS or lex in ORDINAL_HEADS:
        return True
    pattern = "".join(
        ch for ch in pos_pattern_info.get("raw_pattern", "") if ch not in HARAKAT
    )
    if pattern.startswith(("ٱ", "إ")):
        return True
    # the أفعال plural: أهداف, and أموال whose middle root letter is weak
    if pattern.startswith(("أ12ا", "أ1وا", "أ1يا")):
        return True
    if any("3" + suffix in pattern for suffix in PRONOUN_SUFFIXES):
        return True
    return (
        pattern.startswith("أ")
        and pattern[1:2] != "1"
        and pos_pattern_info["pos"] != VERB
    )


def is_afila_plural(info):
    """أقرباء، أعمدة: a plural noun, not the أفعل of a comparison."""
    pattern = "".join(ch for ch in info.get("raw_pattern", "") if ch not in HARAKAT)
    return pattern.startswith(("أ123ا", "أ123ة", "أ123ت"))


def is_tafdil_genitive(pos_pattern_info, passing_num):
    return pos_pattern_info.get("num") != passing_num


def is_afal_head(word, pos_pattern_info):
    if pos_pattern_info["pos"] in NON_HEAD_POS:
        return False
    if pos_pattern_info.get("prc0") == AL_DET:
        return False
    return word.startswith(ALIF_FORMS)


def is_hunak_place(tokens, index, disambiguated, pair_surface):
    if index == 0:
        return False
    if tokens[index - 1][1] == pair_surface:
        return True
    if index > 1 and tokens[index - 2][1] == pair_surface:
        if disambiguated[index - 1]["pos"] == CONJ:
            return True
    previous = disambiguated[index - 1]
    if previous["pos"] != PREP:
        return False

    bare = previous["lex"].translate(ALIF_FOLD)
    return tokens[index - 1][1].translate(ALIF_FOLD).endswith(bare)


def seeks_subject(tokens, index, disambiguated, mistagged_frame_surfaces=None):
    if index == 0:
        return False
    if tokens[index - 1][1] in (mistagged_frame_surfaces or ()):
        return True
    return disambiguated[index - 1]["lex"] in SUBJECT_SEEKERS


def is_hunak_framed(tokens, index, disambiguated):
    if index == 0 or disambiguated[index].get("prc2") not in NO_PROCLITIC:
        return True
    previous = disambiguated[index - 1]
    if previous["pos"] == VERB:
        return previous["lex"] in EXISTENCE_FRAME_VERBS
    return previous["pos"] not in NOMINAL_POS


def is_relative_min(disambiguated, index, min_lex):
    info = disambiguated[index]
    if info["lex"] != min_lex or info.get("prc2") not in NO_PROCLITIC:
        return False
    if index + 1 >= len(disambiguated):
        return False
    return disambiguated[index + 1]["pos"] in RELATIVE_MIN_NEXT_POS


def may_hide_a_verb(disambiguated, index, min_lex):
    if disambiguated[index]["lex"] != min_lex or index + 2 >= len(disambiguated):
        return False
    if disambiguated[index].get("prc2") not in NO_PROCLITIC:
        return False
    word, after = disambiguated[index + 1], disambiguated[index + 2]
    return (
        word["pos"] == NOUN
        and word["lex"] not in LOCATING_ADVERBS
        and after["pos"] == PREP
    )


def is_resumed_min(disambiguated, hunak_index, index, min_lex):
    if not hunak_index or disambiguated[hunak_index - 1]["pos"] == VERB:
        return False
    if disambiguated[index]["lex"] != min_lex or index + 2 >= len(disambiguated):
        return False
    if disambiguated[index].get("prc2") not in NO_PROCLITIC:
        return False
    if disambiguated[index + 1]["pos"] != NOUN:
        return False
    after = index + 2
    if disambiguated[after]["pos"] in (NOUN, ADJ) and after + 1 < len(disambiguated):
        after += 1
    return disambiguated[after]["pos"] == PRON_REL or is_relative_min(
        disambiguated, after, min_lex
    )


def is_negated_event(disambiguated, hunak_index, index):
    if hunak_index and disambiguated[hunak_index - 1]["pos"] == VERB:
        return False
    if disambiguated[index]["pos"] != PART_NEG or index + 1 >= len(disambiguated):
        return False
    verb = disambiguated[index + 1]
    return verb["pos"] == VERB and verb["lex"] != "زال"


def is_hunak_subject(pos_pattern_info, framed):
    pos = pos_pattern_info["pos"]
    if framed:
        return pos not in (CONJ, CONJ_SUB)
    return (
        pos not in NON_SUBJECT_POS
        and pos != PREP
        and pos_pattern_info["lex"] not in LOCATING_ADVERBS
        and pos_pattern_info.get("prc1") in NO_PROCLITIC
        and pos_pattern_info.get("prc2") not in WAW_PROCLITICS
    )


def get_hunak_explanation():
    return "«هناك» للدلالة على الوجود لا على المكان"


def get_hunak_suggestion():
    return "يمكن حذف «هناك» وتقديم الخبر، أو استعمال «ثمّة»"


def is_yujad_trigger(word, pos_pattern_info, trigger_lexes, mistagged_surfaces=()):
    if word in mistagged_surfaces or word in YUJAD_FUSED_FORMS:
        return True
    return word in YUJAD_PRESENT_FORMS and pos_pattern_info["lex"] in trigger_lexes


def get_yujad_explanation():
    return "«يوجد / توجد» منقولة عن there is بدل تقديم الخبر"


def get_yujad_suggestion():
    return "يمكن حذف «يوجد» وتقديم الخبر، أو استعمال «ثمّة» أو «لا» النافية للجنس، أو فعل أدق مثل «يقع» و«يقيم»"


def get_akthar_explanation():
    return "تفضيل مُركَّب بدل صيغة أفعل"


def get_akthar_suggestion():
    return "يمكن استبدال «الأكثر + تمييز» بصيغة أفعل مباشرة"


def get_akthar_tamyiz_explanation():
    return "تمييز منصوب بعد أكثر بدل صيغة أفعل"


def get_akthar_tamyiz_suggestion():
    return "يمكن استبدال «أكثر + تمييز» بصيغة أفعل مباشرة"


def get_ahad_explanation():
    return "حشو في «أحد» قبل أفعل التفضيل"


def get_ahad_suggestion():
    return "يمكن استبدال «أحد + أفعل» بـ«من + أفعل»"


def get_wahid_explanation():
    return "حشو في «واحد / واحدة» قبل «من» وأفعل التفضيل"


def get_wahid_suggestion():
    return "يمكن حذف «واحد / واحدة» والاكتفاء بـ«من + أفعل»"


def get_wahid_ahad_suggestion():
    return "يمكن استبدال «واحد من / واحدة من» بـ«أحد / إحدى»"


def get_qabl_explanation():
    return "فاعل مُقحَم على المبني للمجهول"
