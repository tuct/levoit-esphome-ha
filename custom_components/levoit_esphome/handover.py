"""Stepping aside for Room Climate, which runs the device pages, cards and groups now.

Room Climate (tuct/room-climate-ha) took over the purifier groups, the
humidifier entities, the dashboard cards and the device pages. While a Room
Climate entry exists that is not disabled, this integration does not set
those up, so Room Climate can move their entities over with their entity ids
(its handover.py). It keeps the rest: Add device, the Device Builder and the
firmware updates.

* It decides at setup, and sets itself up again when that changes: a Room
  Climate entry added, deleted or disabled. Deleted or disabled, it takes the
  groups and humidifiers back, as they were stored before the handover.
* Without Room Climate a repair issue says where they are going: a later
  version removes them here.
* Room Climate reads the entity names from the devices' Device Builder
  configs through the `entity_names` service, and on its first start the
  purifier groups through `purifier_groups`, so it never opens this
  integration's storage itself.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .groups import STORAGE_KEY as GROUPS_STORAGE_KEY, STORAGE_VERSION as GROUPS_STORAGE_VERSION

if TYPE_CHECKING:
    from .coordinator import LevoitEsphomeCoordinator

ROOM_CLIMATE_DOMAIN = "room_climate"
ROOM_CLIMATE_URL = "https://github.com/tuct/room-climate-ha"
ISSUE_MOVING = "moving_to_room_climate"
SERVICE_ENTITY_NAMES = "entity_names"
SERVICE_PURIFIER_GROUPS = "purifier_groups"


@callback
def room_climate_runs(hass: HomeAssistant) -> bool:
    """Whether a Room Climate entry exists that is not disabled."""
    return bool(
        hass.config_entries.async_entries(
            ROOM_CLIMATE_DOMAIN, include_ignore=False, include_disabled=False
        )
    )


@callback
def async_follow_room_climate(
    hass: HomeAssistant, entry: ConfigEntry, handed_over: bool
) -> CALLBACK_TYPE:
    """Set the entry up again when Room Climate comes, goes or is disabled."""

    @callback
    def _changed(change: ConfigEntryChange, changed: ConfigEntry) -> None:
        if changed.domain == ROOM_CLIMATE_DOMAIN and room_climate_runs(hass) != handed_over:
            hass.config_entries.async_schedule_reload(entry.entry_id)

    return async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _changed)


@callback
def async_update_issue(hass: HomeAssistant, handed_over: bool) -> None:
    """Without Room Climate, say that the pages, cards and groups move there."""
    if handed_over:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_MOVING)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_MOVING,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_MOVING,
        learn_more_url=ROOM_CLIMATE_URL,
    )


@callback
def async_register_services(hass: HomeAssistant) -> None:
    """The entity_names and purifier_groups services (once, at integration setup)."""

    @callback
    def entity_names(call: ServiceCall) -> ServiceResponse:
        """MAC -> controls key -> entity name, from the devices' Device Builder configs."""
        devices: dict[str, Any] = {}
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            coordinator: LevoitEsphomeCoordinator = entry.runtime_data
            for device in coordinator.data.devices.values() if coordinator.data else ():
                if device.control_names:
                    devices[device.mac] = dict(device.control_names)
        return {"devices": devices}

    async def purifier_groups(call: ServiceCall) -> ServiceResponse:
        """The stored purifier groups, as saved: Room Climate makes rooms of them once."""
        store: Store[dict[str, Any]] = Store(hass, GROUPS_STORAGE_VERSION, GROUPS_STORAGE_KEY)
        data = await store.async_load() or {}
        return {
            "groups": list(data.get("groups", [])),
            "dismissed_areas": list(data.get("dismissed_areas", [])),
        }

    hass.services.async_register(
        DOMAIN, SERVICE_ENTITY_NAMES, entity_names, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
        DOMAIN, SERVICE_PURIFIER_GROUPS, purifier_groups, supports_response=SupportsResponse.ONLY
    )
