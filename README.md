<!--
Copyright © 2026 frozenmartini.
This README is not licensed under the GPL-3.0.
See NOTICE.md for permitted uses.
-->

# Kitbash

A Home Assistant custom integration that assembles entities from any
integration into whole HomeKit devices.

Home Assistant's own HomeKit bridge maps one entity to one accessory. Kitbash
builds one **device** from several entities instead: a ceiling fan's motor and
light become one tile in the Home app, and a set of smart plugs become one power
strip. Each device runs on Kitbash's own HAP-python driver and pairs with the
Home app on its own, with its own code.

Entities can come from anywhere. A `number`, `input_number`, `select`,
`switch` or `input_boolean` can stand in for a native fan speed, direction,
oscillation or mode (the form lists what each part accepts), with the values you
pick in the form.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/ceiling-fan-dark.png">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/ceiling-fan-light.png" width="440" alt="A Kitbash ceiling fan as the Home app draws it: a tile for the whole device, a small tile for the fan and one for the light, and the opened view with a fan speed slider and a light brightness slider">
  </picture>
</p>

## Words used here

A **device** is one pairing with the Home app: one code, one tile. An
**accessory** is a thing inside a device: a Fan, a Light, a Thermostat, an
Outlet or a Switch. A device holds up to 16 accessories.

## What you can build

| Type | Filled from | The Home app shows |
|---|---|---|
| Fan | A `fan` entity, or a `switch` or `input_boolean` as the power, with an optional speed, oscillation, direction and Manual / Auto | A speed slider (always a percentage), a Direction button, and on the settings page Manual / Auto and Oscillate |
| Light | A `light` entity, or a `switch` or `input_boolean` as the power with up to four `number` or `input_number` entities for brightness, hue, saturation and color temperature | An on/off knob that is a slider where the light dims, with hue, saturation and color temperature where the light or your numbers provide them |
| Thermostat | A `climate` entity, or a mode `select` with numbers and a temperature sensor, or a power `switch` with a target `number` | The dial, the current reading (orange while heating, blue while cooling), and a mode menu of the modes you filled: Off, Heat, Cool and Auto |
| Outlet | One `switch` or `input_boolean` per outlet | A power button per outlet in the opened view (round when an Outlet comes first in the device); the Home app sorts outlets by name |
| Switch | One `switch` or `input_boolean` per switch | A flip switch (round when an Outlet comes first in the device) |

Pick the device and Kitbash fills each part it can find by name or feature, and
the form lists every entity that could fill the rest. A part you leave off is not
drawn in the Home app. A Thermostat needs at least a Heat or a Cool mode.

### A device of several accessories

Add another accessory to the same device, up to 16. A ceiling fan is
a Fan and a Light. The Home app shows one tile for the device, a count such as
"All On" or "2 On" on it, and the accessories as small tiles and as controls in
the opened view, the primary (the first one you add) first.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/thermostat-dark.png">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/thermostat-light.png" width="440" alt="A Kitbash Thermostat as the Home app draws it: the tile with the reading and the opened view with the dial and its mode menu">
  </picture>
</p>

Outlets and Switches work the same way. Several Outlets in one device make a
power strip, one row on the summary page. A Switch is shown as an Outlet when
the device holds two or more accessories and every one is a Switch or an Outlet.
Otherwise it is shown as a Switch.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/outlet-strip-dark.png">
    <img src="https://raw.githubusercontent.com/frozenmartini/kitbash/main/protected-assets/outlet-strip-light.png" width="440" alt="Three Kitbash Outlets as one power strip in the Home app: the tile with the power strip icon and the opened view with a round power button per outlet">
  </picture>
</p>

## Requirements

- Home Assistant 2026.9 or later.
- `HAP-python` 5.0.0 or later and `PyQRCode`, which Home Assistant installs
  from the manifest.
- The Home Assistant host must be reachable from your iPhone or home hub on the
  local network. Each device listens on its own TCP port, starting at 21200,
  and announces itself over mDNS.

## Install

**HACS:** search for Kitbash, download it, and restart Home Assistant.

**Manual:** copy `custom_components/kitbash/` into your Home Assistant
`config/custom_components/` folder and restart Home Assistant.

## Add a device

1. Go to *Settings → Devices & services → Add integration → Kitbash*.
2. Give the device a name, pick the **Device type**, and choose the Home
   Assistant device it is built from (or pick one of its entities directly).
3. Review the accessory's settings. Kitbash has filled what it could find; change
   any of it, switch parts on or off, and press *Next*.
4. The summary page shows the device as the Home app will draw it. Use
   *Add another accessory* for more, then *Save*.
5. A notification shows a QR code and the HomeKit setup code. In the Home app
   choose *Add Accessory*, scan the code or choose *More options…*, pick the
   device and enter the code.

## Changing a device

Use *Configure* on the device's entry. Its pairing is kept: the Home app
follows the change at once, with no new code. Two changes cost you something in
the Home app, and Configure says so before you save:

- **A Thermostat's lowest or highest temperature.** The Home app does not redraw
  a changed dial range. After saving, remove the device in the Home app and add
  it again with its code (this loses its room and scenes).
- **A Switch that changes between Switch and Outlet** (because the device gained
  or lost another type of accessory). That control loses its scenes and its
  Display As setting in the Home app. Its name is kept.

Deleting the entry and adding it again makes a new device, paired from scratch.

## Limitations

- Kitbash creates no Home Assistant control entities. What you build is the
  device in the Home app, plus two diagnostic entities per device: the *Last
  HomeKit write* sensor and the *Report Log* switch.
- Each device is paired separately. Kitbash does not run a bridge.

## Troubleshooting

### Report Log

If a device does not do what you expect, turn on its **Report Log** switch (on
the device's page, under diagnostics), reproduce the problem, and turn it off.
Kitbash writes everything that passed between the Home app and Home Assistant
into one file under `config/custom_components/kitbash/reports/`: what the Home
app read or changed, the calls Kitbash made for it, the state changes it passed
back to HomeKit, and Kitbash's own warnings. The first line says which versions
and which devices were running.

The file is made to be attached to an issue. Names and entity ids are masked: the
first character stays, every other character becomes `*` (an entity id keeps
its domain, and underscores, dots and trailing digits stay, so
`fan.living_room_fan` reads `fan.l*****_****_***`). The name of the device whose
switch you turned on is written in the clear, the controller's address is
always `xxx.xxx.xxx.xxx`, and pairing codes are never recorded.

Turning the switch on starts a new file; a Home Assistant restart carries on in
the same one, and a file over 8 MB continues in a second part. Kitbash never
deletes a report. **A HACS update or reinstall replaces the integration's
folder and deletes any report still in it**, so move a report out before
updating if you want to keep it.

### Dev mode

For a full trace with nothing masked, add this to `configuration.yaml` and
restart Home Assistant:

```yaml
kitbash:
  dev_mode: true
```

A new file `kitbash-<date>-<time>.jsonl` is written at each Home Assistant
start, under `config/kitbash/logs/`. It changes nothing about how your devices
behave. It is not masked, so check it before you share it, and turn it off when
you are done: the files are never rotated.

## Upgrading from 0.1

Version 0.1 had a Fan and a Ceiling fan as the only kinds, one entry each. Those
entries do not load in 0.5. Delete each one in *Settings → Devices & services*,
add the device again with the Fan type (and a Light for a ceiling fan), and pair
it again in the Home app.

## License and trademarks

Kitbash's source code is licensed separately from its documentation and branding.

- The [source code is licensed under the GNU General Public License, version 3 only](LICENSE)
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
