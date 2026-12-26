"""Read the installed firmware version over Bluetooth.

Idea and characteristics from bertb4/ha-xiaomi-s400 (Apache-2.0).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)

FIRMWARE_UUIDS = (
    "00000004-0000-1000-8000-00805f9b34fb",  # Xiaomi firmware version
    "00002a26-0000-1000-8000-00805f9b34fb",  # standard firmware revision
)
READ_TIMEOUT = 3.0


def parse_version(raw: bytes) -> str | None:
    text = raw.split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
    return text if 0 < len(text) <= 32 and text.isprintable() and text.isascii() and any(map(str.isdigit, text)) else None


async def read_firmware_version(client: Any) -> str | None:
    """Best effort: None when the scale or the Bluetooth proxy doesn't support it."""
    for uuid in FIRMWARE_UUIDS:
        try:
            raw = bytes(await asyncio.wait_for(client.read_gatt_char(uuid), READ_TIMEOUT))
        except Exception as err:  # noqa: BLE001 - never let an optional read break a weigh-in
            _LOGGER.debug("Reading firmware version from %s failed: %s", uuid[4:8], err or type(err).__name__)
            continue
        if version := parse_version(raw):
            return version
    return None
