"""Device page: which entity is which setting, with and without a config."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.levoit_esphome.const import DOMAIN
from custom_components.levoit_esphome.controls import config_names
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import MAC, PURIFIER_CONFIG, FakeBuilder, add_esphome_device

NO_CONFIG_MAC = "de:ad:be:ef:00:02"


def _add_entities(hass: HomeAssistant, mac: str, entities: dict[str, str]) -> dict[str, str]:
    """ESPHome entities on the device with that MAC: 'domain.object_id' -> name.

    The device is found like the integration finds it: through its ESPHome
    config entry (registry lookups by connection are deprecated).
    """
    dev_reg = dr.async_get(hass)
    entry, device = next(
        (entry, device)
        for entry in hass.config_entries.async_entries("esphome")
        for device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
        if (dr.CONNECTION_NETWORK_MAC, mac) in device.connections
    )
    ids = {}
    for key, name in entities.items():
        domain, object_id = key.split(".", 1)
        entity = er.async_get(hass).async_get_or_create(
            domain,
            "esphome",
            f"{mac}-{domain}-{object_id}",
            device_id=device.id,
            config_entry=entry,
            original_name=name,
            suggested_object_id=object_id,
        )
        ids[key] = entity.entity_id
    return ids


async def _setup(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Levoit ESPHome", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _controls(client: Any, name: str) -> dict[str, Any]:
    await client.send_json_auto_id({"type": "levoit_esphome/device_controls", "name": name})
    msg = await client.receive_json()
    assert msg["success"], msg
    return msg["result"]


def test_config_names() -> None:
    """Names of levoit entities only, per key; the fan has no type."""
    config = {
        "fan": [{"platform": "levoit", "name": "Purifier"}],
        "light": [{"platform": "levoit", "type": "nightlight", "name": "Glow"}],
        "select": [
            {"platform": "levoit", "type": "auto_mode", "name": "Auto"},
            {"platform": "template", "name": "Other"},
        ],
        "text_sensor": [{"platform": "levoit", "type": "esp_version", "name": "ESP Version"}],
        # a time entity: `type` is the datetime kind, the key is `setting`
        "datetime": [
            {"platform": "levoit", "type": "TIME", "setting": "auto_clean_time", "name": "Clean At"}
        ],
        "api": {"encryption": {"key": "secret"}},
    }
    assert config_names(config) == {
        "fan.fan": "Purifier",
        "light.nightlight": "Glow",
        "select.auto_mode": "Auto",
        "text_sensor.esp_version": "ESP Version",
        "datetime.auto_clean_time": "Clean At",
    }


@pytest.mark.usefixtures("patch_sources")
@pytest.mark.parametrize("model", ["CLASSIC300S", "LV600S", "NEOCLASSIC650S", "OASISMIST450S"])
async def test_humidifier_model_sensor(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, model: str
) -> None:
    """The humidifiers on the levoit component are found by their model sensor."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass, "bedroom-humidifier", NO_CONFIG_MAC, "Bedroom", "1.8.0 esphome", model=model
    )
    await _setup(hass)
    client = await hass_ws_client(hass)

    result = await _controls(client, "bedroom-humidifier")
    assert result["model"] == model
    assert result["from_config"] is False


