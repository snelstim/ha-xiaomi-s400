"""Protocol-level tests: login handshake, CMTP reassembly, parsing, body composition."""

from __future__ import annotations

import asyncio

import pytest

from custom_components.xiaomi_s400.config_flow import normalize_token
from custom_components.xiaomi_s400.coordinator import age_from_birthday
from custom_components.xiaomi_s400.s400 import (
    BadTokenError,
    S400Session,
    UserProfile,
    compute,
    parse_payload,
)

from custom_components.xiaomi_s400.s400.firmware import read_firmware_version
from custom_components.xiaomi_s400.s400.miot import TYPE_STRING, TYPE_UINT8, build_action, parse_message
from custom_components.xiaomi_s400.s400.offline import build_request, mask_account_id, parse_records
from custom_components.xiaomi_s400.s400.parcel import parse_lost
from custom_components.xiaomi_s400.s400.protocol import CMTP, RCV_LOST, RCV_OK

from .fake_scale import FakeScale, csv_plaintext

TOKEN = bytes.fromhex("00112233445566778899aabb")
FINAL_CSV = "0,2,1,905,1,2,1760607000," + ",".join(["0"] * 23) + ",4890,4413"


def test_parse_live() -> None:
    ev = parse_payload(csv_plaintext("907,0"))
    assert ev.type == "live"
    assert ev.weight_kg == pytest.approx(90.7)
    assert ev.stable is False


def test_parse_final() -> None:
    ev = parse_payload(csv_plaintext(FINAL_CSV))
    assert ev.type == "final"
    assert ev.profile_id == 2
    assert ev.weight_kg == pytest.approx(90.5)
    assert ev.timestamp == 1760607000
    assert ev.impedance_ohm == pytest.approx(489.0)
    assert ev.impedance_low_ohm == pytest.approx(441.3)
    assert len(ev.fields) == 32


def test_parse_unknown() -> None:
    assert parse_payload(b"\x01\x02\x03").type == "raw"


def test_body_composition() -> None:
    body = compute(90.5, 489.0, UserProfile(sex="male", age_years=35, height_cm=180))
    assert body["bmi"] == pytest.approx(27.9, abs=0.05)
    assert 5 < body["fat_percent"] < 45
    assert body["body_type_name"]


def test_age() -> None:
    from datetime import date

    assert age_from_birthday("1990-10-17", date(2026, 10, 16)) == 35
    assert age_from_birthday("1990-10-16", date(2026, 10, 16)) == 36


def test_normalize_token() -> None:
    assert normalize_token(" 00 11 22 33 44 55 66 77 88 99 AA BB ") == "00112233445566778899aabb"
    with pytest.raises(ValueError):
        normalize_token("abc")


async def test_login_and_stream() -> None:
    scale = FakeScale(TOKEN)
    session = S400Session(scale, TOKEN)
    await session.login()
    assert scale.login_ok

    scale.send_csv("812,0")
    scale.send_csv("905,1")
    scale.send_csv(FINAL_CSV)
    events = [await session.next_event(2) for _ in range(3)]
    assert [e.type for e in events] == ["live", "live", "final"]
    assert events[1].stable
    assert events[2].profile_id == 2
    assert await session.next_event(0.1) is None


async def test_login_bad_token() -> None:
    scale = FakeScale(TOKEN)
    session = S400Session(scale, bytes(12))
    with pytest.raises(BadTokenError):
        await session.login()


async def test_disconnect_ends_stream() -> None:
    scale = FakeScale(TOKEN)
    session = S400Session(scale, TOKEN)
    await session.login()
    asyncio.get_running_loop().call_later(0.05, session.mark_disconnected)
    assert await session.next_event(5) is None


# Illustrative record from the forum post (not real data).
RECORD = (
    "42,123456789,1,1,750,0,1,1790000000,200,565,580,32,7,170,310,231,700,-10,-50,-40,11,1666,4,38,82,"
    "753,43,150,600,435,128,5200,4750"
)


def miot_event(siid: int, eiid: int, piid: int, type_: int, value) -> bytes:
    msg = bytearray(build_action(7, siid, eiid, [(piid, type_, value)]))
    msg[4] = 0x07  # same layout as an action, different op
    return bytes(msg)


def test_offline_request_bytes() -> None:
    assert build_request(1) == bytes.fromhex("0e2001000509010001040001100" + "0")


def test_parse_miot_event() -> None:
    msg = parse_message(miot_event(9, 2, 3, TYPE_UINT8, 4))
    assert (msg.op, msg.siid, msg.iid, msg.values) == (7, 9, 2, {3: 4})


