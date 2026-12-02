#!/usr/bin/env python3
"""
clean.py - a style cleaner for captions, scripts, comments and DMs.

Three passes, in this order:

  1. INVISIBLE   delete or normalise stray copy-paste characters: zero-width
                 spaces, word joiners, soft hyphens, BOMs, hidden tag text,
                 non-breaking and narrow spaces. Characters that are doing
                 real work are kept: the joiner inside an emoji like 👩‍💻,
                 the tags inside the England/Scotland/Wales flags, and the
                 marks Persian, Arabic, Hebrew and Indic text need
                 (see textsafety.py).
  2. TYPOGRAPHIC em dash -> full stop when a new clause follows, otherwise a
                 comma; a paired aside "— like this —" becomes commas. En dash
                 -> hyphen, curly quotes -> straight, ellipsis -> three dots.
  3. LEXICAL     replace stock words in slop.json with plain ones, preserving
                 capitalisation. Entries marked "action": "flag" are never
                 replaced, only reported, because they have real meanings
                 ("landscape photography", "a dog harness", "Arsenal").

Never touched: URLs, and any phrase listed under "protect" in slop.json or
passed with --protect (your own call to action, a brand name, a catchphrase).

Structural patterns (rule-of-three, "not just X, it's Y", hashtag walls) are
REPORTED, never auto-rewritten - rewriting a sentence's shape needs judgement,
so that is the model's job, not a regex's.

Usage
  python3 clean.py draft.txt
  python3 clean.py draft.txt --report
  pbpaste | python3 clean.py - --report
  python3 clean.py draft.txt --json
  python3 clean.py draft.txt -o clean.txt
  python3 clean.py draft.txt --protect "Comment CONTRACT,save this for later"
"""

import argparse
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "slop.json")
sys.path.insert(0, HERE)
from textsafety import protected_positions  # noqa: E402

URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")


def load_lexicon(path=LEX):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _cp(spec):
    """'U+200B' -> '\\u200b';  'U+E0000-U+E007F' -> (start, end)."""
    if "-" in spec:
        a, b = spec.split("-")
        return (int(a[2:], 16), int(b[2:], 16))
    return int(spec[2:], 16)


def protect_urls(text):
    """Swap URLs for placeholders so no pass rewrites inside a link."""
    found = []

    def stash(m):
        found.append(m.group(0))
        return f"\x00URL{len(found) - 1}\x00"

    return URL_RE.sub(stash, text), found


def restore_urls(text, found):
    for i, url in enumerate(found):
        text = text.replace(f"\x00URL{i}\x00", url)
    return text


def protect_phrases(text, phrases):
    """Swap protected phrases for placeholders so no pass rewrites them."""
    found = []
    for phrase in sorted({p.strip() for p in phrases if p.strip()}, key=len, reverse=True):
        pattern = re.compile(re.escape(phrase).replace(r"\ ", r"\s+"), re.IGNORECASE)

        def stash(m):
            found.append(m.group(0))
            return f"\x00KEEP{len(found) - 1}\x00"

        text = pattern.sub(stash, text)
    return text, found


def restore_phrases(text, found):
    for i, phrase in enumerate(found):
        text = text.replace(f"\x00KEEP{i}\x00", phrase)
    return text


def pass_invisible(text, lex):
    """Delete or space-normalise stray invisible characters. Returns (text, hits).

    Characters that protected_positions() marks as load-bearing (emoji
    joiners, flag tags, script joiners, direction marks in RTL text) stay.
    """
    keep = protected_positions(text)
    rules = []
    for entry in lex["invisible"]:
        cp = _cp(entry["cp"])
        lo, hi = cp if isinstance(cp, tuple) else (cp, cp)
        rules.append((lo, hi, entry))
    counts, out, stray = {}, [], 0
    for i, c in enumerate(text):
        if i in keep:
            out.append(c)
            continue
        o = ord(c)
        rule = next((r for r in rules if r[0] <= o <= r[1]), None)
        if rule:
            entry = rule[2]
            counts[entry["cp"]] = counts.get(entry["cp"], 0) + 1
            out.append("" if entry["action"] == "delete" else " ")
        elif unicodedata.category(c) == "Cf":
            stray += 1                       # any other format char is invisible
        else:
            out.append(c)
    hits = [{"name": e["cp"] + " " + e["name"], "count": counts[e["cp"]], "action": e["action"]}
            for _, _, e in rules if e["cp"] in counts]
    if stray:
        hits.append({"name": "other invisible format chars", "count": stray,
                     "action": "delete"})
    kept = len(keep)
    if kept:
        hits.append({"name": "emoji / flag / script joiners", "count": kept, "action": "kept"})
    return "".join(out), hits


