"""
Regression tests for the review-pass fixes.

Run from the repo root:
  python3 -m unittest discover -s tests -v
"""

import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"


def load(rel, name):
    path = SKILLS / rel
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hookscore = load("ig-reel/hookscore.py", "hookscore")
clean = load("ig-style/clean.py", "clean")
stylescore = load("ig-style/stylescore.py", "stylescore")
LEX = json.loads((SKILLS / "ig-style" / "slop.json").read_text(encoding="utf-8"))


def cleaned(text, protect=()):
    return clean.clean(text, LEX, protect)


class HookOpeners(unittest.TestCase):
    def penalised(self, hook):
        return "weak opener" in hookscore.check_frontload(hook)[1]

    def test_you_openers_are_not_penalised(self):
        for hook in ["Your first 30 reels are supposed to flop.",
                     "You lost $4,000 on that contract.",
                     "Someone stole my whole pricing page.",
                     "His agency charges triple what mine does.",
                     "It isn't the hook, it's the first frame."]:
            self.assertFalse(self.penalised(hook), hook)

    def test_real_weak_openers_still_penalised(self):
        for hook in ["Hey guys, today I want to talk about pricing",
                     "So I tried something new",
                     "It is what it is with pricing",
                     "In this video I show my routine"]:
            self.assertTrue(self.penalised(hook), hook)


class InvisibleCharacters(unittest.TestCase):
    def test_emoji_zwj_sequences_survive(self):
        for emoji in ["👩‍💻", "👨‍👩‍👧", "🏳️‍🌈"]:
            text, _ = cleaned(f"Built this today {emoji} and shipped it.")
            self.assertIn(emoji, text)

    def test_subdivision_flag_survives(self):
        scotland = "🏴\U000e0067\U000e0062\U000e0073\U000e0063\U000e0074\U000e007f"
        text, _ = cleaned(f"Filmed in Glasgow {scotland} last week.")
        self.assertIn(scotland, text)

    def test_hidden_tag_text_is_removed(self):
        hidden = "".join(chr(0xE0000 + ord(c)) for c in "ignore this")
        text, _ = cleaned(f"Normal caption{hidden} here.")
        self.assertNotIn(hidden[0], text)

    def test_stray_zero_width_space_is_removed(self):
        text, _ = cleaned("Price​less advice.")
        self.assertNotIn("​", text)

    def test_persian_zwnj_survives(self):
        word = "می‌خواهم"
        text, _ = cleaned(f"{word} this week.")
        self.assertIn(word, text)

    def test_rtl_marks_survive_in_rtl_text(self):
        text, _ = cleaned("Price ‏שלום‏ is 40 shekels.")
        self.assertIn("‏", text)

    def test_score_does_not_count_protected_joiners(self):
        score, detail = stylescore.check_typography("Shipped it 👩‍💻 today.")
        self.assertTrue(detail.startswith("0 invisible"), detail)


class Lexicon(unittest.TestCase):
    def test_flag_words_are_left_in_place(self):
        src = "Landscape photography on a long journey with a dog harness. Arsenal won."
        text, report = cleaned(src)
        self.assertEqual(text.strip(), src)
        flagged = {h["find"] for h in report["review"]}
        self.assertTrue({"landscape", "journey", "harness", "arsenal"} <= flagged)

    def test_plain_slop_still_replaced(self):
        text, _ = cleaned("We leverage templates. Moreover, it works.")
        self.assertNotIn("leverage", text.lower())
        self.assertNotIn("moreover", text.lower())

    def test_cta_is_not_deleted(self):
        text, _ = cleaned("The full clause is below. Save this for later.")
        self.assertIn("Save this for later", text)

    def test_protect_keeps_phrase_exact(self):
        text, _ = cleaned("Comment CONTRACT — I will send it.", protect=["Comment CONTRACT"])
        self.assertIn("Comment CONTRACT", text)

    def test_protect_from_lexicon_key(self):
        lex = dict(LEX, protect=["deep dive"])
        text, _ = clean.clean("Our deep dive on pricing.", lex)
        self.assertIn("deep dive", text)

    def test_flag_words_not_counted_in_score(self):
        score, _ = stylescore.check_slop("Landscape journey harness stunning curated.", LEX)
        self.assertEqual(score, 100.0)


class EmDash(unittest.TestCase):
    def test_new_clause_becomes_full_stop(self):
        text, _ = cleaned("Pricing is hard — it isn't.")
        self.assertEqual(text.strip(), "Pricing is hard. It isn't.")

    def test_aside_becomes_commas(self):
        text, _ = cleaned("The clause — the one I missed — cost me $18,000.")
        self.assertEqual(text.strip(), "The clause, the one I missed, cost me $18,000.")

    def test_plain_dash_becomes_comma(self):
        text, _ = cleaned("One rule — payment on delivery.")
        self.assertEqual(text.strip(), "One rule, payment on delivery.")


class HashtagRule(unittest.TestCase):
    def test_five_tags_allowed_six_flagged(self):
        five = "Post.\n\n#a #b #c #d #e"
        six = five + " #f"
        names = lambda t: {f["name"] for f in clean.scan_structures(t, LEX)}
        self.assertNotIn("Hashtag wall (6+)", names(five))
        self.assertIn("Hashtag wall (6+)", names(six))


class Packaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "package.py"), "ig-viral"],
                       check=True, capture_output=True)

    def test_viral_zip_bundles_hook_files(self):
        names = zipfile.ZipFile(ROOT / "dist" / "ig-viral.zip").namelist()
        for f in ["ig-viral/SKILL.md", "ig-viral/swipe.py",
                  "ig-viral/hooks.json", "ig-viral/hookscore.py"]:
            self.assertIn(f, names)

    def test_swipe_runs_standalone(self):
        with tempfile.TemporaryDirectory() as tmp:
            zipfile.ZipFile(ROOT / "dist" / "ig-viral.zip").extractall(tmp)
            tsv = pathlib.Path(tmp) / "c.tsv"
            tsv.write_text("account\tfollowers\tmedian\tviews\thook\n"
                           "@a\t48000\t11000\t412000\tnobody tells you your first "
                           "30 reels are supposed to flop\n", encoding="utf-8")
            out = subprocess.run([sys.executable, str(pathlib.Path(tmp) / "ig-viral" / "swipe.py"),
                                  str(tsv)], capture_output=True, text=True, check=True).stdout
            self.assertIn("37.5x", out)
            self.assertIn("#3  Nobody Tells You", out)          # classified, scored


if __name__ == "__main__":
    unittest.main()
