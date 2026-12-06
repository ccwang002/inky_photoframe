"""Prepare images for Inky or convert them to the Spectra 6 palette."""

from __future__ import annotations

import warnings
from os import PathLike
from pathlib import Path
from typing import Literal

from PIL import Image, ImageOps

DitherMethod = Literal["none", "floyd-steinberg", "atkinson"]
Orientation = Literal["landscape", "portrait"]
DisplayMode = Literal["scale", "cut"]
Size = tuple[int, int]

# RGB values used by the Spectra 6 palette.
SPECTRA_6_PALETTE: tuple[tuple[int, int, int], ...] = (
    (0, 0, 0),       # black
    (255, 255, 255), # white
    (255, 0, 0),     # red
    (0, 255, 0),     # green
    (0, 0, 255),     # blue
    (255, 255, 0),   # yellow
)

_FLOYD_STEINBERG: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 7, 16),
    (-1, 1, 3, 16),
    (0, 1, 5, 16),
    (1, 1, 1, 16),
)

# Atkinson deliberately diffuses only six eighths of the quantization error.
_ATKINSON: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 1, 8),
    (2, 0, 1, 8),
    (-1, 1, 1, 8),
    (0, 1, 1, 8),
    (1, 1, 1, 8),
    (0, 2, 1, 8),
)


def _to_rgb(image: Image.Image) -> Image.Image:
    """Apply EXIF orientation and composite transparent pixels over white."""
    oriented = ImageOps.exif_transpose(image)
    rgba = oriented.convert("RGBA")
    background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    return Image.alpha_composite(background, rgba).convert("RGB")


