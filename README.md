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
- Image converter: https://github.com/Toon-nooT/PhotoPainter-E-Ink-Spectra-6-image-converter


### Raspberry Pi pin configuration

```bash
sudo raspi-config nonint do_i2c 0
sudo raspi-config nonint do_spi 0
```