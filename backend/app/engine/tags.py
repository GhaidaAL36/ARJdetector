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

NON_GENITIVE_POS = frozenset({PUNC, PREP, CONJ, CONJ_SUB, PART, PRON})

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

PLURAL_MARKERS = ("ات", "ة", "ت", "ين", "ون")


ALIF_FORMS = ("ا", "أ", "إ", "آ")


CARDINALS = frozenset(
    {
        "ثلاث", "ثلاثة", "أربع", "اربع", "أربعة", "اربعة",
        "خمس", "خمسة", "ست", "ستة", "سبع", "سبعة",
        "ثمان", "ثماني", "ثمانية", "تسع", "تسعة", "عشر", "عشرة",
    }
)


ORDINAL_HEADS = frozenset({"أول", "أولى", "أوائل", "آخر", "أواخر"})

NON_WAHID_GENITIVE_POS = frozenset({PREP, DIGIT})

HARAKAT = frozenset("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670")


EXISTENCE_FRAME_VERBS = frozenset(
    {"كان", "ليس", "زال", "عاد", "أصبح", "صار", "بات", "دام", "وجد"}
)

SUBJECT_SEEKERS = frozenset({"أن", "إن", "ليس", "وجد"})

LOCATING_ADVERBS = frozenset(
    {"قبل", "بعد", "تحت", "فوق", "أثناء", "خلال", "ضمن", "منذ"}
)

NOMINAL_POS = frozenset({NOUN, ADJ, NOUN_PROP, NOUN_QUANT, "noun_num", DIGIT})

NON_SUBJECT_POS = frozenset(
    {CONJ, CONJ_SUB, PART, PART_NEG, PART_VERB, PRON, ABBREV}
)

RELATIVE_MIN_NEXT_POS = frozenset({VERB, PART_NEG, PRON})

QUOTE_MARKS = frozenset('"“”«»‘’\'([')

ALIF_FOLD = str.maketrans("أإآ", "ااا")

YUJAD_PRESENT_FORMS = frozenset(
    prefix + person + "وجد" + ending
    for prefix in ("", "و", "ف", "س", "وس", "فس", "ل", "ول", "فل")
    for person in ("ي", "ت")
    for ending in ("", "ان", "ون", "ن")
)

YUJAD_FUSED_FORMS = frozenset(
    prefix + person + "وجد" + ending
    for prefix in ("لا", "ولا", "فلا", "ما", "وما")
    for person in ("ي", "ت")
    for ending in ("", "ان", "ون", "ن")
)

#: a preposition standing alone; «بها» and «له» are tagged prep too
BARE_PREPOSITIONS = frozenset(
    prefix + word
    for prefix in ("", "و", "ف")
    for word in (
        "في", "فى", "من", "إلى", "الى", "الي", "إلي", "على", "علي",
        "عن", "مع", "منذ", "حتى", "لدى", "خلال",
    )
)

#: «لواحدة / بواحد / كواحد»: the preposition joined to the word
JOINED_PREP_PREFIXES = tuple(
    prefix + letter for prefix in ("", "و", "ف") for letter in ("ل", "ب", "ك")
)

AHAD_BARE_FORMS = frozenset({"أحد", "احد", "إحدى", "احدى", "أحدى", "إحدي", "احدي"})

# --- «واحد» as the predicate: the first full-sentence rewrite (v7.1) ---

WAHID_BARE_FORMS = frozenset({"واحد", "واحدا", "واحدة"})

COPULA_LEXES = frozenset(
    {
        "عد", "اعتبر", "كان", "أصبح", "صار", "بات", "ظل", "زال", "بقي",
        "جعل", "وصف", "صنف", "لقب", "ليس",
    }
)

#: CAMeL reads «تعد» as lex عاد, so these are matched by spelling
COPULA_TAUDD_SURFACES = frozenset(
    prefix + person + "عد" for prefix in ("", "و", "ف") for person in ("ي", "ت")
)

WAHID_BLOCKING_PREV = frozenset(
    {"بعد", "قبل", "خلال", "بين", "عند", "لدى", "ضمن", "مع", "مجرد"}
)

# --- «بشكل» + adjective as an adverb (v7.3) ---

BSHAKL_TRIGGERS = frozenset({"بشكل", "وبشكل", "فبشكل"})

#: end in ي but are not nisba: «بشكل قوي» is not «قويا»
NON_NISBA = frozenset({"قوي", "ذكي", "غني", "نقي", "جلي", "خفي", "سوي", "شهي", "بهي"})

#: «واسع النطاق», «أحادي الجانب»: the next word belongs to the adjective
IDAFA_ADJECTIVES = frozenset(
    {"واسع", "أحادي", "احادي", "ثنائي", "ثلاثي", "متعدد", "شديد", "بالغ", "طويل"}
)

#: fit right after a verb only: «فهم المرض أفضل» reads as another sentence
AFAL_ADVERBS = frozenset(
    {"أفضل", "أسرع", "أقل", "أوسع", "أقوى", "أعمق", "أسهل", "أبطأ", "أسوأ"}
)

DEGREE_WORDS = frozenset({"جدا", "للغاية", "نسبيا"})

CHAIN_WORDS = frozenset({"أو", "او", "ثم", "،", ",", "و"})

# --- «الأكثر / أكثر» + تمييز as one أفعل word (v7.4) ---

#: can follow «أصعب» without joining it: «أصعب بعد الانتخابات»
AFAL_SAFE_NEXT = LOCATING_ADVERBS | frozenset(
    {
        "بين", "عند", "عندما", "حول", "وسط", "لدى", "مثل", "أيضا", "أمام",
        "عبر", "نحو", "ضد", "دون", "داخل", "خارج", "حيث", "مقابل", "حاليا",
        "حين", "حينما", "بعدما", "كلما", "طالما", "مقارنة", "اليوم", "الآن",
    }
)
