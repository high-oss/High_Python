# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""Rebuilds the committed index table from the canonical source and asserts
it still matches — the same guarantee ``test_review_findings.py`` gives the
generated OpenAPI types, applied to ``scripts/regenerate_index_map.py``'s
output (datafeed plan, Phase 1: "each SDK ships a test that rebuilds the
join from the committed source").

The canonical source, ``High/sdk/index-feed-map.json``, lives one directory
above every SDK repo — it is shared by all five and is not part of this
repo, so it is not present inside the Docker container the project's own
test command mounts. Rather than skip there, this rebuilds from a pinned
copy committed at ``tests/fixtures/index-feed-map.json`` instead, so the
check runs in CI every time. ``scripts/regenerate_index_map.py`` refreshes
that fixture together with the generated module whenever it is run for
real against the canonical file — the two are meant to move together,
exactly like the REST client's ``spec.lock.json`` and its generated types.
"""

import importlib.util
import json
from pathlib import Path

from high_openapi.feed._index_map import AMBIGUOUS_INDEX_KEYS, INDEX_FEED_MAP

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE_SOURCE = REPO_ROOT / "tests" / "fixtures" / "index-feed-map.json"


class TestCommittedTableSanity:
    def test_has_the_same_eighty_eight_entries_as_the_high_app(self):
        assert len(INDEX_FEED_MAP) == 88

    def test_every_entry_is_a_segment_symbol_pair(self):
        for scrip_key, (segment, symbol) in INDEX_FEED_MAP.items():
            assert isinstance(scrip_key, str) and "@" in scrip_key
            assert segment in ("nse_cm", "bse_cm")
            assert isinstance(symbol, str) and symbol != ""

    def test_the_four_upstream_rows_with_no_feed_counterpart_are_absent(self):
        # See the datafeed plan, Phase 1: HANGSENG BEES-NAV, S&P BSE
        # CARBONEX, S&P BSE GREENEX and S&P BSE DOLLEX 30 have no feed
        # counterpart and must never appear here.
        absent_keys = {"NSE@26016", "BSE@19058", "BSE@19081", "BSE@19018"}
        assert absent_keys.isdisjoint(INDEX_FEED_MAP.keys())
        assert absent_keys.isdisjoint(AMBIGUOUS_INDEX_KEYS.keys())

    def test_known_examples_from_the_plan(self):
        assert INDEX_FEED_MAP["NSE@26000"] == ("nse_cm", "Nifty 50")
        assert INDEX_FEED_MAP["NSE@26009"] == ("nse_cm", "Nifty Bank")
        assert INDEX_FEED_MAP["BSE@19000"] == ("bse_cm", "SENSEX")


class TestAppOverrides:
    """The HIGH app's table, verified against the live feed, settles the keys
    the canonical source lists as ambiguous and adds the one it lacks."""

    def test_nothing_is_left_ambiguous(self):
        assert AMBIGUOUS_INDEX_KEYS == {}

    def test_the_app_names_win(self):
        assert INDEX_FEED_MAP["NSE@26002"] == ("nse_cm", "Nifty FMCG")
        assert INDEX_FEED_MAP["NSE@26020"] == ("nse_cm", "Nifty PSU Bank")
        assert INDEX_FEED_MAP["NSE@26034"] == ("nse_cm", "Nifty Metal")
        assert INDEX_FEED_MAP["NSE@26040"] == ("nse_cm", "Nifty Commodities")
        assert INDEX_FEED_MAP["NSE@26044"] == ("nse_cm", "NIFTY MIDCAP 100")
        assert INDEX_FEED_MAP["NSE@26046"] == ("nse_cm", "NIFTY SMLCAP 100")
        assert INDEX_FEED_MAP["NSE@26144"] == ("nse_cm", "Nifty Housing")


class TestRebuildMatchesTheCommittedModule:
    def test_rebuilding_from_the_fixture_matches_the_committed_table(self):
        path = REPO_ROOT / "scripts" / "regenerate_index_map.py"
        spec = importlib.util.spec_from_file_location("regenerate_index_map", path)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)

        source = script.apply_overrides(json.loads(FIXTURE_SOURCE.read_text(encoding="utf-8")))

        assert {
            entry["scripKey"]: (entry["feedSegment"], entry["feedSymbol"]) for entry in source["indices"]
        } == INDEX_FEED_MAP
        assert {entry["scripKey"]: tuple(entry["candidates"]) for entry in source["ambiguous"]} == AMBIGUOUS_INDEX_KEYS
