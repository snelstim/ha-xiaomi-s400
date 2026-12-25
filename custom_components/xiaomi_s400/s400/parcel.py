"""Multi-frame parcels, as used on 0x19, 0x1A and 0x1B.

Header: 00 00 00 TT LL LL        -> receiver replies RCV_RDY, expects LL frames (little endian)
Data:   NN NN <up to 18 bytes>   -> receiver replies RCV_OK once it has all of them, or
Lost:   00 00 01 05 (NN NN)*     -> the frames it is missing, which the sender then repeats

Bluetooth proxies can drop notifications or deliver them out of order, and drop writes that
follow each other too closely.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from weakref import WeakKeyDictionary

from .protocol import RCV_LOST, RCV_OK

_LOGGER = logging.getLogger(__name__)

WRITE_GAP = 0.1  # s between writes; Android-based proxies drop back-to-back writes
LOST_WAIT = 1.0  # s without a new frame before asking for the missing ones
LOST_RETRIES = 3  # requests in a row that bring nothing new before giving up
MAX_LOST = 8  # frame numbers that fit in one 20-byte write
CHUNK = 18

_last_write: WeakKeyDictionary[Any, float] = WeakKeyDictionary()  # client -> loop time


async def write(client: Any, uuid: str, data: bytes) -> None:
    """Write without response, at least WRITE_GAP after the previous write."""
    loop = asyncio.get_running_loop()
    if (wait := _last_write.get(client, 0.0) + WRITE_GAP - loop.time()) > 0:
        await asyncio.sleep(wait)
    _LOGGER.debug("-> %s %s", uuid[4:8], data.hex(" "))
    await client.write_gatt_char(uuid, data, response=False)
    _last_write[client] = loop.time()


def parse_lost(data: bytes) -> list[int]:
    """Frame numbers in a lost-frames reply; empty for any other message."""
    if not data.startswith(RCV_LOST):
        return []
    body = data[len(RCV_LOST) :]
    return [int.from_bytes(body[i : i + 2], "little") for i in range(0, len(body) - 1, 2)]


async def write_frames(client: Any, uuid: str, q: asyncio.Queue[bytes], data: bytes, timeout: float) -> bytes:
    """Send the data frames, repeating any the scale reports lost; return its final reply."""
    chunks = {i // CHUNK + 1: data[i : i + CHUNK] for i in range(0, len(data), CHUNK)}
    wanted = list(chunks)
    reply = b""
    for _ in range(1 + LOST_RETRIES):
        for n in wanted:
            await write(client, uuid, n.to_bytes(2, "little") + chunks[n])
        reply = await asyncio.wait_for(q.get(), timeout)
        wanted = [n for n in parse_lost(reply) if n in chunks]
        if not wanted:
            break
        _LOGGER.debug("Scale lost frames %s of %d, sending them again", wanted, len(chunks))
    return reply


class FrameBuffer:
    """Collects the frames of one incoming parcel by number, whatever order they arrive in."""

    def __init__(self) -> None:
        self.expected = 0
        self.frames: dict[int, bytes] = {}
        self._attempts = 0

    def start(self, expected: int) -> None:
        self.expected = expected
        self.frames = {}
        self._attempts = 0

    @property
    def partial(self) -> bool:
        """Some frames arrived, but not all."""
        return 0 < len(self.frames) < self.expected

    def add(self, data: bytes) -> bytes | None:
        """Add a data frame; return the whole payload once complete."""
        n = int.from_bytes(data[:2], "little")
        if not 1 <= n <= self.expected:
            return None
        if n not in self.frames:
            self.frames[n] = data[2:]
            self._attempts = 0
        if len(self.frames) < self.expected:
            return None
        full = b"".join(self.frames[i] for i in range(1, self.expected + 1))
        self.start(0)
        return full

    def request_missing(self) -> bytes | None:
        """The message asking for the missing frames, or None (dropping the parcel) after too many tries."""
        missing = [n for n in range(1, self.expected + 1) if n not in self.frames]
        if self._attempts >= LOST_RETRIES:
            _LOGGER.warning("Gave up on a parcel from the scale: frames %s of %d never arrived", missing, self.expected)
            self.start(0)
            return None
        self._attempts += 1
        _LOGGER.debug("Missing frames %s of %d, asking for them again", missing, self.expected)
        return RCV_LOST + b"".join(n.to_bytes(2, "little") for n in missing[:MAX_LOST])
