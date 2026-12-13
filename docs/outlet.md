# Outlet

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

<details open>
<summary><b>Outlet</b> (this page)</summary>

- [What the Home app shows](#what-the-home-app-shows)
- [What you can build it from](#what-you-can-build-it-from)
- [Accessory settings](#accessory-settings)
  - [Editing grouped Outlets](#editing-grouped-outlets)
  - [Outlet names](#outlet-names)
- [How the controls work](#how-the-controls-work)
- [Limits](#limits)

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

## What the Home app shows

An Outlet gives you a power socket in the Home app. On its own, it has a socket icon and one on/off control when you open the tile. In a device with several accessories, each Outlet has a control. The Home app writes their names underneath when there are at least two Outlets. A single Outlet beside a Light or Thermostat has no name underneath.

When an Outlet is primary, the controls are small round power buttons. With another primary, they are tall flip switches about the size of a slider. [“The primary accessory”](several_accessories.md#the-primary-accessory) explains the power strip icon and the count the Home app puts on a shared tile.

In the Home app's accessory settings, **Display As** lets you show an Outlet as a Fan or Light. It cannot show an Outlet as a Switch. Kitbash never sees this setting.

## What you can build it from

A `switch` such as `switch.desk_lamp` or one plug of a smart power strip gives you an Outlet that stays on or off. An `input_boolean` such as `input_boolean.night_fan` works the same way for testing or a virtual switch. A `button`, `input_button`, `scene` or `script` gives you an Outlet that acts as a push button.

In **Choose device**, you see Home Assistant devices that have at least one switch with the `outlet` device class. Kitbash searches the chosen device and its children, including the individual plugs on a strip. It selects every outlet-class `switch` except disabled switches and entities this device already uses. It sorts them by name, so one choice can bring in all four Outlets of a four-socket strip.

Use **On/Off entity** to start with just one entity of any of the six eligible kinds. A plug with no device class is eligible here. Each entity can be used once in a device. A `number`, `select`, `light` or power sensor cannot supply an Outlet.

## Accessory settings

On page 2, "Accessory settings", the picture shows either one opened Outlet or the round buttons of a power strip. Below it, each outlet Kitbash found has a switch labelled with its entity's name. The initial selections start on. Turn off any you want to leave out. The page has room for up to 16 of these switches.

Use "More outlets" to choose any number of additional eligible entities. The picker leaves out entities already on the page or used elsewhere in this device. The closed Remove box contains "Remove this accessory". Turn it on and press Next to remove the accessory.

Press Next when you have picked or switched on at least one outlet. For a new Outlet, an empty selection gives "Turn on or pick at least one outlet." If your selection would exceed 16 accessories, "More outlets" shows "A device can contain at most 16 configured accessories."

Page 3, "Accessory values", opens only if an Outlet needs a name. You see "Home app sorts outlets by name." followed by one Name box per Outlet, in alphabetical order and labelled with the entity name. The Remove box is also available here. Press Next to return to the summary. It reports "Outlet added." or a count such as "3 Outlets added." The first accessory of a new device gets no such message.

An Outlet that you reopen before the device is first saved still has its Name box. A saved Outlet that you reopen in Configure has no Name box, so Next on page 2 takes you back to the summary if there is nothing to name. Rename a saved Outlet in the Home app.

### Editing grouped Outlets

Two or more Outlets share a summary row such as "Outlet × 3". Open it to edit the whole group. Page 2 also offers unused outlet-class switches from the same Home Assistant devices, initially switched off. This also happens when you reopen a single Outlet.

Switch off an Outlet to remove it, turn one on to add it or choose additional entities in "More outlets". Outlets you keep stay in place with their names. New ones go at the end. Removing the primary Outlet makes the next accessory in device order primary. If you switch everything off and choose nothing else, Next removes the whole row and reports, for example, "3 Outlets removed."

### Outlet names

When you add several Outlets together, each Name box starts with its entity's name. For just one, Kitbash uses the name you entered on page 1, then the name of the Home Assistant device you picked, then the entity name, in that order of preference. You can change the name. Kitbash cuts names longer than 64 characters to 64 and uses the entity name if you clear the box. [“Review and save your device”](user_guide.md#review-and-save-your-device) explains how Kitbash handles duplicate names.

The Home app sorts controls by the name it displays after the Thermostat dial and primary control. For a specific order, you can start names with 1, 2 and 3. When a strip starts a new device, the Outlet whose name sorts first becomes primary. [“Order and rows in the opened view”](several_accessories.md#order-and-rows-in-the-opened-view) explains how renaming an accessory changes its position.

About 20 to 80 seconds after the first pairing, the Home app assigns names such as "Outlet" and "Outlet 2". Kitbash restores the names you chose once. If you add an Outlet to an already paired device and your first rename is exactly "Outlet" or "Outlet" followed by a number, Kitbash takes it for one of those defaults and restores its name. Rename it again to keep your choice.

Kitbash remembers a name you choose in the Home app across Home Assistant restarts. It also copies it into the accessory's device settings, so Configure keeps it. If the name is empty, exceeds 64 characters or duplicates another accessory name in the device, Kitbash still remembers it but leaves the name in the settings as it was.

## How the controls work

When you tap an Outlet backed by a switch or helper, Kitbash immediately tells Home Assistant to turn the entity on or off. The Outlet follows any state changes, even if its entity turns itself off just after you tap it. An unavailable entity shows "No Response" until it comes back. For a button, scene or script, see [“Buttons, scenes and scripts”](switch.md#buttons-scenes-and-scripts) in “Switch”.

## Limits

A device can hold up to 16 Outlets if it has no other accessories. Kitbash always reports each Outlet as in use, which in the Home app means something is plugged in. It does not measure power or show consumption.

The Home app builds the main tile when you add the device. It chooses the icon, control shapes and text such as "All On" or "2 On". You cannot change the icon in the Home app or choose these features in Kitbash.

<!-- nav -->

---

Next: [Switch](switch.md) · [Back to Device types](device_types.md)
<!-- /nav -->
