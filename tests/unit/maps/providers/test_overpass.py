"""The Overpass provider's requests, usage limits and query templates."""

from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from importlib.metadata import version
from urllib.parse import parse_qs

import httpx
import pytest

from pyntpot.maps.providers.base import Features, ProviderBudgetExceededError, ProviderError
from pyntpot.maps.providers.overpass import OverpassFeatures
from pyntpot.maps.providers.payload import FeatureNode, FeaturePayload
from pyntpot.maps.track import BoundingBox

from support.http_server import Request, Server, serve

#: The box of the Ambleside track.
AMBLESIDE = BoundingBox(54.43, -3.02, 54.45, -2.96)

#: An Overpass reply holding one village, and the payload it reads to.
VILLAGE_REPLY = (
    '{"version": 0.6, "elements": [{"type": "node", "id": 7, "lat": 54.4446, "lon": -2.9984,'
    ' "tags": {"place": "village", "name": "Ambleside"}}]}'
)
VILLAGE = FeaturePayload(
    elements=(
        FeatureNode(id=7, lat=54.4446, lon=-2.9984, tags={"place": "village", "name": "Ambleside"}),
    )
)


@contextmanager
def _client() -> Generator[httpx.Client]:
    """Yield a client that ignores proxy settings, so it reaches the loopback server."""
    with httpx.Client(trust_env=False) as client:
        yield client


def _sent_query(request: Request) -> str:
    """Return the Overpass query a recorded form post carried."""
    return parse_qs(request.body.decode())["data"][0]


@contextmanager
def _servers(*scripts: list[tuple[int, str]]) -> Generator[list[Server]]:
    """Run one scripted server per script, all shut down on exit."""
    with ExitStack() as stack:
        yield [stack.enter_context(serve(script)) for script in scripts]


def test_overpass_features_is_a_features_provider() -> None:
    """`OverpassFeatures` satisfies `Features` and carries the id the cache keys on."""
    provider: Features = OverpassFeatures("walker@example.org")
    assert provider.id == "overpass"
    assert provider.credit.url == "https://www.openstreetmap.org/copyright"


@pytest.mark.parametrize("contact", ["", "  "], ids=["empty", "blank"])
def test_contact_is_required(contact: str) -> None:
    """An empty or blank contact string is refused at construction."""
    with pytest.raises(ValueError, match="contact"):
        OverpassFeatures(contact)


def test_user_agent_carries_the_contact() -> None:
    """Every request names the package version and the caller's contact."""
    with serve([(200, "{}")]) as server, _client() as client:
        OverpassFeatures("walker@example.org", (server.url,), client=client).features(AMBLESIDE)
    expected = f"pyntpot/{version('pyntpot')} (walker@example.org)"
    assert server.requests[0].headers["user-agent"] == expected


def test_too_many_requests_backs_off_then_tries_the_next_endpoint() -> None:
    """A 429 sleeps 30 s once and the second endpoint's reply is returned as a payload."""
    slept: list[float] = []
    with _servers([(429, "")], [(200, VILLAGE_REPLY)]) as (busy, free), _client() as client:
        provider = OverpassFeatures(
            "walker@example.org", (busy.url, free.url), client=client, sleep=slept.append
        )
        payload = provider.landcover(AMBLESIDE)
    assert payload == VILLAGE
    assert slept == [30.0]
    assert (len(busy.requests), len(free.requests)) == (1, 1)


def test_a_reply_that_is_not_overpass_json_raises_provider_error() -> None:
    """A busy server's error page sent with a 200 is a `ProviderError` from the parse error."""
    with serve([(200, "<html>The server is too busy</html>")]) as server, _client() as client:
        provider = OverpassFeatures("walker@example.org", (server.url,), client=client)
        with pytest.raises(ProviderError, match="not a features payload") as caught:
            provider.features(AMBLESIDE)
    assert isinstance(caught.value.__cause__, ValueError)


def test_a_reply_naming_no_elements_is_an_empty_payload() -> None:
    """An Overpass reply with no `elements` reads as a payload of none."""
    with serve([(200, "{}")]) as server, _client() as client:
        provider = OverpassFeatures("walker@example.org", (server.url,), client=client)
        assert provider.features(AMBLESIDE) == FeaturePayload()


def test_every_endpoint_failing_raises_provider_error() -> None:
    """When every endpoint errors, `ProviderError` is raised from the last HTTP error."""
    slept: list[float] = []
    with _servers([(504, "")], [(502, "")]) as (first, second), _client() as client:
        provider = OverpassFeatures(
            "walker@example.org", (first.url, second.url), client=client, sleep=slept.append
        )
        with pytest.raises(ProviderError) as caught:
            provider.features(AMBLESIDE)
    assert isinstance(caught.value.__cause__, httpx.HTTPStatusError)
    assert caught.value.__cause__.response.status_code == 502
    assert slept == []


def test_budget_refuses_the_query_past_it_before_any_request() -> None:
    """With a budget of one, the second query raises and only one request is sent."""
    with serve([(200, "{}")]) as server, _client() as client:
        provider = OverpassFeatures("walker@example.org", (server.url,), budget=1, client=client)
        provider.features(AMBLESIDE)
        with pytest.raises(ProviderBudgetExceededError):
            provider.landcover(AMBLESIDE)
    assert len(server.requests) == 1


def test_feature_query_carries_the_size_bound_and_the_box() -> None:
    """The posted query starts with the size bound and holds the box as six-decimal text."""
    with serve([(200, "{}")]) as server, _client() as client:
        OverpassFeatures("walker@example.org", (server.url,), client=client).features(AMBLESIDE)
    query = _sent_query(server.requests[0])
    assert query.startswith("[out:json][maxsize:67108864][timeout:240];\n")
    assert 'way["natural"="wood"](54.430000,-3.020000,54.450000,-2.960000);' in query


def test_landcover_query_carries_the_size_bound() -> None:
    """The posted land cover query starts with the size bound and its own timeout."""
    with serve([(200, "{}")]) as server, _client() as client:
        OverpassFeatures("walker@example.org", (server.url,), client=client).landcover(AMBLESIDE)
    assert _sent_query(server.requests[0]).startswith("[out:json][maxsize:67108864][timeout:300];")


def test_the_query_asks_for_the_things_a_runner_would_pick() -> None:
    """Buildings, bridges and zoos are in the box's own question to OSM."""
    with serve([(200, "{}")]) as server, _client() as client:
        OverpassFeatures("walker@example.org", (server.url,), client=client).features(AMBLESIDE)
    query = _sent_query(server.requests[0])
    assert "zoo" in query
    assert '"bridge"' in query
    assert "cathedral" in query
    assert "place_of_worship" in query


def test_landcover_query_asks_for_education_land() -> None:
    """Education land is asked for; a campus `site` relation, which is not an area, is not."""
    with serve([(200, "{}")]) as server, _client() as client:
        OverpassFeatures("walker@example.org", (server.url,), client=client).landcover(AMBLESIDE)
    query = _sent_query(server.requests[0])
    assert "education" in query
    assert 'way["amenity"~"^(university|college)$"]' in query
    assert 'relation["amenity"~"^(university|college)$"]["type"="multipolygon"]' in query
