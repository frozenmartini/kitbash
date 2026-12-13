# A device of several accessories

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

<details>
<summary><b>Device types</b></summary>

- [Go to Device types](device_types.md)
- [Lights and fans](device_types.md#lights-and-fans)
  - [Light](device_types.md#light)
  - [Fan](device_types.md#fan)
- [Climate](device_types.md#climate)
  - [Thermostat](device_types.md#thermostat)
- [Power](device_types.md#power)
  - [Outlet](device_types.md#outlet)
  - [Switch](device_types.md#switch)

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

<details open>
<summary><b>A device of several accessories</b> (this page)</summary>

- [The primary accessory](#the-primary-accessory)
- [Order and rows in the opened view](#order-and-rows-in-the-opened-view)
- [Outlet and Switch controls](#outlet-and-switch-controls)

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

You can combine different accessory types in one device. A ceiling fan might have a Fan and a Light. A bedside device might have a Thermostat, a Fan and two Outlets. On the summary page, choose "＋ Add another accessory" or use a suggestion. [“Review and save your device”](user_guide.md#review-and-save-your-device) explains the choices and the 16-accessory limit.

## The primary accessory

The first accessory in device order is primary. This is the one you added first unless your first choice added several Outlets or Switches at once. In that case, the one whose name sorts first is primary.

You cannot mark an accessory as primary or reorder the summary. New accessories go at the end. If you remove the primary accessory, the next becomes primary. To move an accessory to the front, remove the ones above it and add them again after it.

The primary accessory determines the main tile's icon. An Outlet gives it a socket, a Switch a rocker, a Light a bulb and a Fan a fan. A primary Thermostat puts the current temperature in the icon's place. You cannot choose another icon in the Home app.

Two combinations have their own icons. A primary Fan with a Light gives you a ceiling fan icon. Whether that icon appears with another primary has not been checked. A primary Outlet with at least three Outlets in the device gives you a power strip icon. With another primary, the tile keeps that primary's own icon. [“When a Switch is shown as an Outlet”](switch.md#when-a-switch-is-shown-as-an-outlet) explains which Switches count as Outlets.

The Home app usually puts a count on the tile, such as "All On", "All Off", "2 On" or "2 On • 1 Off". With exactly two accessories, it can show a percentage such as "90% Brightness" if the primary is off and the second is a Light or Fan with a level. This exception does not apply to a primary Thermostat.

In the opened view, the line under the name usually shows a count such as "All On" or "3 On • 1 Off". With two accessories it can show the primary's state, such as "Off". With a primary Thermostat and a Fan, it can read "Current 76° · Speed 8%".

## Order and rows in the opened view

Open the tile to see the name and status line fixed at the top and the settings gear at the bottom right. The controls scroll between them.

1. If the device has a Thermostat, its dial and mode menu come first, whichever accessory is primary.
2. The primary control comes first among the remaining controls, whatever its name.
3. The Home app sorts the other controls alphabetically by the names it displays. This is the Home app's own rule, not the order of the summary page. Renaming one moves it immediately. For example, if neither is primary, a Fan named "Window fan" follows an Outlet named "Lamp" even if you added the Fan first.

Controls normally sit two to a row. A third slider wraps to the next row, and a single control on the last row is centred. For example, seven Outlets give you three rows of two and one centred Outlet. A Fan's Direction button sits under its slider and makes that row taller.

One exception has been measured. If there are exactly three controls and all three are round power buttons, the Home app draws one per row. The Thermostat dial does not count toward the three. Three flip switches still sit two to a row.

## Outlet and Switch controls

With an Outlet as primary, every Outlet and Switch is a small round power button. When a button shares a row with a slider, it sits beside the slider at the top of the row. With a Thermostat, Fan or Light as primary, Outlets and Switches are tall flip switches. A Switch beside one of those accessories appears as a Switch, including when an Outlet is primary and gives it a round button.

The Home app puts names under Outlets if there are at least two, and under controls shown as Switches if there are at least two of those. A lone Outlet or a lone Switch beside other accessories has no name beneath it. In a device containing only Switches and Outlets, with at least two in total, the Home app shows them all as Outlets.

<!-- nav -->

---

Next: [Troubleshooting](troubleshooting.md) · [Back to the start of the guide](user_guide.md)
<!-- /nav -->
