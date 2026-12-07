"""Fetch OpenStreetMap ways and nodes from the Overpass mirror, for `make_track`.

Key types: `MIRROR`, the Overpass endpoint the fixture tools use. `list_ways` lists the
`highway` ways in a box, `fetch_ways` returns ways and nodes by id, and `fetch_ref_ways`
the highway ways carrying a `ref` in a box.

Ways are fetched with a raw `httpx` POST to `MIRROR`, sending the shipped provider's
User-Agent with the contact, one request at a time, retrying a 504 up to `TRIES` times.
The raw response is not kept.

It joins and measures nothing: `fixtures.track_chain` does. It does not read the
environment.
"""

import logging
import time
from collections.abc import Sequence
from typing import Any

import httpx
from fixtures.track_chain import Point, TrackError

from pyntpot.maps import OverpassFeatures

log = logging.getLogger("make_track")

#: The Overpass mirror that answers from the sessions this fixture work runs in.
MIRROR = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"

#: Tries per request when the mirror answers a 504.
TRIES = 3

#: Seconds waited before the nth retry, per attempt already made.
RETRY_WAIT_S = 20.0

#: Seconds the client waits for one reply.
TIMEOUT_S = 240.0


def _post(client: httpx.Client, query: str, agent: str) -> dict[str, Any]:
    """Post one query to the mirror, retrying a 504 with a growing wait."""
    for attempt in range(1, TRIES + 1):
        response = client.post(
            MIRROR, data={"data": query}, headers={"User-Agent": agent}, timeout=TIMEOUT_S
        )
        if response.status_code != httpx.codes.GATEWAY_TIMEOUT or attempt == TRIES:
            response.raise_for_status()
            return response.json()
        log.info("the mirror answered 504, try %d of %d", attempt, TRIES)
        time.sleep(RETRY_WAIT_S * attempt)
    raise TrackError("unreachable")


def list_ways(contact: str, box: str) -> list[str]:
    """Return one line per `highway` way in a south,west,north,east box."""
    agent = OverpassFeatures(contact).user_agent
    query = f'[out:json][timeout:180];way["highway"]({box});out tags;'
    with httpx.Client() as client:
        elements = _post(client, query, agent)["elements"]
    lines = []
    for way in elements:
        tags = way.get("tags", {})
        lines.append(
            f"{way['id']}\t{tags.get('name', '-')}\t{tags.get('highway', '-')}"
            f"\t{tags.get('sac_scale', '-')}"
        )
    return lines


def fetch_ways(
    contact: str, way_ids: Sequence[int], node_ids: Sequence[int]
) -> tuple[dict[int, dict[str, Any]], dict[int, Point]]:
    """Return the ways by id, with geometry and version, and the checked nodes' points."""
    if not way_ids and not node_ids:
        return {}, {}
    agent = OverpassFeatures(contact).user_agent
    parts = f"way(id:{','.join(str(i) for i in way_ids)});" if way_ids else ""
    if node_ids:
        parts += f"node(id:{','.join(str(i) for i in node_ids)});"
    query = f"[out:json][timeout:180];({parts});out meta geom;"
    with httpx.Client() as client:
        elements = _post(client, query, agent)["elements"]
    found = {e["id"]: e for e in elements if e["type"] == "way"}
    nodes = {e["id"]: (e["lat"], e["lon"]) for e in elements if e["type"] == "node"}
    missing = [i for i in way_ids if i not in found] + [i for i in node_ids if i not in nodes]
    if missing:
        raise TrackError(f"not returned by the mirror: {missing}")
    return found, nodes


def fetch_ref_ways(contact: str, ref: str, box: str) -> list[dict[str, Any]]:
    """Return the highway ways carrying `ref` in a south,west,north,east box, with geometry."""
    agent = OverpassFeatures(contact).user_agent
    query = f'[out:json][timeout:180];way["highway"]["ref"~"(^|;){ref}(;|$)"]({box});out meta geom;'
    with httpx.Client() as client:
        elements = _post(client, query, agent)["elements"]
    return [e for e in elements if e["type"] == "way" and ref in e["tags"]["ref"].split(";")]
