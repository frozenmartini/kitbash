# Device types

<!-- toc -->
**User guide**

<details>
<summary><b>Getting started</b></summary>

- [Go to Getting started](user_guide.md)
- [How Kitbash works](user_guide.md#how-kitbash-works)
- [Requirements](user_guide.md#requirements)
- [Install](user_guide.md#install)
- [Add a device](user_guide.md#add-a-device)
  - [Choose a name, type and source](user_guide.md#choose-a-name-type-and-source)
  - [Set up the accessory](user_guide.md#set-up-the-accessory)
  - [Review and save your device](user_guide.md#review-and-save-your-device)
- [Pair it with the Home app](user_guide.md#pair-it-with-the-home-app)
  - [Recover a dismissed notification](user_guide.md#recover-a-dismissed-notification)
- [Change a device](user_guide.md#change-a-device)
  - [Changes that affect the Home app](user_guide.md#changes-that-affect-the-home-app)
  - [Missing entities and older devices](user_guide.md#missing-entities-and-older-devices)
- [Remove a device](user_guide.md#remove-a-device)
- [License and trademarks](user_guide.md#license-and-trademarks)

</details>

<details open>
<summary><b>Device types</b> (this page)</summary>

- [Lights and fans](#lights-and-fans)
  - [Light](#light)
  - [Fan](#fan)
- [Climate](#climate)
  - [Thermostat](#thermostat)
- [Power](#power)
  - [Outlet](#outlet)
  - [Switch](#switch)

</details>

<details>
<summary><b>Light</b></summary>

- [Go to Light](light.md)
- [What the Home app shows](light.md#what-the-home-app-shows)
- [What you can build it from](light.md#what-you-can-build-it-from)
- [Accessory settings](light.md#accessory-settings)
- [How the controls work](light.md#how-the-controls-work)
  - [A light entity](light.md#a-light-entity)
  - [A power switch and separate numbers](light.md#a-power-switch-and-separate-numbers)
- [Limits](light.md#limits)

</details>

<details>
<summary><b>Fan</b></summary>

- [Go to Fan](fan.md)
- [What the Home app shows](fan.md#what-the-home-app-shows)
- [What you can build it from](fan.md#what-you-can-build-it-from)
- [Accessory settings](fan.md#accessory-settings)
  - [Speed](fan.md#speed)
  - [Oscillate, Direction and Manual / Auto](fan.md#oscillate-direction-and-manual--auto)
  - [Review the Fan](fan.md#review-the-fan)
- [How the controls work](fan.md#how-the-controls-work)
  - [Changes from the Home app](fan.md#changes-from-the-home-app)
  - [Changes from Home Assistant](fan.md#changes-from-home-assistant)
- [Limits](fan.md#limits)

</details>

<details>
<summary><b>Thermostat</b></summary>

- [Go to Thermostat](thermostat.md)
- [What the Home app shows](thermostat.md#what-the-home-app-shows)
- [What you can build it from](thermostat.md#what-you-can-build-it-from)
- [Accessory settings](thermostat.md#accessory-settings)
  - [Choosing what each mode sends](thermostat.md#choosing-what-each-mode-sends)
  - [Level, temperature and humidity fields](thermostat.md#level-temperature-and-humidity-fields)
- [How the controls work](thermostat.md#how-the-controls-work)
  - [What Auto does on the dial](thermostat.md#what-auto-does-on-the-dial)
  - [The dial's temperature range](thermostat.md#the-dials-temperature-range)
  - [The Level knob](thermostat.md#the-level-knob)
  - [Thermostat commands](thermostat.md#thermostat-commands)
  - [Heating, cooling and idle](thermostat.md#heating-cooling-and-idle)
- [Limits](thermostat.md#limits)

</details>

<details>
<summary><b>Outlet</b></summary>

- [Go to Outlet](outlet.md)
- [What the Home app shows](outlet.md#what-the-home-app-shows)
- [What you can build it from](outlet.md#what-you-can-build-it-from)
- [Accessory settings](outlet.md#accessory-settings)
  - [Editing grouped Outlets](outlet.md#editing-grouped-outlets)
  - [Outlet names](outlet.md#outlet-names)
- [How the controls work](outlet.md#how-the-controls-work)
- [Limits](outlet.md#limits)

</details>

<details>
<summary><b>Switch</b></summary>

- [Go to Switch](switch.md)
- [What the Home app shows](switch.md#what-the-home-app-shows)
- [What you can build it from](switch.md#what-you-can-build-it-from)
- [Accessory settings](switch.md#accessory-settings)
  - [Presets](switch.md#presets)
- [How the controls work](switch.md#how-the-controls-work)
  - [Buttons, scenes and scripts](switch.md#buttons-scenes-and-scripts)
  - [Operating preset Switches](switch.md#operating-preset-switches)
  - [When a Switch is shown as an Outlet](switch.md#when-a-switch-is-shown-as-an-outlet)
- [Limits](switch.md#limits)

</details>

<details>
<summary><b>A device of several accessories</b></summary>

- [Go to A device of several accessories](several_accessories.md)
- [The primary accessory](several_accessories.md#the-primary-accessory)
- [Order and rows in the opened view](several_accessories.md#order-and-rows-in-the-opened-view)
- [Outlet and Switch controls](several_accessories.md#outlet-and-switch-controls)

</details>

<details>
<summary><b>Troubleshooting</b></summary>

- [Go to Troubleshooting](troubleshooting.md)
- [When a source is unavailable](troubleshooting.md#when-a-source-is-unavailable)
- [Common problems](troubleshooting.md#common-problems)
- [What Kitbash adds to Home Assistant](troubleshooting.md#what-kitbash-adds-to-home-assistant)
- [Report Log](troubleshooting.md#report-log)
- [Dev mode](troubleshooting.md#dev-mode)

</details>
<!-- /toc -->

Choose the type that matches the control you want in the Home app. The types are grouped by what they control. Each type has its own page describing the accessory, its sources and settings, how its controls behave and its limits.

## Lights and fans

### Light

One lamp. A lamp that only turns on and off is a tall switch; a dimmable lamp adds brightness in percent, and a lamp with color adds a color or a warm-to-cool white. Build it from a `light` entity, or from a `switch` or `input_boolean` for power plus up to four `number` or `input_number` entities for brightness, hue, saturation and color temperature.

[More about the Light →](light.md)

### Fan

A power control, a speed slider in percent and a round Direction button; Oscillate and Manual / Auto sit behind the gear. You see only the controls your fan provides. One `fan` entity can supply all five parts, or you can combine a `switch`, `select`, `number` or helper for each.

[More about the Fan →](fan.md)

## Climate

### Thermostat

A round dial with a target temperature and a mode button (Off, Cool, Heat, Auto). The tile shows the current temperature, orange while heating and blue while cooling. Build it from a `climate` entity, or from a power switch or mode select with a target number and an optional temperature sensor.

[More about the Thermostat →](thermostat.md)

## Power

### Outlet

A power socket with an on/off control. Build it from a `switch` or `input_boolean`; a `button`, `input_button`, `scene` or `script` gives an Outlet that acts as a push button. Choosing a smart power strip brings in all its outlet plugs at once.

[More about the Outlet →](outlet.md)

### Switch

An on/off control with a rocker icon. It can operate a `switch` or `input_boolean`, act as a push button for a `button`, `input_button`, `scene` or `script`, or select one preset of a `select`, `input_select`, `climate` or `fan`.

[More about the Switch →](switch.md)

To put several of these in one device, see [A device of several accessories](several_accessories.md).

<!-- nav -->

---

Next: [Light](light.md) · [Back to the start of the guide](user_guide.md)
<!-- /nav -->
