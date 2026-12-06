import re

from camel_tools.utils.dediac import dediac_ar

from app.engine.tags import AL_DET, VERB

WEAK_LETTERS = ["و", "ي", "ء"]
SHADDA = "ّ"
HAMZA_FORMS = "ءأإآئؤ"

#: How an indefinite accusative singular — a تمييز — ends in undiacritized
#: text: the tanwīn fatḥ is written ا, and the other endings are ة, ء, ى.
#: A fact about Arabic orthography, not a tunable list.
TAMYIZ_ENDINGS = ("ا", "ة", "ء", "ى")

#: How a 3rd-person masculine plural perfect ends: ذهبوا، قالوا، اجتمعوا. It
#: collides with `TAMYIZ_ENDINGS` above, because that test reads the tanwīn
#: fatḥ as a bare ا — so the two are indistinguishable by surface alone and
#: the pos tag has to come into it. A تمييز is SINGULAR, so it can never end
#: this way; a weak-final مصدر can (نموا، صحوا), which is why the test is
#: gated on `pos` rather than used on its own. Measured 2026-12-06 over all
#: 1,543 flags both أفعل rules raise on 300K plus the 103 إضافة re-quote rows:
#: six targets end in وا, five read `verb` and every one of those five is a
#: false flag (Ghaida on ذهبوا and on «الأكثر صحواً» — «الأصحّ» does not mean
#: صحوا), while نموا reads `noun` and keeps its flag.
PLURAL_VERB_ENDING = "وا"

#: `prc1` values that mean "no proclitic". Anything else in that slot is a
#: preposition, and a تمييز cannot carry one.
NO_PROCLITIC_VALUES = ("0", "na", "")

#: The measure-II marker on a hollow root — تَفْعِيل of a و/ي middle radical,
#: as in تطوير `تَ1ْوِي3` and تقييم `تَ1ْيِي3`. CAMeL does not always put it at
#: the start: تتويج comes back `1َتْوِي3اً`, because the root's own ت takes the
#: radical-1 slot and the measure prefix is written literally. So the marker is
#: searched for anywhere in the pattern, not only at position 0.
MEASURE_II_HOLLOW = re.compile(r"تْ(وِي|يِي)")

VIII_INFIX_BY_RADICAL = {
    "ص": "ط",
    "ض": "ط",
    "ط": "ط",
    "ظ": "ط",
    "ز": "د",
    "د": "د",
    "ذ": "د",
}


def hollow_weak_letter_from_pattern(camel_root, raw_pattern):
    parts = camel_root.split(".")
    if len(parts) != 3 or parts[1] != "#" or "2" in raw_pattern:
        return None
    if "1" not in raw_pattern or "3" not in raw_pattern:
        return None

    middle = dediac_ar(raw_pattern[raw_pattern.index("1") + 1 : raw_pattern.index("3")])
    middle = middle.lstrip("ا")
    if middle.startswith("و"):
        return "و"
    if middle.startswith("ي"):
        return "ي"
    return None


def generate_root_candidates(camel_root, raw_pattern=""):
    parts = camel_root.split(".")
    if "#" not in parts:
        return ["".join(parts)]

    resolved_letter = hollow_weak_letter_from_pattern(camel_root, raw_pattern)
    if resolved_letter:
        return ["".join(resolved_letter if p == "#" else p for p in parts)]

    return [
        "".join(letter if p == "#" else p for p in parts) for letter in WEAK_LETTERS
    ]


def classify_measure(raw_pattern):
    has_shadda = SHADDA in raw_pattern

    if raw_pattern.startswith(("ٱِسْتَ", "ٱِسْتِ", "اِسْتَ", "اِسْتِ")):
        return "X"
    if raw_pattern.startswith(("ٱِنْ", "اِنْ")):
        return "VII"
    if raw_pattern.startswith(("ٱِ", "اِ")):
        if any(infix in raw_pattern for infix in ("تِ", "طِ", "دِ")):
            return "VIII"
        if len(raw_pattern) > 3 and "ت" in raw_pattern[2:5]:
            return "VIII"
        if "تا" in raw_pattern and raw_pattern.endswith("3"):
            return "VIII"
        return "IV_or_VIII_unclear"
    if raw_pattern.startswith(("إِ", "أَ")):
        return "IV"
    if raw_pattern.startswith("م") and "1ا" in raw_pattern:
        return "III"
    if raw_pattern.startswith("ت"):
        if has_shadda and "ا" not in raw_pattern:
            return "V"
        if "ا" in raw_pattern[:4] and not has_shadda:
            return "VI"
        if (
            "ِي" in raw_pattern
            or "ْيِي" in raw_pattern
            or ("ْ" in raw_pattern and "ي" in raw_pattern)
        ):
            return "II"
        if has_shadda:
            return "V"
        return "V_or_VI_unclear"
    return "I"


