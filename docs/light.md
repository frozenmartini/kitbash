# Light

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

<details open>
<summary><b>Light</b> (this page)</summary>

- [What the Home app shows](#what-the-home-app-shows)
- [What you can build it from](#what-you-can-build-it-from)
- [Accessory settings](#accessory-settings)
- [How the controls work](#how-the-controls-work)
  - [A light entity](#a-light-entity)
  - [A power switch and separate numbers](#a-power-switch-and-separate-numbers)
- [Limits](#limits)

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

## What the Home app shows

A Light controls one lamp. If the lamp only turns on and off, you see a tall switch. Its knob sits high when the lamp is on and low when it is off. A dimmable lamp has a brightness control marked in percent. A lamp with color lets you pick a color, and one with **color temperature** lets you choose a warm or cool white. The color and white controls have been checked on a Light alone in its device.

A Light on its own has its own tile. In a device with several accessories, it has a small tile and a control in the opened view. [“The primary accessory”](several_accessories.md#the-primary-accessory) explains the main tile's count and the ceiling fan icon.

## What you can build it from

If Home Assistant already has a `light` entity for your lamp, choose it in **On/Off entity** or choose its device in **Choose device**. The device picker lists only devices with a `light` entity, while **On/Off entity** lists `light`, `switch` and `input_boolean` entities. Kitbash reads the light's modes and supplies its controls automatically.

| Control | When Kitbash includes it |
|---|---|
| Power | Every light can turn on and off. |
| Brightness | The light supports any mode other than plain on/off. |
| Hue and saturation | The light supports `hs`, `rgb`, `rgbw`, `rgbww` or `xy`. |
| Color temperature | The light supports `color_temp`, `rgbw`, `rgbww` or `white`. |

If your lamp uses a separate power switch, pick its `switch` or `input_boolean` in **On/Off entity**. Kitbash uses that entity for power even if the device also has a `light`. The power switch alone gives you a working on/off Light. You can add up to four optional `number` or `input_number` entities for brightness, hue, saturation and color temperature. A `select` cannot supply these values.

Kitbash looks for numbers on the switch's Home Assistant device. It ignores disabled and diagnostic entities. It matches whole words in the name supplied by the integration, ignoring capital letters. Your own name for the entity and the longer friendly name that includes the device name do not enter into the match.

| Part | Words that match | Words that exclude a match |
|---|---|---|
| Brightness | `brightness` | `color`, `colour` |
| Hue | `hue` | None |
| Saturation | `saturation` | None |
| Color temperature | `color temperature`, `colour temperature`, `color temp` or `colour temp` | None |

For example, "Color Brightness" cannot match Brightness. Kitbash fills a part only if exactly one entity matches. If none matches or several do, the part starts off and its picker is empty. You can still choose any number yourself. Kitbash never assigns a number it has already matched to a second part automatically.

## Accessory settings

For a `light` entity, **Accessory settings** has no fields of its own. The picture shows a slider if the light dims, colored dots if it supports color and white dots if it supports color temperature. Press **Next** to add the Light.

For a Light with a separate power switch, the page has four sections separated by thin grey lines. Each has a switch and, while it is on, an unlabelled picker for a `number` or `input_number`. If Kitbash found a match, it fills the picker for you. A part you turn off disappears from the Home app and its number is ignored.

1. Turn on **Brightness** to choose the number that controls dimming. **Brightness: what it maps to** shows the number's range alongside the Home app's range, for example "0 – 255 → 0 – 100%".
2. Use **Hue** and its picker the same way. **Hue: what it maps to** shows the conversion to degrees, for example "0 – 360 → 0 – 360°".
3. Use **Saturation** to choose the number for saturation. **Saturation: what it maps to** shows a percentage, for example "0 – 1 → 0 – 100%".
4. Use **Color temperature** for warm and cool white. **Color temperature: what it maps to** shows both ranges in kelvin, for example "1,000 – 10,000 K → 2,000 – 7,142 K". The second range gives the warmest and coolest white the Home app can reach with that number.

Each mapping line appears while its picker holds the entity shown when the page opened. After you change the picker, press **Next** to see the new mapping. In Home Assistant before 2026.11, all fields appear and the grey lines are absent. Kitbash saves only the parts you switch on, whatever the other pickers contain.

The first preview shows all four parts with red rings around those that start off. Press **Next** to see only the enabled parts, without rings, then press **Next** again to add the Light. Even a power switch with no other parts takes these two presses.

If you change a switch or picker, **Next** shows the updated picture for review before adding the Light.

Either kind of Light has the collapsed **Remove** section at the bottom. Turn on "Remove this accessory" and press **Next** to remove it.

| Message | What to check |
|---|---|
| "Pick an entity." | A part is on and its picker is empty. |
| "Already used for Hue." | Hue and Saturation are both on and use the same number. The message appears under Saturation. This is the only pair Kitbash refuses. If you use one number for two other parts, each writes its own value to it. |
| "Choose a source entity for this accessory." | The source is a kind of entity a Light cannot use. This message appears at the top. |

## How the controls work

The Home app uses whole numbers for light controls. Brightness and saturation run from 0 to 100 percent, and hue runs from 0 to 360 degrees. Color temperature uses mireds. A lower value gives cooler white. Divide one million by the temperature in kelvin to get mireds. For example, 285 mireds is about 3,500 kelvin.

### A light entity

When you set brightness, Kitbash sends the percentage to Home Assistant. Home Assistant converts it to its own scale from 0 to 255, so 50% requests 128 out of 255. Tapping off or dimming to 0 turns the light off and discards any other values sent at the same moment.

The Home app sends hue and saturation together. For example, hue 30 and saturation 67 become one color request. If only one value arrives, Kitbash uses the other value showing in the Home app. For color temperature, Kitbash divides one million by the mired value and drops the fraction, so 285 requests 3,508 kelvin. For a light without `color_temp`, Kitbash uses the white channels its modes provide.

The Home app often sends related values together, such as brightness and power, or brightness and color. Kitbash collects them for a hundredth of a second and sends one request. If color and color temperature arrive within that time, the last wins. If they arrive in the same message, color temperature wins.

When the light reports back, Kitbash converts brightness to a whole percentage. The lowest brightness shown while the light is on is 1%. Hue and saturation also round to whole numbers. White mode shows 0 for both. While the light is off, the Home app keeps the last values it showed.

For a light with `color_temp`, Kitbash converts the reported kelvin value to mireds. If only the white channels provide color temperature, the control shows its coolest setting in white mode and otherwise keeps its previous value. The range runs from the light's coolest to warmest reported white, or from 6,500 K to 2,000 K if the light gives no range. A light with only `rgbw` or `white` modes has a single point in its range.

### A power switch and separate numbers

Kitbash scales each setting to its number's range, keeps it within the minimum and maximum and rounds it to the number's step.

| Part | Source range | Home app setting | Value written |
|---|---|---|---|
| Brightness | 0 to 255 | 33% | Kitbash writes 84 because 33% of 255 is 84.15 before rounding. |
| Hue | 0 to 100 | 180° | Kitbash writes 50 because 180° is halfway around the 360° range. |
| Saturation | 0 to 1 in steps of 0.01 | 25% | Kitbash writes 0.25. |
| Color temperature | 2,700 to 6,500 K in steps of 100 | 250 mireds | Kitbash writes 4,000 K because one million divided by 250 is 4,000. |

A color temperature number must use kelvin. For a number from 2,700 to 6,500 K, the Home app offers 153 to 370 mireds. The widest possible range is 140 to 500 mireds. Kitbash offers that full range if it cannot read the number's limits.

If you turn the Light on or set a value while the power switch is not on, Kitbash turns on the power first. It then writes the values you set in order of brightness, hue, saturation and color temperature. If color temperature arrives with hue or saturation, Kitbash skips the hue and saturation writes. It issues all the calls at the same moment without waiting for one to finish. Turning off or dimming to 0 switches off only the power and leaves the numbers alone.

On the way back, a brightness reading of 84 on a 0 to 255 scale shows as 33%. Brightness never shows 0 while the power is on. Kitbash ignores unknown readings and numbers outside their range. When the switch is off, only the on/off state updates because some devices report 0 for every number while off. When the switch turns on, Kitbash reads every number again.

Every tap goes to Home Assistant immediately without a wait for confirmation or a retry. The control keeps the value you chose until the source reports back. For example, you might ask for 70% and see 69% when the lamp rounds the setting. [“When a source is unavailable”](troubleshooting.md#when-a-source-is-unavailable) explains when a control shows "No Response".

## Limits

Kitbash does not support Adaptive Lighting, which the Home app uses to schedule color temperature changes. The Home app decides where to show the color picker and warm-to-cool strip, and their positions may differ by iOS version. A power-switch Light can have hue without saturation or saturation without hue. How the Home app draws either case has not been checked.

Kitbash reads a light's capabilities when the device starts. If a light has a color mode, a change to its color modes or color temperature range rebuilds the Light automatically. For any other light, reload the Kitbash device after changing what the light can do.

<!-- nav -->

---

Next: [Fan](fan.md) · [Back to Device types](device_types.md)
<!-- /nav -->
