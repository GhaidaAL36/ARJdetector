from camel_tools.morphology.database import MorphologyDB
from camel_tools.morphology.analyzer import Analyzer
from camel_tools.disambig.mle import MLEDisambiguator
from camel_tools.utils.dediac import dediac_ar

from app.text.normalize import normalize_lookup_key

_mle = None
_analyzer = None

UNANALYSED = {
    "pos": "",
    "pattern": "",
    "raw_pattern": "",
    "lex": "",
    "prc0": "0",
    #: 🔴 `num` must NOT default to "s". v6.3's genitive test is a deny-list —
    #: pass only on a clearly singular genitive, flag otherwise (Ghaida's
    #: ruling, 2026-12-05) — so a default of "s" would make every unanalysed
    #: token silence its sentence, which is the one direction that rule may
    #: not fail in. "" is not "s", so an unanalysed genitive flags.
    "num": "",
    "prc1": "0",
    "prc2": "0",
}


def _get_mle():
    global _mle
    if _mle is None:
        _mle = MLEDisambiguator.pretrained()
    return _mle


def _get_analyzer():
    global _analyzer
    if _analyzer is None:
        _analyzer = Analyzer(MorphologyDB.builtin_db())
    return _analyzer


def get_pos_and_pattern_in_context(tokens):
    mle = _get_mle()
    words = [word for _, word in tokens]
    disambiguated = mle.disambiguate(words)

    results = []
    for entry in disambiguated:
        if not entry.analyses:
            results.append(dict(UNANALYSED))
            continue

        top_analysis = entry.analyses[0].analysis
        pos = top_analysis.get("pos", "")
        pattern = dediac_ar(top_analysis.get("pattern", ""))
        #: still diacritized. `classify_measure` reads the structural marks
        #: (kasra, sukun, shadda) that dediacritization removes, so a rule that
        #: needs a measure must use this and not `pattern`.
        raw_pattern = top_analysis.get("pattern", "")
        lex = normalize_lookup_key(dediac_ar(top_analysis.get("lex", "")))
        #: grammatical number of the token, which v6.3 reads on the genitive
        #: after an أفعل head: التفضيل governs a plural («أحد أهم الأسباب»)
        #: while an ordinary partitive إضافة governs a singular («أحد أعضاء
        #: المجلس»). The head's own analysis cannot separate those — أشهر
        #: comes back as the plural *months* in all 22 corpus occurrences of
        #: the تفضيل reading — so the number of the NEXT token is the signal,
        #: measured at V63-3 and scored at V63-6.
        #:
        #: 🔴 It takes values beyond s/p/d: "na" and "-" both occur, and
        #: neither means singular. Reading either as singular silences a real
        #: case, which a probe did on 2026-12-06 and reported 65 misses where
        #: there are 39.
        num = top_analysis.get("num", "")
        prc2 = top_analysis.get("prc2", "")
        prc1 = top_analysis.get("prc1", "")
        prc0 = top_analysis.get("prc0", "")
        results.append(
            {
                "pos": pos,
                "pattern": pattern,
                "raw_pattern": raw_pattern,
                "lex": lex,
                "num": num,
                "prc0": prc0,
                "prc1": prc1,
                "prc2": prc2,
            }
        )

    return results


def analyze_word(word):
    return _get_analyzer().analyze(word)


def _has_bare_reading(word, tags):
    """Does the analyser allow `word`, with no clitics, as one of `tags`? Says
    what is possible, never what the sentence means."""
    return any(
        analysis["pos"] in tags
        and analysis.get("prc2", "0") == "0"
        and analysis.get("enc0", "0") == "0"
        for analysis in analyze_word(word)
    )


def has_noun_reading(word):
    """For a word the sentence-level model tagged `verb`: «تناقض» can be a
    noun, «تسير» cannot."""
    return _has_bare_reading(word, ("noun", "adj"))


def has_verb_reading(word):
    """The mirror case: «شذ» is tagged `noun` in «هناك من شذ عن ذلك»."""
    return _has_bare_reading(word, ("verb",))
