# My Setup of an Inky Impression 7" photoframe

- Raspberry Pi 5 Model B
- [Inky Impression 7" e-ink display](https://shop.pimoroni.com/products/inky-impression?variant=55186435244411) using an E Ink Spectra 6 panel


## Setup


### Installation

My Raspberry Pi is linked to the Inky display by a 40-pin rainbow ribbon cable.

<details>
<summary>Schematic of the connection</summary>

![Schematic of the connection](assets/inky-impression-40pin-color-map.svg)

Sources:

- Board artwork: Efa, Wikimedia Commons, CC BY-SA 4.0; adapted for the diagram. <https://commons.wikimedia.org/wiki/File:RaspberryPi_5B_28-08-2024.svg>
- GPIO functions: pinout.xyz and Philipp Schweizer / Raspberry-tips-projekte, Wikimedia Commons, CC BY 4.0. <https://commons.wikimedia.org/wiki/File:Raspberry_Pi_GPIO_pinout_(40-pin_header).svg>
- Cable color order: Custom.
</details>


### Tutorial

- Official guide: <https://github.com/pimoroni/inky/tree/main>
- Dithering reference: [PhotoPainter E-Ink Spectra 6 converter script](https://github.com/Toon-nooT/PhotoPainter-E-Ink-Spectra-6-image-converter/blob/main/ConvertTo6ColorsForEInkSpectra6.py), which demonstrates Floyd–Steinberg and Atkinson dithering.


### Raspberry Pi pin configuration

```bash
sudo raspi-config nonint do_i2c 0
sudo raspi-config nonint do_spi 0
```


## Convert an image

Install the project and its dependencies with `uv sync`, then convert one image:

```bash
uv run inky-photoframe convert photo.jpg
```

This writes `photo_optimized.png` next to the input using landscape orientation (800x480), cut mode, and Floyd–Steinberg dithering by default. Cut mode fills the target and center-crops; scale mode preserves the full image and pads to the target dimensions in black. Resizing happens before dithering.

Choose portrait orientation, cut mode, Atkinson dithering, or a different target size with:

```bash
uv run inky-photoframe convert photo.jpg --orientation portrait --size 800x480 --dither atkinson --output photo-atkinson.png
```

Portrait orientation swaps the target dimensions, so the example produces a 480x800 image. The CLI warns when an original dimension is below the target or when scale mode needs more than 40% black padding.

The Python function accepts one image path or a Pillow image and returns a Pillow RGB image using the six Spectra 6 colors:

```python
from inky_photoframe import convert_image

converted = convert_image(
    "photo.jpg",
    dither="atkinson",
    orientation="portrait",
    target_size=(800, 480),
)
converted.save("photo-atkinson.png")
```

### Batch convert photos

Use the batch script to convert JPG/JPEG files in the default photo folders. It skips outputs that already exist and runs two conversions at a time by default:

```bash
./scripts/convert-photos.sh
```

Set the maximum number of concurrent jobs with `--jobs` (or `-j`), and optionally override either folder:

```bash
./scripts/convert-photos.sh --jobs 4 \
  --input-dir ~/Pictures/photoframe/original \
  --output-dir ~/Pictures/photoframe/converted
```

### Schedule the batch conversion

The user timer runs the batch script every day at 2:00 a.m. local time. From the project root, install and enable it with:

```bash
mkdir -p ~/.config/systemd/user
install -m 0644 scripts/systemd/batch-process-photoframe-photos.service ~/.config/systemd/user/
install -m 0644 scripts/systemd/batch-process-photoframe-photos.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now batch-process-photoframe-photos.timer
```

These units expect the project at `~/Documents/Projects/inky_photoframe`; update `WorkingDirectory` and `ExecStart` in the service unit if your checkout is elsewhere. Check the timer and its next run with:

```bash
systemctl --user status batch-process-photoframe-photos.timer
systemctl --user list-timers batch-process-photoframe-photos.timer
```

Run the service immediately with `systemctl --user start batch-process-photoframe-photos.service`, view its logs with `journalctl --user -u batch-process-photoframe-photos.service`, or stop the schedule with `systemctl --user disable --now batch-process-photoframe-photos.timer`. The unit files are in `scripts/systemd/`.


## Display a converted image

Show a specific PNG on the connected Inky display. The image must be provided:

```bash
uv run inky-photoframe display ~/Pictures/photoframe/converted/photo_optimized.png
```

The CLI reports when it loads the image, starts the refresh, and finishes the refresh.


## Slideshow

Randomly display a PNG from `~/Pictures/photoframe/converted`, or provide another folder:

```bash
uv run inky-photoframe slideshow
uv run inky-photoframe slideshow ~/Pictures/photoframe/converted
```

The slideshow only considers PNGs whose width and height are each within 20% of 800×480. It prints the number of valid PNGs, the number that match the size range, and its selection. Pass `--random-seed` to make the selection repeatable for the same folder contents:

```bash
uv run inky-photoframe slideshow ~/Pictures/photoframe/converted --random-seed 42
```

### Schedule the slideshow

Install and enable the user timer to display a random image at each half-hour mark:

```bash
mkdir -p ~/.config/systemd/user
install -m 0644 scripts/systemd/refresh-photoframe-slideshow.service ~/.config/systemd/user/
install -m 0644 scripts/systemd/refresh-photoframe-slideshow.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now refresh-photoframe-slideshow.timer
```

Check its next run with `systemctl --user list-timers refresh-photoframe-slideshow.timer`, view refresh logs with `journalctl --user -u refresh-photoframe-slideshow.service`, or stop the schedule with `systemctl --user disable --now refresh-photoframe-slideshow.timer`. The unit expects the project at `~/Documents/Projects/inky_photoframe`.
