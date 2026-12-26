"""Xiaomi QR login: only Xiaomi addresses are opened, and secrets stay out of addresses."""

from __future__ import annotations

from http.cookies import SimpleCookie
from typing import Any

import aiohttp
import pytest

from custom_components.xiaomi_s400.cloud import CloudDevice, CloudError, XiaomiCloud, _xiaomi_url

STS = "https://sts.api.io.mi.com/sts?a=b%2Fc"


class Response:
    def __init__(self, status: int = 200, text: str = "", headers: dict | None = None, cookie: str = "") -> None:
        self.status = status
        self.headers = headers or {}
        self.cookies = SimpleCookie(cookie)
        self._text = text

    async def text(self) -> str:
        return self._text

    async def __aenter__(self) -> Response:
        return self

    async def __aexit__(self, *_: Any) -> None:
        pass


class Session:
    """Answers requests in order and records them."""

    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)
        self.calls: list[tuple[str, dict]] = []
        self.cookie_jar: list = []

    def get(self, url: Any, **kwargs: Any) -> Response:
        self.calls.append((str(url), kwargs))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    post = get


@pytest.mark.parametrize("url", [
    "https://account.xiaomi.com/pass/qr?x=1",
    "https://sgp.lp.account.xiaomi.com/lp/s?k=1",
    STS,
])
def test_xiaomi_url_accepted(url: str) -> None:
    assert _xiaomi_url(url) == url


@pytest.mark.parametrize("url", [
    None,
    "",
    "http://account.xiaomi.com/login",
    "https://account.xiaomi.com.example.org/login",
    "https://notxiaomi.com/login",
    "https://user@account.xiaomi.com/login",
    "https://account.xiaomi.com:8443/login",
    "https://account.xiaomi.com:bad/login",
    "https://account.xiaomi.com/a) [x](https://example.org",
])
def test_xiaomi_url_refused(url: Any) -> None:
    with pytest.raises(CloudError):
        _xiaomi_url(url)


async def test_service_token_after_redirect() -> None:
    session = Session(Response(302, headers={"Location": "/next"}), Response(200, cookie="serviceToken=abc"))
    cookie = await XiaomiCloud(session)._fetch_service_token(STS)
    assert cookie.value == "abc"
    assert [url for url, _ in session.calls] == [STS, "https://sts.api.io.mi.com/next"]


async def test_redirect_elsewhere_refused() -> None:
    session = Session(Response(302, headers={"Location": "https://example.org/"}))
    with pytest.raises(CloudError):
        await XiaomiCloud(session)._fetch_service_token(STS)
    assert len(session.calls) == 1


async def test_call_keeps_secret_out_of_address() -> None:
    session = Session(Response(500), aiohttp.ClientConnectionError(), TimeoutError())
    cloud = XiaomiCloud(session)
    cloud._user_id, cloud._ssecurity, cloud._service_token = "1", "c2VjcmV0", "tok"
    for _ in range(3):  # a region that fails or doesn't answer is skipped
        assert await cloud._call("de", "/x", {}) is None
    url, kwargs = session.calls[0]
    assert url == "https://de.api.io.mi.com/app/x"
    assert "params" not in kwargs and kwargs["data"]["ssecurity"] == "c2VjcmV0"


def test_device_repr_hides_keys() -> None:
    assert "cafe" not in repr(CloudDevice("S400", "m", "AA", "cafe", "cafe"))