@pytest.mark.usefixtures("patch_sources")
async def test_without_config(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """No Device Builder config: the default names, older spellings and prefixes match."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass, "office-purifier", NO_CONFIG_MAC, "Office", "1.7.3+abcdef1 esphome", model="CORE300S"
    )
    ids = _add_entities(
        hass,
        NO_CONFIG_MAC,
        {
            "fan.fan": "Fan",
            "select.auto_mode": "Auto Mode",
            "number.timer": "Timer (min)",
            "sensor.pm25": "AQ - PM 2.5",
            # an older spelling, and an old config's device-name prefix
            "button.reset": "Reset Filter Stats",
            "switch.display": "office-purifier Display",
            "switch.other": "Something Else",
        },
    )
    await _setup(hass)
    client = await hass_ws_client(hass)

    result = await _controls(client, "office-purifier")
    assert result["supported"] is True
    assert result["model"] == "CORE300S"
    assert result["from_config"] is False
    controls = result["controls"]
    assert controls["fan.fan"] == ids["fan.fan"]
    assert controls["select.auto_mode"] == ids["select.auto_mode"]
    assert controls["number.timer"] == ids["number.timer"]
    assert controls["sensor.pm25"] == ids["sensor.pm25"]
    assert controls["button.reset_filter_stats"] == ids["button.reset"]
    assert controls["switch.display"] == ids["switch.display"]
    assert ids["switch.other"] not in controls.values()


@pytest.mark.usefixtures("patch_sources")
async def test_eleva_aqi(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """On the Eleva "AQI" is the index and "Air Quality Level" the level."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass, "eleva", NO_CONFIG_MAC, "Eleva", "1.7.3+abcdef1 esphome", model="ELEVA300X"
    )
    ids = _add_entities(
        hass, NO_CONFIG_MAC, {"sensor.aqi": "AQI", "sensor.level": "Air Quality Level"}
    )
    await _setup(hass)
    client = await hass_ws_client(hass)

    controls = (await _controls(client, "eleva"))["controls"]
    assert controls["sensor.aqi_index"] == ids["sensor.aqi"]
    assert controls["sensor.aqi"] == ids["sensor.level"]


@pytest.mark.usefixtures("patch_sources")
async def test_vital_pet_pro_page(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """The Vital Pet Pro: a purifier page, by the names in its tuct/levoit common.yaml."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass, "pet-purifier", NO_CONFIG_MAC, "Pet", "1.9.0 esphome", model="VITALPETPRO"
    )
    ids = _add_entities(
        hass,
        NO_CONFIG_MAC,
        {
            "fan.fan": "Fan",
            "select.auto_mode": "Auto Mode",
            "switch.display": "Display",
            "switch.child_lock": "Child Lock",
            "switch.mute": "Mute",
            "switch.self_clean": "Self Clean",
            "number.timer": "Timer",
            "number.filter_months": "Filter Months",
            "sensor.pm2_5": "PM2.5",
            "sensor.aqi": "AQI",
            "sensor.tvoc": "TVOC",
            "sensor.tvoc_level": "TVOC Level",
            "sensor.self_clean_remaining": "Self Clean Remaining",
            "sensor.filter_life": "Filter Life",
            "sensor.current_cadr": "Current CADR",
            "binary_sensor.filter_low": "Filter Low",
            "binary_sensor.self_clean_paused": "Self Clean Paused",
            "button.filter_reset": "Filter Reset",
            "select.auto_clean_mode": "Auto Clean Mode",
            "time.auto_clean_time": "Auto Clean Time",
            "number.auto_clean_after": "Auto Clean After",
            "sensor.filter_used_since_clean": "Filter Used Since Clean",
        },
    )
    await _setup(hass)
    client = await hass_ws_client(hass)

    result = await _controls(client, "pet-purifier")
    assert result["supported"] is True
    assert result["model"] == "VITALPETPRO"
    controls = result["controls"]
    assert "fan.humidifier" not in controls
    expected = {
        "fan.fan": "fan.fan",
        "select.auto_mode": "select.auto_mode",
        "switch.display": "switch.display",
        "switch.child_lock": "switch.child_lock",
        "switch.mute": "switch.mute",
        "switch.self_clean": "switch.self_clean",
        "number.timer": "number.timer",
        "number.filter_lifetime_months": "number.filter_months",
        "sensor.pm25": "sensor.pm2_5",
        "sensor.aqi": "sensor.aqi",
        "sensor.tvoc": "sensor.tvoc",
        "sensor.tvoc_level": "sensor.tvoc_level",
        "sensor.self_clean_remaining": "sensor.self_clean_remaining",
        "sensor.filter_life_left": "sensor.filter_life",
        "sensor.current_cadr": "sensor.current_cadr",
        "binary_sensor.filter_low": "binary_sensor.filter_low",
        "binary_sensor.self_clean_paused": "binary_sensor.self_clean_paused",
        "button.reset_filter_stats": "button.filter_reset",
        "select.auto_clean_mode": "select.auto_clean_mode",
        "datetime.auto_clean_time": "time.auto_clean_time",
        "number.auto_clean_after": "number.auto_clean_after",
        "sensor.auto_clean_filter_used": "sensor.filter_used_since_clean",
    }
    assert {key: controls.get(key) for key in expected} == {
        key: ids[name] for key, name in expected.items()
    }


@pytest.mark.usefixtures("patch_sources")
@pytest.mark.parametrize(
    ("misting", "mist", "tank"),
    [
        ("Humidifying", "Mist Level", "Tank Removed"),
        ("Misting", "Mist Output", "Water Tank Removed"),
    ],
)
async def test_neoclassic650s_page(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    misting: str,
    mist: str,
    tank: str,
) -> None:
    """The NeoClassic 650S by its entity names, the usual ones and those of tuct/levoit #277."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass,
        "bedroom-humidifier",
        NO_CONFIG_MAC,
        "Bedroom",
        "1.11.0 esphome",
        model="NEOCLASSIC650S",
    )
    names = {
        "fan.humidifier": "Humidifier",
        "light.nightlight": "Night Light",
        "switch.display": "Display",
        "select.auto_mode": "Auto Preference",
        "number.humidity_target": "Target Humidity",
        "number.timer": "Timer",
        "sensor.humidity": "Humidity",
        "sensor.temperature": "Temperature",
        "sensor.mist_level": mist,
        "text_sensor.timer_duration_remaining": "Timer Remaining",
        "binary_sensor.water_tank_empty": "Water Tank Empty",
        "binary_sensor.tank_removed": tank,
        "binary_sensor.humidifying": misting,
        "binary_sensor.target_reached": "Target Reached",
        "binary_sensor.cleaning_due": "Cleaning Due",
        "button.cleaning_done": "Reset Cleaning Reminder",
    }
    ids = _add_entities(
        hass,
        NO_CONFIG_MAC,
        {key.replace("text_sensor.", "sensor."): name for key, name in names.items()},
    )
    await _setup(hass)
    client = await hass_ws_client(hass)

    result = await _controls(client, "bedroom-humidifier")
    assert result["supported"] is True
    controls = result["controls"]
    assert "fan.fan" not in controls
    assert {key: controls.get(key) for key in names} == {
        key: ids[key.replace("text_sensor.", "sensor.")] for key in names
    }


