"""How often Home Assistant is asked to walk every sensor."""

import json

import pytest


class _Resp:
    def __init__(self, status, body):
        self.status, self._body = status, body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def raise_for_status(self):
        if self.status >= 400:
            raise RuntimeError(f"HTTP {self.status}")

    async def text(self):
        return json.dumps(self._body)

    async def json(self):
        return self._body


class _Session:
    def __init__(self):
        self.templates, self.reads, self.pages = 0, [], {"sensor.kitchen_current_page": "http://ha/kitchen"}

    def post(self, url, **kw):
        self.templates += 1
        return _Resp(200, {"10.0.0.5": {"page": "sensor.kitchen_current_page", "url": "http://ha/first",
                                        "device": "dev1", "name": "Kitchen"}})

    def get(self, url, **kw):
        entity = url.rsplit("/", 1)[1]
        self.reads.append(entity)
        if entity not in self.pages:
            return _Resp(404, {})
        return _Resp(200, {"state": self.pages[entity]})


@pytest.fixture
def app(monkeypatch):
    import main

    monkeypatch.setattr(main, "HA_API", "http://ha/api")
    monkeypatch.setattr(main, "HA_TOKEN", "token")
    monkeypatch.setattr(main, "ha_map", {"by_ip": {}, "at": float("-inf")})
    main.fleet.devices.clear()
    main.fleet.devices["ks:a"] = {"id": "a", "host": "10.0.0.5"}
    return main


async def test_walks_once_then_reads_only_the_page_sensor(app, monkeypatch):
    s = _Session()
    clock = [1000.0]
    monkeypatch.setattr(app.time, "time", lambda: clock[0])
    await app.enrich_from_ha(s)
    assert s.templates == 1 and app.fleet.devices["ks:a"]["dashboard_url"] == "http://ha/first"
    for _ in range(5):
        clock[0] += 60
        await app.enrich_from_ha(s)
    assert s.templates == 1
    assert s.reads == ["sensor.kitchen_current_page"] * 5
    assert app.fleet.devices["ks:a"]["dashboard_url"] == "http://ha/kitchen"
    assert app.fleet.ha_error is None
    clock[0] += app.DISCOVER_EVERY
    await app.enrich_from_ha(s)
    assert s.templates == 2


async def test_an_unmatched_panel_walks_again_only_after_the_retry_gap(app, monkeypatch):
    s = _Session()
    clock = [1000.0]
    monkeypatch.setattr(app.time, "time", lambda: clock[0])
    await app.enrich_from_ha(s)
    app.fleet.devices["ks:b"] = {"id": "b", "host": "10.0.0.9"}   # no Home Assistant device has this address
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert s.templates == 1
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 2


async def test_a_gone_page_sensor_walks_again_next_poll(app, monkeypatch):
    s = _Session()
    clock = [1000.0]
    monkeypatch.setattr(app.time, "time", lambda: clock[0])
    await app.enrich_from_ha(s)
    s.pages.clear()
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert s.templates == 1
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert s.templates == 2
