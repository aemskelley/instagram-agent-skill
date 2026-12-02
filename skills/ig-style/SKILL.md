---
name: ig-style
description: >-
  Style-check any Instagram draft before it goes out - clean stray copy-paste
  characters and stock wording, flag flat sentence shapes, and score how
  specific and spoken it reads. Use when the user says "tighten this", "make
  this sound like me", "this sounds generic", "remove the em dashes", "de-slop
  this", or before any caption, script, comment, reply or DM is shown to the
  user.
---

# ig-style

> **Paths.** `$SKILL_DIR` is this skill's own folder (Claude Code shows it as
> the skill's base directory when the skill loads). `$IG_STATE_DIR` is the
> user's state folder: the `IG_STATE_DIR` environment variable if it is set,
> otherwise `~/.claude/instagram`. Ideally it is a git repo, so commit after
> writing to it. On claude.ai, where files do not persist between chats, ask
> the user to paste `voice.md` and hand back any file you would have written.

Two tools live in this folder and they both actually run. Use them. Do not
eyeball this.

```bash
python3 "$SKILL_DIR/clean.py" draft.txt --report                   # clean it, show what changed
python3 "$SKILL_DIR/clean.py" draft.txt --protect "Comment CONTRACT" # never touch the CTA
python3 "$SKILL_DIR/stylescore.py" draft.txt                       # score it, five checks
python3 "$SKILL_DIR/stylescore.py" before.txt after.txt            # show the delta
```

Both read `slop.json`: stock words and phrases with plain replacements,
invisible character classes, typographic substitutions and structural
patterns. It is meant to be edited. If the user has a word they always use
that the lexicon changes, take it out of the file or add it to `protect`.

## Why this matters on Instagram

Captions are short and scripts get said out loud. A written-sounding line in a
600-character caption is a larger share of the text than the same line in an
essay, and a voiceover that nobody could say naturally is obvious in the first
take. The problem is not a checker flagging the post. The problem is a person
scrolling past something that reads like a brand, or a creator stumbling over
their own script.

## What gets fixed automatically

**1. Stray invisible characters.** Zero-width spaces, word joiners, soft
hyphens, byte-order marks, hidden tag text, non-breaking and narrow spaces.
They sneak in through copy-paste, break search and line wrapping, and can
carry hidden text. Characters that are doing real work are **kept**: the
joiner inside emoji like 👩‍💻 or 👨‍👩‍👧, the tags inside the England, Scotland
and Wales flags, the joiner Persian and Indic scripts need, and the direction
marks in Arabic or Hebrew text. The report lists how many were kept.

**2. Typography.** An em dash becomes a full stop when a new clause follows it
("pricing is hard — it isn't" -> "pricing is hard. It isn't"), a comma
otherwise, and a paired aside "— like this —" becomes commas. En dash to
hyphen, curly quotes to straight, ellipsis to three dots, bullet to hyphen.

**3. Stock words.** delve, leverage, utilize, moreover, "in today's
fast-paced world", plus the Instagram block: "stop scrolling", "in today's
video", "run don't walk". Each swapped for a plain word or deleted, with
capitalisation preserved and URLs left untouched.

## What gets flagged, not changed

**Words with real meanings** are marked `"action": "flag"` in `slop.json` and
reported under REVIEW instead of replaced: "landscape" (photography),
"journey" (travel), "harness" (climbing, dogs), "Arsenal" (football),
"stunning", "curated", "hidden gem", "bespoke" and others. Decide each one in
context. They are not counted against the style score.

**Calls to action** like "save this for later", "follow for more" and "let me
know in the comments" are flagged too, never deleted. The other skills in this
pack write exactly one ask per post; the cleaner must not remove it. Always
pass that ask with `--protect`.

**Structural patterns** need judgement, so they are reported for a rewrite:

- "It's not just X, it's Y" and "not only X but also Y"
- Rule-of-three triads
- Rhetorical one-word question lines: "The result?"
- The video preamble: "in this video I'm going to show you"
- Emoji bullet lists
- Three or more shouted words in a row
- Hashtag walls (six or more; Instagram caps a post at five)
- Reflex bait: "follow for more", "tag someone who", "double tap if"

Rewrite each flagged line by hand, keeping the meaning, then re-run
`stylescore.py`. This is the part that moves the score from REVIEW to PASS,
and it is the part a script cannot do.

## The five checks

`stylescore.py` scores five signals 0-100, higher is better:

| check | what it measures | flat looks like |
| --- | --- | --- |
| BURSTINESS | sentence-length variation | every sentence the same length |
| SPECIFICITY | numbers, names, concrete markers per 100 words | abstract nouns, no figures |
| SLOP DENSITY | stock-word hits per 100 words (flag-only words excluded) | stock vocabulary |
| TYPOGRAPHY | stray invisible chars, em dashes, curly quotes per 1k chars | pasted-in formatting |
| VOICE | contractions, person, structural patterns | no contractions, staged reveals |

The verdict weights the mean at 60% and the **weakest single check** at 40%,
because one flat property is enough to lose a reader. PASS needs an overall of
70+ with no check below 55.

## Say this honestly

These are five local heuristics for readability and voice. They run entirely
on the user's machine and nothing is uploaded. They say nothing about who or
what wrote a draft, and you should not describe them as if they do. A high
score means the copy is specific and sounds spoken. It does not mean the copy
is right for the account: that is what `voice.md` and the user are for.

## Order of operations

1. `clean.py draft.txt -o clean.txt --report --protect "<the post's one ask>"`
2. Read REVIEW and the structural flags. Decide each REVIEW word in context and
   rewrite the flagged lines yourself.
3. `stylescore.py draft.txt clean.txt` to show the before and after.
4. If the verdict is not PASS, fix the weakest check named in the output and go
   again. Two rounds is normal. Five means the draft was written by formula,
   and the fix is a different draft, not more passes.
5. Show the user the cleaned text and the score. Never the score alone.
