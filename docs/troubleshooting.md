# Troubleshooting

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

<details>
<summary><b>A device of several accessories</b></summary>

- [Go to A device of several accessories](several_accessories.md)
- [The primary accessory](several_accessories.md#the-primary-accessory)
- [Order and rows in the opened view](several_accessories.md#order-and-rows-in-the-opened-view)
- [Outlet and Switch controls](several_accessories.md#outlet-and-switch-controls)

</details>

<details open>
<summary><b>Troubleshooting</b> (this page)</summary>

- [When a source is unavailable](#when-a-source-is-unavailable)
- [Common problems](#common-problems)
- [What Kitbash adds to Home Assistant](#what-kitbash-adds-to-home-assistant)
- [Report Log](#report-log)
- [Dev mode](#dev-mode)

</details>
<!-- /toc -->

## When a source is unavailable

Each control follows its own sources. If an entity reports `unavailable` or no longer exists, only the controls that depend on it show "No Response". A disabled entity has no state and also counts as missing. Other controls keep working. Kitbash writes one warning naming the unavailable entity in Home Assistant's log.

A tap on an affected control still goes to Home Assistant, which skips actions on an unavailable entity. Once the source reports a value again, the control recovers by itself. For a permanently removed entity, see [“Missing entities and older devices”](user_guide.md#missing-entities-and-older-devices) to choose a replacement in Configure.

When a source reports `unknown` or a number outside its minimum and maximum, the Home app keeps the last value without showing "No Response". An out-of-range number counts as `unknown` for every use and never means "off". The control follows the source again when it has a valid reading. [“How the controls work”](fan.md#how-the-controls-work) under “Fan” describes the specific Direction and mode readings.

Kitbash restores the last value of each control after Home Assistant restarts, so the tiles still have values while sources load. Each tap goes to Home Assistant immediately. The value you tapped stays on screen until the entity changes. If the entity reports a different value or the command fails in Home Assistant, the control shows the entity's state.

## Common problems

**If the Home app cannot find or pair a device**, wait for Home Assistant to finish starting. Check that your iPhone or iPad can reach it as described in [“Requirements”](user_guide.md#requirements). A guest network, a separate smart-home network or a VPN can block the announcement or connection. If you use a firewall or container, make the device's TCP port reachable from your network. The first device normally uses 21200, the next 21201, and so on.

If another program holds the port, the Home Assistant log says "cannot start HAP server on port" followed by the number. During setup, a reload or a change, the entry's card also says it is retrying. After a Home Assistant restart, the card looks normal and the same message appears in the log under "could not publish the HomeKit accessory". Free the port, or delete and add the device again to get a new port.

**If there is no pairing notification**, the device may already be paired, because a paired device shows no notification. For an unpaired device, follow [“Recover a dismissed notification”](user_guide.md#recover-a-dismissed-notification). If a setup code fails, use the notification currently displayed. A code from before the last device start will no longer work.

**If a control shows "No Response"**, check its sources in Home Assistant as described in [“When a source is unavailable”](#when-a-source-is-unavailable). For a Thermostat dial that keeps its old range after a change, follow [“Changes that affect the Home app”](user_guide.md#changes-that-affect-the-home-app).

**If a name, tile or control looks wrong after a change**, close and reopen the Home app. It keeps its own copy of the device's appearance. If the old name or tile persists, or a control is still missing, record the problem as described in [“Report Log”](#report-log).

**If Save says "Not saved:"**, the text that follows identifies what to fix. A common cause is an entity that no longer exists or is disabled. If the dialog says "A device can contain at most 16 configured accessories.", remove an accessory or build a second device.

## What Kitbash adds to Home Assistant

Each Kitbash device appears in Home Assistant with manufacturer "Kitbash" and model "Assembled device". Its controls live in the Home app. In Home Assistant it has two diagnostic entities and no control entities. You can find them under **Diagnostic** on its device page. Home Assistant leaves them off its automatically generated dashboards.

The **Last HomeKit write** sensor answers the question "what did the Home app really send?" when a slider makes that hard to tell. Its state names the accessory and lists the values, for example "Hall fan / Fanv2: Active=1". The state is cut after 255 characters. A device with several accessories has one sensor for the last write to any of them.

| Sensor attribute | What it tells you |
|---|---|
| `raw` | This is the value the Home app sent. |
| `stored` | This is the value Kitbash kept after applying the control's step and limits. |
| `received_at` | This gives the time of the write. |
| `service` and `accessory` | Together these identify the part of the device that received the write. |

**Report Log** is the switch for recording a report you can attach to an issue. Its `file` attribute gives the name of the report file currently being written. There is one report for the whole installation, so the switch shows the same state on every device.

## Report Log

1. On the affected device's page in Home Assistant, open **Diagnostic** and turn on **Report Log**.
2. Reproduce the problem. For example, tap the control in the Home app or wait for a change that the control fails to follow.
3. Turn off **Report Log** to finish the report.
4. Open `config/custom_components/kitbash/reports/` with the File editor, Samba or SSH. The file starts with `kitbash-report-` followed by the UTC date and time, for example `kitbash-report-20261101-134500.jsonl`. Attach the file to your GitHub issue.

The first line gives the Home Assistant and Kitbash versions and describes the devices and their configuration. While recording, Kitbash logs everything that passes between the Home app and Home Assistant. This includes reads and changes from the Home app, the resulting calls to Home Assistant, state changes sent back, and Kitbash warnings and errors.

Kitbash masks names and entity IDs for sharing. It keeps the first character of a name, underscores, dots and one or two trailing digits. Other characters become `*`. Entity IDs keep their domains, so `fan.living_room_fan` appears as `fan.l*****_****_***`. The device where you started recording keeps its full name so the reader can identify it. The phone or home hub address appears as `xxx.xxx.xxx.xxx`. Kitbash never records pairing codes, setup codes or QR secrets in the report.

Turning on the switch starts a new file. If Home Assistant restarts during recording, Kitbash continues in the same file. Once it reaches 8 MB, recording continues in a file ending in `_p2`, then `_p3` and so on. Removing the last Kitbash device from Home Assistant ends a running report.

Kitbash never deletes a report itself. Updating or reinstalling Kitbash through the Marketplace or HACS replaces the integration's folder and deletes any reports still in it. Move reports you want to keep out of that folder beforehand. The folder's `README.txt` has the same reminder.

## Dev mode

For a full trace with nothing masked, add the following to `configuration.yaml` and restart Home Assistant.

```yaml
kitbash:
  dev_mode: true
```

At each Home Assistant start, Kitbash creates a file in `config/kitbash/logs/` with a name starting with `kitbash-`, followed by the date and time and ending in `.jsonl`. Dev mode leaves device behavior unchanged. Read a trace before sharing it because nothing is masked. Turn the setting off when you finish because Kitbash never rotates or deletes these files.

<!-- nav -->

---

[Back to the start of the guide](user_guide.md)
<!-- /nav -->
