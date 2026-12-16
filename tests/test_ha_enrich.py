"""How often Home Assistant is asked to walk every sensor, and what a panel
shows from it."""

import asyncio
import json

import pytest


class _Resp:
    def __init__(self, status, body, delay=0):
        self.status, self._body, self._delay = status, body, delay

    async def __aenter__(self):
        if self._delay:
            await asyncio.sleep(self._delay)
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


def _entry(page, url, device, name):
    return {"page": page, "url": url, "device": device, "name": name}


class _Session:
    def __init__(self):
        self.templates, self.reads = 0, []
        self.template_status, self.delay = 200, 0
        self.by_ip = {
            "10.0.0.5": _entry("sensor.kitchen_current_page", "http://ha/kitchen0", "dev1", "Kitchen"),
            "10.0.0.6": _entry("sensor.office_current_page", "http://ha/office0", "dev2", "Office"),
        }
        self.pages = {"sensor.kitchen_current_page": "http://ha/kitchen", "sensor.office_current_page": "http://ha/office"}
        self.broken = set()

    def post(self, url, **kw):
        self.templates += 1
        return _Resp(self.template_status, dict(self.by_ip), self.delay)

    def get(self, url, **kw):
        entity = url.rsplit("/", 1)[1]
        self.reads.append(entity)
        if entity in self.broken:
            return _Resp(500, {})
        if entity not in self.pages:
            return _Resp(404, {})
        return _Resp(200, {"state": self.pages[entity]}, self.delay)


@pytest.fixture
def app(monkeypatch):
    import main

    monkeypatch.setattr(main, "HA_API", "http://ha/api")
    monkeypatch.setattr(main, "HA_TOKEN", "token")
    monkeypatch.setattr(main, "ha_map", {"by_ip": {}, "at": float("-inf"), "tried": float("-inf"), "dirty": False})
    main.fleet.devices.clear()
    main.fleet.devices["ks:a"] = {"id": "a", "host": "10.0.0.5"}
    main.fleet.devices["ks:b"] = {"id": "b", "host": "10.0.0.6"}
    return main


