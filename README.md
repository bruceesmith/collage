# Orchid Poster Collage Generator

A small, self-contained Python CLI using **Pillow** (`PIL`) to composite a folder of JPEG photographs into a print-ready **A2** or **A3** collage poster at 300 DPI. It handles EXIF orientation automatically, centers/crops photos into a grid, adds optional filename captions, and supports a centered header block with wrapping and a divider rule.

## Requirements

- Python 3.10+
- [Pillow](https://python-pillow.org/)

```bash
pip install Pillow
```

## Quick Start

Make the script executable (or invoke it with `python3 poster.py`):

```bash
chmod +x poster.py
```

### Example

```bash
./poster.py --size a3 --margin-mm 30 --gap-mm 3 --labels --cols 3 \
  --header "Spider Orchids" --header-align center \
  --subtitle "Discoveries: Alison, Photos: Bruce" \
  /home/bruce/Desktop/bec/ /home/bruce/Desktop/bec-portrait-a3.jpeg
```

## CLI Options

| Flag             | Default    | Description                                            |
| :--------------- | :--------- | :----------------------------------------------------- |
| `input_dir`      | _required_ | Folder containing only JPEG images (`.jpg`, `.jpeg`)   |
| `output_path`    | _required_ | Destination path for the output JPEG                   |
| `--size`         | `a3`       | Paper size: `a3` (297 × 420 mm) or `a2` (420 × 594 mm) |
| `--landscape`    | `false`    | Swap width and height for landscape orientation        |
| `--dpi`          | `300`      | Target print resolution                                |
| `--cols`         | _auto_     | Number of columns in the grid                          |
| `--margin-mm`    | `15.0`     | Framing allowance: tinted band outside the border (mm) |
| `--border-pad-mm` | `6.0`     | Space between the border and the collage (mm)          |
| `--gap-mm`       | `6.0`      | Spacing between grid cells in millimetres              |
| `--bg`           | `#FDFCF8`  | Background hex colour inside the border                |
| `--mat`          | `#EAEFE4`  | Hex colour of the band outside the border              |
| `--labels`       | `false`    | Render each file's stem beneath its photo              |
| `--header`       | _none_     | Main poster title across the top                       |
| `--subtitle`     | _none_     | Secondary line beneath the header                      |
| `--header-mm`    | _auto_     | Explicit height of the header band in millimetres      |
| `--header-align` | `center`   | Header text alignment: `left`, `center`, or `right`    |
| `--header-rule`  | `false`    | Draw a thin horizontal rule beneath the header band    |
| `--font`         | _Lora_     | Path to a `.ttf` font file, used for all text          |

## Styling

- **Framing border:** `--margin-mm` is the space left for the frame. It is a pale tinted band, the same width on all four sides, ending in a double-line border. Everything that matters sits inside that line, so a frame or mat can cover up to the full margin.
- **Photo borders:** each photo has a narrow white strip and a fine green line around it.
- **Text:** titles shrink to stay on one line before they wrap. Captions shrink if a name is too long for its photo.
- **Colours, text sizes and line widths** are the constants at the top of `poster.py`.
- **Fonts:** keep the `fonts` folder next to `poster.py`. It holds Lora (Copyright 2011-2013 Cyreal, SIL Open Font License 1.1, <http://scripts.sil.org/OFL>). Without it the program falls back to a system serif font.

## Notes & Gotchas

- **Reference dimensions at 300 DPI:** A3 portrait is `3508 × 4961` px; A2 portrait is `4961 × 7016` px.
- **Cropping:** `ImageOps.fit` center-crops each photo to fill its cell cleanly. Pre-crop or adjust margins/columns if off-center subjects get clipped.
- **File manager thumbnails:** Some desktop file managers cache previews/details panes after an overwrite; re-selecting the file or writing to a new filename confirms the latest render.
- **Type checkers:** The script runs cleanly, though strict linters/type checkers may emit minor remarks around Pillow font stub unions.

## Acknowledgements

- Developed iteratively with **Gemini** (architecture, layout math, header wrapping/centering, and CLI ergonomics).
