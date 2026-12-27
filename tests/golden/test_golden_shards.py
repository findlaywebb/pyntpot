"""The golden shards: every golden test in exactly one, and one check that speaks for them all."""

import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest
from ruamel.yaml import YAML

from support import REPO_ROOT
from support.golden_shards import COSTS, Shard, assign_shards, parse_shard

WORKFLOW = REPO_ROOT / ".github" / "workflows" / "golden.yml"
JOBS = YAML(typ="safe").load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def _collecting(*args: str) -> subprocess.Popen[str]:
    """Start a pytest that lists the golden tests a run with `args` would select."""
    command = [sys.executable, "-m", "pytest", "-m", "golden", "--collect-only", *args]
    return subprocess.Popen(command, cwd=REPO_ROOT, stdout=subprocess.PIPE, text=True)


def _node_ids(process: subprocess.Popen[str]) -> list[str]:
    """Wait for a listing and return its test IDs, requiring that it succeeded."""
    out, _ = process.communicate()
    assert process.returncode == 0, out
    return [line for line in out.splitlines() if "::" in line]


class Listing(NamedTuple):
    """The test IDs pytest selects: without a shard, and for each shard of the macOS matrix."""

    whole: list[str]
    shards: list[list[str]]


@pytest.fixture(scope="module")
def listing() -> Listing:
    """Collect the golden tests once whole and once per shard, side by side."""
    matrix = JOBS["golden-macos-shard"]["strategy"]["matrix"]["shard"]
    whole = _collecting()
    shards = [_collecting(f"--golden-shard={shard}/{len(matrix)}") for shard in matrix]
    return Listing(_node_ids(whole), [_node_ids(shard) for shard in shards])


class TestAssignShards:
    """Which shard each unit goes to, on literal tables."""

    def test_the_assignment_is_pinned_for_a_literal_table(self) -> None:
        """Dearest first onto the lightest shard, ties by name and then to the lowest shard."""
        costs = {"d": 10.0, "b": 30.0, "a": 40.0, "c": 30.0}
        assert assign_shards(costs, 2) == {"a": 1, "b": 2, "c": 2, "d": 1}

    def test_the_order_of_the_units_does_not_matter(self) -> None:
        """Runners that collect in different random orders agree on the assignment."""
        costs = {"a": 5.0, "b": 5.0, "c": 5.0, "d": 1.0}
        assert assign_shards(dict(reversed(costs.items())), 3) == assign_shards(costs, 3)


class TestParseShard:
    """The `K/N` the option takes."""

    def test_a_shard_is_its_index_and_the_count(self) -> None:
        """`2/3` is the second of three."""
        assert parse_shard("2/3") == Shard(index=2, count=3)

    @pytest.mark.parametrize("text", ["0/2", "3/2", "1/0", "2", "/2", "a/b", "1/2/3"])
    def test_a_shard_that_does_not_exist_is_refused(self, text: str) -> None:
        """An index outside 1 to N, or text of another form, raises rather than selecting nothing."""
        with pytest.raises(ValueError, match="shard"):
            parse_shard(text)


class TestTheMacosShards:
    """What pytest collects for each shard of the workflow's matrix, against an unsharded run."""

    def test_together_they_are_the_whole_golden_selection_once(self, listing: Listing) -> None:
        """Every golden test is in one shard, none is in two, and no shard is empty."""
        assert all(listing.shards)
        assert sorted(node for shard in listing.shards for node in shard) == sorted(listing.whole)

    def test_the_modules_that_share_a_paint_stay_in_one_shard(self, listing: Listing) -> None:
        """The tests that read `default_paint` are never split, so no shard repeats its paint."""
        sharing = (
            "tests/golden/test_parity.py::",
            "tests/unit/maps/test_route_ink.py::",
            "tests/unit/maps/lettering/test_notes.py::",
        )
        found = [
            {module for module in sharing if any(node.startswith(module) for node in shard)}
            for shard in listing.shards
        ]
        assert [modules for modules in found if modules] == [set(sharing)]

    def test_every_test_id_and_module_with_a_cost_is_a_golden_one(self, listing: Listing) -> None:
        """A renamed test takes its cost with it, or the shards drift apart unseen."""
        known = {*listing.whole, *(node.partition("::")[0] for node in listing.whole)}
        assert {name for name in COSTS if name.startswith("tests/")} <= known


