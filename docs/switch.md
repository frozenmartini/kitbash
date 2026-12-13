# Switch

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

<details open>
<summary><b>Switch</b> (this page)</summary>

- [What the Home app shows](#what-the-home-app-shows)
- [What you can build it from](#what-you-can-build-it-from)
- [Accessory settings](#accessory-settings)
  - [Presets](#presets)
- [How the controls work](#how-the-controls-work)
  - [Buttons, scenes and scripts](#buttons-scenes-and-scripts)
  - [Operating preset Switches](#operating-preset-switches)
  - [When a Switch is shown as an Outlet](#when-a-switch-is-shown-as-an-outlet)
- [Limits](#limits)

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

## What the Home app shows

A Switch gives you an on/off control. On its own, it has a rocker icon and one control when you open the tile. It can operate a switch, act as a push button or select a preset from a dropdown, climate or fan.

A Switch shown as a Switch alongside other accessories is a tall flip switch about the size of a slider. With an Outlet as primary, it becomes a small round button. Two or more controls shown as Switches have their names underneath. A single Switch next to a Light or Thermostat has no name under it.

In its accessory settings, **Display As** lets you show a Switch as a Fan or Light. It has no Outlet choice. Kitbash itself shows a Switch as an Outlet in certain combinations, as described in [“When a Switch is shown as an Outlet”](#when-a-switch-is-shown-as-an-outlet).

## What you can build it from

**Choose device** lists every Home Assistant device with a `switch`. Kitbash takes all switches that are enabled and have no entity category, including switches with the `outlet` device class. It leaves out configuration and diagnostic switches. If there are no usable switches, the form says "No switch found in these entities."

**On/Off entity** accepts a `switch`, `input_boolean`, `button`, `input_button`, `scene` or `script`. To add a button, scene or script, use this picker, "More switches" on page 2 or **＋ Add switch from device** on the summary. Choosing a Home Assistant device on page 1 brings in only switches.

To build a Switch for one option of a `select`, `input_select`, `climate` or `fan`, use **＋ Add switch from device**. The source pickers for Switch and Outlet on page 1 never offer those entities.

## Accessory settings

The three pages work as described in [“Accessory settings”](outlet.md#accessory-settings) under “Outlet”. On page 1, choose Switch under "Device type". On page 2, each switch found has an on/off switch labelled with the entity name. Below them are "More switches" and the Remove box. If you select nothing for a new Switch, the page says "Turn on or pick at least one switch."

Page 3, "Accessory values", starts with "Home app sorts switches by name." and has a Name box for each new Switch. Two or more Switches share one summary row, such as "Switch × 2", that opens page 2 for the group.

The same naming, sorting and renaming rules apply as in [“Outlet names”](outlet.md#outlet-names). At pairing, the Home app assigns "Switch" and "Switch 2" to controls shown as Switches, or "Outlet" and "Outlet 2" to those shown as Outlets. Kitbash restores your chosen names once. A name stored in the device settings stays with the Switch even if its appearance changes between Switch and Outlet.

### Presets

A preset Switch selects one named setting from a *source*, which here means the dropdown, climate or fan that supplies the options. A dropdown might offer "Breeze" and "Storm", a climate might offer "Eco", "Boost" or "Away", and a fan might offer "Normal", "Natural" and "Sleep".

Open **＋ Add switch from device** on the summary. One page lists the climate sources first, then fans, then dropdowns, followed by plain switches. It shows up to 16 sources and 16 plain switches at a time. Anything beyond those limits appears the next time you open the row.

A dropdown must have at least two options and be unused by other accessories. For example, a Thermostat's mode dropdown cannot also supply preset Switches. A climate with presets or a fan with preset modes can supply Switches even when an accessory already uses that entity. The Thermostat never sends a preset, and the Fan's presets can have their own Switches.

1. Find the source's dropdown by its name and the line **Add a switch for each of these presets**. It lists the remaining options under their Home Assistant names. A climate's "none" means no active preset and cannot become a Switch. Pick the options you want. Each selection appears as a chip and becomes a separate Switch. Each plain switch listed below has its own on/off switch. Turn on the ones you want to add as individual Switches. Nothing is selected at first, and this page has no "More switches" picker.
2. Choose what turning a preset Switch off should do. A dropdown with exactly two options automatically selects the other option. For a dropdown with three or more, or for any fan or climate, **When a switch turns off, change to** appears even before you pick a preset. It lists all the source's options by their Home Assistant names, including a climate's "none". It starts empty unless this device already has Switches for the source, in which case it shows their choice.
3. Once you select a preset that needs an off choice, fill in that field or you see "Pick what it changes to when a switch turns off." The choice applies to all Switches for that source, including existing ones. If you pick nothing and enable no plain switch, the top of the page says "Turn on or pick at least one switch." If your picks would exceed the device limit, you see "A device can contain at most 16 configured accessories."
4. On the next page, enter a name for each new Switch under "Home app sorts switches by name." Each preset starts with the option name as Home Assistant shows it, adjusted for use in HomeKit. You can edit it like any Switch name.

When a fan supports setting a speed, its **When a switch turns off, change to** list also offers **Back to regular speed (if no preset is required)**. It turns the fan on at the last speed Kitbash saw while no preset was active. If Kitbash has not seen such a speed since Home Assistant started, it uses the lowest speed, one speed step. If the fan reports no step and has no remembered speed, Kitbash sends nothing.

When a climate does not list "none", its **When a switch turns off, change to** list can also offer **Back to regular mode (if no preset is required)**. Kitbash must have seen it without a preset, either when the page opens or in Home Assistant's recorder history. A reading taken while unavailable does not count. Once a Switch uses this choice, it stays in the list.

This choice resends the current mode, which clears the preset on some devices, including the BedJet. An ecobee always has a preset and never offers this choice. Its presets are holds that outlast Off and mode changes, and none of the choices resumes its schedule.

To edit presets later, open the Switch row on the summary. Its page lists each source with its preset picker and off choice, followed by the row's plain switches, other available plain switches initially off, and "More switches". Here each source lists every eligible option. Existing Switches appear as chips. Remove a chip to take out that Switch, or select another option to add one. If you remove everything and select nothing else, Next removes the row.

If a source loses either a Switch's option or its chosen off option, Configure marks the Switch on the summary with a line saying its option is gone. You can open the rest of the device as usual, but you must remove that Switch before saving.

## How the controls work

A Switch backed by a `switch` or `input_boolean` follows the same rules as an Outlet. A tap turns the source on or off and a change in Home Assistant updates the control. An unavailable source shows "No Response".

### Buttons, scenes and scripts

A `button`, `input_button`, `scene` or `script` has an action to run and no lasting on/off setting of its own. An Outlet or Switch built from one rests at Off. Kitbash draws it Off in settings and on the summary. On the first page its tile is drawn On, as for any Switch or Outlet.

Tap on to press the button, activate the scene or run the script. The control shows On, then returns to Off after 5 seconds without sending anything to Home Assistant. Home Assistant's HomeKit Bridge handles these actions the same way but resets after 10 seconds. Tapping off while the control shows On sends nothing to Home Assistant, and the control simply shows Off.

Every tap on runs the action again and starts its own 5 seconds. An earlier timer keeps running, so the control can turn off less than 5 seconds after the most recent tap. The button's last-pressed time and a script's running state do not change the control. An unavailable source shows "No Response". A button that has never been pressed counts as available.

A script runs under its key in `scripts.yaml`. If you renamed its entity in Home Assistant without changing the key, the tap fails and Kitbash writes the failure to Home Assistant's log. Home Assistant's HomeKit Bridge has the same limit.

Changing from a switch to a button or back in Configure keeps the pairing. As with any change of an accessory's entity, the Home app sees a new control. Set up the scenes that used it again.

### Operating preset Switches

Only the Switch for the source's active option shows On. When you turn on a Switch, it selects its option. Once Home Assistant reports the change, Kitbash shows the other Switches for that source as Off.

While a fan or climate is off, its preset Switches all show Off. This is only what they show: Kitbash sends nothing to the device when it turns off, and the device keeps its preset. A tap on a Switch is still sent, as the next paragraph describes.

An unavailable source gives "No Response". The setup and summary pictures draw preset Switches Off. Preset Switches have not yet been checked in the Home app on a phone.

Tapping on while a fan is off turns it on in the chosen preset with a single command. A climate that is off receives just the preset, with no mode selection. A BedJet then turns itself on. An ecobee stays off with its preset set ahead, and its Switch shows Off until the climate runs.

Tapping an active Switch off selects your choice in **When a switch turns off, change to**. Tapping off a Switch that already shows Off, or whose off choice is its own option, sends nothing. The control returns to what the source reports. If the source reports "unknown", Kitbash sends nothing and the Switch shows On again.

Kitbash sends Back to regular mode only while the climate reports a mode in its list. After either Back to regular choice, the Switch shows Off until the source reports again. If the device kept its preset, the Switch shows On again.

A Fan's Manual and Auto buttons and its preset Switches can both change the fan's preset. Each follows what the fan actually reports.

### When a Switch is shown as an Outlet

Kitbash shows every Switch to the Home app as an Outlet when the device has at least two accessories and all are Switches or Outlets. A lone Switch, or any Switch in a device with a Thermostat, Fan or Light, appears as a Switch. The rule includes preset Switches. Kitbash's own forms always list them as Switches.

When the Home app presents a Switch as an Outlet, its control is a round power button with its name underneath. If it is primary, its tile uses a socket icon, or a power strip icon when at least three controls appear as Outlets. A primary Switch that keeps its Switch appearance uses the rocker icon.

Adding a second Switch or an Outlet to a lone Switch changes it to an Outlet. Removing all but one changes a remaining Switch back. Adding a Thermostat, Fan or Light to a group of Switches changes each to a Switch. Removing the last of those other types turns them back into Outlets if there are still at least two accessories.

The Home app follows the change at once, without a "No Response" or a new pairing. The room and stored name survive. The control loses its **scenes** and **Display As** setting, even if it changes back later. Decide what the device will hold before setting up scenes or Display As if you want to keep them.

Configure warns you before saving a change that affects an existing Switch. For example, the summary might say "Switch × 2 · Hallway plugs: changes to Outlet in the Home app after Save. Scenes that use them must be set again." It names the row and uses "it" in place of "them" for a single accessory. The warning does not appear during initial setup or for an accessory added in the current Configure session.

## Limits

The Outlet rules apply to Switches too: the 16-accessory limit, the sources listed under [“What you can build it from”](outlet.md#what-you-can-build-it-from) in the Outlet section, and Display As showing only a Fan or a Light. [“Presets”](#presets) describes the additional sources for a Switch. You cannot choose whether Kitbash presents it as a Switch or Outlet, or change the shape the Home app gives it beside other accessories.

<!-- nav -->

---

Next: [A device of several accessories](several_accessories.md) · [Back to Device types](device_types.md)
<!-- /nav -->
