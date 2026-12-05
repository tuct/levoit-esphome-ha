# Design: our purifier and humidifier, and mapping any device onto them

Status: draft for discussion
[#87](https://github.com/tuct/levoit-esphome-ha/discussions/87). Nothing
here is implemented yet.

## Why

Discussion #87 is about room climate: groups, rooms, windows, heating, A/C.
All of it needs one thing first: a clear idea of what "a purifier" and "a
humidifier" are in this integration, and a way for any device, not only a
Levoit running ESPHome, to become one.

- **Home Assistant's entities are thin.** A purifier is a `fan` entity
  (power, speed, preset modes). A humidifier is a `humidifier` entity
  (power, target, current humidity, mode, action).
- **A real purifier has more:** filter life, a timer, the display, child
  lock, PM sensors, CADR. A real humidifier has tank empty or removed, mist
  level, warm mist, temperature. In HA these are loose entities on a device.
- **This integration already builds the richer object for Levoit devices,**
  automatically: one purifier or humidifier with a device page, cards,
  history and groups.
- **Goal:** adding any other purifier or humidifier (another brand, a Levoit
  on VeSync) should be as easy as possible, by mapping its fan, sensors,
  switches and so on onto that same object. Groups and rooms then work on
  Levoit and mapped devices alike.

Decided so far:
- **Mapping:** the user picks an HA device and a kind. Roles are suggested
  from domain and device_class, and the user confirms or corrects each one.
- **What a mapped device gets:** the same device page, dashboard cards,
  history and group membership as a Levoit device. Firmware and updates stay
  Levoit-only.
- **Role keys:** today's keys stay (`fan.fan`, `sensor.pm25`,
  `text_sensor.timer_duration_remaining`, …), so nothing has to migrate.
- **Features:** what only some models have (Self clean, Drying, Warm mist,
  the cleaning reminder, …) becomes a named feature in the contract: a
  group of roles with a section on the device page. A mapped device gets a
  feature by mapping its entities to the feature's roles.
- **Custom sections:** an entity that no role covers still gets a place on
  the device page, in a section the user names and fills. Levoit devices
  can have them too.

## How it works today

- **The object is already a role map.**
  - `controls.py` `DEFAULT_NAMES` has about 80 role keys; `match_controls`
    turns them into `{role: entity_id}` per device by entity name (the
    Device Builder config names, otherwise the defaults plus
    `MODEL_NAMES`).
  - `websocket.py` `_device_dict` sends `controls`, `model` and `supported`
    to the panel.
- **The panel renders its sections from that map.** Only about 11 places
  branch on the model (Eleva AQI index, Everest Turbo, timer quirks).
  Purifier vs humidifier is decided by `isHumidifier(model)`, so a mapped
  device needs an explicit `kind`.
- **Groups read the same map.** `groups.py` `levoit_fans()` builds group
  members from each device's `fan.fan`, PM sensors and CADR. A mapped
  purifier in the device list becomes a group member with no extra
  third-party code. The editor's "Other fans: Coming later" row is answered
  by mapping.
- **The device record is ESPHome-bound.** `coordinator.py` `LevoitDevice`
  has mac, ESPHome device id, components, firmware and channel. Mapped
  devices need their own record type, shown in the same device list.
- **The humidifier entity is synthesized** (`humidifier.py`) from the map
  for the four Levoit humidifiers. A mapped humidifier usually has its own
  HA `humidifier` entity, which needs a role of its own (new key, for
  example `humidifier.humidifier`).