@pytest.fixture
def clock(app, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(app.time, "time", lambda: now[0])
    return now


def _dash(app, ident):
    return app.fleet.devices[ident].get("dashboard_url")


async def test_walks_once_then_reads_only_the_page_sensors(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    assert s.templates == 1 and _dash(app, "ks:a") == "http://ha/kitchen0"
    for _ in range(4):
        clock[0] += 60
        await app.enrich_from_ha(s)
    assert s.templates == 1 and len(s.reads) == 8
    assert _dash(app, "ks:a") == "http://ha/kitchen" and _dash(app, "ks:b") == "http://ha/office"
    assert app.fleet.ha_error is None
    clock[0] += 60
    await app.enrich_from_ha(s)   # first matches are looked at once more
    assert s.templates == 2
    for _ in range(25):
        clock[0] += 60
        await app.enrich_from_ha(s)
    assert s.templates == 2
    clock[0] += app.DISCOVER_EVERY
    await app.enrich_from_ha(s)
    assert s.templates == 3


async def test_swapped_addresses_are_matched_again_not_crossed(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    app.fleet.devices["ks:a"]["host"], app.fleet.devices["ks:b"]["host"] = "10.0.0.6", "10.0.0.5"
    # Home Assistant agrees: the office's device is at .6 still, so panel a (now
    # at .6) is the office's panel... a real swap of devices between screens.
    clock[0] += 60
    await app.enrich_from_ha(s)
    # Too soon to walk: neither shows the other's page meanwhile.
    assert s.templates == 1 and _dash(app, "ks:a") is None and _dash(app, "ks:b") is None
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 2 and _dash(app, "ks:a") is None   # another device than before: waits for a second walk
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 3
    assert app.fleet.devices["ks:a"]["ha_name"] == "Office" and _dash(app, "ks:a") == "http://ha/office0"


async def test_a_gone_page_sensor_drops_its_link_and_walks_after_the_gap(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    del s.pages["sensor.kitchen_current_page"]
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None and _dash(app, "ks:b") == "http://ha/office"
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert s.templates == 1
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 2


async def test_a_failing_walk_is_not_retried_every_poll(app, clock):
    s = _Session()
    s.template_status = 500
    await app.enrich_from_ha(s)
    assert s.templates == 1 and app.fleet.ha_error
    for _ in range(4):
        clock[0] += 60
        await app.enrich_from_ha(s)
    assert s.templates == 1 and app.fleet.ha_error
    s.template_status = 200
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 2 and app.fleet.ha_error is None


async def test_one_failing_page_read_does_not_hold_up_the_others(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    s.broken.add("sensor.kitchen_current_page")
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:b") == "http://ha/office"
    assert "kitchen_current_page" in app.fleet.ha_error


async def test_overlapping_calls_walk_once(app, clock):
    s = _Session()
    s.delay = 0.05
    await asyncio.gather(*(app.enrich_from_ha(s) for _ in range(3)))
    assert s.templates == 1


async def test_a_swap_during_the_walk_is_not_matched(app, clock):
    s = _Session()
    s.delay = 0.05
    task = asyncio.ensure_future(app.enrich_from_ha(s))
    await asyncio.sleep(0.01)
    app.fleet.devices["ks:a"]["host"], app.fleet.devices["ks:b"]["host"] = "10.0.0.6", "10.0.0.5"
    await task
    assert _dash(app, "ks:a") is None and _dash(app, "ks:b") is None


async def test_a_match_after_a_move_is_checked_by_the_next_walk(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)   # the first match's recheck
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 2
    app.fleet.upsert("a", host="10.0.0.7")
    s.by_ip["10.0.0.7"] = s.by_ip.pop("10.0.0.5")
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert s.templates == 3 and _dash(app, "ks:a") == "http://ha/kitchen0"
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 4
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 4


async def test_a_walk_that_no_longer_finds_a_panel_clears_its_link(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    del s.by_ip["10.0.0.5"]
    clock[0] += app.DISCOVER_EVERY
    await app.enrich_from_ha(s)
    assert s.templates == 2
    assert _dash(app, "ks:a") is None and "ha_device" not in app.fleet.devices["ks:a"]
    assert _dash(app, "ks:b") == "http://ha/office0"


async def test_slow_page_reads_run_together(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    s.delay = 0.2
    clock[0] += 60
    t = asyncio.get_running_loop().time()
    await app.enrich_from_ha(s)
    assert asyncio.get_running_loop().time() - t < 0.35


async def test_a_lagging_map_after_a_swap_is_not_taken_at_once(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    app.fleet.devices["ks:a"]["host"], app.fleet.devices["ks:b"]["host"] = "10.0.0.6", "10.0.0.5"
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)   # Home Assistant still has the old addresses
    assert _dash(app, "ks:a") is None and _dash(app, "ks:b") is None
    s.by_ip = {"10.0.0.6": s.by_ip["10.0.0.5"], "10.0.0.5": s.by_ip["10.0.0.6"]}   # caught up
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert app.fleet.devices["ks:a"]["ha_name"] == "Kitchen" and app.fleet.devices["ks:b"]["ha_name"] == "Office"


async def test_a_move_during_page_reads_clears_the_old_link(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    s.delay = 0.05
    clock[0] += 60
    task = asyncio.ensure_future(app.enrich_from_ha(s))
    await asyncio.sleep(0.01)
    app.fleet.devices["ks:a"]["host"] = "10.0.0.9"
    await task
    assert _dash(app, "ks:a") is None and "ha_device" not in app.fleet.devices["ks:a"]


async def test_another_device_at_the_same_address_waits_for_a_second_walk(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    s.by_ip["10.0.0.5"] = _entry("sensor.lounge_current_page", "http://ha/lounge0", "dev9", "Lounge")
    clock[0] += app.DISCOVER_EVERY
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None and "ha_name" not in app.fleet.devices["ks:a"]
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None and "sensor.lounge_current_page" not in s.reads
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert app.fleet.devices["ks:a"]["ha_name"] == "Lounge"


async def test_a_move_then_an_empty_walk_then_another_device_waits(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    app.fleet.devices["ks:a"]["host"] = "10.0.0.7"
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)   # nothing at .7 yet
    assert _dash(app, "ks:a") is None
    s.by_ip["10.0.0.7"] = _entry("sensor.lounge_current_page", "http://ha/lounge0", "dev9", "Lounge")
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") == "http://ha/lounge0"


async def test_a_move_away_and_back_during_the_walk_still_waits(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    s.by_ip["10.0.0.5"] = _entry("sensor.lounge_current_page", "http://ha/lounge0", "dev9", "Lounge")
    s.delay = 0.05
    clock[0] += app.DISCOVER_EVERY
    task = asyncio.ensure_future(app.enrich_from_ha(s))
    await asyncio.sleep(0.01)
    app.fleet.upsert("a", host="10.0.0.9")
    await asyncio.sleep(0.01)
    app.fleet.upsert("a", host="10.0.0.5")
    await task
    assert _dash(app, "ks:a") is None


async def test_a_new_panel_moving_away_and_back_during_its_first_walk_waits(app, clock):
    s = _Session()
    s.delay = 0.05
    task = asyncio.ensure_future(app.enrich_from_ha(s))
    await asyncio.sleep(0.01)
    app.fleet.upsert("a", host="10.0.0.9")
    await asyncio.sleep(0.01)
    app.fleet.upsert("a", host="10.0.0.5")
    await task
    assert _dash(app, "ks:a") is None and _dash(app, "ks:b") == "http://ha/office0"


async def test_a_gone_page_sensor_id_is_not_read_again_before_a_walk(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    del s.pages["sensor.kitchen_current_page"]
    clock[0] += 60
    await app.enrich_from_ha(s)
    s.pages["sensor.kitchen_current_page"] = "http://ha/someone-else"   # the id is reused elsewhere
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None
    assert s.reads.count("sensor.kitchen_current_page") == 1


async def test_a_panel_saved_by_0_4_8_confirms_a_different_device(app, clock):
    app.fleet.devices["ks:a"].update(ha_device="dev9", dashboard_url="http://ha/old")
    s = _Session()
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None and _dash(app, "ks:b") == "http://ha/office0"
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") == "http://ha/kitchen0"


async def test_a_restart_right_after_a_held_back_match_does_not_confirm_it(app, clock, monkeypatch):
    s = _Session()
    await app.enrich_from_ha(s)
    app.fleet.devices["ks:a"]["host"], app.fleet.devices["ks:b"]["host"] = "10.0.0.6", "10.0.0.5"
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)   # stale map: held back
    monkeypatch.setattr(app, "ha_map", {"by_ip": {}, "at": float("-inf"), "tried": float("-inf"), "dirty": False})
    clock[0] += 10   # restarted: walks at once, Home Assistant still stale
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None and _dash(app, "ks:b") is None


async def test_a_move_between_the_two_looks_starts_confirmation_again(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    app.fleet.upsert("a", host="10.0.0.6")
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)   # held back: the office's device at .6
    app.fleet.upsert("a", host="10.0.0.5")
    app.fleet.upsert("a", host="10.0.0.6")
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert _dash(app, "ks:a") is None


async def test_a_new_panel_on_a_reused_address_is_looked_at_again(app, clock):
    s = _Session()
    s.by_ip["10.0.0.5"] = _entry("sensor.old_current_page", "http://ha/old0", "dev7", "Old panel")   # stale in HA
    await app.enrich_from_ha(s)
    s.by_ip["10.0.0.5"] = _entry("sensor.kitchen_current_page", "http://ha/kitchen0", "dev1", "Kitchen")   # caught up
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert app.fleet.devices["ks:a"]["ha_name"] == "Kitchen"


async def test_a_restart_soon_after_a_first_match_keeps_its_recheck(app, clock, monkeypatch):
    s = _Session()
    s.by_ip["10.0.0.5"] = _entry("sensor.old_current_page", "http://ha/old0", "dev7", "Old panel")   # stale in HA
    await app.enrich_from_ha(s)
    monkeypatch.setattr(app, "ha_map", {"by_ip": {}, "at": float("-inf"), "tried": float("-inf"), "dirty": False})
    clock[0] += 10   # restarted: walks at once, still stale
    await app.enrich_from_ha(s)
    s.by_ip["10.0.0.5"] = _entry("sensor.kitchen_current_page", "http://ha/kitchen0", "dev1", "Kitchen")   # caught up
    for _ in range(3):
        clock[0] += app.DISCOVER_RETRY
        await app.enrich_from_ha(s)
    assert app.fleet.devices["ks:a"]["ha_name"] == "Kitchen"


async def test_a_move_clears_the_link_at_once_and_away_and_back_rematches(app, clock):
    s = _Session()
    await app.enrich_from_ha(s)
    app.fleet.upsert("a", host="10.0.0.9")
    assert _dash(app, "ks:a") is None and "ha_device" not in app.fleet.devices["ks:a"]
    app.fleet.upsert("a", host="10.0.0.5")
    s.by_ip["10.0.0.5"] = _entry("sensor.lounge_current_page", "http://ha/lounge0", "dev9", "Lounge")
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert s.templates == 1 and _dash(app, "ks:a") is None   # too soon to walk; nothing shown meanwhile
    clock[0] += app.DISCOVER_RETRY
    await app.enrich_from_ha(s)
    assert s.templates == 2 and _dash(app, "ks:a") is None   # another device: held back


async def test_a_panel_with_no_ha_device_waits_for_the_regular_walk(app, clock):
    s = _Session()
    app.fleet.devices["ks:c"] = {"id": "c", "host": "10.0.0.8"}   # a projector: nothing in HA
    await app.enrich_from_ha(s)
    for _ in range(3):
        clock[0] += app.DISCOVER_RETRY
        await app.enrich_from_ha(s)
    assert s.templates == 2   # the first walk and the first matches' recheck only
    app.fleet.upsert("d", host="10.0.0.11")   # a new panel still walks soon
    clock[0] += 60
    await app.enrich_from_ha(s)
    assert s.templates == 3
