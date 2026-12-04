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

## Mapped devices

- **Storage:** a new Store `levoit_esphome.devices` holding
  `{id, kind, device_id, title, controls}`.
- **Suggestions:**
  - fan → `fan.fan`;
  - sensor device_class pm25, pm1 or pm10 → the PM roles;
  - humidity and temperature → those roles;
  - problem or moisture binary sensors → tank candidates;
  - switches by name → display and child lock;
  - and so on.
- **The device list** shows mapped devices next to Levoit devices, with a
  `kind` and without firmware fields. Model-specific behaviour never
  applies to them.
- **Renames and removals:** the mapping follows entity registry updates,
  and a role whose entity is gone shows as unmapped.
- **What a mapped device gets:** device page sections for the roles it has;
  cards and history; group membership (purifier groups now, humidifier
  groups when they come). Not updates, firmware or onboarding.
- **Panel flow:**
  1. "Add a device".
  2. Pick an HA device, from those with a fan or humidifier entity that are
     not Levoit ESPHome devices and not this integration's own.
  3. Pick the kind.
  4. Review the suggested roles and confirm.

  The mapping can be edited later.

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

1. The contract table and required-role checks in code, with no behaviour
   change.
2. The mapped device store and its websocket CRUD.
3. Mapped devices in the device list and `_device_dict` with `kind`; the
   panel uses `kind`.
4. Suggestion rules.
5. Panel mapping flow.
6. Groups accept mapped purifiers (a test only, if PR 3 already covers it).
7. Mapped humidifiers with `humidifier.humidifier`.
8. User docs (`docs/entities.md` and a new page).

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
