# Thermostat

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

<details open>
<summary><b>Thermostat</b> (this page)</summary>

- [What the Home app shows](#what-the-home-app-shows)
- [What you can build it from](#what-you-can-build-it-from)
- [Accessory settings](#accessory-settings)
  - [Choosing what each mode sends](#choosing-what-each-mode-sends)
  - [Level, temperature and humidity fields](#level-temperature-and-humidity-fields)
- [How the controls work](#how-the-controls-work)
  - [What Auto does on the dial](#what-auto-does-on-the-dial)
  - [The dial's temperature range](#the-dials-temperature-range)
  - [The Level knob](#the-level-knob)
  - [Thermostat commands](#thermostat-commands)
  - [Heating, cooling and idle](#heating-cooling-and-idle)
- [Limits](#limits)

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

A Thermostat lets you choose a mode and set a target temperature on a round dial. It can represent a heater, air conditioner, heat pump or another device with a temperature to aim for.

On the tile, the current temperature appears in whole degrees where an icon would usually be. The number is orange while heating, blue while cooling and black while idle or Off. The line under the name can read "Heat to 67°", "Cool to 82°", "74°-78°" in Auto, or "Off".

In a device with several accessories, the main tile shows a count such as "All On" or "2 On". When the Thermostat is the primary accessory, the current temperature takes the icon's place. With another primary, the tile shows that accessory's icon.

Open the tile to see the dial. In Heat it shows "HEAT TO" and the target. In Cool it shows "COOL TO". Auto can show "KEEP BETWEEN" with two targets you can drag. A small dot marks the current temperature. Under the name you may see "Current 74° · Humidity 59%".

The button under the dial lists only the modes you set up. The Home app orders them Off, Cool, Heat, Auto. Open the gear to see Unit, the room and automations. If the Thermostat provides humidity, its rows include "Desired Humidity", which you can change when the device has a target, and "Currently", which shows the reading.

## What you can build it from

A Thermostat needs an entity that sets the mode and a source for the target temperature. A `climate` entity can provide both. A heater with a power switch and a target number can also work, as can a thermostat with a mode dropdown, numbers and a sensor.

On the first page of *Add integration → Kitbash*, choose Thermostat under **Device type**. **Choose device** lists devices with a `climate` or a `number` with the temperature device class. For a device with neither, such as a heater with a switch and a plain number, pick an entity directly. The entity picker accepts `climate`, `switch`, `input_boolean`, `select`, `number`, `input_number` and `sensor`.

If a chosen device has no climate entity or mode select, has two or more switches and Kitbash cannot identify the power switch, you see **Power switch** under the device picker after pressing Next. [“Choose a name, type and source”](user_guide.md#choose-a-name-type-and-source) explains how to use this dropdown and how to choose between several climate entities.

Kitbash checks for a mode source in the following order. The first match determines how you set up the Thermostat.

1. A `climate` supplies its own modes, target and current temperature. Kitbash finds humidity if the climate reports it, although its switch starts off. A climate that supports a temperature range can supply both Auto targets.
2. If you chose an individual entity, Kitbash considers it next. A `switch` you picked supplies power. A `select` you picked supplies the mode if it has an Off option or the device lacks a power switch. Otherwise it supplies an **Extra command**, a second command sent after power-on. For example, "Heat" can mean "power on, then set Mode to Auto".
3. Kitbash looks for a mode `select` or `input_select` with an Off word and a Heat or Cool word among its options. It matches options to Off, Heat, Cool and Auto, and looks by name for a target `number` and an optional current-temperature `sensor`.
4. For a power-switch device, Kitbash uses a `switch` or `input_boolean` if it is the only switch or its name identifies it as the power switch. The device also needs a target number and can have a temperature sensor and a mode select or switch for an Extra command. Kitbash uses the select's options or, failing that, the device's name to fill the mode rows.

A `number` alone cannot set modes. A device with only numbers gives "Nothing on this device can set its modes." on the first page. Without a climate, choose a `number` or `input_number` for the target on the settings page. If the target is missing, Next shows "Choose a climate entity, or mode, current temperature and target temperature sources." at the top.

## Accessory settings

"Accessory settings" shows the Thermostat with its mode menu open to the modes you have filled. Red rings mark parts that opened empty and need attention, such as the mode rows or target temperature. The picture is drawn once, when the page opens, and does not change as you edit the fields.

### Choosing what each mode sends

The first four dropdowns are **⏻ Off**, **🔥 Heat**, **❄️ Cool** and **🅰️ Auto**. Choose what each Home app mode should send. A climate lists its own mode names. A mode select lists "entity name: option". A power-switch device lists all its switches as "entity name: on" and "entity name: off".

You need at least Heat or Cool. Leave a row empty to omit that mode from the Home app. For instance, a heater can have just Off and Heat. Without an Auto row, the **Level knob**, which lets the Auto dial select a device level such as low, medium or high, cannot work.

Kitbash prefills modes it recognises. You can change any dropdown. A mode the device lacks starts empty. For a climate or mode select, Kitbash matches off, heat and cool to their respective rows. For Auto it looks for heat_cool first, then auto.

Words must match exactly, ignoring case. Kitbash never automatically chooses dry or fan_only, though you can choose either yourself. Either one in the Cool row appears as Cool in the Home app and does not count as cooling when Kitbash sizes the dial.

On a power-switch device, Off starts with "power switch name: off". Under a filled Heat, Cool or Auto row, **Extra command** lets you send a select option such as "Mode: Auto" or another switch's state such as "Auto: on". It lists selects and switches whose names include the whole word mode, preset or auto and excludes the power switch itself.

Kitbash combines commands automatically only for "power on" with an Extra command. If exactly one select named with mode, preset or auto has a Heat or Cool option, Kitbash fills each of Heat, Cool and Auto for which that select has a matching option. Each gets "power on" followed by that option. Otherwise Kitbash uses whole English words in the Home Assistant device's name, ignoring case.

| Words in the device name | How Kitbash interprets them |
|---|---|
| "AC" or "air conditioner" | The device heats and cools. Kitbash fills Cool with "power on". |
| "HVAC", "climate", "heat pump", or both "heater" and "cooler" | The device heats and cools. Kitbash leaves the rows unfilled from the name. |
| "heat" or "heater", including "Fan Heater" | The device only heats. |
| "fan" or "cooler" | The device only cools. |

When the name shows that the device only heats or only cools, Kitbash fills that side's row and does not draw the other one. If it cannot tell, it leaves the rows empty. On a device that it is sure has only one side, it then also looks for a single entity with manual and automatic settings. This can be a select with auto or automatic and manual or normal options, or a switch named Auto, Automatic, Fan Auto, Auto Mode or Automatic Mode.

If Kitbash finds that entity, it puts the device's automatic setting on the one side the device has, Heat or Cool, because that setting aims for a temperature. It assigns the manual setting to the Home app's Auto so you can choose a level there. If there is also a level source, the Level knob starts on.

If a one-sided device has a level source but lacks that mode control, you see only Off and Heat, or only Off and Cool. An exception applies when a mode, preset or auto dropdown has options Kitbash cannot recognise as a manual and automatic pair.

For example, Tuya uses "space" and "body". Auto then appears empty and the Level knob starts off. You might choose "power on" with "Mode: space" for Heat, "power on" with "Mode: body" for Auto, and turn on the knob. A select that supplies the levels itself, such as "Speed Mode", does not count as a mode dropdown here.

### Level, temperature and humidity fields

After the modes, you may see a collapsed **Level knob** section. Its heading names the chosen source and its levels, for example "Level knob: Fan speed - 3 speed. [1 Low, 2 Medium, 3 High]". To use it, turn on **Use the dial as a level knob in Auto** and fill the Auto row. The picture under the switch shows how the Home app will label each level.

For a device without a climate, **Target temperature** chooses the `number` or `input_number` that the Heat and Cool dial will set. **Current temperature** optionally takes a `sensor`, `number` or `input_number` for the tile and the dot on the dial. An empty picker reads "Same as target temperature". In that case the tile shows the target entity's reading, with orange for Heat and blue for Cool. A climate supplies its own readings, so neither field appears.

**Humidity** appears only when the device has a humidity reading or target, and starts off. Turn it on to show current humidity and, if available, a target you can change. Turning it off omits humidity entirely. There are no range options for humidity. The collapsed "Remove" section at the bottom lets you take the accessory out of the device.

When you press Next, Kitbash checks the mode choices in the order shown here. Each message appears at the field to change.

| Message | When it appears |
|---|---|
| "Pick Heat or Cool." | Both rows are empty. The message appears under Heat. |
| "Pick the same entity as the other modes." | The first dropdowns in the mode rows refer to different entities. Each must use the same climate, select or power switch. |
| "Pick two different values." | Two rows send the same thing. |
| "This mode needs an Extra command too: another mode turns the device on the same way and sends one." | Two rows use the same power state. One sends an Extra command from an entity and the other sends none from it, so the modes would not differ. |
| "This is the Level knob's entity. Pick another Extra command, or turn the Level knob off." | Auto is filled, the knob is on and an Extra command uses the knob's entity. |

## How the controls work

### What Auto does on the dial

Auto works even without Cool. A Thermostat with Off, Heat and Auto still has an Auto button and dial. Kitbash chooses what the dial does in this order.

1. If the Level knob is on, Auto selects a device level.
2. If the device supplies both a lower and an upper target temperature, Auto shows two draggable points and "KEEP BETWEEN". A range-capable `climate` can provide both, or Kitbash can find two `number` entities by names that identify a heat setpoint and a cool setpoint. There are no fields for choosing those numbers.
3. Otherwise Auto shows one point and sets the target temperature just as Heat and Cool do. Publishing just one end of a range also gives this single point.

The lower point cannot go above the upper one. When they meet, the Home app moves both together. [“Thermostat commands”](#thermostat-commands) explains what gets sent to the device.

### The dial's temperature range

When you press Next on settings, Kitbash chooses and stores the dial's limits from the target `climate` or `number` entity's minimum, maximum and current target. You do not have to set them. Many entities report a range wider than is practical on a room thermostat. Kitbash sizes the dial in Fahrenheit, then converts back to the entity's unit.

1. Kitbash determines whether the device heats, cools or does both. A Cool row set to dry or fan_only does not count toward cooling.
2. Kitbash keeps a range no wider than **40 degrees** for heating or cooling alone, or **60 degrees** for both.
3. For a wider range with a readable target inside it, Kitbash rounds the target to a whole degree. It extends the dial **20 degrees** each way for one side or **30 degrees** each way for both, staying inside the entity's limits.
4. For a wider range with no usable target, Kitbash uses **50 to 90** for Cool only, **60 to 100** for Heat only or **45 to 105** for both. This applies if the entity is unknown, unavailable or outside its range, as when a heater reports 0 while off.
5. If the result misses the entity's range entirely, Kitbash keeps the entity's range.

For example, a heater's target `number` runs from 40 to 120 °F and currently reads 72 °F. Heat alone gives a dial from 52 to 92 °F. Heat and Cool give 42 to 102 °F. If the number is unavailable during setup, Heat alone gives 60 to 100 °F and both give 45 to 105 °F.

Kitbash reads each source in its reported unit and supplies Celsius to the Home app. Your phone's region determines the unit you see, regardless of Home Assistant's unit. The accessory's Unit setting in the Home app does not change the tile or dial. Kitbash sends temperatures back in the source entity's unit.

The dial uses the climate's target temperature step or the number's own step, with a default of 0.5 °C when none is given. On a Fahrenheit phone, the dial lands on whole degrees. For an entity with a whole-degree Fahrenheit step, Kitbash supplies a step just below that size so the dial can reach every whole degree. Kitbash also extends each endpoint by 0.05 °C so the Home app keeps the first and last positions. This adjustment is invisible.

When you drag the dial, Kitbash rounds to the nearest step counted from the lowest dial temperature, converts to the entity's unit and sends one decimal place.

- An entity that runs from 60 to 100 °F in steps of 1 receives 72.0 when you choose 72 °F.
- An entity that runs from 16 to 30 °C in steps of 0.5 receives 21.0 when you choose 70 °F. The phone moves in whole Fahrenheit degrees. Although 70 °F is 21.1 °C, the nearest step is 21.0 °C. When that reading comes back, its equivalent of 69.8 °F shows as 70 °F again.

All measurements used to tune the dial were made on a Fahrenheit phone. Kitbash also supports Celsius, but the Home app's dial steps on a Celsius phone have not been measured.

Configure keeps the stored range while the target entity and the heating or cooling sides stay the same. If changing either would move the range, the summary includes "its temperature range changed. After Save, remove this device in the Home app and add it again with its code." Kitbash does not unpair the device itself. [“Change a device”](user_guide.md#change-a-device) explains how to get the Home app to use the new range.

### The Level knob

In Auto, a space heater with low, medium and high levels can use the two dial points as a pair. They move together and their position selects a level. Although the dial still shows numbers, each pair identifies a level. If you change the level in Home Assistant, including through an automation, the pair follows it.

Kitbash looks for a source with 3 to 12 levels. Up to ten levels have been checked on a phone.

| Source | Which levels qualify |
|---|---|
| `number` or `input_number` | The number must have a step of 1, a whole-number minimum and a device class other than temperature. Each whole value is a level except a minimum of 0, which means off. A range from 0 to 3 supplies levels 1, 2 and 3. |
| `select` or `input_select` | The name must contain the word speed or level. The options supply the levels in order. None may contain a mode word from the list below. |
| `climate` | The climate's fan modes supply the levels through its set fan mode action. The same mode-word exclusions apply. |

The excluded words are manual, auto, automatic, sleep, natural, nature, eco, smart, breeze and comfort. If several sources qualify, Kitbash prefers a name containing speed or level, then goes by entity ID. The section heading lists the chosen source and every level. You cannot choose a different source. The count reads "3 speed" when the source name says speed and "3 levels" otherwise.

The section appears in three cases.

- For a climate that offers only one of Heat and Cool and has a level source, the knob starts off.
- For a power-switch device that Kitbash recognises as heating only or cooling only, it starts on when the device has both levels and a recognised manual and automatic pair.
- For the power-switch device with the unrecognised mode dropdown described in [“Choosing what each mode sends”](#choosing-what-each-mode-sends), it starts off.

The switch has no effect on devices where the section does not appear.

In Auto with the knob enabled, moving the dial sends only the numeric level, select option or climate fan mode. In Heat and Cool it sends only the target temperature. This matters on devices where setting a level or a temperature also changes the device's mode.

Kitbash numbers the pairs according to Home Assistant's unit because it cannot see your phone's unit.

| Home Assistant and phone units | What the dial shows |
|---|---|
| Both use Fahrenheit. | The first levels read "KEEP BETWEEN 10 - 19", "KEEP BETWEEN 20 - 29" and "KEEP BETWEEN 30 - 39". Each further level adds ten. |
| Both use Celsius. | The intended labels run from 1.0 to 1.5 for level 1, 2.0 to 2.5 for level 2 and 3.0 to 3.5 for level 3, continuing the same way. This has not been checked on a phone. |
| Home Assistant uses Fahrenheit and the phone uses Celsius. | The phone shows the Celsius equivalents of 10–19, 20–29 and so on, which can look like odd negative or fractional numbers. This has not been checked on a phone. |
| Home Assistant uses Celsius and the phone uses Fahrenheit. | The phone shows the Fahrenheit equivalents of the Celsius pairs, such as about 33.8 to 34.7 for level 1. This has not been checked on a phone. |

### Thermostat commands

Kitbash sends changes immediately, even if an entity reports that it is unavailable. The dial holds your setting until the device reports a change. The exception to immediate sending is an Extra command that must wait for power-on.

A mode change on a climate uses its set HVAC mode action with the mode in the row, such as heat or heat_cool. Kitbash never sets a climate preset from a Thermostat. A mode select receives its select option action. A plain on/off row sends the corresponding power command every time.

For a power-on row with an Extra command, Kitbash first turns on the power if necessary and waits for that action to finish. It then sends the select option or turns the other switch on or off. Changing between modes while the power is already on sends only the Extra command. Off turns the power switch off.

Some devices ignore mode commands just after startup. After a tap that turned the power on, Kitbash sends the Extra command **six times in all**. It sends it immediately, then once per second for five more seconds. Kitbash does not check whether the device has reported the requested mode before repeating it. It never repeats the power command.

Repeats stop if you tap another mode, the power reads off, or the power switch or Extra command entity becomes unavailable. Changing the target or Auto range also stops repeats because many devices then start a mode of their own.

If you tap Off during power-on, Kitbash waits for power-on to finish and cancels the rest. Off arriving with other values takes precedence over all of them. The Home app can resend the displayed mode when you just look at the temperature. Kitbash skips that repeat.

A single target goes to a climate's set temperature action or a number's set value action. For a climate that only supports a range, Heat sets its lower temperature and Cool sets its upper temperature. Single-point Auto sends the target too. Auto with the Level knob sends no temperature.

When you adjust the two Auto range points, a climate receives both targets in one set temperature action. If the points would cross, the point you moved wins and the other stays at least 5 °C (9 °F) away. Two separate `number` entities each receive a set value action.

A climate receives humidity through its set humidity action. Kitbash keeps it inside the climate's limits and rounds to a whole percent. Other humidity targets get a set value action.

### Heating, cooling and idle

The temperature's color reflects what the Thermostat is doing. Kitbash determines that in the following order.

1. Off always counts as idle.
2. If a climate reports an action, such as heating or cooling, Kitbash uses it.
3. Auto with the Level knob counts as heating.
4. Without a separate current temperature, Heat counts as heating and Cool as cooling.
5. Otherwise Kitbash compares current and target temperatures. A reading below target in Heat means heating. A reading above target in Cool means cooling. In Auto, Kitbash compares the reading with the ends of the range, or with the single target.

In a device with several accessories, Kitbash's summary picture counts the Thermostat as on in every mode except Off. How the Home app counts it has not been checked mode by mode. On newer iOS versions, a primary Thermostat alongside a Fan can give an opened status line such as "Current 77° · Speed 20%".

## Limits

Off, Cool, Heat and Auto are the only mode names the Home app offers. You cannot rename them or add one. You can assign a mode such as dry or fan only to one of those names. You cannot assign a preset. Only power-switch devices take Extra commands. A mode select or climate never takes one, and climate presets can override a mode and outlast it.

A climate's fan and swing modes do not add a fan control to the Thermostat. Its fan modes can supply the Level knob. For a separate fan control, add a Fan accessory to the same device.

If a climate changes its modes or limits, Kitbash automatically reloads the device and keeps the dial range stored at setup. [“When a source is unavailable”](troubleshooting.md#when-a-source-is-unavailable) describes what happens to individual Thermostat readings when their entities are missing, unknown or outside their ranges.

<!-- nav -->

---

Next: [Outlet](outlet.md) · [Back to Device types](device_types.md)
<!-- /nav -->