class TestTheWorkflow:
    """What `golden.yml` runs, read from the file itself."""

    def test_each_job_passes_its_own_shard_to_the_golden_step(self) -> None:
        """The matrix entry and the matrix size reach pytest; Linux runs the one whole shard."""
        macos, ubuntu = JOBS["golden-macos-shard"], JOBS["golden-ubuntu"]
        assert macos["env"]["GOLDEN_SHARD"] == "${{ matrix.shard }}/${{ strategy.job-total }}"
        assert ubuntu["env"]["GOLDEN_SHARD"] == "1/1"
        assert macos["steps"] == ubuntu["steps"]
        parity = [step["run"] for step in macos["steps"] if "--golden-shard" in step.get("run", "")]
        assert len(parity) == 1
        assert "--golden-shard=${{ env.GOLDEN_SHARD }}" in parity[0]

    def test_no_golden_test_is_left_out_on_linux(self) -> None:
        """The Linux jobs select the whole golden suite between them: in one, or with the gallery's pictures in another."""
        selected = {
            job["env"].get("GOLDEN_SELECT", "golden")
            for job in JOBS.values()
            if job["runs-on"] == "ubuntu-latest" and "GOLDEN_SHARD" in job.get("env", {})
        }
        assert selected in ({"golden"}, {"golden and not picture", "golden and picture"})

    def test_the_first_macos_shard_checks_the_pinned_plate_hashes(self) -> None:
        """The matrix has a shard 1, and the arm64 step runs on macOS in that shard."""
        job = JOBS["golden-macos-shard"]
        steps = [step for step in job["steps"] if "test_paper.py" in step.get("run", "")]
        assert job["strategy"]["matrix"]["shard"][0] == 1
        assert [step["if"] for step in steps] == [
            "env.GOLDEN_OS == 'macos-15' && startsWith(env.GOLDEN_SHARD, '1/')"
        ]

    def test_no_two_jobs_upload_an_artifact_of_the_same_name(self) -> None:
        """Every artifact is named by the job's own key, which on macOS holds the shard."""
        macos, ubuntu = JOBS["golden-macos-shard"], JOBS["golden-ubuntu"]
        assert macos["env"]["GOLDEN_ARTIFACT"] == "macos-15-${{ matrix.shard }}"
        assert ubuntu["env"]["GOLDEN_ARTIFACT"] == "ubuntu-latest"
        names = [
            step["with"]["name"]
            for step in macos["steps"]
            if "upload-artifact" in step.get("uses", "")
        ]
        assert names == [
            "golden-paints-${{ env.GOLDEN_ARTIFACT }}",
            "golden-diffs-${{ env.GOLDEN_ARTIFACT }}",
        ]

    def test_the_macos_check_reports_whatever_happens_to_the_shards(self) -> None:
        """The job with the check's name always runs, because a skipped job passes as a check."""
        gate = JOBS["golden-macos"]
        assert gate["name"] == "golden (macos-15)"
        assert gate["if"] == "${{ always() }}"
        assert gate["needs"] == ["changes", "golden-macos-shard"]
        assert gate["steps"][0]["env"] == {
            "NEEDED": "${{ needs.changes.outputs.macos }}",
            "SHARDS": "${{ needs.golden-macos-shard.result }}",
        }

    @pytest.mark.parametrize(
        ("needed", "shards", "passes"),
        [
            ("true", "success", True),
            ("", "success", True),
            ("false", "skipped", True),
            ("true", "failure", False),
            ("true", "cancelled", False),
            ("true", "skipped", False),
            ("", "skipped", False),
            ("false", "failure", False),
        ],
        ids=[
            "every-shard-passed",
            "paths-unknown-and-every-shard-passed",
            "leg-not-needed",
            "a-shard-failed",
            "a-shard-was-cancelled",
            "skipped-though-needed",
            "skipped-with-paths-unknown",
            "failed-though-not-needed",
        ],
    )
    def test_the_macos_check_passes_only_on_success_or_a_leg_not_needed(
        self, tmp_path: Path, needed: str, shards: str, passes: bool
    ) -> None:
        """The check's own script fails on any other result of the shards."""
        script = JOBS["golden-macos"]["steps"][0]["run"]
        done = subprocess.run(
            ["bash", "-e", "-c", script],
            cwd=tmp_path,
            env={"NEEDED": needed, "SHARDS": shards},
            capture_output=True,
            check=False,
        )
        assert (done.returncode == 0) is passes
