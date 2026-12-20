# --- pos ---
VERB = "verb"
NOUN = "noun"
ADJ = "adj"
NOUN_PROP = "noun_prop"
PART_NEG = "part_neg"
NOUN_QUANT = "noun_quant"
PREP = "prep"
PUNC = "punc"
CONJ = "conj"
CONJ_SUB = "conj_sub"
PART = "part"
PART_VERB = "part_verb"
PRON = "pron"
PRON_REL = "pron_rel"
PRON_DEM = "pron_dem"
PRON_INTERROG = "pron_interrog"
DIGIT = "digit"
ADV = "adv"
ADV_REL = "adv_rel"
ADV_INTERROG = "adv_interrog"
ABBREV = "abbrev"
FOREIGN = "foreign"

# --- proclitics ---
AL_DET = "Al_det"
BI_PREP = "bi_prep"

DESCRIPTOR_POS = frozenset({ADJ, NOUN, NOUN_PROP})

WAW_PROCLITICS = frozenset({"wa_part", "wa_conj", "wa_sub"})

#: "no proclitic in this slot". `na` appears on punctuation.
NO_PROCLITIC = frozenset({"0", "na", ""})

#: sentence-final punctuation. A comma is deliberately absent — it separates
#: chain members rather than ending the chain.
SENTENCE_END = frozenset({".", "!", "?", "؟", "۔"})

#: pos tags that cannot head a مضاف إليه: function words and punctuation.
#: A DENY-list, deliberately — the polarity is the safety property. An unknown
#: or newly-invented tag then FLAGS, which is the tolerated direction; an
#: allow-list would silence it, and a silent miss is the one thing the rule may
#: not do. Measured over 1,469 corpus occurrences of bare «من قبل»: the tags
#: outside both lists (pron_dem, pron_interrog, pron_rel, digit, foreign,
#: abbrev, verb) are 30 sentences, 26 of them real agents.
NON_GENITIVE_POS = frozenset({PUNC, PREP, CONJ, CONJ_SUB, PART, PRON})

#: pos tags that الأكثر/الأقلّ cannot be describing: function words,
#: punctuation, numerals. A DENY-list, same polarity as NON_GENITIVE_POS and
#: for the same reason — an unfamiliar tag then reaches the measure test and
#: may FLAG, which is the tolerated direction, whereas an allow-list would
#: silence it. Measured over 2,608 corpus occurrences of the trigger: these
#: stop 233, every one of them correctly (في 93 · منذ 18 · حتى 15 · على 13 ·
#: إلى 10 · أن · عن · خلال · لا · قد · هذا · التي · هو).
#:
#: `verb` is deliberately ABSENT. 76 occurrences of a real تمييز are tagged
#: verb in context (فقرا 58، فتكا 8، لفتا، شوقا، تعبا، فسادا…), and silencing
#: them would be missed عرنجية. Admitting every verb-tagged target costs one
#: extra occurrence in 300K once a preceding «على» is excluded, which is why
#: no shape test guards it (design C, ratified 2026-11-24).
NON_DESCRIBED_POS = frozenset(
    {
        PUNC, PREP, CONJ, CONJ_SUB, PART, PART_NEG, PART_VERB,
        PRON, PRON_REL, PRON_DEM, PRON_INTERROG,
        DIGIT, ADV, ADV_REL, ADV_INTERROG, ABBREV, FOREIGN,
    }
)

PART_DET = "part_det"
PART_FOCUS = "part_focus"
PART_FUT = "part_fut"
PART_INTERROG = "part_interrog"
PART_RESTRICT = "part_restrict"
PART_VOC = "part_voc"
PRON_EXCLAM = "pron_exclam"
INTERJ = "interj"
LATIN = "latin"