def has_afal_form(raw_pattern, lex="", forced_lemmas=(), surface="",
                  no_afal_lemmas=(), proclitic="0", determiner="0", pos=""):
    """Can أفعل التفضيل be built from this word?

    `raw_pattern` must be the STILL-DIACRITIZED pattern. `classify_measure`
    reads kasra, sukun and shadda, and its fallback is "I" — so a
    dediacritized pattern answers yes to everything.

    `forced_lemmas` carries the measured exceptions: a form IV مصدر whose أفعل
    is attested anyway (أهمية -> أهمّ). Capped, and it only ever ADDS a flag.

    `surface` is the ـية test: an abstract noun in ـية has no أفعل whatever its
    measure reads. It must read the surface, not the lex — شعبية lemmatises to
    `شعبي`, which does not end in ـية.

    A م-initial pattern is اسم مفعول / اسم فاعل / مفاعلة, never a measure-I
    مصدر, so it has no أفعل either: `مبيعا` is `مَ1ِي3ا`, not a مصدر at all.
    Reading this off the PATTERN is what makes it safe — radicals appear there
    as digits, so a literal م can only be a prefix, never a first radical.

    `no_afal_lemmas` is the one list the shape tests cannot replace: a
    measure-I تمييز that simply has no أفعل in use. عرضة and شهرة carry the
    IDENTICAL pattern `1ُ2ْ3َةً` and get opposite verdicts, so nothing about the
    form separates them. This list SILENCES, so a wrong entry is a missed
    عرنجية — every entry must be Ghaida's verdict on a real sentence, never a
    guess, and it is capped.

    `proclitic` is the target's `prc1`: a تمييز cannot carry a preposition, so
    بـ + نسبة in «الأقل بنسبة» is not one. The pos gate cannot see this —
    `بنسبة` is an ordinary `noun`.

    `determiner` is the target's `prc0`, and it is the same kind of test: a
    تمييز is منصوب نكرة, so a definite target is not one at all. «أكثر
    **الأعضاء** إسهاما» is an إضافة — أكثر governs a genitive plural and the
    تمييز sits one token further on — and «الأكثر **الأهمية**» is not the
    construction either. This is grammatically categorical rather than a
    judgement, which is why it may silence without a hand verdict: the
    accusative-ending test cannot reach it, since a definite noun still ends
    in ا/ة/ء (الأعضاء، الشهرة).

    A تمييز is منصوب, and an indefinite accusative singular always shows its
    ending in writing: ـاً -> ا, ـةً -> ة, ـاءً -> ء, ـىً -> ى. So a `surface`
    ending in anything else is not a تمييز at all, and the trigger is an
    ordinary comparative adjective — «النسخة الأقل غير المدمجة» is *the cheaper
    version*, with no تفضيل construction in it.

    `pos` is read for one case only, and it is the exception to that ending
    test rather than a second pos gate: a 3mp perfect ends in وا, which the
    ending test accepts as a tanwīn ا. A تمييز is singular, so «أكثر العلماء
    **ذهبوا**» is an ordinary sentence and not this construction. The pos
    condition is load-bearing — نموا and صحوا are real تمييز that end the same
    way, and `noun` is what keeps نموا flagging. See `PLURAL_VERB_ENDING`.
    """
    if lex and lex in forced_lemmas:
        return True
    if lex and lex in no_afal_lemmas:
        return False
    if surface and surface.endswith("ية"):
        return False
    if raw_pattern.startswith("م"):
        return False
    if proclitic not in NO_PROCLITIC_VALUES:
        return False
    if determiner == AL_DET:
        return False
    if MEASURE_II_HOLLOW.search(raw_pattern):
        return False
    if pos == VERB and surface.endswith(PLURAL_VERB_ENDING):
        return False
    if surface and not surface.endswith(TAMYIZ_ENDINGS):
        return False
    if not raw_pattern:
        #: no pattern is not evidence of measure I — `classify_measure` falls
        #: through to "I" on anything it does not recognise, including "".
        return False
    return classify_measure(raw_pattern) == "I"


def same_radical(letter, root_letter):
    return _normalize_hamza(letter) == _normalize_hamza(root_letter)


def _normalize_hamza(letter):
    return "ء" if letter in HAMZA_FORMS else letter


def _root_options(root_field):
    return [option for option in root_field.split(";") if option]


def verb_matches_measure(verb_row, measure):
    verb = verb_row["unvocalized"]
    has_shadda = SHADDA in verb_row["vocalized"]
    root = verb_row.get("root", "")
    roots = _root_options(root)

    def is_first_radical(index):
        if not roots:
            return True
        if index >= len(verb):
            return False
        return any(same_radical(verb[index], option[0]) for option in roots)

    if measure == "X":
        return verb.startswith("است") and is_first_radical(3)

    if measure == "VIII":
        if len(verb) < 4:
            return False
        if verb[1] == "ت":
            return True
        if verb[2] != VIII_INFIX_BY_RADICAL.get(verb[1], "ت"):
            return False
        return is_first_radical(1)

    if measure == "VII":
        return verb.startswith("ان") and is_first_radical(2)

    if measure == "IV":
        if verb.startswith(("ان", "است")):
            return False
        if not verb.startswith(("أ", "ا")):
            return False
        if len(verb) >= 4 and "ت" in verb[1:3] and "ت" not in root:
            return False
        return True

    if measure == "III":
        return len(verb) == 4 and verb[1] == "ا" and is_first_radical(0)

    if measure == "VI":
        return verb.startswith("ت") and len(verb) >= 4 and "ا" in verb

    if measure == "V":
        return verb.startswith("ت") and not verb.startswith("است")

    if measure == "II":
        return len(verb) == 3 and has_shadda

    if measure == "I":
        if len(verb) == 2:
            return has_shadda
        return len(verb) == 3 and not has_shadda

    return True
