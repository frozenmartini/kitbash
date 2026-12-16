<!--
Copyright © 2026 frozenmartini.
This README is not licensed under the GPL-3.0.
See NOTICE.md for permitted uses.
-->
<center><div align="center">
  <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/custom_components/kitbash/brand/icon@2x.png" width="96" alt="Kitbash icon: a jigsaw piece">

# Kitbash

**Mix and match Home Assistant entities into one HomeKit device.**

[![Install](https://img.shields.io/github/downloads/frozenmartini/kitbash/latest/total?label=Install&color=18BCF2&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHBhdGggZmlsbD0iI2ZmZiIgZD0iTTEwIDNoNHY3aDRsLTYgNy02LTdoNHpNNCAxOWgxNnYySDR6Ii8%2BPC9zdmc%2B)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=frozenmartini&repository=kitbash&category=integration)
[![Home Assistant 2026.9 or later](https://img.shields.io/badge/HA-2026.9%2B-18BCF2?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![License: GPL-3.0-only](https://img.shields.io/badge/License-GPL--3.0--only-blue)](https://github.com/frozenmartini/kitbash/blob/main/LICENSE)

</div></center>

<br>

## <a href="https://github.com/frozenmartini/kitbash#heres-what-you-can-kitbash"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>Here's what you can kitbash

<center><div align="center">

  <picture>
    <source media="(min-width:626px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-wide-dark.svg">
    <source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-wide-light.svg">
    <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-dark.svg">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/cards-light.svg" alt="Three devices in the Home app, animated as a stack of cards: a ceiling fan with its light, a thermostat with a switch and a fan, and a power strip with a button per outlet">
  </picture>
</div></center>

Kitbash brings related Home Assistant entities together on one tile in the Home app. A single setup code pairs the whole device, including all its accessories.

Give each outlet on a power strip its own button. Tap one to turn off the desk lamp while the speaker stays on.

Choose from five accessory types and combine up to 16 in one device.

**Coming soon:** lock, shower valve and faucet.

<br>

---

<br>

## <a href="https://github.com/frozenmartini/kitbash#kitbash-vs-homekit-bridge"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>Kitbash vs HomeKit Bridge

<center><div align="center">

  <picture>
    <source media="(min-width:626px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-bedjet-wide-dark.svg">
    <source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-bedjet-wide-light.svg">
    <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-bedjet-dark.svg">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-bedjet-light.svg" alt="A BedJet's modes, animated: Heat is picked in Home Assistant and both Home app pages show Heat; Dry is picked and Kitbash shows Auto, while the HomeKit Bridge stays on Heat with no mode for Dry; Fan only is picked and both show Cool">
  </picture>
</div></center>

The HomeKit Bridge leaves out Dry on this BedJet. With Kitbash, assign Dry to Auto and all four modes work in the Home app. Both integrations can run side by side.

<br>

<center><div align="center">

  <picture>
    <source media="(min-width:626px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-fan-wide-dark.svg">
    <source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-fan-wide-light.svg">
    <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-fan-dark.svg">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/vs-fan-light.svg" alt="A fan in the Home app, animated: with Kitbash one tap on the Direction button turns Oscillate on; with the HomeKit Bridge it takes two taps, the gear and then the Oscillate switch on the settings page">
  </picture>
</div></center>

Set this fan's Direction button to control oscillation, and one tap on the tile starts it swinging. With the bridge, tap the gear first, then Oscillate.

<br>

<center><div align="center">

  <picture>
    <source media="(min-width:626px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/heater-wide-dark.svg">
    <source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/heater-wide-light.svg">
    <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/heater-dark.svg">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/heater-light.svg" alt="A heater, animated: Kitbash's Home app page on the left, the heater's own app on the right. Eco mode in the app is Heat to 75 in Home; Power mode is Auto, and each power level, 1 to 3, moves the level knob in Home">
  </picture>
</div></center>

If your heater or fan has both a manual heat or speed level and an auto mode, you can turn the unused Auto button in HomeKit into a knob.

<br>

---

<br>

## <a href="https://github.com/frozenmartini/kitbash#how-to-kitbash-a-device"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>How to kitbash a device

<center><div align="center">

  <picture>
    <source media="(min-width:626px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/dialog-wide-dark.svg">
    <source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/dialog-wide-light.svg">
    <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/dialog-dark.svg">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/dialog-light.svg" alt="The setup dialog, animated: the Device type list opens with Fan, Light, Thermostat, Outlet and Switch, and Fan is picked; the device Ceiling Fan is picked; the settings page shows the fan as the Home app will draw it and rings Manual and Auto, Oscillate and Direction; the summary shows the fan; its light is added and gets its own settings page; the summary ends as one ceiling fan with a fan slider and a light slider">
  </picture>
</div></center>

Here's how to add a device in Home Assistant 2026.11.

1. In **Settings**, open **Devices & services**, select **Add integration** and choose **Kitbash**.
2. Pick a type and a device, then review **Accessory settings**.
3. On **Your device**, add any other accessories and select **Save**.

<br>

---

<br>

## <a href="https://github.com/frozenmartini/kitbash#pair-it-with-the-home-app"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>Pair it with the Home app

<center><div align="center">

  <picture>
    <source media="(min-width:626px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/pairing-wide-dark.svg">
    <source media="(min-width:626px)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/pairing-wide-light.svg">
    <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/pairing-dark.svg">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/pairing-light.svg" alt="Pairing, animated: the pairing notification in Home Assistant with its QR code; a screenshot of it, where the phone offers Open in Home; the Home app's Fan card with Set Up; the Uncertified Accessory alert with Add Anyway; Setup Complete">
  </picture>
</div></center>

Open the pairing notification under the bell in Home Assistant. Scan the QR code from another screen, or take a screenshot on your iPhone and tap **Open in Home** to start pairing.

<br>

---

<br>

## <a href="https://github.com/frozenmartini/kitbash#works-with-alexa"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>Works with Alexa

<center><div align="center">

  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/alexa-fan-dark.png">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/alexa-fan-light.png" width="440" alt="The same Vornado fan in the Alexa app and in the Home app, joined through Works with Alexa">
  </picture>
</div></center>

Works with Alexa brings Alexa devices into Home Assistant. Use their supported entities to build a device for the Home app.

- [Works with Alexa on GitHub](https://github.com/frozenmartini/works-with-alexa)
- [Works with Alexa on the Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=frozenmartini&repository=works-with-alexa&category=integration)

<br>

---

<br>

## <a href="https://github.com/frozenmartini/kitbash#install"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>Install

On Home Assistant 2026.11 or later, you can install Kitbash from the built-in Marketplace.

<center><div align="center">

[![Open this repository in the Marketplace on your Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=frozenmartini&repository=kitbash&category=integration)

</div></center>

1. Select the button above if you have My Home Assistant set up in your browser. You can also open **Settings**, choose **Marketplace** and search for **Kitbash**.
2. Select **Install**.
3. Restart Home Assistant.

<details><summary><ins>Other ways to install</ins></summary>

- **HACS**, before Home Assistant 2026.11: open HACS, search for **Kitbash**, download it and restart Home Assistant.
- **By hand:** copy `custom_components/kitbash/` into the `custom_components/` folder of your Home Assistant configuration and restart Home Assistant.

See [Install in the user guide](https://github.com/frozenmartini/kitbash/blob/main/docs/user_guide.md#install).

</details>

<br>

---

<br>

## <a href="https://github.com/frozenmartini/kitbash#full-guide"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>Full guide

Everything else is in the [full user guide](https://github.com/frozenmartini/kitbash/blob/main/docs/user_guide.md), in the [`docs/`](https://github.com/frozenmartini/kitbash/tree/main/docs) folder of this repository.

<br>

---

<br>

## <a href="https://github.com/frozenmartini/kitbash#license-and-trademarks"><picture><source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-dark.svg"><img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/link-light.svg" alt=""></picture></a>License and trademarks

Kitbash's source code is licensed separately from its documentation and branding.

- The source code is licensed under the GNU General Public License, version 3 only
  (GPL-3.0-only).
- This README and everything in
  [`brand/`](https://github.com/frozenmartini/kitbash/tree/main/custom_components/kitbash/brand) and
  [`protected-assets/`](https://github.com/frozenmartini/kitbash/tree/main/protected-assets) are not
  licensed under the GPL-3.0. The original project materials among them are Copyright © 2026
  frozenmartini. They may be displayed and copied as needed for normal use, installation,
  development and contribution to this project, but may not be reused as the documentation or
  branding of a derivative or independently distributed project without permission. See
  [NOTICE.md](NOTICE.md) for details.
- Apple and HomeKit are trademarks of Apple Inc. Kitbash is not affiliated with, authorised by,
  or endorsed by Apple Inc.
