# Getting started

<!-- toc -->
**User guide**

<details open>
<summary><b>Getting started</b> (this page)</summary>

- [How Kitbash works](#how-kitbash-works)
- [Requirements](#requirements)
- [Install](#install)
- [Add a device](#add-a-device)
  - [Choose a name, type and source](#choose-a-name-type-and-source)
  - [Set up the accessory](#set-up-the-accessory)
  - [Review and save your device](#review-and-save-your-device)
- [Pair it with the Home app](#pair-it-with-the-home-app)
  - [Recover a dismissed notification](#recover-a-dismissed-notification)
- [Change a device](#change-a-device)
  - [Changes that affect the Home app](#changes-that-affect-the-home-app)
  - [Missing entities and older devices](#missing-entities-and-older-devices)
- [Remove a device](#remove-a-device)
- [License and trademarks](#license-and-trademarks)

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

## How Kitbash works

Kitbash brings Home Assistant entities together in Apple's Home app. Take a ceiling fan with a light, a speed control and a direction switch. Home Assistant's own HomeKit Bridge shows each entity as a separate accessory, so you need to know which tiles go together. Kitbash gives the ceiling fan one tile with all its controls.

A **device** is one thing you pair with the Home app. Each device has its own setup code, network port and tile. An **accessory** is one part of that device. The ceiling fan has two accessories, a Fan and a Light. You can mix any types in one device: a bedside device might have a Thermostat, a Fan and two Outlets. [Device types](device_types.md) lists every type.

You can put up to 16 accessories in a device. The first is called the **primary** accessory. It determines the tile's icon. When you open the tile, its control comes first after any Thermostat dial. [“The primary accessory”](several_accessories.md#the-primary-accessory) explains how this works when you combine several accessories.

Kitbash publishes each device independently. It neither runs a bridge nor adds devices to Home Assistant's HomeKit Bridge. You can pair as many devices as you like, and you can change, remove or pair one again without affecting the others.

## Requirements

You need **Home Assistant 2026.9 or later.** From 2026.11, forms can hide fields that do not apply to your choices. On 2026.9 and 2026.10, you see the same pages as plain forms with every field visible.

Your iPhone, iPad or home hub needs to reach Home Assistant. Each device announces itself on the local network using mDNS, which Apple calls Bonjour. The Home app uses that announcement to find the device and connects to its TCP port. Use the same network as Home Assistant, or a network that passes both the announcements and the TCP connections through.

When you save a device, Kitbash gives it the lowest port from 21200 upwards that no other Kitbash device holds and no other program is using. The device keeps that port.

Kitbash lists Home Assistant's `http`, `network` and `zeroconf` integrations as dependencies. They come with a normal installation. When Home Assistant loads Kitbash, it installs two Python packages for you. HAP-python 5.0.0 or later connects Kitbash to HomeKit. PyQRCode draws the QR code in the pairing notification.

## Install

On Home Assistant 2026.11 or later, you can install Kitbash from the built-in Marketplace.

[![Open this repository in the Marketplace on your Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=frozenmartini&repository=kitbash&category=integration)

1. Select the button above if you have [My Home Assistant](https://my.home-assistant.io/) set up in your browser. You can also open **Settings**, choose **Marketplace** and search for **Kitbash**.
2. Select **Install**.
3. Restart Home Assistant.

The Marketplace replaced HACS in Home Assistant 2026.11. You can no longer install HACS on that version or later. If you already have HACS on an older version, open it, search for **Kitbash**, download the integration and restart Home Assistant.

To install Kitbash by hand, copy `custom_components/kitbash/` from the repository into the `custom_components/` folder of your Home Assistant configuration. The resulting path should be `config/custom_components/kitbash/`. Restart Home Assistant.

## Add a device

After the restart, go to *Settings → Devices & services → Add integration → Kitbash*. The **New device** page opens. Your first accessory starts the device. You can add others in the same Home Assistant dialog before you save.

### Choose a name, type and source

1. Enter a **Name** if you want to choose what appears on the tile. You can use up to 64 characters. This also names the first accessory unless you add several Outlets or Switches together. In that case, **Name** names the device and each accessory takes its own entity's name.
2. Choose a **Device type**. The list starts on "Kitbash". Until you choose Fan, Light, Thermostat, Outlet or Switch, the pickers are grey and show the Kitbash logo. Once you choose a type, you see a picture of its tile and can use the pickers.
3. Select either **Choose device** or **On/Off entity**. The first lists Home Assistant devices with the type's own kind of entity, such as a light for a Light. The second lists individual entities eligible as a starting point for the type, including switches. Once you fill one picker, the other turns grey.

If you leave **Name** empty, Kitbash uses the name of the entity the first accessory is built on. It uses the Home Assistant device's name for an Outlet or Switch picked by device, or for a Thermostat built without a climate entity.

The entities that supply an accessory's controls are its *sources*. When you choose a Home Assistant device, Kitbash looks through its entities and those of its child devices. When you choose an entity, Kitbash looks up its device and does the same search.

Kitbash uses entity types, features and names to fill in the parts it recognises. If two entities could equally well fill a part, Kitbash leaves it empty for you to choose on the next page. You choose what written values mean, such as which option means "Off".

For a Thermostat only, pressing Next after choosing a device can bring you back to this page with an extra dropdown under **Choose device**.

If **Climate** appears, Kitbash found several climate entities and selected the first unused one. You can choose another.

If **Power switch** appears, Kitbash needs you to choose which switch controls the power. It leaves the field empty to avoid turning the wrong thing on or off. Make your selection and press Next again. [“What you can build it from”](thermostat.md#what-you-can-build-it-from) under “Thermostat” explains when a power switch needs this extra step.

| Message | When it appears |
|---|---|
| "Pick a device type." | **Device type** still shows Kitbash. |
| "Pick a device or an entity." | You chose a type and left both source pickers empty. |
| "No fan found in these entities." | Your choice has no source the type can use. The message names the missing kind of entity. For a Light it reads "No light found in these entities." For an Outlet or Switch it reads "No switch found in these entities." |
| "Already in this device." | Another accessory in this device already uses the entity you chose. |
| "Pick the power switch." | You pressed Next again without choosing a switch in **Power switch**. |

### Set up the accessory

On **Accessory settings**, you can see which parts Kitbash found and choose entities for any parts it could not identify. Fill the required pickers before continuing. An optional part has a switch. Turn it off to leave its control out of the Home app.

The picture at the top shows how the accessory will look in the Home app. It updates when the page opens again. On a Fan, Light or Thermostat, a red ring marks a part that needs your attention. Outlets and Switches have no rings.

To discard the accessory, open the collapsed **Remove** section at the bottom, turn on **Remove this accessory** and press **Next**.

Some types also have an **Accessory values** page where you choose values or enter names.

When you press Next, Kitbash checks the accessory by building it as it will appear in the Home app. If it finds a problem, it adds nothing and reopens the page with a red message. A field may say "Pick a value.", "Pick an entity." or "Pick Heat or Cool." A message that applies to the whole page appears at the top, such as "Turn on or pick at least one outlet." Each type supplies its own messages.

### Review and save your device

After the last settings page, you reach **Your device**. This summary page is a menu. Its picture shows the tile and the controls you see when you open it. With one accessory, you see that accessory's own controls. With several, you also see the small tiles, and the main tile usually shows a count such as "All On" or "2 On". [“Order and rows in the opened view”](several_accessories.md#order-and-rows-in-the-opened-view) explains the control order.

An italic line above the device name reports changes, such as "Light added.", "Light removed." or "2 Outlets added." If a suggested entity cannot be used for that type, the line starts with "Not added:" and tells you why.

The menu lists accessories in device order. Each row shows the type and, below it, the Home Assistant device's name. An entity with no device shows its own name.

Open a row to change or remove the accessory. Your change takes effect in the summary only after you press Next on its settings page.

Two or more Outlets share a row such as "Outlet × 2". Switches group the same way under "Switch × 2". The number tells you how many you can edit together.

A **＋ Add {type}: {name}** suggestion opens settings with an unused light or fan already selected. Kitbash looks on the Home Assistant devices your accessories use, so a ceiling fan's light can appear here. Lights come before fans. Hidden and disabled entities are left out. The second line reads "From" followed by the device and entity. The name in the row is the entity's own, without the device's name in front, so it fits one line on a phone.

After those suggestions, **＋ Add switch from device** appears if Kitbash finds switches or presets you can still add. A preset is a named setting you can select, such as a fan mode. It looks on the same devices for switches, buttons, input buttons, scenes, dropdown options, climate presets and fan presets. It also finds scenes that use an accessory's entity and scripts that use an accessory's entity or its device. A climate or fan used by an accessory can supply presets even if it belongs to no Home Assistant device. The line under the row says what it found, such as "Found here: climate, fan and dropdown presets, setting switches", naming only the kinds there are.

Kitbash skips hidden and disabled entities. It also skips dropdowns, switches, buttons and scenes on those devices if Home Assistant marks them as configuration or diagnostic, or if another accessory already uses them. A climate or fan can still supply a separate Switch for each preset. For example, a Fan with presets keeps the suggestion available until all its presets have been added or the device is full.

The menu shows at most four suggestion rows, including **＋ Add switch from device**. That row stays until you have added everything it offers or reached 16 accessories. Open it to choose presets and plain switches on one page. [“Presets”](switch.md#presets) in “Switch” explains what you can choose.

To add another accessory to the same device, select **＋ Add another accessory**. It takes you back to the source pickers. The page is now called **Add an accessory**. It asks for **Accessory type** in place of **Device type** and omits **Name** because the device already has one. At 16 accessories this row and all suggestions disappear.

Select **Save** to create the device and publish it to HomeKit. If saving fails, the summary reopens with "Not saved:" and the reason. The device must contain one to 16 accessories. HomeKit allows 100 parts per device, including two for the device's own information. Each accessory uses one more, so you reach the 16-accessory limit first.

Kitbash compares accessory names without regard to capital letters. Each accessory in the device needs a different name. If a second accessory has the same name, Kitbash adds its type once, as in "Heater outlet". A third with that name prevents saving and gives the message "Not saved: Use a different name for each accessory."

When you save successfully, the dialog closes. Home Assistant creates the device and its two diagnostic entities, and Kitbash publishes it on its own port. If you add the first device just after a restart, the notification can take a moment because publishing waits for Home Assistant to finish starting.

## Pair it with the Home app

Open the bell in Home Assistant's sidebar. An unpaired device has a persistent notification titled **Kitbash HomeKit pairing**. It reads "{name} is ready to pair" and tells you how to scan the QR code or enter the setup code through *More options…*. The setup code appears in large type above the QR code.

1. Open the notification on a screen you can point your camera at, such as a computer or tablet.
2. Open the Home app on your iPhone or iPad, tap **+** and choose **Add Accessory**.
3. Scan the QR code. If you cannot scan it, choose **More options…**, find the device by name in the list of nearby accessories and enter the setup code.
4. If the Home app says the accessory is not certified for HomeKit, choose to add it anyway. This warning is expected for Kitbash software running on your own network.
5. Choose a name and room for the device. If it has several accessories, the Home app also asks for their individual names and rooms. You can change all of these in the Home app later.

Once pairing succeeds, Kitbash removes the notification and stops making its QR code available. A paired device has no pairing notification. Kitbash remembers accessory names you change in the Home app across Home Assistant restarts. For an Outlet or a Switch, it also copies the new name into the device's settings, as described in [“Outlet names”](outlet.md#outlet-names). Removing the device from the Home app clears the remembered names.

### Recover a dismissed notification

A dismissed notification has no saved copy or button to bring it back. For an unpaired device, restart Home Assistant or reload the device. To reload, open its entry under *Settings → Devices & services → Kitbash*, open the three-dot menu and choose **Reload**. Saving a change in Configure also reloads it.

Each time the device starts, including after a reload, Kitbash makes a new setup code. Removing a paired device from the Home app also brings back the notification, this time with the code from its most recent start. Use the notification you see now. An older QR code stops working as soon as a newer notification appears.

## Change a device

Go to *Settings → Devices & services → Kitbash*, open the device's entry and choose **Configure**. The **Your device** summary opens with your saved accessories. Open a row to edit an accessory, choose **＋ Add another accessory** to add one or use **Remove** in the accessory's settings to take one away. Configure cannot rename the device.

Choose **Save** when you are ready. The row reads "Saves the changes; the device stays paired". If you changed nothing, the dialog closes immediately. Otherwise Kitbash republishes the device with the same identity and port. The Home app picks up the changes within moments without a new setup code. It keeps the room, name and scenes of controls that remain as they were.

### Changes that affect the Home app

If a Thermostat's lowest or highest dial temperature changes, the summary says "Thermostat · {device}: its temperature range changed. After Save, remove this device in the Home app and add it again with its code." The Home app keeps drawing the old dial even if you close the app or restart the phone, and it will not send values outside the new range. Save, remove the device in the Home app and pair it again with its code to get the new dial. The device loses its room and scenes in the process.

If a saved Switch changes type, the summary says "{row}: changes to Outlet in the Home app after Save. Scenes that use it must be set again." It uses "Switch" for a change in the other direction and "them" if the row contains several accessories. [“When a Switch is shown as an Outlet”](switch.md#when-a-switch-is-shown-as-an-outlet) explains which combinations cause the change and what happens to scenes and Display As.

### Missing entities and older devices

| Message | What to do |
|---|---|
| "{Type} · {name}: its entity is gone. Remove it and add it again." | The source the accessory was built on no longer exists. Remove the accessory and add it again. |
| "{row}: an entity is gone, open it to pick again." | One part lost its entity. Open the row and choose a replacement, or remove the accessory. Until then, Save gives "Not saved: … still has an entity that is gone." |
| "{Type} · {name}: an entity is disabled or not loaded. Turn it on to change this accessory." | Home Assistant currently has an entity switched off. Kitbash keeps the accessory as saved. You can edit it once the entity is back. |
| "To change this device, delete it and add it again." | Configure cannot open this device as stored by an older version. Delete it, add it again and pair it as a new device. |

## Remove a device

1. In the Home app, open the device, go to its settings and choose **Remove Accessory**. Kitbash sees that the last controller has left and shows the pairing notification again.
2. In Home Assistant, go to *Settings → Devices & services → Kitbash*, open the three-dot menu on the device's entry and choose **Delete**.

Home Assistant removes the device and its two diagnostic entities. Kitbash stops publishing it, removes any pairing notification and deletes its pairing, saved names and last values. If you add it again, it gets a new identity and setup code and needs a new pairing.

Removing it in the Home app first keeps you from leaving a tile behind. If you delete the Home Assistant entry first, the Home app keeps a tile that no longer works. Remove that tile in the Home app.

## License and trademarks

Kitbash's source code is licensed under the GNU General Public License, version 3 only (GPL-3.0-only). The full text is in the file `LICENSE` in the repository.

The README, the Kitbash icon and branding in `custom_components/kitbash/brand/`, and everything in `protected-assets/` are not licensed under the GPL-3.0. The file `NOTICE.md` in the repository says what you may do with them.

Apple and HomeKit are trademarks of Apple Inc. Kitbash is not affiliated with, authorised by, or endorsed by Apple Inc.

<!-- nav -->

---

Next: [Device types](device_types.md)
<!-- /nav -->
