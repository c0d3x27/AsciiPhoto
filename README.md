<div align="center">
  <img src="github-rsc/21a1cbee-fce2-4015-8bf9-22148bb51164.png" width="72" alt="AsciiPhoto icon">
  <h1>AsciiPhoto</h1>
  <p><strong>Make photos into beautiful ASCII art — straight from your terminal.</strong></p>
  <p>A lightweight, offline Python CLI for turning PNGs, JPEGs and more into customizable, text-based art.<br>No login, no uploads, no complicated setup.</p>
  <p>
    <a href="https://github.com/c0d3x27/AsciiPhoto/actions/workflows/tests.yml"><img src="https://github.com/c0d3x27/AsciiPhoto/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
    <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.10 or later"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-blue" alt="GPL-3.0"></a>
    <a href="https://github.com/c0d3x27/AsciiPhoto/stargazers"><img src="https://img.shields.io/github/stars/c0d3x27/AsciiPhoto?style=flat&amp;logo=github&amp;label=stars" alt="GitHub stars"></a>
  </p>
</div>

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="github-rsc/asciiphoto-showcase.svg">
    <img src="github-rsc/asciiphoto-demo.gif" alt="Illustrative six-frame animation: a mountain landscape is transformed into ASCII art in a terminal using the AsciiPhoto command" width="620">
  </picture>
</p>
<p align="center"><sub>Illustrative before-and-after demo · The CLI prints the completed ASCII art.</sub></p>

<p align="center">
  <strong>Fast · Local · Simple</strong><br>
  <a href="#quick-start">Get started</a> ·
  <a href="#examples">Explore examples</a> ·
  <a href="#options">CLI options</a> ·
  <a href="#development-and-contributions">Contribute</a>
</p>

## Quick start

**Requires Python 3.10 or newer.** Clone once and install the command:

```bash
git clone https://github.com/c0d3x27/AsciiPhoto.git
cd AsciiPhoto
python -m pip install .
ascii-photo PhotoSample.png
```

Prefer not to install the CLI? Run the original Python script directly:

```bash
python -m pip install -r requirements.txt
python AsciiPhoto.py PhotoSample.png
```

On Windows, use `py` instead of `python` if necessary. Works offline after installation; files stay on your machine.

## Examples

```bash
# More detail (up to 240 characters across)
ascii-photo portrait.jpg --width 100

# Save a text file instead of printing
ascii-photo portrait.jpg --width 80 --output portrait.txt

# Truecolor in a terminal that supports 24-bit ANSI color
ascii-photo sunset.png --width 80 --color

# Improve contrast for low-contrast photos
ascii-photo landscape.webp --contrast

# Reverse light/dark characters for a different terminal theme
ascii-photo photo.jpg --invert --background black

# Classic character palette from the original AsciiPhoto
ascii-photo photo.jpg --palette classic
```

Supported formats depend on Pillow and commonly include **PNG, JPEG, GIF, WebP, BMP, and TIFF**. For animated images, the first frame is rendered. EXIF orientation is respected, and transparent pixels are composited onto white (or black with `--background black`). Images are only read locally, never uploaded.

### Options

| Flag | What it does |
| --- | --- |
| `-w`, `--width 60` | Output width in characters, from 1 to 240 |
| `-o`, `--output FILE` | Save UTF-8 output instead of printing to stdout |
| `--palette` | Choose `standard` or `classic` character ramp |
| `--char-aspect 0.5` | Adjust terminal character proportions (default 0.5) |
| `--contrast` | Stretch grayscale levels for better visibility |
| `--invert` | Reverse dark and light characters |
| `--background` | Use `white` or `black` for transparent pixels |
| `--color` | Include 24-bit ANSI foreground color escapes |
| `--help` | See all options |

**Note:** Unlike the old script, AsciiPhoto no longer silently overwrites `img.txt` every run. Use `--output img.txt` to save a file. Standard output stays clean for piping, e.g. `ascii-photo image.png | less -S`. Color codes are output only if you explicitly use `--color`.

**Output safety:** `--output FILE` replaces an existing separate file. AsciiPhoto refuses an output path that refers to the same input image, including a symbolic or hard link. Use a distinct output file; shell redirection (`> FILE`) is handled by the shell before AsciiPhoto starts and does not have this protection.

## How it works

AsciiPhoto applies EXIF orientation, composites transparency, resizes the image with high-quality Lanczos filtering, and converts pixel brightness into printable characters. Because terminal characters are usually taller than they are wide, the default 0.5 aspect correction helps keep images from looking stretched. Optional ANSI color retains each character's approximate original color.

The implementation is deliberately small and built on [Pillow](https://pillow.readthedocs.io/). It runs locally on Windows, macOS, and Linux.

## Why AsciiPhoto?

- **Offline by default:** your images stay on your machine.
- **Great for terminals:** output width and character proportions are adjustable.
- **Made for sharing:** pipe the output into another tool or save it as a UTF-8 text file.
- **Optional truecolor:** use `--color` for terminals with 24-bit ANSI color support.
- **Small and hackable:** a single Python module powered by Pillow.

If it helps your workflow or inspires a project, [**star AsciiPhoto**](https://github.com/c0d3x27/AsciiPhoto) to help other people discover it.

## Development and contributions

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

PRs for real bugs, accessibility, performance, portability, and focused new features are welcome. Please include a before/after example, a regression test when appropriate, and update the README for new flags. Avoid committing user photos or other private files.

## License

[GNU GPL v3](LICENSE). Original project and author: [c0d3x27](https://github.com/c0d3x27). This project is not affiliated with any image service and does not transmit images to a server.
