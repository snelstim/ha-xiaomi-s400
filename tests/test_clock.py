"""Setting the scale's clock and reading its battery."""

from __future__ import annotations

import asyncio
import time
from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.xiaomi_s400.s400 import S400Session, ScaleEvent
from custom_components.xiaomi_s400.s400.miot import build_get_property, build_set_property, parse_message

from .fake_scale import FakeScale
from .test_integration import ADDRESS, BINDKEY, TOKEN_HEX, _entry, _hr_adv, no_bluetooth  # noqa: F401

COORD = "custom_components.xiaomi_s400.coordinator."
TOKEN = bytes.fromhex(TOKEN_HEX)


def record(ts: int, weight: int = 909, index: int = 7, user: int = 1, account: int = 1) -> str:
    return (
        f"{index},{account},{user},1,{weight},0,1,{ts},251,620,535,31,12,170,310,297,700,-10,-50,-40,11,1810,4,40,71,"
        "682,34,228,681,486,155,4890,4413"
    )


def test_property_messages() -> None:
    assert build_set_property(7, 2, 3, 5, 1796600000) == bytes.fromhex("0f20 0700 00 01 02 0300 0450") + (1796600000).to_bytes(4, "little")
    assert build_get_property(8, 12, 1) == bytes.fromhex("0920 0800 02 01 0c 0100")
    written = parse_message(bytes.fromhex("0b20 0700 01 01 02 0300 0000")).properties[0]
    assert (written.siid, written.piid, written.code) == (2, 3, 0)
    read = parse_message(bytes.fromhex("0e20 0800 03 01 0c 0100 0000 0110 01")).properties[0]
    assert (read.siid, read.piid, read.code, read.value) == (12, 1, 0, 1)
    refused = parse_message(bytes.fromhex("0b20 0800 03 01 0c 0100 fcff")).properties[0]
    assert (refused.code, refused.value) == (-4, None)
    assert parse_message(bytes.fromhex("0820 0800 03 01 0c 01")) is None


async def test_session_properties() -> None:
    scale = FakeScale(TOKEN)
    scale.battery = 2
    scale.stored = record(1790000000)
    session = S400Session(scale, TOKEN)
    await session.login()
    scale.send_csv("612,0")  # someone steps on meanwhile: must not get lost
    await session.sync_clock(1790000001)
    assert scale.clock == 1790000001
    assert await session.read_battery_level() == 2
    assert len(await session.request_offline_data()) == 1
    assert (await session.next_event(1)).weight_kg == 61.2
    scale.property_code = -4
    with pytest.raises(RuntimeError):
        await session.sync_clock(1790000002)
    scale.property_code = None
    with pytest.raises(TimeoutError):
        await session.read_battery_level(timeout=0.1)


async def setup(hass: HomeAssistant, persons=(("Dave", 1, "male"),), mode: str = "after"):
    entry = _entry(list(persons))
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"mode": mode})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, entry.runtime_data


def connected(scale: FakeScale):
    scale.disconnect = AsyncMock()

    async def connect(*args, **kwargs):
        return scale

    p = [
        patch(COORD + "establish_connection", side_effect=connect),
        patch(COORD + "close_stale_connections_by_address", AsyncMock()),
        patch(COORD + "bluetooth.async_ble_device_from_address", return_value=object()),
    ]

    class All:
        def __enter__(self):
            for x in p:
                x.start()

        def __exit__(self, *_):
            for x in p:
                x.stop()

    return All()


def entity(hass: HomeAssistant, entry, key: str) -> str:
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return next(e.entity_id for e in entities if e.unique_id == f"{ADDRESS}_{key}")


async def press(hass: HomeAssistant, entry) -> None:
    await hass.services.async_call("button", "press", {"entity_id": entity(hass, entry, "sync_clock")}, blocking=True)


async def session_with(coordinator, scale: FakeScale) -> None:
    coordinator._read_due = 0.0
    with connected(scale):
        await asyncio.wait_for(coordinator._async_session(object()), 5)


@pytest.mark.parametrize("persons", [(), (("Dave", 1, "male"), ("Asia", 2, "female"))])
@pytest.mark.parametrize("mode", ["after", "live"])
async def test_button_sets_clock(hass: HomeAssistant, mode: str, persons) -> None:
    entry, coordinator = await setup(hass, persons, mode=mode)
    coordinator._read_due = None
    first, scale = FakeScale(TOKEN), FakeScale(TOKEN)
    if mode == "live":
        # Already connected and idle: the button has to start a new connection.
        with connected(first):
            coordinator._async_tick()
            for _ in range(200):
                await asyncio.sleep(0.01)
                if coordinator.state.battery_level is not None:
                    break
            assert coordinator.state.connected and first.clock
    with connected(scale):
        await press(hass, entry)
        assert abs(scale.clock - time.time()) < 5
        await asyncio.sleep(0.3)
        assert coordinator.state.connected is (mode == "live")
        assert await hass.config_entries.async_unload(entry.entry_id)
    if mode == "live":
        first.disconnect.assert_awaited()