@pytest.mark.usefixtures("esphome_devices", "patch_sources")
async def test_names_from_config(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, builder: FakeBuilder
) -> None:
    """With a config, its names win: renamed entities are found too."""
    builder.api.configs["bedroom-purifier.yaml"] = {
        **PURIFIER_CONFIG,
        "select": [{"platform": "levoit", "type": "auto_mode", "name": "Smart Mode"}],
    }
    ids = _add_entities(hass, MAC, {"select.smart_mode": "Smart Mode", "fan.fan": "Fan"})
    await _setup(hass)
    client = await hass_ws_client(hass)

    result = await _controls(client, "bedroom-purifier")
    assert result["from_config"] is True
    assert result["controls"]["select.auto_mode"] == ids["select.smart_mode"]
    assert result["controls"]["fan.fan"] == ids["fan.fan"]


@pytest.mark.usefixtures("patch_sources")
async def test_oasismist_page(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """The OasisMist 450S has a page: its fan, warm mist, night light and cleaning reminder."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass,
        "bedroom-humidifier",
        NO_CONFIG_MAC,
        "Bedroom",
        "1.9.0 esphome",
        model="OASISMIST450S",
    )
    ids = _add_entities(
        hass,
        NO_CONFIG_MAC,
        {
            "fan.humidifier": "Humidifier",
            "light.night_light": "Night Light",
            "number.warm_mist_level": "Warm Mist Level",
            "number.timer": "Timer",
            "switch.auto_off": "Auto Off",
            "binary_sensor.tank_removed": "Tank Removed",
            "binary_sensor.water_tank_empty": "Water Tank Empty",
            "switch.cleaning_reminder": "Cleaning Reminder",
            "number.cleaning_interval": "Cleaning Interval",
            "binary_sensor.cleaning_due": "Cleaning Due",
            "button.cleaning_done": "Cleaning Done",
        },
    )
    await _setup(hass)
    client = await hass_ws_client(hass)

    result = await _controls(client, "bedroom-humidifier")
    assert result["supported"] is True
    controls = result["controls"]
    assert controls["fan.humidifier"] == ids["fan.humidifier"]
    assert "fan.fan" not in controls
    assert controls["light.nightlight"] == ids["light.night_light"]
    assert controls["number.warm_level"] == ids["number.warm_mist_level"]
    assert controls["number.timer"] == ids["number.timer"]
    assert controls["switch.auto_off"] == ids["switch.auto_off"]
    assert controls["binary_sensor.tank_removed"] == ids["binary_sensor.tank_removed"]
    assert controls["binary_sensor.water_tank_empty"] == ids["binary_sensor.water_tank_empty"]
    assert controls["switch.cleaning_reminder"] == ids["switch.cleaning_reminder"]
    assert controls["number.cleaning_interval"] == ids["number.cleaning_interval"]
    assert controls["binary_sensor.cleaning_due"] == ids["binary_sensor.cleaning_due"]
    assert controls["button.cleaning_done"] == ids["button.cleaning_done"]


@pytest.mark.usefixtures("patch_sources")
async def test_superior_page(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """Superior 6000S: its own names for the water, cover and filter sensors, and drying."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass,
        "living-humidifier",
        NO_CONFIG_MAC,
        "Living",
        "1.9.0 esphome",
        model="SUPERIOR6000S",
    )
    ids = _add_entities(
        hass,
        NO_CONFIG_MAC,
        {
            "fan.fan": "Fan",
            "binary_sensor.water_level": "Water Level",
            "binary_sensor.cover_state": "Cover State",
            "binary_sensor.filter_state": "Filter State",
            "select.dry_level": "Dry Level",
            "switch.auto_dry_power_off": "Auto Dry (Power Off)",
            "sensor.timer_remaining": "Timer Remaining",
        },
    )
    await _setup(hass)
    client = await hass_ws_client(hass)

    result = await _controls(client, "living-humidifier")
    assert result["supported"] is True
    controls = result["controls"]
    assert controls["fan.fan"] == ids["fan.fan"]
    assert controls["binary_sensor.water_tank_empty"] == ids["binary_sensor.water_level"]
    assert controls["binary_sensor.cover_open"] == ids["binary_sensor.cover_state"]
    assert controls["binary_sensor.filter_low"] == ids["binary_sensor.filter_state"]
    assert controls["select.dry_level"] == ids["select.dry_level"]
    assert controls["switch.auto_dry_power_off"] == ids["switch.auto_dry_power_off"]
    # a sensor in hours there; the page reads its unit
    assert controls["text_sensor.timer_duration_remaining"] == ids["sensor.timer_remaining"]


@pytest.mark.usefixtures("patch_sources")
async def test_unsupported_model(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """Models without a page yet (Sprout here) say so; unknown device names fail."""
    hass.config.components.add("esphome")
    add_esphome_device(
        hass, "sprout", NO_CONFIG_MAC, "Sprout", "1.7.3+abcdef1 esphome", model="SPROUT"
    )
    _add_entities(hass, NO_CONFIG_MAC, {"fan.fan": "Fan"})
    await _setup(hass)
    client = await hass_ws_client(hass)

    assert (await _controls(client, "sprout"))["supported"] is False
    await client.send_json_auto_id({"type": "levoit_esphome/device_controls", "name": "nope"})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_found"


@pytest.mark.usefixtures("esphome_devices", "patch_sources")
async def test_admins_only(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, hass_read_only_access_token: str
) -> None:
    """Like the other panel commands: admins only."""
    await _setup(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": "levoit_esphome/device_controls", "name": "x"})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "unauthorized"