#: pos tags that cannot head the إضافة after «أحد / إحدى». A DENY-list, same
#: polarity and same reason as `NON_GENITIVE_POS` and `NON_DESCRIBED_POS`: an
#: unfamiliar tag must reach the decision rather than silence it.
#:
#: The membership is the probes' own list **verbatim**, which is what lets
#: V63-4's ladder and V63-6's scores transfer to the shipped rule — change a
#: member and those numbers stop describing this code. It stops 671 of 7,106
#: trigger occurrences (9.4%), and the commonest are alif-initial function
#: words the أفعل shape test cannot see: أن 64 · إلى · أو · إن, beside في 106
#: and من 104.
#:
#: 🔶 `foreign` is deliberately OUT, unlike `NON_DESCRIBED_POS`. v5 measured
#: أحد itself coming back `foreign` in real corpus text, and a foreign-tagged
#: alif-initial token in the head slot is more likely a mistagged Arabic word
#: than a real exclusion — silencing it would be a missed عرنجية, and that is
#: the direction this list may not fail in.
NON_HEAD_POS = frozenset(
    {
        PUNC, PREP, CONJ, CONJ_SUB, PART, PART_NEG, PART_VERB,
        PART_DET, PART_FOCUS, PART_FUT, PART_INTERROG, PART_RESTRICT,
        PART_VOC, PRON, PRON_REL, PRON_DEM, PRON_INTERROG, PRON_EXCLAM,
        ABBREV, DIGIT, ADV, ADV_REL, ADV_INTERROG, INTERJ, LATIN,
    }
)

# --- Arabic orthography ---

PRONOUN_SUFFIXES = frozenset(
    {
        "ه", "ها", "هما", "هم", "هن",   # 3rd person
        "ك", "كما", "كم", "كن",         # 2nd person
        "ي", "نا",                      # 1st person
    }
)

#: Markers a noun carries directly before a possessive pronoun when it is
#: plural or ـة-feminine. Used to tell an **إضافة head** from a تمييز: a تمييز
#: is منصوب نكرة and singular, so it can carry no possessive pronoun at all,
#: while «أكثر قادتها دهاء» puts the pronoun behind a plural marker
#: (قادت+ها · سنوات+ها · جنرالات+ها · رهانات+ها · حركات+ها). A bare ة never
#: appears here because ة before a clitic is written ت.
#:
#: This is a SURFACE test on purpose, measured 2026-12-05 over the 1,543 flags
#: both أفعل rules raise on 300K: it matches exactly 5 targets — the four
#: known إضافة heads plus حركاتها — and no real تمييز, because an accusative
#: تمييز writes its tanwin as ا and its stem never ends in a plural marker
#: (حرمانا، جنونا، عنفوانا، حزنا، يمينا، رفاها all pass). The three principled
#: fields were tried first and are all unusable: `stt` fires on a third of all
#: flags, `enc0` reads `3ms_poss` on ordinary ـة-final تمييز AND `0` on
#: رهاناتها, and `PRONOUN_SUFFIXES` alone hits those same ـاً-final words.
PLURAL_MARKERS = ("ات", "ة", "ت", "ين", "ون")

#: The alif an أفعل opens with, in every spelling real text uses. أَفْعَل،
#: أَفْعال and أَفْعُل all begin here — which is exactly why the shape alone
#: cannot decide this rule's verdict (V63-3: «أحد أعضاء المجلس» is a broken
#: plural and فصيح), and why it is used only to find the slot the genitive
#: test then decides.
ALIF_FORMS = ("ا", "أ", "إ", "آ")

#: Arabic's cardinals from three to ten, which govern a plural genitive — so
#: «أحد أهم **أربع** جزرٍ» puts the real plural at index+3, exactly as a
#: coordinated أفعل does, and reading the adjacent token instead silences the
#: sentence. Measured 2026-12-06: 4 occurrences in 300K, and fixing them cost
#: no new miss and no new false flag.
#:
#: 🔴 There is no numeral `pos` to test instead — `أربع` comes back
#: `pos=noun_prop` and `عشرة` comes back `pos=noun`, so the slot's tag carries
#: nothing. Lesson 1, on a field nothing in `app/` had read.
#:
#: It is here rather than in `data/` because it is a **closed class the
#: grammar fixes**, like `PRONOUN_SUFFIXES` above — Arabic has these cardinals
#: and no more of them. Changing it does not configure the rule, it breaks it,
#: which is this project's own test for what may not live in a config file.
#: Both hamza spellings are listed because the comparison is against a
#: dediacritized `lex` and nothing folds the hamza for it.
CARDINALS = frozenset(
    {
        "ثلاث", "ثلاثة", "أربع", "اربع", "أربعة", "اربعة",
        "خمس", "خمسة", "ست", "ستة", "سبع", "سبعة",
        "ثمان", "ثماني", "ثمانية", "تسع", "تسعة", "عشر", "عشرة",
    }
)

