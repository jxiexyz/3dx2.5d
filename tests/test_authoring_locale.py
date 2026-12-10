"""English operator surfaces must not normalize or translate authored stories."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from examples.screenplay_stories import author
from kampung.cli import main
from kampung.model import load, untouched_story


class AuthoringLocale(TestCase):
    def test_cli_starter_is_english_and_recognizes_only_exact_blank_stories(self):
        legacy = "# Ganti dengan cerita asli\n\nTulis dulu tempat, tujuan tokoh, perubahan dan petunjuk visual.\n"
        with TemporaryDirectory() as work:
            ep = Path(work) / "blank"
            self.assertFalse(untouched_story(ep))
            with patch("kampung.cli.episode", return_value=ep), redirect_stdout(StringIO()):
                self.assertEqual(main(["init", "--episode", "blank", "--living"]), 0)
            project, _, _, _ = load(ep)
            self.assertTrue(project["opening_gate"])
            self.assertTrue(project["living_scene"])
            p = ep / "story.md"
            self.assertIn("Replace this with an original story", p.read_text(encoding="utf-8"))
            self.assertTrue(untouched_story(ep))
            p.write_text(legacy, encoding="utf-8")
            self.assertTrue(untouched_story(ep))
            p.write_text(legacy + "\nPunten, Teh.\n", encoding="utf-8")
            self.assertFalse(untouched_story(ep))

    def test_screenplay_keeps_indonesian_speech_and_legacy_export_paths(self):
        with TemporaryDirectory() as work:
            ep = Path(work) / "locale"
            with patch("kampung.cli.episode", return_value=ep), redirect_stdout(StringIO()):
                main(["init", "--episode", "locale"])
                author(ep, "drama")
                main(["screenplay", "--episode", "locale"])
            build = ep / "build"
            d = (build / "dialogue-clean.txt").read_bytes()
            self.assertEqual(d, (build / "dialog-bersih.txt").read_bytes())
            self.assertEqual((build / "narration-clean.txt").read_bytes(), (build / "narasi-bersih.txt").read_bytes())
            self.assertIn("Yang kiri buat kamu. Masih anget.", d.decode("utf-8"))
            self.assertIn("These are direction notes", (build / "performance.md").read_text(encoding="utf-8"))
