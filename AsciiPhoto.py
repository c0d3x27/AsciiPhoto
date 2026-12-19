"""AsciiPhoto: turn a local image into terminal-friendly ASCII art."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageOps

# Characters run from darkest to lightest. Spaces are intentional.
PALETTES = {
    "standard": "@%#*+=-:. ",
    "classic": "@_#S%?*+;:,.",
}
MAX_WIDTH = 240
MAX_CELLS = 250_000


def resize(image: Image.Image, new_width: int = 60, char_aspect: float = 0.5) -> Image.Image:
    """Resize for terminal characters, which are taller than they are wide."""
    if not 1 <= new_width <= MAX_WIDTH:
        raise ValueError(f"width must be between 1 and {MAX_WIDTH}")
    if not 0 < char_aspect <= 2:
        raise ValueError("character aspect ratio must be greater than 0 and at most 2")
    if image.width < 1 or image.height < 1:
        raise ValueError("image dimensions must be positive")
    height = max(1, round(image.height / image.width * new_width * char_aspect))
    if new_width * height > MAX_CELLS:
        raise ValueError("result would be too large; try a smaller --width or --char-aspect")
    return image.resize((new_width, height), Image.Resampling.LANCZOS)


def grayscalify(image: Image.Image) -> Image.Image:
    """Return the image's luminance channel."""
    return image.convert("L")


def modify(image: Image.Image, buckets: int = 25) -> str:
    """Legacy helper: map grayscale pixels to the classic dark-to-light ramp."""
    if buckets < 1:
        raise ValueError("buckets must be positive")
    ramp = PALETTES["classic"]
    return "".join(ramp[min(len(ramp) - 1, value // buckets)] for value in grayscalify(image).tobytes())


def _rgb_on_background(image: Image.Image, background: str) -> Image.Image:
    if image.mode == "RGB":
        return image.copy()
    rgba = image.convert("RGBA")
    base_color = (255, 255, 255, 255) if background == "white" else (0, 0, 0, 255)
    base = Image.new("RGBA", rgba.size, base_color)
    return Image.alpha_composite(base, rgba).convert("RGB")


def to_ascii(
    image: Image.Image,
    width: int = 60,
    *,
    char_aspect: float = 0.5,
    palette: str = "standard",
    invert: bool = False,
    contrast: bool = False,
    color: bool = False,
    background: str = "white",
) -> str:
    """Render a PIL image as text, optionally with ANSI truecolor escapes."""
    if palette not in PALETTES:
        raise ValueError(f"unknown palette: {palette}")
    if background not in ("white", "black"):
        raise ValueError("background must be white or black")
    rgb = _rgb_on_background(image, background)
    small = resize(rgb, width, char_aspect)
    gray = grayscalify(small)
    if contrast:
        gray = ImageOps.autocontrast(gray)
    ramp = PALETTES[palette][::-1] if invert else PALETTES[palette]
    pixels = gray.tobytes()
    colors = small.tobytes() if color else None
    rows: list[str] = []
    for y in range(small.height):
        parts: list[str] = []
        for x in range(width):
            i = y * width + x
            char = ramp[pixels[i] * (len(ramp) - 1) // 255]
            if colors is not None:
                red, green, blue = colors[i * 3 : i * 3 + 3]
                char = f"\x1b[38;2;{red};{green};{blue}m{char}\x1b[0m"
            parts.append(char)
        rows.append("".join(parts))
    return "\n".join(rows)


def do(image: Image.Image, new_width: int = 60) -> str:
    """Backwards-compatible convenience function for rendering an image."""
    return to_ascii(image, width=new_width, palette="classic")


def runner(path: str | Path, new_width: int = 60) -> str:
    """Read an image, respect EXIF orientation, and return rendered ASCII."""
    with Image.open(path) as source:
        oriented = ImageOps.exif_transpose(source)
        return do(oriented, new_width)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ascii-photo",
        description="Convert a local image into readable ASCII art.",
    )
    parser.add_argument("image", type=Path, help="input image (PNG, JPEG, GIF, WebP, etc.)")
    parser.add_argument("-w", "--width", type=int, default=60, help="characters per line (1–240; default: 60)")
    parser.add_argument("-o", "--output", type=Path, help="write output to this file instead of stdout")
    parser.add_argument("--char-aspect", type=float, default=0.5, help="terminal character height correction (default: 0.5)")
    parser.add_argument("--palette", choices=sorted(PALETTES), default="standard", help="ASCII character palette")
    parser.add_argument("--invert", action="store_true", help="invert dark and light characters")
    parser.add_argument("--contrast", action="store_true", help="auto-stretch luminance contrast")
    parser.add_argument("--color", action="store_true", help="add ANSI truecolor for compatible terminals")
    parser.add_argument("--background", choices=["white", "black"], default="white", help="background for transparent images")
    args = parser.parse_args(argv)

    try:
        if args.output is not None and (
            args.output.resolve() == args.image.resolve()
            or (args.output.exists() and args.image.samefile(args.output))
        ):
            raise ValueError("output must not overwrite the input image")
        with Image.open(args.image) as source:
            oriented = ImageOps.exif_transpose(source)
            art = to_ascii(
                oriented,
                width=args.width,
                char_aspect=args.char_aspect,
                palette=args.palette,
                invert=args.invert,
                contrast=args.contrast,
                color=args.color,
                background=args.background,
            )
        if args.output is None:
            print(art)
        else:
            args.output.write_text(art + "\n", encoding="utf-8")
            print(f"Saved ASCII art to {args.output}", file=sys.stderr)
    except BrokenPipeError:
        return 0
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        print(f"ascii-photo: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