# Words that open a new clause. An em dash in front of one of these is
# joining two sentences, and a comma there would be a comma splice
# ("pricing is hard, it isn't"), so it becomes a full stop instead.
CLAUSE_OPENERS = {
    "i", "i'm", "i've", "i'd", "i'll", "it", "it's", "you", "you're", "you've",
    "we", "we're", "we've", "they", "they're", "he", "she", "there's",
    "here's", "nobody", "everyone", "everybody", "nothing", "that's",
}


def _em_dash(text):
    # A paired aside, "the clause — the one I missed — cost me", reads as commas.
    text = re.sub(r"\s*—\s*([^—\n.!?]{1,80}?)\s*—\s*", r", \1, ", text)

    def single(m):
        word = m.group(1)
        if word and word.lower().replace("’", "'") in CLAUSE_OPENERS:
            return ". " + word[0].upper() + word[1:]
        return ", " + word

    return re.sub(r"\s*—\s*([A-Za-z'’]*)", single, text)


def pass_typographic(text, lex):
    hits = []
    for entry in lex["typographic"]:
        ch = entry["from"]
        n = text.count(ch)
        if not n:
            continue
        to = "full stop or comma" if ch == "—" else (entry["to"].strip() or "(space)")
        hits.append({"name": f"{ch} {entry['name']}", "count": n, "to": to})
        if ch == "—":
            text = _em_dash(text)
        elif ch == "–":
            text = re.sub(r"\s*–\s*(?=\d)", "-", text)      # 5–10  -> 5-10
            text = re.sub(r"\s+–\s+", ", ", text)            # used as em dash
            text = text.replace("–", "-")
        else:
            text = text.replace(ch, entry["to"])
    # A comma inserted before existing punctuation reads wrong.
    text = re.sub(r",\s*([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*\n", "\n", text)
    return text, hits


