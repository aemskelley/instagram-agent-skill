# The Instagram agent skill

> **This is a fork** of
> [Jakeschincariol/instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill)
> with a review pass applied. See [What this fork changes](#what-this-fork-changes).

Thirteen Claude skills that run an Instagram account. Free, MIT, no signup, no
API key, nothing to connect.

One of them writes your Reels off 26 hook formulas and scores the hook before
you waste a take on it. One goes and finds the reels that are actually working
in your niche and ranks them by how far each beat its own account. One writes
the caption and shows you exactly what the feed shows before the "... more".
One scores your profile out of 100 and rewrites what lost points. One plans the
week.

And one is the style checker, which is the reason the rest are usable. It
cleans stray copy-paste characters and stock wording out of a draft, flags the
sentence shapes that read as filler, and scores how specific and spoken what is
left sounds, before you ever see it.

**Nothing gets posted until you say yes.** These skills write. You post.

## Install

Paste this into Claude:

```
https://github.com/aemskelley/instagram-agent-skill

Install this skill, then confirm /ig-reel works.
```

Or do it yourself, in Claude Code:

```bash
git clone https://github.com/aemskelley/instagram-agent-skill.git
cp -r instagram-agent-skill/skills/ig-* ~/.claude/skills/
```

Or as a plugin:

```
/plugin marketplace add aemskelley/instagram-agent-skill
/plugin install instagram-agent
```

Project-local instead of global: copy the same folders into your repo's
`.claude/skills/`.

**On claude.ai (web or mobile app), with the Python tools working:** run
`python3 scripts/package.py`, then upload the zips from `dist/` under
Settings > Capabilities > Skills, with code execution on. One zip per skill.
claude.ai keeps no files between chats, so paste your `voice.md` at the start
of a chat and save anything the skills hand back.

Then spend ten minutes on `templates/voice.md` (see [Your state folder](#your-state-folder)
for where it goes), or send Claude three of your own reels and say "write my
voice.md from these". Every skill reads that file. It
matters more here than on other platforms, because you have to say the words
out loud.

## The thirteen

| command | what it does |
| --- | --- |
| `/ig-reel` | One idea into a Reel. Three hooks from [26 formulas](skills/ig-reel/hooks.json), scored, then the script, the on-screen text and a timed beat sheet. |
| `/ig-viral` | Goes and finds what is working in your niche, ranks it by multiple over each account's own median, names the formula, writes the swipe file. |
| `/ig-caption` | The caption, linted. Shows you the 125 characters the feed actually shows before the tap. |
| `/ig-carousel` | Swipe posts. The cover that earns the swipe, slide copy, and the 1080x1350 files. |
| `/ig-story` | The daily story sequence, which sticker does which job, and the DM funnel that starts with them moving first. |
| `/ig-profile` | Scores your profile against a [12-part rubric](skills/ig-profile/rubric.json) out of 100, then rewrites in fix-first order. |
| `/ig-plan` | The week. What to post, which format, when, and the 10 accounts to engage with. |
| `/ig-style` | The style checker. Two scripts that actually run. See below. |
| `/ig-comment` | Comments on other people's posts. Nine types, picked by what the post actually is. Never "🔥🔥🔥". |
| `/ig-reply` | The thread under your own post. Sorts into keyword / lead / substance / question / support / noise, then writes in that order. |
| `/ig-dm` | The keyword delivery, the first message, the collab pitch, and the two follow-ups. Two. |
| `/ig-repurpose` | One video, podcast or newsletter into a week of reels and carousels that each stand alone. |
| `/ig-audit` | Post-mortem on what you already posted. Ranks by outlier multiple and sends per reach, not views. |

## The five tools that actually run

No dependencies, no network, nothing uploaded. They run on your machine, on
your text.

### Hooks

```bash
python3 skills/ig-reel/hookscore.py hooks.txt              # rank your options
python3 skills/ig-reel/beats.py script.txt --target 30     # time it before you shoot it
```

```
HOOK RANKING
==============================================================================
->  85.6 STRONG  Nobody tells you that your first 30 reels are supposed to f...
        weakest: SPECIFICITY (75)
    81.4 STRONG  I lost $18,000 because of one missing contract.
        weakest: ADDRESS (70)
    54.4 OK      Stop scrolling if you want to grow on Instagram in 2026 🔥
        weakest: STAKES (70)
        dealbreaker: Opens with "stop scrolling". Asking for attention proves
                     you have not earned it.
     9.6 WEAK    Hey guys, today I wanted to talk about content strategy
        weakest: FRONTLOAD (0)
        dealbreaker: Greeting. Nobody came to the feed to be greeted.
```

`beats.py` estimates how long each line takes to say, stacks them into
timecodes, and flags the four things that kill a Reel in the edit: a hook that
runs past three seconds, a beat long enough for the viewer to leave, a run of
lines with nothing concrete in them, and no loop back to the first line.

```
BEAT SHEET  ·  73 words  ·  ~26.6s at 165 wpm  ·  target 30.0s
========================================================================
  0:00.0   2.9s  HOOK    I lost $18,000 because of one missing contract.
  0:02.9  14.6s  MID     Here is the exact clause I now put in every single...
                         ^ 14.6s on one beat
  0:17.4   2.9s          Section 4. Payment on delivery, not on approval.
  0:20.4   2.9s          Approval is a feeling. Delivery is a date.
  0:23.3   3.3s  CTA     That one word change is worth $18,000 to me.
------------------------------------------------------------------------
  - Beat 2 runs past 4s. Either split the line or change what is on screen
    inside it. A static frame is where people leave.
  - Loops: the last beat repeats "$18,000" from the hook. Second watches are
    free reach.
  - 3.5s under target. Either add 9 words or shoot it short. Short is usually
    right.
```

### The caption

```bash
python3 skills/ig-caption/caption.py caption.txt --keywords "client contracts,freelance pricing"
```

Instagram gives a caption about 125 characters in the feed and hides the rest
behind a tap. Almost every caption that fails, fails there. So the first thing
this prints is that window, as a box, the way a scrolling stranger reads it:

```
  WHAT THE FEED SHOWS
  +------------------------------------------------------+
  | I lost $18,000 because of one missing clause in a    |
  | contract, and the worst part is that I had read the  |
  | thing twice before I si                              |
  +-------------------------------------------- ... more +

  PASS  LENGTH            389 / 2200 characters
  WARN  FIRST LINE        133 characters, so it gets cut at 125 mid-thought
  PASS  HOOK IS CONCRETE  2 numbers or names in the visible window
  PASS  HASHTAGS          3 tags: #freelance #contracts #agencyowner
  PASS  ONE ASK           one call to action: comment a keyword
  WARN  SEARCH TERMS      1/2 present. Missing: client contracts
```

It enforces the current hashtag cap, which is **five per post**, not thirty.
Instagram cut it on 18 December 2025.

### The style checker

```bash
python3 skills/ig-style/clean.py draft.txt --report --protect "Comment CONTRACT"
python3 skills/ig-style/stylescore.py draft.txt clean.txt    # before and after
```

**What gets cleaned automatically:**

- **Stray invisible characters.** Zero-width spaces, word joiners, soft
  hyphens, byte-order marks, hidden tag text, non-breaking and narrow spaces.
  The ones doing real work are kept: the joiner inside 👩‍💻, the England,
  Scotland and Wales flags, and the marks Persian, Arabic, Hebrew and Indic
  text need.
- **Typography.** An em dash becomes a full stop before a new clause, a comma
  otherwise; a paired aside becomes commas. En dash to hyphen, curly quotes to
  straight, ellipsis to three dots.
- **Stock words.** "delve", "leverage", "moreover", "in today's video", "stop
  scrolling" and the rest of [`slop.json`](skills/ig-style/slop.json), which is
  meant to be edited.

**What gets flagged instead of changed:** words with real meanings
("landscape", "journey", "harness", "Arsenal", "stunning", "hidden gem"), calls
to action ("save this for later", "follow for more"), and sentence shapes:
"It's not just X, it's Y", rule-of-three triads, the video preamble, emoji
bullet lists, shouted runs, hashtag walls over five, uniform sentence length.
Anything you pass with `--protect`, or list under `protect` in `slop.json`, is
never touched.

A real run on a short caption:

```
STYLE CLEAN REPORT
3 changes made, 2 words left for you to judge, 0 structural patterns flagged

1. INVISIBLE CHARACTERS     1x emoji / flag / script joiners  -> kept
2. TYPOGRAPHY               1x — EM DASH  -> full stop or comma
3. STOCK WORDS              1x leverage -> use,  1x moreover -> also
4. REVIEW                   1x save this for later  (a real call to action)
                            1x landscape            (landscape photography)

Pricing is hard. It isn't. I raised my rates 40% last March ...

  31.0 FLAGGED  ->  80.0 PASS   (+49.0)
```

### The swipe file

```bash
python3 skills/ig-viral/swipe.py captured.tsv --out "$IG_STATE_DIR/swipe.md"
```

Raw views are not evidence. A 2,000,000-follower account doing 400,000 views
had a quiet Tuesday. A 4,000-follower account doing 400,000 views found
something. `swipe.py` ranks on the multiple over each account's own median,
names the hook formula, and prints what separates the top third from the
bottom third.

```
SWIPE FILE  ·  4 reels  ·  4 accounts  ·  baseline: account median
==============================================================================
    60.0x  hook  57  #9  The Steal              @c                 180,000
           "steal this four line follow up it took me two years"
    37.5x  hook  86  #3  Nobody Tells You       @a                 412,000
           "nobody tells you that your first 30 reels are supposed to flop"
     1.3x  hook  13  -   unclassified           @b               1,200,000
           "in this video I am going to show you my morning routine"
```

## What I actually measured, which is the part worth reading

I did not want to publish a hook scorer on the claim that it feels right, so I
tested it. The corpus is **74 real short-form hooks**: the first three seconds
of the auto-caption track from the top eight and bottom eight performing shorts
on each of five channels, view counts from 931 to 550,000.

They are YouTube Shorts rather than Reels, because Instagram does not hand you
view counts you can collect without logging into somebody's account, and
scraping it would violate the Terms this repo tells you not to violate. The
hook grammar is the same and the sourcing is public. That is a real limitation
and it is stated here rather than buried.

**Three results, two of them uncomfortable:**

**1. It catches bad hooks well.** Against ten hooks written deliberately badly,
AUC 0.83, and nine of the ten scored below the median of the real corpus. If
your hook opens on a greeting, a preamble or nothing concrete, this tells you.

**2. It does not pick winners.** Separating a good creator's hits from that
same creator's misses: **AUC 0.56, where 0.50 is a coin flip.** Of the five
checks, only SPECIFICITY separated the bands meaningfully, by 60 points of
median. STAKES and ADDRESS had identical medians in both bands, which means on
this corpus they measured nothing.

So the honest use is: kill the obviously weak hooks before you shoot them, then
trust your own retention graph. Nothing that reads text can tell you which of
two decent hooks will travel, because that is decided by your face, your edit,
your audio and who Instagram shows it to.

**3. The formula classifier was broken and the test is what caught it.** The
`match` regexes in `hooks.json` were written off my own templates, and they
named **8%** of real hooks. People do not speak in templates. Rewriting them
against actual transcribed speech took it to **49%**, and four formulas went
into the set because they kept appearing and were not there: Contrarian Flip,
The Statistic, The Reveal, Someone Else's Result, plus The Superlative. On the
other 51% it abstains, which is correct: a lot of short-form is podcast clips
that have no hook formula at all.

One fixed bug worth naming: `SPECIFICITY` only counted digits, so "zero
dollars" and "three marketing books" scored as having nothing concrete in them.
Spoken hooks say their numbers out loud.

What that means in practice, in this fork: `/ig-reel` uses the score as a
filter (anything under 50 has a real defect) and never as a judge between two
decent hooks. For that it suggests posting both as Trial Reels and letting
non-followers decide.

If you re-run this on a bigger or cleaner corpus and get a different answer, I
would rather know. The measurement script is not in the repo because it depends
on `yt-dlp`, but the method is four lines and is written out in
[`/ig-viral`](skills/ig-viral/SKILL.md).

## The fine print, which is the honest part

**These skills do not post to Instagram.** There is a real Content Publishing
API for Professional accounts, and it needs a Meta developer app, a linked
Page, a long-lived token and app review, which is not a thing a skill can hand
you. Everything else people use to automate posting, commenting, following or
DMing is browser automation or a third-party tool, and both violate
[Instagram's Terms of Use](https://help.instagram.com/581066165581870) and get
accounts action-blocked. So every skill here ends the same way: a copy-ready
block, and you post it. That is not a limitation bolted on afterwards, it is
the design, and it is why the approval gate is real rather than a setting.

The one exception is keyword auto-replies in DMs, which Instagram supports
through its own tools and approved partners, and which only fire after somebody
comments first. `/ig-dm` says where that line is.

**`/ig-viral` reads, it does not scrape.** Ten accounts, a dozen reels each, at
human speed, with you driving your own browser. It never asks for your password
and never logs in as you. Automated collection at volume is the thing that gets
accounts restricted, and a crawler is not what this is.

**The five style checks are local heuristics for readability and voice.**
They run entirely on your machine and say nothing about who or what wrote a
draft. A high score means the copy is specific and sounds spoken, not that it
is right for your account.

**Nothing here fabricates.** No invented metrics, clients or outcomes go under
your name. If a draft needs a number you have not given, it comes back with
`{{your number}}` in it and a flag, every time.

**Platform numbers go stale.** The hashtag cap moved from 30 to 5 in December
2025 while this repo was being written, and the linter had the old number in it
until the fact got checked. If something here contradicts what Instagram is
doing when you read it, Instagram is right.

## Files

```
skills/ig-reel/hooks.json          26 hook formulas: template, example, on-screen line,
                                   what it is for, how it gets ruined, and a match regex
skills/ig-reel/hookscore.py        the five-property hook panel
skills/ig-reel/beats.py            script to timed beat sheet
skills/ig-caption/caption.py       the truncation preview and the caption linter
skills/ig-carousel/render.py       HTML slides to 1080x1350 PNGs, ready to upload
skills/ig-style/slop.json          the lexicon: stock terms, flag-only terms, protect list,
                                   invisible classes, structural patterns
skills/ig-style/clean.py           the three cleaning passes
skills/ig-style/stylescore.py      the five-check style panel
skills/ig-style/textsafety.py      which invisible characters are load-bearing
scripts/package.py                 one zip per skill, for claude.ai
tests/test_fixes.py                regression tests: python3 -m unittest discover -s tests
skills/ig-viral/swipe.py           outlier ranking and formula classification
skills/ig-profile/rubric.json      the 100-point profile score
templates/voice.md                 your voice profile. Fill this in first.
```

## Your state folder

The skills remember things between sessions in five files: `voice.md`,
`swipe.md`, `plan.md`, `reel-log.md` (what you shot, which hook) and
`engage-log.md` (who you commented on). They live in `$IG_STATE_DIR`, or
`~/.claude/instagram` if that is not set.

In a cloud or phone session that folder is wiped when the session ends, so put
it in a git repo instead:

```bash
mkdir instagram-ops && cd instagram-ops && git init
cp ../instagram-agent-skill/templates/voice.md .
export IG_STATE_DIR="$PWD"        # or set it in your cloud environment's variables
```

The skills commit after they write, so the history survives and you can see
how your voice file and swipe file changed over time.

## What this fork changes

- **Hook scorer opener bug fixed.** Weak openers were matched by prefix, so
  "yo" docked every hook starting "You"/"Your", "so" docked "Someone", "hi"
  docked "His", "it is" docked "It isn't" (30 points each). Now whole words only.
- **The hook score is a filter, not a gate.** `/ig-reel` no longer discards
  hooks under 50 as unfixable, says plainly the score cannot pick between good
  hooks, and adds a Trial Reels step. `/ig-audit` reads trial results first.
- **Emoji, flags and non-Latin scripts survive cleaning.** Joiners inside
  emoji, subdivision-flag tags, ZWNJ and RTL direction marks are kept and not
  counted against the score. Hidden tag text is still removed.
- **Ambiguous words are flagged, not replaced.** 35 words and 15 phrases
  ("landscape", "journey", "harness", "Arsenal", every CTA) carry
  `"action": "flag"`.
- **Your CTA is protected.** `--protect` and a `protect` list in `slop.json`.
- **Em dashes no longer make comma splices.** Full stop before a new clause,
  commas around an aside.
- **Hashtag-wall rule matches Instagram's 5-tag cap** (it flagged five and
  mentioned LinkedIn).
- **Carousels export as PNGs** via `render.py`, not a PDF Instagram cannot take.
- **`/ig-human` is now `/ig-style`**, `humanize.py`/`detect.py` are
  `clean.py`/`stylescore.py`, and the detector framing is gone.
- **State is configurable and git-friendly** (`$IG_STATE_DIR`), and the shared
  `log.md` is split into `reel-log.md` and `engage-log.md` with a set line format.
- **Script paths are explicit** (`$SKILL_DIR`) so the tools run from any folder.
- **claude.ai packaging** via `scripts/package.py`; `ig-viral` bundles the hook
  files it needs.
- **Regression tests** in `tests/`.

## Credit

Made by Jake Schincariol, [opusjake.ai](https://opusjake.ai). Review-pass
changes in this fork are listed above.

Sibling repo, same idea for a different platform:
[linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill).

## License

MIT. Take it, change it, ship it.