def test_parse_records() -> None:
    socks = RECORD.rsplit(",", 2)[0] + ",0,0"
    records = parse_records(RECORD + "_" + socks)
    assert len(records) == 2
    r = records[0]
    assert (r.user, r.weight_kg, r.timestamp) == (1, 75.0, 1790000000)
    assert (r.impedance_ohm, r.impedance_low_ohm) == (520.0, 475.0)
    assert r.body["fat_percent"] == 20.0
    assert r.body["fat_mass_kg"] == 15.0
    assert r.body["bmr_kcal_day"] == 1666
    assert r.body["body_score"] == 82
    assert r.body["body_type_name"] == "obese"  # 4, confirmed against Xiaomi Home
    assert r.heart_rate is None  # field 5 is 0 in this record
    assert records[1].impedance_ohm is None
    assert "fat_percent" not in records[1].body


async def test_request_offline_data() -> None:
    scale = FakeScale(TOKEN)
    session = S400Session(scale, TOKEN)
    await session.login()

    def respond(msg: bytes) -> None:
        assert msg == build_request(1)
        scale.send_plaintext(bytes.fromhex("0520010006") + b"\x00\x00")
        scale.send_plaintext(miot_event(9, 2, 3, TYPE_UINT8, 2))
        scale.send_csv("700,0")  # live frame interleaved: must not be lost
        scale.send_plaintext(miot_event(9, 1, 1, TYPE_STRING, RECORD + "_" + RECORD.replace("1790000000", "1790000100")))

    scale.on_message = respond
    records = await session.request_offline_data(timeout=3)
    assert [r.timestamp for r in records] == [1790000000, 1790000100]
    # No end-of-reception (siid 9 aiid 2) was sent, so the scale keeps the records.
    assert len(scale.app_in) == 1
    assert (await session.next_event(1)).type == "live"


def test_parse_real_record() -> None:
    """A real S400 record (fw 2.1.1_0006, account id replaced), checked against Xiaomi Home and the broadcast."""
    rec = parse_records(
        "9,123456789,1,1,1027,85,0,1792800837,308,673,471,38,18,177,349,317,700,-116,-327,-211,9,1906,4,38,75,"
        "655,37,316,711,483,182,4895,4447"
    )[0]
    assert (rec.user, rec.weight_kg, rec.heart_rate) == (1, 102.7, 85)
    assert (rec.impedance_ohm, rec.impedance_low_ohm) == (489.5, 444.7)
    b = rec.body
    assert (b["fat_percent"], b["fat_mass_kg"], b["muscle_mass_kg"], b["body_score"]) == (30.8, 31.6, 67.3, 75)
    assert (b["bmi"], b["bmr_kcal_day"], b["metabolic_age_years"], b["visceral_fat"]) == (31.7, 1906, 38, 18)
    assert b["body_type_name"] == "obese"


def test_scale_body_types() -> None:
    base = RECORD.split(",")
    names = {}
    for v in range(-5, 5):
        f = base.copy()
        f[22] = str(v)
        names[v] = parse_records(",".join(f))[0].body["body_type_name"]
    assert names == {
        -5: "lean", -4: "underweight", -3: "invisibly-obese", -2: "slim-muscular", -1: "slim",
        0: "fit", 1: "muscular", 2: "overweight", 3: "athletic", 4: "obese",
    }
    f = base.copy()
    f[22] = "9"
    assert "body_type_name" not in parse_records(",".join(f))[0].body  # unknown: left out, not guessed


def test_parse_final_unidentified() -> None:
    """A real frame from a weigh-in while connected: the user slot is 0, not the constant 1 after it."""
    real = "0,0,1,821,0,2,1792830929," + ",".join(["0"] * 23) + ",4740,4280"
    ev = parse_payload(csv_plaintext(real))
    assert ev.profile_id is None
    assert ev.weight_kg == pytest.approx(82.1)


def test_parse_live_stable_flag_4() -> None:
    ev = parse_payload(csv_plaintext("907,4"))
    assert ev.type == "live"
    assert ev.weight_kg == pytest.approx(90.7)
    assert ev.stable is True


async def _read_through_bad_proxy(**faults) -> tuple[FakeScale, list]:
    """14 stored weigh-ins, a parcel of about 100 frames, with the given proxy faults."""
    scale = FakeScale(TOKEN)
    session = S400Session(scale, TOKEN)
    await session.login()
    scale.stored = "_".join([RECORD] * 14)
    for name, value in faults.items():
        setattr(scale, name, value)
    return scale, await session.request_offline_data(timeout=3)


async def test_stored_frames_out_of_order() -> None:
    _, records = await _read_through_bad_proxy(reorder=True)
    assert len(records) == 14


