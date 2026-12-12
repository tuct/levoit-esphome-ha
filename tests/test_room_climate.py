"""Stepping aside for Room Climate: no groups, humidifiers or cards while it is set up.

Room Climate is a mock here: an entry that sets up nothing.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockModule,
    mock_config_flow,
    mock_integration,
    mock_platform,
)
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.levoit_esphome.const import DOMAIN
from custom_components.levoit_esphome.groups import STORAGE_KEY
from custom_components.levoit_esphome.handover import (
    ISSUE_MOVING,
    ROOM_CLIMATE_DOMAIN,
    SERVICE_ENTITY_NAMES,
    SERVICE_PURIFIER_GROUPS,
)
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.entity import entity_sources

from .conftest import MAC, add_esphome_device

HUMIDIFIER_MAC = "de:ad:be:ef:00:03"
GROUP_FAN = "fan.living_room"
GROUP_LEVEL = "sensor.living_room_level"
HUMIDIFIER = "humidifier.bedroom"
GROUP = {"id": "g1", "name": "Living room", "members": ["fan.bedroom", "fan.living"]}

pytestmark = pytest.mark.usefixtures("patch_sources")


class _RoomClimateFlow(config_entries.ConfigFlow):
    """Room Climate's config flow, there for its entry."""

    VERSION = 1


@pytest.fixture(autouse=True)
def room_climate(hass: HomeAssistant) -> Iterator[None]:
    """Room Climate is installed; its entry sets up nothing."""
    mock_integration(
        hass,
        MockModule(
            ROOM_CLIMATE_DOMAIN,
            async_setup_entry=AsyncMock(return_value=True),
            async_unload_entry=AsyncMock(return_value=True),
        ),
    )
    mock_platform(hass, f"{ROOM_CLIMATE_DOMAIN}.config_flow", None)
    with mock_config_flow(ROOM_CLIMATE_DOMAIN, _RoomClimateFlow):
        yield


async def _setup(hass: HomeAssistant, hass_storage: dict[str, Any]) -> MockConfigEntry:
    """A purifier, a humidifier and a stored group."""
    hass.config.components.add("esphome")
    add_esphome_device(hass, "bedroom-purifier", MAC, "Bedroom", "1.7.0+10361cc esphome")
    add_esphome_device(
        hass,
        "bedroom-humidifier",
        HUMIDIFIER_MAC,
        "Bedroom",
        "1.9.0 esphome",
        model="OASISMIST450S",
    )
    hass_storage[STORAGE_KEY] = {"version": 1, "key": STORAGE_KEY, "data": {"groups": [GROUP]}}
    entry = MockConfigEntry(domain=DOMAIN, title="Levoit ESPHome", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


def _runs(hass: HomeAssistant) -> set[str]:
    """Which of the moving entities this integration runs now."""
    return {GROUP_FAN, GROUP_LEVEL, HUMIDIFIER} & {
        entity_id for entity_id, info in entity_sources(hass).items() if info["domain"] == DOMAIN
    }


async def _subscribed(client: Any) -> dict[str, Any]:
    await client.send_json_auto_id({"type": "levoit_esphome/subscribe"})
    assert (await client.receive_json())["success"]
    return (await client.receive_json())["event"]


async def test_without_room_climate(
    hass: HomeAssistant, hass_storage: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """Everything as before, and a repair issue says where it is going."""
    await _setup(hass, hass_storage)
    assert _runs(hass) == {GROUP_FAN, GROUP_LEVEL, HUMIDIFIER}
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MOVING)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.WARNING
    client = await hass_ws_client(hass)
    assert (await _subscribed(client))["room_climate"] is False


async def test_steps_aside(
    hass: HomeAssistant, hass_storage: dict[str, Any], hass_ws_client: WebSocketGenerator
) -> None:
    """With Room Climate: no groups or humidifiers; the updates and the stored groups stay."""
    MockConfigEntry(domain=ROOM_CLIMATE_DOMAIN).add_to_hass(hass)
    entry = await _setup(hass, hass_storage)

    assert _runs(hass) == set()
    assert entry.runtime_data.groups.groups == {}
    assert hass_storage[STORAGE_KEY]["data"]["groups"] == [GROUP]  # for Room Climate to read
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MOVING) is None
    # the firmware stays here
    assert any(
        e.domain == "update"
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    )

    client = await hass_ws_client(hass)
    assert (await _subscribed(client))["room_climate"] is True
    for command in ({"type": "levoit_esphome/groups/list"}, {"type": "levoit_esphome/cards"}):
        await client.send_json_auto_id(command)
        assert (await client.receive_json())["error"]["code"] == "handed_over"


async def test_follows_room_climate(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    """Room Climate added: steps aside. Disabled or deleted: takes over again, same ids."""
    entry = await _setup(hass, hass_storage)
    assert _runs(hass) == {GROUP_FAN, GROUP_LEVEL, HUMIDIFIER}

    room_climate = MockConfigEntry(domain=ROOM_CLIMATE_DOMAIN)
    await hass.config_entries.async_add(room_climate)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.runtime_data.handed_over
    assert _runs(hass) == set()

    await hass.config_entries.async_set_disabled_by(room_climate.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert not entry.runtime_data.handed_over
    assert _runs(hass) == {GROUP_FAN, GROUP_LEVEL, HUMIDIFIER}

    await hass.config_entries.async_set_disabled_by(room_climate.entry_id, None)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _runs(hass) == set()

    assert await hass.config_entries.async_remove(room_climate.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _runs(hass) == {GROUP_FAN, GROUP_LEVEL, HUMIDIFIER}
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MOVING) is not None


async def test_entity_names(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    """Room Climate reads the names from the Device Builder configs, by MAC address."""
    entry = await _setup(hass, hass_storage)
    devices = entry.runtime_data.data.devices
    devices["bedroom-purifier"].control_names = {"fan.fan": "Purifier", "select.auto_mode": "Auto"}

    response = await hass.services.async_call(
        DOMAIN, SERVICE_ENTITY_NAMES, blocking=True, return_response=True
    )
    # devices without a config have no names to give
    assert response == {"devices": {MAC: {"fan.fan": "Purifier", "select.auto_mode": "Auto"}}}


async def test_purifier_groups(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    """Room Climate gets the stored groups from the service, not from the storage file."""
    await _setup(hass, hass_storage)
    response = await hass.services.async_call(
        DOMAIN, SERVICE_PURIFIER_GROUPS, blocking=True, return_response=True
    )
    assert response == {"groups": [GROUP], "dismissed_areas": []}
