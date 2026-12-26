#!/usr/bin/env python3
"""Create a print-ready A2 or A3 photo collage from a folder of JPEGs."""

from __future__ import annotations

import argparse
import math
from collections.abc import Callable
from pathlib import Path
from typing import cast

from PIL import Image, ImageDraw, ImageFont, ImageOps

PAPER_MM: dict[str, tuple[float, float]] = {
    "a3": (297.0, 420.0),
    "a2": (420.0, 594.0),
}

JPEG_SUFFIXES = {".jpg", ".jpeg"}

# --- Style -----------------------------------------------------------------
# Colours: a light, botanical palette. Change these to restyle the poster.
TITLE_COLOR = "#2F4A36"  # deep leaf green
SUBTITLE_COLOR = "#8A3B5E"  # orchid plum
CAPTION_COLOR = "#26332A"
BORDER_COLOR = "#5F7F66"  # border around the whole collage
PHOTO_LINE_COLOR = "#5F7F66"  # fine line around each photo
PHOTO_MAT_COLOR = "#FFFFFF"  # white strip between photo and line

# Text sizes in mm for A3; A2 scales up in proportion.
TITLE_MM = 19.0
SUBTITLE_MM = 7.5
CAPTION_MM = 4.6

# Line widths in mm.
BORDER_LINE_MM = 0.9
BORDER_INNER_LINE_MM = 0.3
BORDER_LINE_GAP_MM = 0.9
PHOTO_LINE_MM = 0.35
PHOTO_MAT_MM = 0.9

FONT_DIR = Path(__file__).resolve().parent / "fonts"
TITLE_FONTS = [
    FONT_DIR / "Lora-Bold.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
    Path("/System/Library/Fonts/Supplemental/Georgia Bold.ttf"),
    Path("C:/Windows/Fonts/georgiab.ttf"),
]
TEXT_FONTS = [
    FONT_DIR / "Lora-Italic.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"),
    Path("/System/Library/Fonts/Supplemental/Georgia Italic.ttf"),
    Path("C:/Windows/Fonts/georgiai.ttf"),
]

Font = ImageFont.FreeTypeFont | ImageFont.ImageFont


def mm_to_px(mm: float, dpi: int) -> int:
    return round((mm / 25.4) * dpi)


def load_font(size: int, candidates: list[Path], font_path: Path | None = None) -> Font:
    """Load the first available font; an explicit font_path always wins."""
    if font_path is not None:
        if not font_path.exists():
            raise SystemExit(f"Font not found: {font_path}")
        candidates = [font_path]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return cast(ImageFont.ImageFont, ImageFont.load_default(size))


def collect_jpegs(folder: Path) -> list[Path]:
    files = [
        p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in JPEG_SUFFIXES
    ]
    files.sort(key=lambda p: p.name.lower())
    if not files:
        raise SystemExit(f"No JPEG files found in: {folder}")
    return files


def text_width(draw: ImageDraw.ImageDraw, text: str, font: Font) -> int:
    return math.ceil(draw.textlength(text, font=font))


def line_height(draw: ImageDraw.ImageDraw, font: Font) -> int:
    """Height from the top of the capitals to the bottom of the descenders."""
    top = draw.textbbox((0, 0), "H", font=font)[1]
    return round(draw.textbbox((0, 0), "Hgp", font=font)[3] - top)


def wrap_text(
    draw: ImageDraw.ImageDraw, text: str, font: Font, max_width: int
) -> list[str]:
    """Wrap on measured widths, so text only breaks when it really has to."""
    lines: list[str] = []
    for word in text.split():
        if lines and text_width(draw, f"{lines[-1]} {word}", font) <= max_width:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines


def draw_text_line(
    draw: ImageDraw.ImageDraw,
    text: str,
    y: int,
    left: int,
    right: int,
    align: str,
    font: Font,
    fill: str,
) -> None:
    """Draw one line with the top of its capitals at y."""
    tw = text_width(draw, text, font)
    if align == "center":
        x = left + (right - left - tw) // 2
    elif align == "right":
        x = right - tw
    else:
        x = left
    cap_top = draw.textbbox((0, 0), "H", font=font)[1]
    draw.text((x, y - cap_top), text, fill=fill, font=font)


