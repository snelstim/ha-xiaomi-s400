"""Buttons for Xiaomi S400."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import S400ConfigEntry
from .coordinator import S400Coordinator
from .entity import S400Entity, scale_device_info


async def async_setup_entry(
    hass: HomeAssistant, entry: S400ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([SyncClockButton(entry.runtime_data)])


class SyncClockButton(S400Entity, ButtonEntity):
    """Sets the scale's clock, needed after changing its batteries."""

    _attr_translation_key = "sync_clock"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: S400Coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_sync_clock"
        self._attr_device_info = scale_device_info(coordinator)

    async def async_press(self) -> None:
        await self.coordinator.async_sync_clock()