- **Special features are already sections that follow the map.** A section
  shows when its roles are matched, whatever the model: `_selfCleanSection`
  returns nothing without `switch.self_clean`, and `_section` drops a
  section with no rows. What is model-bound is the text (Self clean's "12
  minutes" is the Vital Pet Pro's) and a few branches that are no role at
  all: the top speed named Turbo (Eleva 300X, Everest Air) and a timer that
  can be set only while the unit is on (OasisMist 450S, Classic 300S, Vital
  Pet Pro).
- **The row helpers are generic by domain.** `_toggle`, `_choices`,
  `_stepper`, `_slider` and `_readout` draw a switch, select, number or
  sensor; they take a role key, not an entity id.

## The gap

| Purifier | HA `fan` covers it |
|---|---|
| Power, speed, preset modes | yes |
| Air quality: PM1, PM2.5, PM10, AQI level and index, TVOC | no |
| Filter: life %, low, lifetime, reset, CADR | no |
| Timer: set, remaining | no |
| Display, child lock, night light, light detect, mute | no |
| Auto, sleep and quiet settings | no (model-specific) |
| Cover open, error | no |

| Humidifier | HA `humidifier` covers it |
|---|---|
| Power, target, current humidity, mode, action | yes |
| Mist level and speeds (through the fan) | no |
| Warm mist | no |
| Tank empty, tank removed, drying | no |
| Temperature | no |
| Timer, display, night light, cleaning reminder | no |

The problems:
1. **The object is implicit.** It exists only as role keys the panel reads.
   Nothing says which roles a purifier must have, which are optional, or
   what each role means.
2. **Only Levoit devices running ESPHome can become one.**
3. **A device cannot be mapped by hand.**
4. **Groups, rooms and automations (#87) need one contract** for every
   device.
5. **Special features have no name.** Self clean or Drying exist only as
   loose role keys of the Levoit model that has them, and what a device can
   do beyond every role (a UV lamp, an ionizer, another brand's auto clean)
   has no place on the page at all.

## The contract

One table per kind, generated from `DEFAULT_NAMES`.
- **Columns:** role key, HA domain, required or optional, meaning (unit,
  which states count as on, accepted units such as timer in h, min or s,
  filter in %), and the page section that uses it.
- **Required:**
  - purifier: `fan.fan`;
  - humidifier: `humidifier.humidifier`, or `fan.humidifier` with
    `number.humidity_target`.
- **Levoit-only roles** (auto-mode internals, quiet period, MCU versions)
  are marked as not offered for mapping.

## Features

A feature is a named group of optional roles with its own section on the
device page.
- **Main role:** each feature has one. The mapping offers the other roles
  once it is set, and the section shows when it is mapped. The other roles
  add rows.
- **Text:** a hint written for one model (Self clean's 12 minutes at speed 1)
  stays with that model. A mapped device gets the plain row.
- **Levoit-only features** configure Levoit firmware and are not offered for
  mapping.

| Feature | Kind | Main role | Other roles | Levoit models today | Mappable |
|---|---|---|---|---|---|
| Self clean | purifier | `switch.self_clean` | `sensor.self_clean_remaining`, `binary_sensor.self_clean_paused` | Vital Pet Pro | yes |
| Vent angle | purifier | `number.vent_angle` | | Everest Air | yes |
| Automatic | purifier | `select.auto_mode` | room size numbers, `switch.adaptive_start`, `switch.dynamic_manual` | most Levoit purifiers | no |
| Sleep profile and quick clean | purifier | `select.sleep_preference` | sleep, quick clean and daytime numbers and switches | Vital 200S | no |
| Quiet period | purifier | `switch.quiet_period` | trigger, start, end, `binary_sensor.quiet_active`, `switch.dynamic_sleep` | Eleva 300X | no |
| Warm mist | humidifier | `number.warm_level` | | OasisMist 450S, LV600S | yes |
| Drying | humidifier | `binary_sensor.dry_active` | `select.dry_level`, `switch.auto_dry_power_off`, `switch.auto_dry_water_empty` | Superior 6000S | yes |
| Night light (a `light`: on, brightness, colour as it supports them) | humidifier | `light.nightlight` | | OasisMist 450S | yes |
| Cleaning reminder | humidifier | `switch.cleaning_reminder` | `number.cleaning_interval`, `binary_sensor.cleaning_due`, `button.cleaning_done` | OasisMist 450S | yes |

The rest of the page (display and panel, timer, filter, water, info) stays
role by role, as today.

**Model behaviour as options.** The branches that are no role become
options on the device record, which a mapping can set:
- `top_speed_turbo`: the highest speed is named Turbo (Eleva 300X, Everest
  Air).
- `timer_needs_power`: a timer can be set only while the unit is on
  (OasisMist 450S, Classic 300S, Vital Pet Pro).

For Levoit devices they come from the model, as today.

## Custom sections

For what no role and no feature covers: an ionizer or UV lamp switch,
another brand's auto clean, a sensor someone added to their own ESPHome
config.
- **What:** sections on the device page, each with a title and rows. A row
  is an entity, a label (default: its name) and an optional hint. An auto
  clean with a time left is one section, *Auto clean*, with two rows.
- **Where:** after the feature sections, before Info.
- **Which devices:** mapped devices and Levoit devices alike, stored per HA
  device id. Rows take the device's own entities.
- **Rows by domain,** with the helpers the page already has:
  - `switch`: a toggle;
  - `number`: a slider, or a stepper when the range has few steps;
  - `select`: choices;
  - `button`: a button;
  - `sensor` and `binary_sensor`: a readout with its unit;
  - anything else: the state, opening Home Assistant's more-info dialog.
- **Not on cards and not in groups** at first.
- **Promotion:** when the contract later gets a role or feature for a
  custom row's entity, the page offers to move it there.

## Mapped devices

- **Storage:** a new Store `levoit_esphome.devices`, one record per HA
  device id:
  - mapped devices: `{id, kind, device_id, title, controls, options,
    custom}`;
  - Levoit devices: `{device_id, custom}` only, as their roles and options
    come from their config and model.
- **Suggestions:**
  - fan → `fan.fan`;
  - sensor device_class pm25, pm1 or pm10 → the PM roles;
  - humidity and temperature → those roles;
  - problem or moisture binary sensors → tank candidates;
  - switches by name → display and child lock;
  - entities by name → the main role of a mappable feature (clean, dry,
    warm, night light), always for the user to confirm;
  - and so on.
- **The device list** shows mapped devices next to Levoit devices, with a
  `kind` and without firmware fields. Model branches never apply to them:
  their options do.
- **Renames and removals:** the mapping follows entity registry updates,
  and a role whose entity is gone shows as unmapped.
- **What a mapped device gets:** device page sections for the roles and
  features it has, and its custom sections; cards and history; group
  membership (purifier groups now, humidifier groups when they come). Not
  updates, firmware or onboarding.
- **Panel flow:**
  1. "Add a device".
  2. Pick an HA device, from those with a fan or humidifier entity that are
     not Levoit ESPHome devices and not this integration's own.
  3. Pick the kind.
  4. Review the suggested roles and confirm: the required ones first, then
     the optional ones, then the features with their roles.
  5. Optionally, put entities that are still unused into custom sections.

  The mapping can be edited later. On a Levoit device's page, the same
  editor edits its custom sections only.

## Next on top (#87)

- **Humidifier groups:**
  - Auto pushes one target to every member, and each device regulates with
    its own humidity mode.
  - The per-model table covers all four Levoit humidifiers.
  - Prerequisite: `humidifier.py` calls its fan and target services without
    a context, so a group would mistake its own calls for a person's change.
- **Rooms as Home Assistant areas.**
- **Rules across devices:** windows, heating, A/C.

## PRs, in order

1. The contract table, the feature table and required-role checks in code,
   with no behaviour change.
2. The device store and its websocket CRUD, with custom sections.
3. Custom sections on Levoit devices: the row helpers take an entity id,
   the page draws the sections, and an editor fills them. Useful on its
   own, and it builds the generic rows mapped devices need.
4. Model branches as options (`top_speed_turbo`, `timer_needs_power`),
   filled from the model for Levoit devices.
5. Mapped devices in the device list and `_device_dict` with `kind`; the
   panel uses `kind`.
6. Suggestion rules, features included.
7. Panel mapping flow.
8. Groups accept mapped purifiers (a test only, if PR 5 already covers it).
9. Mapped humidifiers with `humidifier.humidifier`.
10. User docs (`docs/entities.md` and a new page).

Each PR comes with pytest tests, plus a `tests/*.mjs` test where it touches
the panel.

## Open questions

1. Exactly which roles are required per kind?
2. Which role units do we accept or convert (filter in days or %, timer in
   seconds, AQI scales)?
3. Later, may a role take an entity from another device, such as a room PM
   sensor?
4. A Levoit on VeSync: mapped by hand, or recognised automatically?
5. Philips: stays as it is, or becomes a mapped device?
6. Do custom rows belong on the cards, for example a toggle on the large
   card?
7. May a custom row take an entity from another device, such as a room
   sensor?
8. May a user correct a Levoit device's matched roles by hand, for entities
   whose names do not match?
