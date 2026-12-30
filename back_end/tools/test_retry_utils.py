import asyncio


def test_with_network_retry_success_first_try(monkeypatch):
    from back_end.tools.retry_utils import NetworkRetryMixin

    async def ok():
        return 1

    out = asyncio.run(NetworkRetryMixin.with_network_retry(ok, max_retries=1))
    assert out == 1


def test_with_network_retry_retries_once(monkeypatch):
    from back_end.tools.retry_utils import NetworkRetryMixin

    calls = {"n": 0}

    async def flaky():
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("500 Internal Server Error")
        return "ok"

    async def fake_sleep(_):
        return None

    monkeypatch.setattr("asyncio.sleep", fake_sleep)
    out = asyncio.run(NetworkRetryMixin.with_network_retry(flaky, max_retries=2, base_delay=0.0))
    assert out == "ok"
    assert calls["n"] == 2

