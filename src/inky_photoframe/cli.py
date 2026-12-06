"""Command-line interface for converting and displaying images."""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from typing import cast

from PIL import Image

from .processing import DisplayMode, DitherMethod, Orientation, Size, convert_image

DEFAULT_CONVERTED_DIRECTORY = Path.home() / "Pictures" / "photoframe" / "converted"
DISPLAY_TARGET_SIZE: Size = (800, 480)
DISPLAY_SIZE_TOLERANCE = 0.2


def _default_output_path(input_path: Path) -> Path:
    return input_path.with_name(f"{input_path.stem}_optimized.png")


def _parse_size(value: str) -> Size:
    try:
        width_text, height_text = value.lower().split("x", maxsplit=1)
        width, height = int(width_text), int(height_text)
    except ValueError as error:
        message = "size must be written WIDTHxHEIGHT, e.g. 800x480"
        raise argparse.ArgumentTypeError(message) from error
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError("size dimensions must be positive")
    return width, height


def _display_main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="inky-photoframe display",
        description="Show a PNG image on the connected Inky display.",
    )
    parser.add_argument("image", type=Path, help="path to a PNG image")
    args = parser.parse_args(argv)

    image_path = args.image.expanduser()
    if not image_path.is_file():
        parser.error(f"image does not exist or is not a file: {image_path}")
    if image_path.suffix.lower() != ".png":
        parser.error(f"expected a PNG image: {image_path}")

    _show_image(image_path, parser)


def _show_image(image_path: Path, parser: argparse.ArgumentParser) -> None:
    try:
        with Image.open(image_path) as image:
            if image.format != "PNG":
                raise ValueError(f"file is not a PNG image: {image_path}")
            image.load()
            print(f"Loaded image: {image_path.name} ({image.width}x{image.height})")

            from inky.inky_e673 import Inky

            display = Inky()
            display.set_image(image)
        print("Refreshing display...")
        display.show()
        print("Display refresh complete.")
    except SystemExit as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")


def _slideshow_main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="inky-photoframe slideshow",
        description="Randomly display a PNG close to the Inky display's target size.",
    )
    parser.add_argument(
        "folder",
        nargs="?",
        type=Path,
        default=DEFAULT_CONVERTED_DIRECTORY,
        help=f"folder to search (default: {DEFAULT_CONVERTED_DIRECTORY})",
    )
    parser.add_argument(
        "--random-seed",
        type=int,
        help="fix the random seed so the selection is reproducible",
    )
    args = parser.parse_args(argv)

    folder = args.folder.expanduser()
    if not folder.is_dir():
        parser.error(f"image folder does not exist or is not a directory: {folder}")

    print(f"Display a new random image under {folder} ...")

    min_width = DISPLAY_TARGET_SIZE[0] * (1 - DISPLAY_SIZE_TOLERANCE)
    max_width = DISPLAY_TARGET_SIZE[0] * (1 + DISPLAY_SIZE_TOLERANCE)
    min_height = DISPLAY_TARGET_SIZE[1] * (1 - DISPLAY_SIZE_TOLERANCE)
    max_height = DISPLAY_TARGET_SIZE[1] * (1 + DISPLAY_SIZE_TOLERANCE)

    png_files = sorted(
        path
        for path in folder.iterdir()
        if path.is_file() and path.suffix.lower() == ".png"
    )
    candidates = random.Random(args.random_seed).sample(
        png_files,
        k=min(3, len(png_files)),
    )
    print(
        f"... found {len(png_files)} PNG file(s); checking up to "
        f"{len(candidates)} random candidate(s)."
    )

    selected_image: Path | None = None
    attempts = 0
    for path in candidates:
        attempts += 1
        try:
            with Image.open(path) as image:
                if image.format != "PNG":
                    continue
                width, height = image.size
                image.verify()
                if not (
                    min_width <= width <= max_width
                    and min_height <= height <= max_height
                ):
                    continue
        except (EOFError, OSError, SyntaxError, ValueError):
            continue

        selected_image = path
        break

    if selected_image is None:
        parser.error(
            f"no valid PNG image in {folder} matched the "
            f"{DISPLAY_TARGET_SIZE[0]}x{DISPLAY_TARGET_SIZE[1]} target dimensions "
            f"(±{DISPLAY_SIZE_TOLERANCE:.0%}) after checking {attempts} "
            "random candidate(s)"
        )

    print(f"... checked {attempts} random candidate(s).")
    print(f"Selected image: {selected_image.name}")
    _show_image(selected_image, parser)


def _convert_main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="inky-photoframe convert",
        description="Convert one image to the Inky Spectra 6 color palette.",
    )
    parser.add_argument("image", type=Path, help="input image path")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="output image path (default: <input>_optimized.png)",
    )
    parser.add_argument(
        "-d",
        "--dither",
        choices=("none", "floyd-steinberg", "atkinson"),
        default="none",
        help=(
            "dithering method (default: none; Inky applies its built-in "
            "Floyd-Steinberg dithering when displayed)"
        ),
    )
    parser.add_argument(
        "--orientation",
        choices=("landscape", "portrait"),
        default="landscape",
        help="display orientation (default: landscape)",
    )
    parser.add_argument(
        "--mode",
        "--display-mode",
        dest="display_mode",
        choices=("scale", "cut"),
        default="cut",
        help="fit with black padding or fill and center-crop (default: cut)",
    )
    parser.add_argument(
        "--size",
        type=_parse_size,
        default=(800, 480),
        metavar="WIDTHxHEIGHT",
        help="target dimensions in pixels (default: 800x480; swapped for portrait)",
    )
    args = parser.parse_args(argv)

    output_path = args.output or _default_output_path(args.image)
    try:
        converted = convert_image(
            args.image,
            dither=cast(DitherMethod, args.dither),
            orientation=cast(Orientation, args.orientation),
            display_mode=cast(DisplayMode, args.display_mode),
            target_size=cast(Size, args.size),
        )
        converted.save(output_path)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: error: {error}\n")

    print(f"Saved {output_path}")


def main() -> None:
    argv = sys.argv[1:]
    parser = argparse.ArgumentParser(
        prog="inky-photoframe",
        description="Convert and display photos on the Inky photoframe.",
        epilog=(
            "Commands: convert IMAGE [OPTIONS], display IMAGE.png, "
            "slideshow [FOLDER]."
        ),
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=("convert", "display", "slideshow"),
        help="command to run",
    )
    if not argv:
        parser.print_help()
        return

    args = parser.parse_args(argv[:1])
    if args.command == "convert":
        _convert_main(argv[1:])
    elif args.command == "display":
        _display_main(argv[1:])
    elif args.command == "slideshow":
        _slideshow_main(argv[1:])
