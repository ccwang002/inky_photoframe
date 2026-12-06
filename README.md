# My Inky Impression 7" Photo Frame Setup

- Raspberry Pi 5 Model B
- [Inky Impression 7" e-ink display](https://shop.pimoroni.com/products/inky-impression?variant=55186435244411) using an E Ink Spectra 6 panel


## Setup


### Installation

My Raspberry Pi is connected to the Inky display with a 40-pin rainbow ribbon cable.

<details>
<summary>Schematic of the connection</summary>

![Schematic of the connection](assets/inky-impression-40pin-color-map.svg)

Sources:

- Board artwork: Efa, Wikimedia Commons, CC BY-SA 4.0; adapted for the diagram. <https://commons.wikimedia.org/wiki/File:RaspberryPi_5B_28-08-2024.svg>
- GPIO functions: pinout.xyz and Philipp Schweizer / Raspberry-tips-projekte, Wikimedia Commons, CC BY 4.0. <https://commons.wikimedia.org/wiki/File:Raspberry_Pi_GPIO_pinout_(40-pin_header).svg>
- Cable color order: Custom.
</details>


### Guides and references

- [Inky's official guide][official-guide]
- Dithering reference: [Toon-nooT's PhotoPainter E-Ink Spectra 6 converter script](https://github.com/Toon-nooT/PhotoPainter-E-Ink-Spectra-6-image-converter/blob/main/ConvertTo6ColorsForEInkSpectra6.py), which demonstrates Floyd–Steinberg and Atkinson dithering.

[official-guide]: https://github.com/pimoroni/inky


### Raspberry Pi pin configuration

Follow the [official guide][official-guide] to enable I²C and SPI:

```bash
sudo raspi-config nonint do_i2c 0
sudo raspi-config nonint do_spi 0
```

```text
# In /boot/firmware/config.txt
dtoverlay=spi0-0cs  # For Inky Impression display
```


### Install this project

```bash
uv sync
```

On macOS, `uv sync` installs the image-conversion dependencies but skips the Linux-only Inky hardware driver. Run the `display` command on a Raspberry Pi or other Linux device connected to an Inky display.


## Commands

The project provides three main commands through `inky-photoframe [command]`:

- `convert`: Convert a single image for the Inky display.
- `display`: Display a converted image on the Inky display.
- `slideshow`: Randomly display a converted image from a given folder.


### Convert an image with `inky-photoframe convert`

```bash
uv run inky-photoframe convert photo.jpg -o photo_optimized.png
```

By default, this command prepares the image at 800 × 480 pixels. It keeps the image in full color without applying custom dithering; when the image is displayed, Inky quantizes it using its built-in Floyd–Steinberg dithering.

Common parameters:

- `--dither`: Select the dithering method (`none`, `floyd-steinberg`, or `atkinson`).
  - `none` (default) skips custom dithering during conversion and uses Inky's built-in Floyd–Steinberg dithering at display time.
  - `floyd-steinberg` applies the [Floyd–Steinberg dithering algorithm][floyd-steinberg] during conversion.
  - `atkinson` applies the [Atkinson dithering algorithm][atkinson].
- `--orientation`: Set the image orientation (`landscape` or `portrait`).
- `--size`: Set the target size in `WIDTHxHEIGHT` format, such as `800x480`.
- `--mode`: Choose the resizing mode (`cut` or `scale`).
  - `cut` fills the target dimensions and crops the image around the center.
  - `scale` preserves the full image and adds black padding to reach the target dimensions.
- `--output` or `-o`: Set the output file path.

The command warns if either original image dimension is smaller than the corresponding target dimension, or if scale mode would add more than 40% black padding. The corresponding Python function is `convert_image()`.

[floyd-steinberg]: https://en.wikipedia.org/wiki/Floyd%E2%80%93Steinberg_dithering
[atkinson]: https://en.wikipedia.org/wiki/Atkinson_dithering


### Display a converted image with `inky-photoframe display`

Display a specific converted PNG on the connected Inky display by providing its path:

```bash
uv run inky-photoframe display ~/Pictures/photoframe/converted/photo_optimized.png
```

The CLI reports when it loads the image, starts the refresh, and finishes the refresh.


### Run a slideshow with `inky-photoframe slideshow`

Randomly display an image from the given folder:

```bash
uv run inky-photoframe slideshow ~/Pictures/photoframe/converted
```

The slideshow only considers PNG files whose width and height are each within 20% of the corresponding target dimensions (800 × 480).
Pass `--random-seed` to make the selection repeatable when the folder contents are unchanged. For example:

```bash
uv run inky-photoframe slideshow ~/Pictures/photoframe/converted --random-seed 42
```


## Batch operations


To convert multiple photos at once, run the batch script at `./scripts/convert-photos.sh`:

```bash
./scripts/convert-photos.sh --jobs 4 \
  --input-dir ~/Pictures/photoframe/original \
  --output-dir ~/Pictures/photoframe/converted
```

The script skips images that have already been converted.


### Schedule the batch conversion using systemd

To schedule batch conversion, install the example systemd user service and timer named `batch-process-photoframe-photos`.

The example service and timer files are in `scripts/systemd`.
These units expect the project at `~/Documents/Projects/inky_photoframe`.
Update `WorkingDirectory` and `ExecStart` in the service unit if your checkout is elsewhere.
Install them by:

```bash
mkdir -p ~/.config/systemd/user  # or $XDG_CONFIG_HOME/systemd/user

install -m 0644 scripts/systemd/batch-process-photoframe-photos.service ~/.config/systemd/user/
install -m 0644 scripts/systemd/batch-process-photoframe-photos.timer ~/.config/systemd/user/
systemctl --user daemon-reload

# Enable the timer and start the conversion immediately
systemctl --user enable --now batch-process-photoframe-photos.timer
```

The user timer runs the batch script every day at 2:00 a.m. local time.


### Schedule the slideshow using systemd

You can also schedule the slideshow with the `refresh-photoframe-slideshow` systemd user service and timer.
The example below randomly selects an image and refreshes the display every 30 minutes.

```bash
install -m 0644 scripts/systemd/refresh-photoframe-slideshow.service ~/.config/systemd/user/
install -m 0644 scripts/systemd/refresh-photoframe-slideshow.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now refresh-photoframe-slideshow.timer
```

The systemd unit expects the project at `~/Documents/Projects/inky_photoframe` and converted images under `~/Pictures/photoframe/converted`.