#: The ordinal-like heads that look like أفعل but are not التفضيل in
#: «واحد من …»: «واحدة من أوائل الدول», «واحدة من آخر إطلالاته». Ghaida ruled
#: them PASS for AR012, 2026-12-13. A closed class, like CARDINALS: آخر has
#: the very pattern of a real أفعل (آمن), so no shape test can stand in.
ORDINAL_HEADS = frozenset({"أول", "أولى", "أوائل", "آخر", "أواخر"})

#: What can never be the genitive of «واحد من + أفعل»: a preposition
#: («واحد من أكثر من 100 مليون» — أكثر is the comparative, not التفضيل) or a
#: written number («واحد من أغنى 100 شخص»). Ghaida ruled both false flags on
#: the AR012 core draw, 2026-12-16. Punctuation is deliberately NOT here: a
#: quote mark often sits before the real plural («كواحد من أبرز "…").
NON_WAHID_GENITIVE_POS = frozenset({PREP, DIGIT})

#: The short vowels, shadda, sukun and dagger alif — stripped from a raw
#: CAMeL pattern so its letters and radical digits can be compared.
HARAKAT = frozenset("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670")

#: Verbs that put no event before «هناك»: كان وأخواتها plus «وجد». After one
#: of them «هناك» means "there is" even when a preposition follows («كان هناك
#: في إسرائيل 853 ألف عاطل»). بقي and ظل are deliberately OUT: «وبقي هناك حتى
#: عام 1949» is a place (5 of 5 in 300K), and before a noun they flag anyway.
EXISTENCE_FRAME_VERBS = frozenset(
    {"كان", "ليس", "زال", "عاد", "أصبح", "صار", "بات", "دام", "وجد"}
)

#: Words that must have a subject of their own, so a «هناك» right after one can
#: never be the place: «إن هناك …»، «ليس هناك …»، «لا يوجد هناك …». Whatever
#: follows flags, a comma or a mistagged verb included.
SUBJECT_SEEKERS = frozenset({"أن", "إن", "ليس", "وجد"})

#: ظروف that only locate in time or place: «هجمات هناك بعد عام» keeps the place
#: reading. A closed class, read only when a noun or ordinary verb is before.
#: عند is out on purpose: «هناك عندنا من يطرح…» means "there is".
LOCATING_ADVERBS = frozenset(
    {"قبل", "بعد", "تحت", "فوق", "أثناء", "خلال", "ضمن", "منذ"}
)

#: What can stand before «هناك» as part of the previous phrase, so «هناك» may
#: be its place («المصانع هناك استأنفت الإنتاج»). Anything else is a frame.
NOMINAL_POS = frozenset({NOUN, ADJ, NOUN_PROP, NOUN_QUANT, "noun_num", DIGIT})

#: Tags after «noun + هناك» that cannot be a subject it introduces; in a frame
#: only the two conjunction tags are denied. A deny-list for the usual reason: an unfamiliar tag must flag, not pass. VERB is not here
#: because CAMeL tags nouns as verbs in this slot («هناك تناقض»), so verbs get
#: a test of their own.
NON_SUBJECT_POS = frozenset(
    {CONJ, CONJ_SUB, PART, PART_NEG, PART_VERB, PRON, ABBREV}
)

#: What follows «من» when it means "those who": «هناك من يقول / لا يعرف / هو».
RELATIVE_MIN_NEXT_POS = frozenset({VERB, PART_NEG, PRON})

#: Marks that open or close a quotation without ending the phrase.
QUOTE_MARKS = frozenset('"“”«»‘’\'([')

#: Folds the hamza seats for one comparison only: the corpus writes «الى» where
#: the lemma is «إلى».
ALIF_FOLD = str.maketrans("أإآ", "ااا")
