<div align="center">

<img src="https://raw.githubusercontent.com/tuct/levoit-esphome-ha/main/images/logo.png?v=0.11.0" width="112" alt="Levoit ESPHome logo: a teal chip with the letters LE, the E's middle arm a wave of air">

# Levoit ESPHome

**Put your Levoit air purifiers and humidifiers on ESPHome, and keep them up to date.**<br>
Add a device step by step, build it in your ESPHome Device Builder, and install updates over the air.

[![HACS custom repository](https://img.shields.io/badge/HACS-custom-41BDF5)](#installation)
[![Home Assistant 2026.11 or newer](https://img.shields.io/badge/Home%20Assistant-%E2%89%A5%202026.11-18BCF2?logo=homeassistant&logoColor=white)](#requirements)
[![Release](https://img.shields.io/github/v/release/tuct/levoit-esphome-ha?label=release&color=0E8F8A)](https://github.com/tuct/levoit-esphome-ha/releases/latest)
[![Docs](https://img.shields.io/badge/docs-tuct.github.io%2Flevoit--esphome--ha-0E8F8A)](https://tuct.github.io/levoit-esphome-ha/)
[![License](https://img.shields.io/github/license/tuct/levoit-esphome-ha?color=6B7A83)](./LICENSE)

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/P4P721ETB5)

[Features](#features) · [Room Climate](#pages-cards-and-groups-room-climate) · [Installation](#installation) · [Requirements](#requirements) · [Supported models](#supported-models) · [Documentation](#documentation)

</div>

For Levoit and Philips devices running the
[tuct/levoit](https://github.com/tuct/levoit) firmware:

- **[Add device](#add-a-new-purifier):** from picking the model to a compiled config, step by step.
- **[Firmware updates](#firmware-updates):** under *Settings → Updates*, compiled by your ESPHome Device Builder and installed over the air.

**Using your devices** (the sidebar page with a card per device, the device
pages, dashboard cards, purifier groups and humidifier entities) moved to
**[Room Climate](https://github.com/tuct/room-climate-ha)**, which works for
other brands too, and turns the groups into rooms. Install both: see
[Pages, cards and groups](#pages-cards-and-groups-room-climate).

Updates go through Home Assistant's ESPHome integration and your Device
Builder, without the manufacturer's cloud. The integration uses GitHub for
releases, templates, guides and photos.

## Features

### Add a new purifier

*Add device* walks you through it, one step at a time. Pick the model, with
its photo and notes from [tuct/levoit](https://github.com/tuct/levoit), then
the ESP: the original one, a Seeed XIAO ESP32-S3 / C3, or your own board,
with the guide's steps and the wiring diagram for it.
Give it a name and a channel, see exactly what gets written, and create the
config with its own keys. It compiles right away, with the build's steps
live; you flash it once over USB from the Device Builder, and after that,
updates come over the air.
[More](docs/updates.md#add-device)

<img src="https://raw.githubusercontent.com/tuct/levoit-esphome-ha/main/images/add-device-1-model.png?v=0.13.0" width="720" alt="Which device: the air purifiers with a template, then the humidifiers (Classic 300S, OasisMist 450S, Superior 6000S), each with its photo, status, how easy it is to open and the ESPs it has a template for; below them the models with a guide but no template, among them the LV600S">

<img src="https://raw.githubusercontent.com/tuct/levoit-esphome-ha/main/images/add-device-2-esp.png?v=0.10.0" width="720" alt="Which ESP for the Levoit Core 300S, with Seeed XIAO ESP32-S3 picked: the guide's three steps as links (take it apart, add your own ESP32, put it back together) and the wiring diagram for the S3 on the board photo">

<img src="https://raw.githubusercontent.com/tuct/levoit-esphome-ha/main/images/add-device-7-compile.png?v=0.8.1" width="720" alt="Compile: Setup done with ESP-IDF 5.5.6, Compile running at 40 of 936 files with its bar, and the build output below">

<img src="https://raw.githubusercontent.com/tuct/levoit-esphome-ha/main/images/add-device-9-online.png?v=0.8.1" width="720" alt="levoit-core300s-c3-two is online: on the network and in Home Assistant with its config, updates over the air from here on; Open the device, Updates and config, Add another device">

### Firmware updates

Every ESPHome device built with the `levoit` or `philips` component is found
and linked to its config in the ESPHome Device Builder. When the device's
channel has a newer component version, an update shows up under *Settings →
Updates* with its release notes.
[More](docs/updates.md)

<img src="https://raw.githubusercontent.com/tuct/levoit-esphome-ha/main/images/panel-updates.png?v=0.8.1" width="720" alt="Updates and config: every device with its channel, installed and latest version, and Compile and Update">

*Install* compiles the config and uploads it over the air. You can follow
each step live: setup, compile with a file count, link, then the upload with
its percentage.

<img src="https://raw.githubusercontent.com/tuct/levoit-esphome-ha/main/images/build-log-running.png?v=0.8.1" width="720" alt="A running build's log: Setup done with ESP-IDF 5.5.6, Compile at 747 of 936 files on utils.c with its bar, Link and image and Result still to come, and the build output below">

> **Early version.** Part of the
> [firmware update plan](https://github.com/tuct/levoit/blob/main/docs/firmware-updates.md).

## Pages, cards and groups: Room Climate

The sidebar page with a card per device, the device pages with their history
and settings, the dashboard cards, the purifier groups and the humidifier
entities moved to [Room Climate](https://github.com/tuct/room-climate-ha), so
they can work for every brand. There the groups became **rooms**: a room's
purifiers, humidifiers and thermostat together, with its temperature,
humidity and air quality at a glance. Levoit ESPHome keeps *Add device* and
the firmware updates.

<img src="https://raw.githubusercontent.com/tuct/room-climate-ha/main/images/room-hero.png?v=0.3.2" width="720" alt="A room's page in Room Climate: temperature, humidity and air quality on top, then its thermostat, humidifier and purifiers as cards, and the history">

- **Update to 0.14 or later first, then install Room Climate**
  ([its installation](https://github.com/tuct/room-climate-ha#installation)).
  Room Climate won't start next to an older version, so that two
  integrations never run the same groups.
- **From 0.14, Levoit ESPHome hands over** while Room Climate is set up, and
  takes over again if Room Climate is deleted or disabled. Without Room
  Climate it works as before, with a repair issue pointing to it.
- **Your groups, entities and dashboards come along.** Room Climate reads
  your groups and makes them rooms. The group and humidifier entities, and the groups' devices,
  keep their entity ids, areas and names, so history and automations keep
  working. The `custom:levoit-*-card` cards keep working too.
- **Updates and *Add device* stay here.** Each unit's device keeps its
  firmware entities, and the sidebar page keeps *Updates & config*. A device
  with an update shows an *Update* chip in Room Climate, which opens it.
- **To go back,** delete Room Climate's entry: Levoit ESPHome sets the
  groups and humidifiers up again, as they were before the move. Changes
  made in Room Climate don't come back.

[Moving over](https://github.com/tuct/room-climate-ha#coming-from-levoit-esphome)

## Installation

[![Open your Home Assistant instance and open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tuct&repository=levoit-esphome-ha&category=integration)

1. **Add the repository.** It is not in the default Marketplace catalog yet.
   Use the button above, or go to **Settings → Marketplace → ⋮ → Custom
   repositories**, enter `https://github.com/tuct/levoit-esphome-ha` and pick
   type *Integration* (needs a one-time GitHub sign-in).
2. **Install** *Levoit ESPHome* and restart Home Assistant.
3. **Add the integration** under **Settings → Devices & services**, or here:

   [![Add the Levoit ESPHome integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=levoit_esphome)
4. **Optional:** turn on **Configure → Show in the sidebar** for the
   *Levoit ESPHome* page, with *Updates & config* and *Add device*.
5. **For the pages, cards and rooms:** install
   [Room Climate](https://github.com/tuct/room-climate-ha#installation),
   with this integration at 0.14 or later.

## Requirements

* Home Assistant 2026.11 or newer
* The **ESPHome Device Builder add-on**, found by Home Assistant's ESPHome
  integration (Home Assistant OS or Supervised). A standalone Device Builder is
  not supported yet
* For installing updates: each device's config in that Device Builder, for
  example a pasted builder file from
  [tuct/levoit](https://github.com/tuct/levoit/tree/main/devices)
* The `esp_version` text sensor in the device config (the builder files have
  it); it is how the integration reads the installed version
* Optional, for devices without a Device Builder config: the `model` text sensor
  (`type: model`, tuct/levoit after 1.7.0)
* The channel comes from the component's source in the config:

  ```yaml
  external_components:
    - source:
        type: git
        url: https://github.com/tuct/levoit
        ref: stable      # or main
      components: [levoit]
      refresh: always    # fetch on every build; the default (1d) can rebuild an old commit
  ```

## Supported models

The templates *Add device* offers per model (✓). **Other ESP** works for every
model, with your board and pins.

| Model | XIAO ESP32-C3 | XIAO ESP32-S3 | Original ESP: updates through this integration |
|---|---|---|---|
| Levoit Classic 300S (works on a XIAO C3, the S3 is untested; until the next component release, pick the `main` channel) | ✓ | ✓ | no template: its flashing pads are not traced yet |
| Levoit Core 200S | ✓ | ✓ | not tested yet |
| Levoit Core 300S | ✓ | ✓ | not tested yet |
| Levoit Core 400S | ✓ | ✓ | **works**: 1.3.1 → 1.7.2 ([walkthrough](docs/updates.md#original-esp-already-flashed-keep-it-updated)) |
| Levoit Core 600S | ✓ | ✓ | not tested yet |
| Levoit Eleva 300X | ✓ | ✓ | not tested yet (stock ESP32-C3) |
| Levoit Everest Air | ✓ | ✓ | not tested yet |
| Levoit LV600S (no template yet: flash it with [its guide](https://github.com/tuct/levoit/tree/main/devices/levoit-lv600s), then *Add device* → *Device already in Home Assistant*) | | | runs on the stock ESP32-SOLO-1C; an update through this integration is not tested yet |
| Levoit NeoClassic 650S (no template yet: flash it with [its guide](https://github.com/tuct/levoit/tree/main/devices/levoit-neoclassic-650s), then *Add device* → *Device already in Home Assistant*; until the next component release, use the `main` channel) | | | runs on the stock ESP32-C3; an update through this integration is not tested yet |
| Levoit OasisMist 450S | ✓ | ✓ | not tested yet (until the next component release, pick the `main` channel) |
| Levoit Superior 6000S | ✓ | ✓ | not tested yet |
| Levoit Vital 100S | ✓ | ✓ | not tested yet (stock ESP32-C3) |
| Levoit Vital 200S | ✓ | ✓ | not tested yet (stock ESP32-C3) |
| Levoit Vital Pet Pro (works on a XIAO C3, the S3 is untested) | ✓ | ✓ | runs on the stock ESP32-C3; an update through this integration is not tested yet |
| Philips 600 series (AC0650) | ESP32-C3 template | ✓ | not possible: secure boot |
| Philips 900 series (AC0950) | ✓ | ✓ | |

> **Running the `levoit` firmware on the original ESP of one of these?**
> Add it with *Add device* → *Device already in Home Assistant*, install an
> update, and [tell us how it went](https://github.com/tuct/levoit-esphome-ha/issues/new?title=Original%20ESP%3A%20%3Cmodel%3E):
> the model, and whether the update went through. Each report moves a model
> in this table from *not tested yet* to *works*.

## Documentation

| Page | What is in it |
|---|---|
| [Manage and update](docs/updates.md) | The Updates & config tab, extra or original ESP, *Add device*, encrypted OTA, and how an update reaches the purifier |
| [Entities per device](docs/entities.md) | The update, build and channel entities the integration adds for each device |
| [Development](docs/development.md) | Tests, and how the README screenshots are made |
| [Room Climate's docs](https://github.com/tuct/room-climate-ha#documentation) | The sidebar page, device pages, dashboard cards, rooms (the former purifier groups) and the humidifier entity |

The firmware, the device configs and the wiring guides live in
**[tuct/levoit](https://github.com/tuct/levoit)**.