def draw_ornament(
    draw: ImageDraw.ImageDraw,
    y: int,
    left: int,
    right: int,
    align: str,
    width: int,
    height: int,
) -> None:
    """Draw the small line-diamond-line divider between title and subtitle."""
    if align == "center":
        x0 = (left + right - width) // 2
    elif align == "right":
        x0 = right - width
    else:
        x0 = left
    cx, cy, half = x0 + width // 2, y + height // 2, height // 2
    stroke = max(1, height // 8)
    draw.line([(x0, cy), (cx - 2 * half, cy)], fill=BORDER_COLOR, width=stroke)
    draw.line([(cx + 2 * half, cy), (x0 + width, cy)], fill=BORDER_COLOR, width=stroke)
    draw.polygon(
        [(cx, cy - half), (cx + half, cy), (cx, cy + half), (cx - half, cy)],
        fill=SUBTITLE_COLOR,
    )


def layout_header(
    draw: ImageDraw.ImageDraw,
    header: str | None,
    subtitle: str | None,
    max_width: int,
    max_height: int | None,
    mm: Callable[[float], int],
    font_path: Path | None,
) -> tuple[list[tuple[str, str, Font | None, int]], int]:
    """Lay out the header, shrinking it if needed to fit max_width/max_height.

    Returns (kind, text, font, y offset) items and the total height.
    """
    fit = 1.0
    while True:
        items: list[tuple[str, str, Font | None, int]] = []
        y = 0
        too_wide = False
        for kind, text, size, fonts in (
            ("title", header, TITLE_MM, TITLE_FONTS),
            ("subtitle", subtitle, SUBTITLE_MM, TEXT_FONTS),
        ):
            if not text:
                continue
            if items:
                y += mm(3.2 * fit)
                items.append(("ornament", "", None, y))
                y += mm(2.6 * fit) + mm(3.6 * fit)
            font = load_font(max(12, mm(size * fit)), fonts, font_path)
            lines = wrap_text(draw, text, font, max_width)
            too_wide |= any(text_width(draw, ln, font) > max_width for ln in lines)
            # Prefer a slightly smaller single line over wrapping.
            too_wide |= len(lines) > 1 and fit > 0.7
            for i, ln in enumerate(lines):
                if i:
                    y += mm(size * fit * 0.25)
                items.append((kind, ln, font, y))
                y += line_height(draw, font)
        too_tall = max_height is not None and y > max_height
        if not (too_wide or too_tall) or fit <= 0.3:
            return items, y
        fit -= 0.05


def fit_caption_font(
    draw: ImageDraw.ImageDraw,
    captions: list[str],
    max_width: int,
    size: int,
    min_size: int,
    font_path: Path | None,
) -> Font:
    """Largest font, down to min_size, at which every caption fits."""
    while True:
        font = load_font(size, TEXT_FONTS, font_path)
        if size <= min_size or all(
            text_width(draw, c, font) <= max_width for c in captions
        ):
            return font
        size -= 1


def build_collage(
    input_dir: Path,
    output_path: Path,
    paper: str = "a3",
    landscape: bool = False,
    dpi: int = 300,
    cols: int | None = None,
    margin_mm: float = 15.0,
    gap_mm: float = 6.0,
    bg_color: str = "#FDFCF8",
    mat_color: str = "#EAEFE4",
    border_pad_mm: float = 6.0,
    labels: bool = False,
    header: str | None = None,
    subtitle: str | None = None,
    header_mm: float | None = None,
    header_align: str = "center",
    header_rule: bool = False,
    font_path: Path | None = None,
) -> None:
    paper = paper.lower()
    if paper not in PAPER_MM:
        raise ValueError(
            f"Unsupported paper size '{paper}'. Choose from: {list(PAPER_MM)}"
        )
    if cols is not None and cols < 1:
        raise ValueError("--cols must be at least 1")
    if border_pad_mm < 0:
        raise ValueError("--border-pad-mm cannot be negative")

    w_mm, h_mm = PAPER_MM[paper]
    if landscape:
        w_mm, h_mm = h_mm, w_mm

    canvas_w = mm_to_px(w_mm, dpi)
    canvas_h = mm_to_px(h_mm, dpi)
    margin_px = mm_to_px(margin_mm, dpi)
    gap_px = mm_to_px(gap_mm, dpi)

    images = collect_jpegs(input_dir)
    n = len(images)

    if cols is None:
        aspect = canvas_w / canvas_h
        cols = max(1, round(math.sqrt(n * aspect)))
    rows = math.ceil(n / cols)

    canvas = Image.new("RGB", (canvas_w, canvas_h), mat_color)
    draw = ImageDraw.Draw(canvas)

    def px(mm: float) -> int:
        return max(1, mm_to_px(mm, dpi))

    def text_px(mm: float) -> int:
        return px(mm * min(w_mm, h_mm) / 297.0)

    # The margin is the framing allowance: a tinted band, the same width on all
    # four sides, ending in a double-line border with the collage inside it.
    pad_px = mm_to_px(border_pad_mm, dpi)
    inset = margin_px
    for width_mm, color in (
        (BORDER_LINE_MM, BORDER_COLOR),
        (BORDER_LINE_GAP_MM, bg_color),
        (BORDER_INNER_LINE_MM, BORDER_COLOR),
        (0.0, bg_color),
    ):
        if canvas_w <= 2 * inset or canvas_h <= 2 * inset:
            raise SystemExit("Margins leave no room for the photo grid.")
        draw.rectangle(
            (inset, inset, canvas_w - inset - 1, canvas_h - inset - 1), fill=color
        )
        if width_mm:
            inset += px(width_mm)

    grid_left = inset + pad_px
    grid_right = canvas_w - inset - pad_px
    content_top = inset + pad_px
    content_bottom = canvas_h - inset - pad_px

    has_header = bool(header or subtitle)
    header_items: list[tuple[str, str, Font | None, int]] = []
    block_h = header_px = header_gap_px = 0
    rule_pad = px(3.0) if header_rule else 0
    if has_header:
        fixed_px = mm_to_px(header_mm, dpi) if header_mm is not None else None
        header_items, block_h = layout_header(
            draw,
            header,
            subtitle,
            grid_right - grid_left,
            None if fixed_px is None else fixed_px - rule_pad,
            text_px,
            font_path,
        )
        # Unless a height was given, the band is exactly as tall as its text.
        header_px = block_h + px(2.0) + rule_pad if fixed_px is None else fixed_px
        header_gap_px = px(6.0)

    grid_top = content_top + header_px + header_gap_px
    grid_w = (grid_right - grid_left) - (cols - 1) * gap_px
    grid_h = (content_bottom - grid_top) - (rows - 1) * gap_px
    if grid_w <= 0 or grid_h <= 0:
        raise SystemExit(
            "Margins, header height, or gaps leave no room for the photo grid."
        )

    cell_w = grid_w // cols
    cell_h = grid_h // rows
    grid_x = grid_left + (grid_w - cell_w * cols) // 2

    label_height = text_px(CAPTION_MM * 1.75) if labels else 0
    photo_h = cell_h - label_height
    if photo_h <= 0:
        raise SystemExit("Too many rows for label height.")

    photo_line = px(PHOTO_LINE_MM)
    photo_edge = photo_line + px(PHOTO_MAT_MM)
    if min(cell_w, photo_h) <= 2 * photo_edge:
        raise SystemExit("Photos would be too small for their borders.")

    if has_header:
        band_h = header_px - rule_pad
        top = content_top + max(0, (band_h - block_h) // 2)
        for kind, text, font, y in header_items:
            if font is None:
                draw_ornament(
                    draw,
                    top + y,
                    grid_left,
                    grid_right,
                    header_align,
                    text_px(64.0),
                    text_px(2.6),
                )
            else:
                draw_text_line(
                    draw,
                    text,
                    top + y,
                    grid_left,
                    grid_right,
                    header_align,
                    font,
                    TITLE_COLOR if kind == "title" else SUBTITLE_COLOR,
                )

        if header_rule:
            rule_y = content_top + header_px
            draw.line(
                [(grid_left, rule_y), (grid_right, rule_y)],
                fill=BORDER_COLOR,
                width=px(0.4),
            )

    caption_size = text_px(CAPTION_MM)
    caption_min = round(caption_size * 0.75)
    label_font = (
        fit_caption_font(
            draw, [p.stem for p in images], cell_w, caption_size, caption_min, font_path
        )
        if labels
        else None
    )

    for idx, path in enumerate(images):
        r = idx // cols
        c = idx % cols

        x0 = grid_x + c * (cell_w + gap_px)
        y0 = grid_top + r * (cell_h + gap_px)

        with Image.open(path) as raw:
            img = ImageOps.exif_transpose(raw).convert("RGB")

        fitted = ImageOps.fit(
            img,
            (cell_w - 2 * photo_edge, photo_h - 2 * photo_edge),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        # Fine line, then a white strip, then the photo.
        draw.rectangle(
            (x0, y0, x0 + cell_w - 1, y0 + photo_h - 1),
            fill=PHOTO_MAT_COLOR,
            outline=PHOTO_LINE_COLOR,
            width=photo_line,
        )
        canvas.paste(fitted, (x0 + photo_edge, y0 + photo_edge))

        if labels and label_font is not None:
            caption = path.stem
            # An unusually long name shrinks on its own rather than shrinking all.
            font = fit_caption_font(
                draw, [caption], cell_w, caption_min, px(1.5), font_path
            )
            if text_width(draw, caption, label_font) <= cell_w:
                font = label_font
            draw_text_line(
                draw,
                caption,
                y0 + photo_h + text_px(1.9),
                x0,
                x0 + cell_w,
                "center",
                font,
                CAPTION_COLOR,
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(
        output_path,
        format="JPEG",
        quality=95,
        subsampling=0,
        dpi=(dpi, dpi),
        optimize=True,
    )
    print(
        f"Saved {output_path} ({canvas_w}x{canvas_h} px @ {dpi} DPI, {n} photos in {rows}x{cols})"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build an A2/A3 orchid collage poster."
    )
    parser.add_argument(
        "input_dir", type=Path, help="Folder containing only JPEG images"
    )
    parser.add_argument("output_path", type=Path, help="Output JPEG file path")
    parser.add_argument("--size", choices=["a2", "a3"], default="a3", help="Paper size")
    parser.add_argument(
        "--landscape", action="store_true", help="Use landscape orientation"
    )
    parser.add_argument(
        "--dpi", type=int, default=300, help="Print resolution (default: 300)"
    )
    parser.add_argument(
        "--cols", type=int, default=None, help="Number of columns (auto if omitted)"
    )
    parser.add_argument(
        "--margin-mm",
        type=float,
        default=15.0,
        help="Framing allowance in mm: the band outside the border",
    )
    parser.add_argument(
        "--gap-mm", type=float, default=6.0, help="Gap between cells in mm"
    )
    parser.add_argument(
        "--border-pad-mm",
        type=float,
        default=6.0,
        help="Space between the border and the collage in mm",
    )
    parser.add_argument(
        "--bg", default="#FDFCF8", help="Background hex color inside the border"
    )
    parser.add_argument(
        "--mat", default="#EAEFE4", help="Hex color of the band outside the border"
    )
    parser.add_argument(
        "--labels", action="store_true", help="Print filename stems under each photo"
    )
    parser.add_argument("--header", default=None, help="Poster title across the top")
    parser.add_argument(
        "--subtitle", default=None, help="Optional secondary line under the header"
    )
    parser.add_argument(
        "--header-mm", type=float, default=None, help="Header band height in mm"
    )
    parser.add_argument(
        "--header-align",
        choices=["left", "center", "right"],
        default="center",
        help="Header text alignment",
    )
    parser.add_argument(
        "--header-rule", action="store_true", help="Draw a thin rule under the header"
    )
    parser.add_argument(
        "--font", type=Path, default=None, help="Optional TTF font path"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_collage(
        input_dir=args.input_dir,
        output_path=args.output_path,
        paper=args.size,
        landscape=args.landscape,
        dpi=args.dpi,
        cols=args.cols,
        margin_mm=args.margin_mm,
        gap_mm=args.gap_mm,
        bg_color=args.bg,
        mat_color=args.mat,
        border_pad_mm=args.border_pad_mm,
        labels=args.labels,
        header=args.header,
        subtitle=args.subtitle,
        header_mm=args.header_mm,
        header_align=args.header_align,
        header_rule=args.header_rule,
        font_path=args.font,
    )