def _match_case(src, repl):
    if not repl:
        return repl
    if src.isupper() and len(src) > 1:
        return repl.upper()
    if src[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def pass_lexical(text, lex):
    """Replace slop words and phrases. Longest first so phrases win.

    Entries with "action": "flag" are reported for review and left in place.
    Returns (text, replaced_hits, flagged_hits).
    """
    hits, flagged = [], []
    entries = sorted(lex["phrases"] + lex["words"],
                     key=lambda e: len(e["find"]), reverse=True)
    for entry in entries:
        find = entry["find"]
        pattern = re.compile(r"\b" + re.escape(find).replace(r"\ ", r"\s+") + r"\b",
                             re.IGNORECASE)
        found = pattern.findall(text)
        if not found:
            continue
        if entry.get("action") == "flag":
            flagged.append({"find": find, "suggest": entry.get("replace") or "(cut it)",
                            "count": len(found), "why": entry.get("why", "")})
            continue
        hits.append({"find": find, "replace": entry["replace"] or "(deleted)",
                     "count": len(found), "family": entry["family"]})
        text = pattern.sub(lambda m: _match_case(m.group(0), entry["replace"]), text)
    # Clean up after deletions. Deleting a whole clause leaves orphaned
    # punctuation behind ("system. ." or a line that now opens on a comma),
    # and that reads worse than the slop did.
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"(?m)^[ \t]*(?:[,.;:]+[ \t]*)+", "", text)
    text = re.sub(r"(?m)^[ \t](?=\S)", "", text)       # one space left by a deletion.
                                                      # Deeper indents are deliberate.
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*([,.;:!?])", r"\1", text)      # an em dash became a comma,
                                                      # then the clause after it went
    text = text.replace("...", "\x00ELL\x00")          # protect real ellipses
    text = re.sub(r"\.\s*\.+", ".", text)
    text = re.sub(r"([!?])\s*\.", r"\1", text)
    text = text.replace("\x00ELL\x00", "...")
    text = re.sub(r"(?m)^[ \t]+$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # An em dash that became a comma, followed by a sentence connective, leaves
    # a splice ("is important, also, it's proof"). Promote it to a full stop.
    text = re.sub(r",\s*(also|so|still|basically|in the end)\s*,\s*",
                  lambda m: ". " + m.group(1)[0].upper() + m.group(1)[1:] + ", ", text)
    return text, hits, flagged


def scan_structures(text, lex):
    flags = []
    for s in lex["structures"]:
        try:
            pattern = re.compile(s["regex"], re.MULTILINE)
        except re.error:
            continue
        found = pattern.findall(text)
        if found:
            flags.append({"name": s["name"], "count": len(found), "fix": s["fix"]})
    # Sentence-length uniformity is structural too.
    lens = [len(s.split()) for s in SENT_RE.findall(text) if len(s.split()) > 2]
    if len(lens) >= 4:
        mean = sum(lens) / len(lens)
        var = sum((n - mean) ** 2 for n in lens) / len(lens)
        cv = (var ** 0.5) / mean if mean else 0
        if cv < 0.35:
            flags.append({
                "name": f"Uniform sentence length (variation {cv:.2f})",
                "count": len(lens),
                "fix": "Break one sentence in half. Let another run long. Even rhythm reads as flat.",
            })
    return flags


def restore_capitals(original, text):
    """Deleting an opener leaves the next word lower case.

    Only fix it for writers who capitalise their sentences in the first place:
    a deliberately lower-case voice is a style, not an artefact, and shouting
    over it would be exactly the kind of thing this script exists to stop.
    """
    starts = re.findall(r"(?:^|[.!?]\s+|\n)\s*([A-Za-z])", original)
    if not starts or sum(1 for c in starts if c.isupper()) * 2 < len(starts):
        return text
    return re.sub(r"(?:^|(?<=[.!?] )|(?<=[.!?]\n)|(?<=\n))\s*([a-z])",
                  lambda m: m.group(0)[:-1] + m.group(1).upper(), text)


def clean(text, lex, protect=()):
    raw_for_case = text
    text, urls = protect_urls(text)
    text, kept = protect_phrases(text, list(lex.get("protect", [])) + list(protect))
    text, inv = pass_invisible(text, lex)
    text, typo = pass_typographic(text, lex)
    text, lexi, flagged = pass_lexical(text, lex)
    text = restore_capitals(raw_for_case, text)
    text = restore_phrases(text, kept)
    text = restore_urls(text, urls)
    return text.strip() + "\n", {
        "invisible": inv,
        "typographic": typo,
        "lexical": lexi,
        "review": flagged,
        "structures": scan_structures(text, lex),
    }


def render_report(report, out=sys.stderr):
    def head(title):
        print(f"\n{title}\n" + "-" * len(title), file=out)

    total = sum(h["count"] for h in report["invisible"] if h["action"] != "kept") \
        + sum(h["count"] for h in report["typographic"]) \
        + sum(h["count"] for h in report["lexical"])

    head("STYLE CLEAN REPORT")
    print(f"{total} changes made, {len(report['review'])} words left for you to judge, "
          f"{len(report['structures'])} structural patterns flagged for rewrite", file=out)

    if report["invisible"]:
        head("1. INVISIBLE CHARACTERS")
        for h in report["invisible"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['action']}", file=out)
    if report["typographic"]:
        head("2. TYPOGRAPHY")
        for h in report["typographic"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['to']}", file=out)
    if report["lexical"]:
        head("3. STOCK WORDS")
        for h in report["lexical"]:
            print(f"  {h['count']:>3}x  {h['find']}  -> {h['replace']}   [{h['family']}]", file=out)
    if report["review"]:
        head("4. REVIEW  (left in place - these have real meanings too)")
        for h in report["review"]:
            print(f"  {h['count']:>3}x  {h['find']}  -> maybe {h['suggest']}"
                  + (f"   ({h['why']})" if h["why"] else ""), file=out)
    if report["structures"]:
        head("5. STRUCTURAL PATTERNS  (not auto-fixed - rewrite these yourself)")
        for h in report["structures"]:
            print(f"  {h['count']:>3}x  {h['name']}\n        {h['fix']}", file=out)
    if not any(report.values()):
        head("CLEAN")
        print("  Nothing to strip.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Clean stock wording and stray characters out of a draft.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("-o", "--out", help="write cleaned text here instead of stdout")
    ap.add_argument("--report", action="store_true", help="print what changed, to stderr")
    ap.add_argument("--json", action="store_true", help="emit {text, report} as JSON")
    ap.add_argument("--lexicon", default=LEX, help="path to slop.json")
    ap.add_argument("--protect", default="",
                    help="comma-separated phrases to leave untouched, e.g. your CTA")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    lex = load_lexicon(args.lexicon)
    protect = [p for p in args.protect.split(",") if p.strip()]
    cleaned, report = clean(raw, lex, protect)

    if args.json:
        print(json.dumps({"text": cleaned, "report": report}, indent=2, ensure_ascii=False))
        return
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(cleaned)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(cleaned)
    if args.report:
        render_report(report)


if __name__ == "__main__":
    main()
