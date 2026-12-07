"""An elevation provider that asks an OpenTopoData server for a lattice of heights.

Key types: `OpenTopoData`, an `Elevation` provider; `PUBLIC`, the public server's
endpoint. `grid` samples an `n` by `n` lattice evenly spaced from the box's south-west
corner to its north-east corner, asks for 100 points a call, pauses 1.1 seconds after each call and
reads a missing elevation as `0.0`.

The public server's published limits are enforced by default: 100 locations a call, one
call a second (a fixed pause through the injected `sleep`, no clock is read) and at most
`budget` calls, 1000 by default, per provider instance. The call that would pass the
budget raises `ProviderBudgetExceededError` before any request is made. A reply whose
status is not `OK`, or that is not the expected JSON, raises `ProviderError`. Both
errors are public through `pyntpot.maps`. The count is per instance: nothing is shared
between instances or processes.

The credit follows the dataset. The two SRTM datasets of the public server, `srtm30m` and
`srtm90m`, are credited to NASA SRTM; any other dataset is credited under its own name,
as `Elevation: <dataset> via OpenTopoData`, because the provider does not know what a
server holds under a name. `with_credit` returns the provider owed a credit of the
caller's, which is how a dataset's own attribution wording, or a private server's data,
is credited on the card. The provider does not check a credit against the data a server
returns.

The `contact` string is required and goes into the User-Agent as
`pyntpot/<version> (<contact>)`; an empty one raises `ValueError`. The constructor makes
no request. This module imports nothing from the painter and does not cache.
"""

import copy
import json
import logging
import time
from collections.abc import Callable
from importlib.metadata import version
from typing import Self

import httpx

from pyntpot.maps.credit import Credit
from pyntpot.maps.providers.base import (
    ElevationGrid,
    ProviderBudgetExceededError,
    ProviderError,
)
from pyntpot.maps.track import BoundingBox

log = logging.getLogger(__name__)

PUBLIC = "https://api.opentopodata.org/v1"

#: Locations the public server accepts in one call.
POINTS_PER_CALL = 100

#: Seconds to pause after each call, to stay inside one call a second.
PAUSE_S = 1.1

#: Seconds to wait for one reply.
TIMEOUT_S = 240.0

#: Where the public server and its datasets are described.
ABOUT = "https://www.opentopodata.org/"

#: The public server's datasets that are NASA's SRTM data.
SRTM_DATASETS = frozenset({"srtm30m", "srtm90m"})

#: The credit the SRTM datasets are owed.
SRTM_CREDIT = Credit(
    text="Elevation: NASA SRTM via OpenTopoData",
    url=ABOUT,
    short="elevation: NASA SRTM",
)


def dataset_credit(dataset: str) -> Credit:
    """Return the credit a dataset is owed when the caller gives none.

    Args:
        dataset: The dataset's name on the server.

    Returns:
        The NASA SRTM credit for `srtm30m` and `srtm90m`; for any other name a credit
        that names the dataset itself.
    """
    if dataset in SRTM_DATASETS:
        return SRTM_CREDIT
    return Credit(
        text=f"Elevation: {dataset} via OpenTopoData",
        url=ABOUT,
        short=f"elevation: {dataset}",
    )


class OpenTopoData:
    """An OpenTopoData server as an `Elevation` provider.

    Attributes:
        credit: The attribution the elevation data is owed: the dataset's, or the one
            `with_credit` was given. On the class it is the default dataset's, NASA SRTM.
        id: `opentopodata-<dataset>`, the name the fetch cache keys on.
    """

    credit: Credit = SRTM_CREDIT

    def __init__(
        self,
        contact: str,
        endpoint: str = PUBLIC,
        dataset: str = "srtm30m",
        *,
        budget: int = 1000,
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Set up the provider; no request is made.

        Args:
            contact: How the server's operator can reach the caller, such as an email
                address or a project URL.
            endpoint: The server's base URL, without the dataset.
            dataset: The dataset to sample.
            budget: The most calls this instance may make.
            client: The HTTP client to use, or `None` for one per call.
            sleep: Called with the pause in seconds after each call.

        Raises:
            ValueError: When `contact` is empty.
        """
        if not contact.strip():
            raise ValueError("OpenTopoData needs a contact string for its User-Agent")
        self.id = f"opentopodata-{dataset}"
        self.credit = dataset_credit(dataset)
        self._url = f"{endpoint.rstrip('/')}/{dataset}"
        self._headers = {"User-Agent": f"pyntpot/{version('pyntpot')} ({contact})"}
        self._budget = budget
        self._calls = 0
        self._client = client
        self._sleep = sleep

    def with_credit(self, credit: Credit) -> Self:
        """Return this provider owed `credit` in place of its dataset's.

        The returned provider has the same server, dataset, `id`, client and pause. Its
        call count starts at this one's and is counted apart from it afterwards. This
        provider is left as it was.

        Args:
            credit: The attribution the served data is owed.

        Returns:
            A new provider whose `credit` is the given one.
        """
        other = copy.copy(self)
        other.credit = credit
        return other

    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Return an `n` by `n` elevation grid over the box.

        Raises:
            ProviderBudgetExceededError: Before the call that would pass the budget.
            ProviderError: When a call fails, answers a status other than `OK` or
                answers something unreadable.
        """
        south, west, north, east = box
        lats = tuple(south + (north - south) * i / (n - 1) for i in range(n))
        lons = tuple(west + (east - west) * j / (n - 1) for j in range(n))
        points = [(la, lo) for la in lats for lo in lons]
        values: list[float] = []
        for start in range(0, len(points), POINTS_PER_CALL):
            batch = points[start : start + POINTS_PER_CALL]
            values.extend(self._call(batch))
            log.info("elevation %d/%d", len(values), len(points))
            self._sleep(PAUSE_S)
        return ElevationGrid(n=n, box=box, lats=lats, lons=lons, elev=tuple(values))

    def _call(self, batch: list[tuple[float, float]]) -> list[float]:
        """Ask for one batch of points and return their elevations in order."""
        if self._calls >= self._budget:
            raise ProviderBudgetExceededError(
                f"{self.id} would pass its budget of {self._budget} calls"
            )
        self._calls += 1
        locations = "|".join(f"{a:.6f},{b:.6f}" for a, b in batch)
        params = {"locations": locations}
        try:
            if self._client is not None:
                response = self._client.get(self._url, params=params, headers=self._headers)
            else:
                with httpx.Client(timeout=TIMEOUT_S, follow_redirects=True) as client:
                    response = client.get(self._url, params=params, headers=self._headers)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"{self.id} request failed: {exc}") from exc
        try:
            payload = json.loads(response.text)
            status = payload.get("status")
            if status != "OK":
                raise ProviderError(f"{self.id} said {status!r}")
            return [
                0.0 if r["elevation"] is None else float(r["elevation"]) for r in payload["results"]
            ]
        except (json.JSONDecodeError, AttributeError, KeyError, TypeError) as exc:
            raise ProviderError(f"{self.id} answered something unreadable") from exc