async def test_button_errors(hass: HomeAssistant) -> None:
    entry, coordinator = await setup(hass)
    with (
        patch(COORD + "CLOCK_SYNC_TIMEOUT", 0.05),
        patch(COORD + "bluetooth.async_ble_device_from_address", return_value=None),
        pytest.raises(HomeAssistantError) as err,
    ):
        await press(hass, entry)
    assert err.value.translation_key == "clock_timeout"
    assert not coordinator._sync_pending

    scale = FakeScale(TOKEN)
    scale.property_code = -5
    with connected(scale):
        with pytest.raises(HomeAssistantError) as err:
            await press(hass, entry)
        assert err.value.translation_key == "clock_failed"
        await asyncio.sleep(0.2)

    wrong = FakeScale(bytes(12))
    with connected(wrong), pytest.raises(HomeAssistantError) as err:
        await press(hass, entry)
    assert err.value.translation_key == "clock_bad_token"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_battery(hass: HomeAssistant) -> None:
    entry, coordinator = await setup(hass)
    assert hass.states.get(entity(hass, entry, "battery_low")).state == "unknown"
    for level, state in ((0, "off"), (1, "on"), (2, "on"), (0, "off")):
        scale = FakeScale(TOKEN)
        scale.battery = level
        coordinator._next_battery_read = 0.0
        await session_with(coordinator, scale)
        await hass.async_block_till_done()
        assert hass.states.get(entity(hass, entry, "battery_low")).state == state
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_unsupported_scale_still_works(hass: HomeAssistant) -> None:
    """Weigh-ins are read as before, and the scale isn't asked again at every login."""
    entry, coordinator = await setup(hass)
    scale = FakeScale(TOKEN)
    scale.property_code = -4
    scale.stored = record(int(time.time()))
    await session_with(coordinator, scale)
    assert coordinator.state.last_measurement.weight_kg == 90.9 and coordinator._read_due is None
    assert sum(m[4] in (0x00, 0x02) for m in scale.app_in) == 2
    again = FakeScale(TOKEN)
    await session_with(coordinator, again)
    assert again.clock is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_clock_set_once_a_day(hass: HomeAssistant) -> None:
    """Live mode reconnects often; the scale isn't written to each time."""
    entry, coordinator = await setup(hass)
    clocks = []
    for _ in range(2):
        scale = FakeScale(TOKEN)
        await session_with(coordinator, scale)
        clocks.append(scale.clock)
    assert clocks[0] and clocks[1] is None
    coordinator._next_clock_sync = 0.0
    scale = FakeScale(TOKEN)
    await session_with(coordinator, scale)
    assert scale.clock
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_unload_while_waiting(hass: HomeAssistant) -> None:
    entry, coordinator = await setup(hass)
    with patch(COORD + "bluetooth.async_ble_device_from_address", return_value=None):
        waiting = hass.async_create_task(coordinator.async_sync_clock())
        await asyncio.sleep(0.05)
        assert await hass.config_entries.async_unload(entry.entry_id)
        with pytest.raises(HomeAssistantError) as err:
            await waiting
    assert err.value.translation_key == "clock_stopped"


async def test_clock_last_set(hass: HomeAssistant) -> None:
    entry, coordinator = await setup(hass)
    sensor = entity(hass, entry, "clock_last_set")
    assert hass.states.get(sensor).state == "unknown"
    refuses = FakeScale(TOKEN)
    refuses.property_code = -4
    await session_with(coordinator, refuses)
    await hass.async_block_till_done()
    assert hass.states.get(sensor).state == "unknown"
    coordinator._next_clock_sync = 0.0
    await session_with(coordinator, FakeScale(TOKEN))
    await hass.async_block_till_done()
    assert abs(datetime.fromisoformat(hass.states.get(sensor).state).timestamp() - time.time()) < 5
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_clock_offset_from_broadcast(hass: HomeAssistant) -> None:
    entry = _entry([("Dave", 1, "male")], bindkey=BINDKEY.hex())
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"mode": "after"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    coordinator._read_due = None
    sensor = entity(hass, entry, "clock_offset")
    now = int(time.time())

    async def hear(ts: int, source: str = "hci0") -> str:
        coordinator._async_on_advertisement(_hr_adv(1, 909, 80, 4890, ts, source), None)
        await hass.async_block_till_done()
        return hass.states.get(sensor).state

    # The first broadcast from a radio can be one it remembered from before we started.
    assert await hear(now - 3000) == "unknown"
    assert await hear(0) == "unknown"  # no time in it
    assert -605 <= int(await hear(now - 600)) <= -595
    # The same weigh-in again, or an old one from another radio, changes nothing.
    coordinator.state.clock_offset = 1
    assert await hear(now - 600) == await hear(now - 600, "proxy") == await hear(now - 9000, "proxy2") == "1"
    assert 295 <= int(await hear(now + 300, "proxy")) <= 305
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_clock_offset_from_final_frame(hass: HomeAssistant) -> None:
    entry, coordinator = await setup(hass, mode="live")
    coordinator._handle_final(ScaleEvent(type="final", weight_kg=90.9, profile_id=1, timestamp=int(time.time()) - 120))
    await hass.async_block_till_done()
    assert -125 <= int(hass.states.get(entity(hass, entry, "clock_offset")).state) <= -115
    assert await hass.config_entries.async_unload(entry.entry_id)
