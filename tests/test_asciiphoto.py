"""Regression tests with synthetic images; no fixture downloads or network calls."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from AsciiPhoto import do, main, modify, resize, runner, to_ascii


class RenderingTests(unittest.TestCase):
    def test_black_and_white_map_to_ramp_ends(self):
        image = Image.new("RGB", (2, 1))
        image.putpixel((0, 0), (0, 0, 0))
        image.putpixel((1, 0), (255, 255, 255))
        self.assertEqual(to_ascii(image, width=2, char_aspect=1), "@ ")

    def test_width_is_honored_in_do(self):
        image = Image.new("RGB", (10, 4), "black")
        for width in (3, 10, 40):
            with self.subTest(width=width):
                self.assertTrue(all(len(line) == width for line in do(image, new_width=width).splitlines()))

    def test_ultrawide_image_still_has_one_row(self):
        image = Image.new("RGB", (5000, 1), "white")
        art = to_ascii(image, width=10)
        self.assertEqual(art, " " * 10)

    def test_transparent_image_uses_background(self):
        image = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
        self.assertEqual(to_ascii(image, width=4, char_aspect=1, background="white"), "    \n    \n    \n    ")
        self.assertEqual(to_ascii(image, width=4, char_aspect=1, background="black"), "@@@@\n@@@@\n@@@@\n@@@@")

    def test_contrast_and_inversion(self):
        image = Image.new("L", (2, 1))
        image.putpixel((0, 0), 100)
        image.putpixel((1, 0), 120)
        self.assertEqual(to_ascii(image, width=2, char_aspect=1, contrast=True), "@ ")
        self.assertEqual(to_ascii(image, width=2, char_aspect=1, contrast=True, invert=True), " @")

    def test_color_is_opt_in(self):
        image = Image.new("RGB", (1, 1), (12, 34, 56))
        plain = to_ascii(image, width=1)
        colored = to_ascii(image, width=1, color=True)
        self.assertNotIn("\x1b[", plain)
        self.assertIn("\x1b[38;2;12;34;56m", colored)
        self.assertIn("\x1b[0m", colored)

    def test_legacy_modify_clamps_buckets(self):
        image = Image.new("L", (1, 1), 255)
        self.assertEqual(len(modify(image, buckets=1)), 1)

    def test_invalid_dimensions_and_params(self):
        image = Image.new("RGB", (10, 10), "white")
        for width in (0, -1, 241):
            with self.subTest(width=width), self.assertRaises(ValueError):
                resize(image, width)
        with self.assertRaises(ValueError):
            resize(image, 10, char_aspect=0)
        with self.assertRaises(ValueError):
            to_ascii(image, background="transparent")
        with self.assertRaises(ValueError):
            to_ascii(image, palette="unknown")

    def test_output_size_is_bounded(self):
        image = Image.new("RGB", (1, 4000), "black")
        with self.assertRaisesRegex(ValueError, "too large"):
            resize(image, new_width=200)


class CommandLineTests(unittest.TestCase):
    def test_missing_image_argument_is_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as result:
            main([])
        self.assertEqual(result.exception.code, 2)

    def test_missing_file_returns_error(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = main(["/this/file/does/not/exist.png"])
        self.assertEqual(code, 1)
        self.assertIn("ascii-photo:", errors.getvalue())

    def test_output_file_and_stdout(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input.png"
            output = Path(temp) / "output.txt"
            Image.new("RGB", (8, 8), "black").save(path)
            text = io.StringIO()
            with contextlib.redirect_stdout(text):
                self.assertEqual(main([str(path), "--width", "8"]), 0)
            self.assertTrue(all(len(row) == 8 for row in text.getvalue().splitlines()))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(path), "-o", str(output), "--width", "8"]), 0)
            self.assertTrue(output.exists())
            self.assertEqual(output.read_text(), text.getvalue())

    def test_piped_stdout_handles_broken_pipe(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "photo.png"
            Image.new("RGB", (6, 6), "red").save(path)
            with patch("builtins.print", side_effect=BrokenPipeError):
                self.assertEqual(main([str(path)]), 0)

    def test_output_cannot_overwrite_input_image(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "photo.png"
            Image.new("RGB", (6, 6), "red").save(path)
            before = path.read_bytes()
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(main([str(path), "--output", str(path)]), 1)
            self.assertIn("must not overwrite", errors.getvalue())
            self.assertEqual(path.read_bytes(), before)

    def test_output_cannot_overwrite_hard_link_to_input_image(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "photo.png"
            output = Path(temp) / "alias.txt"
            Image.new("RGB", (6, 6), "red").save(path)
            before = path.read_bytes()
            try:
                output.hardlink_to(path)
            except OSError as error:
                self.skipTest(f"hard links unavailable: {error}")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(main([str(path), "--output", str(output)]), 1)
            self.assertIn("must not overwrite", errors.getvalue())
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(output.read_bytes(), before)

    def test_output_cannot_overwrite_symbolic_link_to_input_image(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "photo.png"
            output = Path(temp) / "alias.txt"
            Image.new("RGB", (6, 6), "red").save(path)
            before = path.read_bytes()
            try:
                output.symlink_to(path)
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"symbolic links unavailable: {error}")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(main([str(path), "--output", str(output)]), 1)
            self.assertIn("must not overwrite", errors.getvalue())
            self.assertEqual(path.read_bytes(), before)
            self.assertTrue(output.is_symlink())

    def test_explicit_output_can_replace_separate_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "photo.png"
            output = Path(temp) / "art.txt"
            Image.new("RGB", (6, 6), "black").save(path)
            before = path.read_bytes()
            output.write_text("old output", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(path), "--width", "6", "--output", str(output)]), 0)
            self.assertEqual(output.read_text(encoding="utf-8"), "@@@@@@\n@@@@@@\n@@@@@@\n")
            self.assertEqual(path.read_bytes(), before)

    def test_invalid_image_is_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.png"
            path.write_text("not an image")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(path)]), 1)

    def test_exif_orientation_is_respected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rotated.jpg"
            image = Image.new("RGB", (20, 10), "white")
            exif = Image.Exif()
            exif[274] = 6
            image.save(path, exif=exif)
            art = runner(path, new_width=10)
            # EXIF rotates 20x10 -> 10x20 before character-aspect correction.
            self.assertEqual(len(art.splitlines()), 10)


if __name__ == "__main__":
    unittest.main()