def _prepare_for_display(
    image: Image.Image,
    *,
    orientation: Orientation,
    display_mode: DisplayMode,
    target_size: Size,
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    if orientation not in ("landscape", "portrait"):
        raise ValueError("orientation must be 'landscape' or 'portrait'")
    if display_mode not in ("scale", "cut"):
        raise ValueError("display_mode must be 'scale' or 'cut'")
    if len(target_size) != 2 or any(dimension <= 0 for dimension in target_size):
        raise ValueError("target_size must contain two positive dimensions")

    target_width, target_height = target_size
    if (orientation == "landscape" and target_width < target_height) or (
        orientation == "portrait" and target_width > target_height
    ):
        target_width, target_height = target_height, target_width
    target = (target_width, target_height)

    source_width, source_height = image.size
    if source_width < target_width or source_height < target_height:
        smaller_dimensions = []
        if source_width < target_width:
            smaller_dimensions.append("width")
        if source_height < target_height:
            smaller_dimensions.append("height")
        warnings.warn(
            f"Original image {source_width}x{source_height} is smaller than "
            f"the {target_width}x{target_height} target in "
            f"{', '.join(smaller_dimensions)}; output detail may be limited.",
            UserWarning,
            stacklevel=3,
        )

    if display_mode == "scale":
        resize_factor = min(target_width / source_width, target_height / source_height)
        resized_size = (
            max(1, round(source_width * resize_factor)),
            max(1, round(source_height * resize_factor)),
        )
        resized = image.resize(resized_size, Image.Resampling.LANCZOS)
        padding_fraction = 1 - (resized_size[0] * resized_size[1]) / (
            target_width * target_height
        )
        if padding_fraction > 0.4:
            warnings.warn(
                f"Black padding will occupy {padding_fraction:.1%} of the "
                f"{target_width}x{target_height} target image (more than 40%).",
                UserWarning,
                stacklevel=3,
            )

        canvas = Image.new("RGB", target, (0, 0, 0))
        left = (target_width - resized.width) // 2
        top = (target_height - resized.height) // 2
        canvas.paste(resized, (left, top))
        return canvas, (left, top, left + resized.width, top + resized.height)

    resize_factor = max(target_width / source_width, target_height / source_height)
    resized_size = (
        max(target_width, round(source_width * resize_factor)),
        max(target_height, round(source_height * resize_factor)),
    )
    resized = image.resize(resized_size, Image.Resampling.LANCZOS)
    left = (resized.width - target_width) // 2
    top = (resized.height - target_height) // 2
    cropped = resized.crop((left, top, left + target_width, top + target_height))
    return cropped, (0, 0, target_width, target_height)


def _nearest_palette_color(
    red: float,
    green: float,
    blue: float,
) -> tuple[int, int, int]:
    best_color = SPECTRA_6_PALETTE[0]
    best_distance = float("inf")
    for color in SPECTRA_6_PALETTE:
        distance = (
            (red - color[0]) ** 2
            + (green - color[1]) ** 2
            + (blue - color[2]) ** 2
        )
        if distance < best_distance:
            best_color = color
            best_distance = distance
    return best_color


def convert_image(
    image: Image.Image | str | PathLike[str],
    *,
    dither: DitherMethod = "none",
    orientation: Orientation = "landscape",
    display_mode: DisplayMode = "cut",
    target_size: Size = (800, 480),
) -> Image.Image:
    """Prepare an image for Inky, optionally converting it to Spectra 6 colors.

    ``image`` may be a Pillow image or a path to an image file. The input is
    not modified. The returned image is RGB. Transparent pixels are composited
    over white. The default ``"none"`` mode preserves full color without
    custom dithering, for Inky to quantize and dither when displayed. The
    custom dithering modes return an image containing only the six Spectra 6
    palette colors.

    ``dither`` selects ``"none"`` (default), ``"floyd-steinberg"``, or
    ``"atkinson"``. ``orientation`` selects landscape or portrait output.
    ``display_mode`` fits the full image with black padding (``"scale"``) or
    fills the target and center-crops excess (``"cut"``). ``target_size`` is
    width, height; portrait orientation swaps them when needed. Resizing
    happens before dithering.
    """
    if dither not in ("none", "floyd-steinberg", "atkinson"):
        raise ValueError("dither must be 'none', 'floyd-steinberg', or 'atkinson'")

    if isinstance(image, Image.Image):
        rgb_image = _to_rgb(image)
    else:
        with Image.open(Path(image)) as opened_image:
            rgb_image = _to_rgb(opened_image)

    rgb_image, content_box = _prepare_for_display(
        rgb_image,
        orientation=orientation,
        display_mode=display_mode,
        target_size=target_size,
    )

    if dither == "none":
        return rgb_image

    width, height = rgb_image.size
    source = rgb_image.load()
    output = bytearray(width * height * 3)

    # Keep error buffers for the current and next two scanlines. This avoids
    # storing a full floating-point copy of the input image.
    current_errors = [[0.0, 0.0, 0.0] for _ in range(width)]
    next_errors = [[0.0, 0.0, 0.0] for _ in range(width)]
    after_next_errors = [[0.0, 0.0, 0.0] for _ in range(width)]
    neighbors = _FLOYD_STEINBERG if dither == "floyd-steinberg" else _ATKINSON

    for y in range(height):
        for x in range(width):
            red, green, blue = source[x, y]
            error = current_errors[x]
            adjusted_red = max(0.0, min(255.0, red + error[0]))
            adjusted_green = max(0.0, min(255.0, green + error[1]))
            adjusted_blue = max(0.0, min(255.0, blue + error[2]))

            color = _nearest_palette_color(adjusted_red, adjusted_green, adjusted_blue)
            output_index = (y * width + x) * 3
            output[output_index : output_index + 3] = bytes(color)

            error_red = adjusted_red - color[0]
            error_green = adjusted_green - color[1]
            error_blue = adjusted_blue - color[2]

            for dx, dy, numerator, denominator in neighbors:
                neighbor_x = x + dx
                neighbor_y = y + dy
                if neighbor_x < 0 or neighbor_x >= width or neighbor_y >= height:
                    continue

                if dy == 0:
                    target_errors = current_errors
                elif dy == 1:
                    target_errors = next_errors
                else:
                    target_errors = after_next_errors

                target = target_errors[neighbor_x]
                weight = numerator / denominator
                target[0] += error_red * weight
                target[1] += error_green * weight
                target[2] += error_blue * weight

        if dither == "floyd-steinberg":
            current_errors = next_errors
            next_errors = [[0.0, 0.0, 0.0] for _ in range(width)]
        else:
            current_errors = next_errors
            next_errors = after_next_errors
            after_next_errors = [[0.0, 0.0, 0.0] for _ in range(width)]

    left, top, right, bottom = content_box
    if content_box != (0, 0, width, height):
        black = bytes(width * 3)
        for y in range(height):
            row_start = y * width * 3
            if top <= y < bottom:
                output[row_start : row_start + left * 3] = bytes(left * 3)
                output[row_start + right * 3 : row_start + width * 3] = bytes(
                    (width - right) * 3
                )
            else:
                output[row_start : row_start + width * 3] = black

    return Image.frombytes("RGB", (width, height), bytes(output))