async def test_stored_frames_dropped(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #2: a run of dropped frames, more than fit in one request, is asked for again."""
    monkeypatch.setattr("custom_components.xiaomi_s400.s400.session.LOST_WAIT", 0.05)
    scale, records = await _read_through_bad_proxy()
    assert len(records) == 14
    scale, records = await _read_through_bad_proxy(drop=set(range(0x10, 0x22)))
    assert len(records) == 14
    requests = [d for u, d in scale.writes if u == CMTP and d.startswith(RCV_LOST)]
    assert requests[0] == RCV_LOST + b"".join(bytes([n, 0]) for n in range(0x10, 0x18))


async def test_stored_frame_never_arrives(monkeypatch: pytest.MonkeyPatch) -> None:
    """The parcel is given up on without acknowledging it."""
    monkeypatch.setattr("custom_components.xiaomi_s400.s400.session.LOST_WAIT", 0.05)
    scale, records = await _read_through_bad_proxy(never={0x10})
    assert records == []
    assert len(scale.cmtp_out) == 1


async def test_scale_reports_lost_frame() -> None:
    scale, records = await _read_through_bad_proxy(lose_app_frame=1)
    assert len(records) == 14
    assert scale.lose_app_frame is None


def test_parse_lost() -> None:
    """Both replies were seen from a real scale."""
    assert parse_lost(bytes.fromhex("000001050100")) == [1]
    assert parse_lost(bytes.fromhex("000001050200")) == [2]
    assert parse_lost(RCV_OK) == []


async def test_writes_are_spaced(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #8: Android-based proxies drop writes that follow each other too closely."""
    monkeypatch.setattr("custom_components.xiaomi_s400.s400.parcel.WRITE_GAP", 0.03)
    scale = FakeScale(TOKEN)
    times = []
    original = scale.write_gatt_char

    async def timed(*args, **kwargs) -> None:
        times.append(asyncio.get_running_loop().time())
        await original(*args, **kwargs)

    scale.write_gatt_char = timed
    session = S400Session(scale, TOKEN)
    await session.login()
    await session.request_offline_data()
    assert len(times) > 10
    assert min(b - a for a, b in zip(times, times[1:])) >= 0.025


@pytest.mark.parametrize("extra", ["0", "0,0", "0,0,0"])
def test_parse_final_unknown_length(extra: str, caplog: pytest.LogCaptureFixture) -> None:
    """A longer frame (another model) is ignored rather than read with the wrong offsets."""
    ev = parse_payload(csv_plaintext(FINAL_CSV + "," + extra))
    assert ev.type == "raw"
    assert ev.weight_kg is None
    assert "Ignoring a live weigh-in" in caplog.text


def test_unevaluated_record_has_no_source() -> None:
    """Only values the scale evaluated itself are labelled as the scale's."""
    # Real record without impedance or BMI (account id replaced), from PR #5.
    empty = "48,123456789,1,1,786,0,1,1794460120" + ",0" * 25
    unrecognised = RECORD.split(",")
    unrecognised[2] = "0"
    records = parse_records("_".join([empty, ",".join(unrecognised), RECORD]))
    assert [r.body.get("source") for r in records] == [None, None, "scale"]


def test_parse_record_pro() -> None:
    """The S400 Pro sends 35 fields, with its own scaling (weight and impedances from PR #1)."""
    fields = RECORD.split(",")
    fields[4], fields[12], fields[31], fields[32] = "6055", "105", "6010", "5510"
    record, = parse_records(",".join([*fields, "6114", "5606"]))
    assert (record.weight_kg, record.impedance_ohm, record.impedance_low_ohm) == (60.55, 611.4, 560.6)
    assert record.body["visceral_fat"] == 10.5
    socks, = parse_records(",".join([*fields, "0", "0"]))
    assert socks.impedance_ohm is None and "fat_percent" not in socks.body


async def test_account_id_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("DEBUG")
    scale = FakeScale(TOKEN)
    session = S400Session(scale, TOKEN)
    await session.login()
    pro = RECORD + ",5300,4850"  # 35 fields, S400 Pro
    scale.stored = "_".join([RECORD, pro, RECORD])
    records = await session.request_offline_data(timeout=3)
    assert len(records) == 3
    assert [r.raw[1] for r in records] == [0, 0, 0]
    assert [r.raw[2:] for r in records[:2]] == [[int(v) for v in t.split(",")[2:]] for t in (RECORD, pro)]
    assert "plaintext" in caplog.text
    assert "123456789" not in caplog.text
    assert b"123456789".hex(" ") not in caplog.text


@pytest.mark.parametrize("raw", [FINAL_CSV, "907,0", RECORD.replace("123456789", "0")])
def test_mask_leaves_other_messages_alone(raw: str) -> None:
    assert mask_account_id(csv_plaintext(raw)) == csv_plaintext(raw)


async def test_firmware_version() -> None:
    scale = FakeScale(TOKEN)
    assert await read_firmware_version(scale) == "2.1.1_0006"
    scale.firmware = b"\xff\xfe\x01"
    assert await read_firmware_version(scale) is None
    scale.firmware = None
    assert await read_firmware_version(scale) is None
