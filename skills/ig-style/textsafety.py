"""
textsafety.py - decide which invisible characters are doing real work.

Most invisible format characters in a caption are junk left by copy-paste.
Some are load-bearing, and deleting them breaks what the reader sees:

  ZWJ  U+200D            glues emoji into one glyph: 👩‍💻, 👨‍👩‍👧, 🏳️‍🌈.
                         Deleting it splits them into separate emoji.
  TAG  U+E0020-U+E007F   spell the subdivision flags (England, Scotland,
                         Wales) after a black flag 🏴. Anywhere else they
                         are hidden text and still get removed.
  ZWNJ U+200C            needed between letters in Persian and several
                         Indic scripts.
  LRM, RLM, ALM          direction marks that keep Arabic and Hebrew text
                         in the right order when it is mixed with English.

clean.py and stylescore.py both call protected_positions() so the cleaner
never deletes these and the score never counts them against the draft.
"""

import unicodedata

ZWJ = 0x200D
ZWNJ = 0x200C
BIDI_MARKS = {0x200E, 0x200F, 0x061C}
BLACK_FLAG = 0x1F3F4
TAG_START, TAG_END = 0xE0020, 0xE007F
VARIATION_SELECTORS = {0xFE0E, 0xFE0F}

# Ranges that hold emoji and the pictographs emoji are built from.
_PICTO = [
    (0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2300, 0x23FF), (0x2B00, 0x2BFF),
    (0x2190, 0x21FF), (0x2934, 0x2935), (0x3030, 0x3030), (0x303D, 0x303D),
    (0x3297, 0x3299), (0x00A9, 0x00A9), (0x00AE, 0x00AE), (0x203C, 0x203C),
    (0x2049, 0x2049), (0x2122, 0x2122), (0x2139, 0x2139),
]

_RTL = [(0x0590, 0x08FF), (0xFB1D, 0xFDFF), (0xFE70, 0xFEFF)]


def _in(cp, ranges):
    return any(a <= cp <= b for a, b in ranges)


def is_pictographic(ch):
    return _in(ord(ch), _PICTO)


def has_rtl(text):
    return any(_in(ord(c), _RTL) for c in text)


def _prev_base(text, i):
    """The nearest character before i that is not a variation selector."""
    j = i - 1
    while j >= 0 and ord(text[j]) in VARIATION_SELECTORS:
        j -= 1
    return text[j] if j >= 0 else ""


def _is_complex_letter(ch):
    return bool(ch) and ord(ch) > 0x024F and unicodedata.category(ch).startswith(("L", "M"))


def protected_positions(text):
    """Indices of invisible characters that must survive cleaning."""
    keep = set()
    rtl = has_rtl(text)
    n = len(text)
    i = 0
    while i < n:
        cp = ord(text[i])
        if cp == ZWJ:
            before = _prev_base(text, i)
            after = text[i + 1] if i + 1 < n else ""
            if before and after and is_pictographic(before) and is_pictographic(after):
                keep.add(i)
        elif cp == BLACK_FLAG:
            # 🏴 + tag letters + CANCEL TAG (U+E007F) is one flag.
            j = i + 1
            while j < n and TAG_START <= ord(text[j]) < TAG_END:
                j += 1
            if j < n and ord(text[j]) == TAG_END and j > i + 1:
                keep.update(range(i + 1, j + 1))
                i = j
        elif cp == ZWNJ:
            before = text[i - 1] if i else ""
            after = text[i + 1] if i + 1 < n else ""
            if _is_complex_letter(before) and _is_complex_letter(after):
                keep.add(i)
        elif cp in BIDI_MARKS and rtl:
            keep.add(i)
        i += 1
    return keep
