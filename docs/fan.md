# Fan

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

<details open>
<summary><b>Fan</b> (this page)</summary>

- [What the Home app shows](#what-the-home-app-shows)
- [What you can build it from](#what-you-can-build-it-from)
- [Accessory settings](#accessory-settings)
  - [Speed](#speed)
  - [Oscillate, Direction and Manual / Auto](#oscillate-direction-and-manual--auto)
  - [Review the Fan](#review-the-fan)
- [How the controls work](#how-the-controls-work)
  - [Changes from the Home app](#changes-from-the-home-app)
  - [Changes from Home Assistant](#changes-from-home-assistant)
- [Limits](#limits)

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

## What the Home app shows

Every Fan has a power control. A Fan with no speed control has a tall on/off switch. A Fan with speed control has a tall slider marked in percent. If the Fan also has direction control, you see a round Direction button under the slider.

Open the gear at the bottom right to see the Fan's settings. The Manual and Auto buttons appear under Fan Mode. The Oscillate toggle and Fan Speed slider also appear here. You see only the controls your Fan provides.

In a device with several accessories, the Fan has a small tile and a control in the opened view. [“The primary accessory”](several_accessories.md#the-primary-accessory) explains the count on the main tile and when it shows a ceiling fan icon.

## What you can build it from

Choose an entity for power. Each of the other four parts is optional.

| Part | Eligible entities | Control in the Home app |
|---|---|---|
| Power | `fan`, `switch`, `input_boolean` | You can turn the fan on or off. |
| Speed | A `fan` that supports speed, a `select`, a `number` or an `input_number` can supply speed. | You can drag the speed slider. |
| Oscillate | A `fan` that supports oscillation, a `switch`, an `input_boolean`, a `select`, a `number` or an `input_number` can supply oscillation. | You can use the Oscillate toggle in settings. |
| Direction | A `fan` that supports direction, a `switch`, an `input_boolean` or a `select` can supply direction. | You can tap the Direction button. |
| Manual / Auto | A `fan` with preset modes, a `switch`, an `input_boolean` or a `select` can supply the mode. | You can use the Manual and Auto buttons in settings. |

One `fan` can supply all five parts. You can also combine entities, such as a `switch` for power, a `select` for speed and an `input_boolean` for direction. One helper can supply more than one part, such as Direction and Manual / Auto.

**Choose device** lists Home Assistant devices with a `fan` entity. Kitbash uses one of the device's fans for power. If the device has other fans, you can add each as a separate accessory through **Add another accessory** or the "＋ Add Fan" suggestion on the summary page.

**On/Off entity** lets you choose an entity directly. The picker includes selects and numbers, although neither can turn the Fan on and off. If you choose one, Kitbash looks for a fan on its Home Assistant device to supply power. If it cannot find one, you see "No fan found in these entities."

For each optional part, Kitbash compares eligible entities on the device. A `fan` that supports the feature takes priority. Otherwise Kitbash looks for whole words in the entity's names, ignoring capital letters.

| Part | Names that match |
|---|---|
| Speed | Kitbash looks for `speed`. |
| Oscillate | Kitbash looks for `oscillate`, `oscillation` or `swing`. |
| Direction | Kitbash looks for `direction` or `reverse`. |
| Manual / Auto | Kitbash looks for `mode` or `preset`. It also recognises the names and option pairs described below. |

A switch, helper or select can match Manual / Auto if its name is Auto or Automatic, optionally with "fan" before it or "mode" after it. It also matches if the name ends in "fan auto" or "fan automatic", optionally followed by "mode", or if the name is "Auto/Manual" or "Auto Manual". A select with exactly two options matches if one is auto or automatic and the other is manual or normal.

For Oscillate, Kitbash excludes names for an oscillation angle, which has no on/off setting, and names for airflow direction, which does not control swing. It never suggests disabled or diagnostic entities. The pickers still list all entities of the eligible kinds, including entities outside the device.

When Kitbash finds one best match, it fills the picker and turns on the part's switch if it has one. If candidates tie or none matches, the picker starts empty and the optional switch starts off. You can turn the part on and choose its entity. If the power `fan` supports a feature that no other entity filled, Kitbash uses that fan. For Manual / Auto this fills only the entity picker. You still choose which preset means Auto.

## Accessory settings

A Fan has just one settings page, **Accessory settings**. Its preview shows the opened Fan beside the Home app's settings. The slider is drawn at a random level each time to illustrate the layout. On the first visit a dashed red ring marks Oscillate, Direction or Manual / Auto if its switch starts off or a value is missing. When the page is shown again, a part whose switch is off is left out of the picture. Speed never has a ring.

### Speed

**Speed** has no switch. Choose a speed-capable `fan`, `select`, `number` or `input_number` or leave the picker empty. With a `switch` or `input_boolean` for power, an empty picker gives you on/off control only. With a speed-capable `fan` for power, an empty picker uses the fan's own speed.

**Speed: what it maps to** shows the speeds, for example "Low · Medium · High". With more than six, it shows the first and last, such as "1–8". A fan entity's speeds have numbers, such as "1 · 2 · 3". The line reads "On / off only" if there is no speed control.

### Oscillate, Direction and Manual / Auto

The next three sections appear in order, with a grey line and a blank line between them. Turn on **Oscillate**, **Direction** or **Manual / Auto** to show its unlabelled entity picker. Turning a part off hides its control in the Home app, even when the power fan could supply it itself.

If the chosen entity needs values, the page shows two more pickers. Otherwise a line explains what its values mean. You decide which written values to use.

| Part | First picker | Second picker |
|---|---|---|
| Oscillate | **◯ Off** | **◉ On** |
| Direction | **↺ Direction Off** | **↻ Direction On** |
| Manual / Auto | **Auto** | **Manual** |

For a `switch` or `input_boolean`, Oscillate and Direction offer "Off" and "On" in that order by default. Manual / Auto starts with "On" for Auto and "Off" for Manual. You can swap either pair.

For a `select`, the pickers list its options. Kitbash can prefill an option if it matches a plain word exactly, ignoring case. Oscillate recognises "off" and "on". Direction recognises "reverse" for Off and "forward" for On. Manual / Auto recognises "auto" or "automatic" and "manual" or "normal". A picker stays empty if no option matches or if two options match it.

For a `number` or `input_number` supplying Oscillate, enter the Off and On numbers in the two boxes. They start empty and use the entity's range.

A `fan` supplying its own oscillation or direction needs no value pickers. The lines read "The fan's own" and "Forward · Reverse", respectively. **Direction On** lights the button and means Forward for the fan's own direction. **Direction Off** leaves it unlit and means Reverse. Kitbash does not assign a blade rotation to the button. If the button feels backwards on a switch, helper or select, swap its values.

For a `fan` with preset modes, choose its Auto preset. You can leave Manual empty. Choosing Manual in the Home app then sets a fixed speed equal to the current speed, or 50 percent if there is no current speed.

### Review the Fan

Press **Next** to check the settings. Kitbash checks them in this order.

1. If you changed an entity, Kitbash reopens the page with the new entity's starting values. It ignores any values submitted with the change because they belonged to the previous entity.
2. For a part that is on and still has the same entity, an empty required value gives "Pick a value." under the picker. Matching values give "Pick two different values." A fan's Manual preset can stay empty.
3. Kitbash checks whether it can build the Fan. If it cannot, for example because a select has yet to load its options, a message under the picker or at the top tells you what to change.
4. If the page opened with a red ring, you changed a switch or you picked a different entity, Kitbash reopens the page with an updated picture. Otherwise it adds the Fan. Changing just a value picker does not require another review.

A Fan whose Oscillate, Direction and Manual / Auto were all found and filled takes one press of **Next**. If any starts off, the first press updates the picture and the second adds the Fan. After you change a switch or entity, a blue box reading "New selection. Pick a value." marks each picker that still needs a value. Red messages appear only when the page cannot be accepted.

To remove the Fan, open **Remove** at the bottom, turn on the switch beside the red words "Remove this accessory" and press **Next**.

## How the controls work

The speed slider runs from 0 to 100 percent. It cannot show names such as "Low", and Kitbash does not add a switch for each speed. Stops are evenly spaced, one per speed, down to a minimum spacing of one percent. When you drag the slider, the Home app sends back the exact percentage Kitbash supplied for that stop. Dragging up from off starts the fan at that speed.

| Source | Speeds | Slider stops |
|---|---|---|
| A `select` with Low, Medium, High and Turbo | 4 | 25%, 50%, 75% and 100% |
| A `fan` with three speeds | 3 | About 33%, 67% and 100% |
| A `number` from 0 to 6 in steps of 1 | 6 | About 17%, 33%, 50%, 67%, 83% and 100% |
| A `number` from 1 to 256 in steps of 1 | 256 | The slider has a stop at every whole percent. |

A number starting at 0 uses 0 for off and the next step for the first speed. A number starting above 0 uses its minimum for the first speed, and power switches separately. For a select, list the options from slowest to fastest. Even an option named Off counts as a speed and becomes the slowest one. Low, Medium and High on a three-speed fan appear as roughly one third, two thirds and full speed.

### Changes from the Home app

A `fan` receives the exact percentage, such as 66.67, and chooses its own speed. A three-speed fan using Home Assistant's speed steps treats 66.67 as speed two. For a `select` or `number`, Kitbash writes the option or number that corresponds to the percentage. In the examples above, 50% selects speed 3 on the six-speed number and 75% selects the third option on the four-option select.

Speed 0 turns the power off. If the Home app sends "off" with it, Kitbash sends only one off request. A power-off command also drops other simultaneous changes such as direction. A Direction tap on its own still goes through when the fan is off.

If power-on and speed arrive together, a `fan` gets one turn-on request containing the speed so it need not start at 100%. For a power `switch` with a `select` or `number` for speed, Kitbash sends both requests together.

For Oscillate, Direction and Manual / Auto, Kitbash writes your chosen value. It uses a fan's own oscillation, direction or preset action, turns a switch or helper on or off, selects an option or writes a number. When several controls arrive together, it sends power, oscillation, direction, speed and then Manual / Auto. Sending speed near the end leaves the fan at the requested speed. All requests go out immediately without waiting for one another. Kitbash sends each tap once without waiting for confirmation.

### Changes from Home Assistant

While the fan is off, the slider keeps its last speed for the next time you turn it on. Once the fan reports its speed, the slider follows. A tap stays on screen until the source reports a change. If the source stays unchanged, the value you tapped stays visible.

| Source or control | What the Home app shows |
|---|---|
| Fan speed | A `fan` supplies its percentage. A missing percentage or 0 leaves the slider where it was because the Home app treats 0 as off. |
| Numeric speed | Kitbash uses the nearest speed. A value at or below 0 or outside the number's range leaves the slider where it was. |
| Select speed | Kitbash uses the matching option. An unlisted option leaves the slider where it was. |
| Oscillate | The toggle follows its entity even with the fan off. If you chose a pair of values, only those two update the toggle. |
| Direction | The button lights for the chosen Direction On value and stays unlit for other values. An unknown source gives Direction Off. An unavailable source shows "No Response". |
| Manual / Auto | The control follows its entity even with the fan off. The chosen Auto value shows Auto. Other values show Manual. |

[“When a source is unavailable”](troubleshooting.md#when-a-source-is-unavailable) explains what happens to an individual control when its source goes missing or has no usable value.

## Limits

The Home app never draws a fan's current state, such as "blowing air" or "idle", so Kitbash does not publish it. A Fan has no child lock, light or temperature sensor of its own. You can add a Light to the same device. Kitbash has no separate sensor type, so a temperature reading can appear only as part of a Thermostat.

The table in [“What you can build it from”](#what-you-can-build-it-from) under “Fan” lists the limits for each part. A `number` cannot supply Direction or Manual / Auto, and neither a `select` nor a `number` can supply power.

Kitbash reads a Fan's capabilities when the device starts. If its `fan` entity changes speed count, preset list or supported features, reload the Kitbash device or restart Home Assistant.

<!-- nav -->

---

Next: [Thermostat](thermostat.md) · [Back to Device types](device_types.md)
<!-- /nav -->
