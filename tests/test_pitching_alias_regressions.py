"""
Regression tests for #339: pitching stat aliases that did not match the keys
the MLB Stats API actually returns.

The base models ignore unknown fields, so a wrong alias does not raise; the
value is silently dropped and the field stays ``None``. These tests use stat
payloads recorded from the live API (Tarik Skubal, person 669373, 2025
regular season, ``group=pitching``) and check that each affected field is
populated with the real value.
"""

import pytest

from mlbstatsapi._parsers.stats import parse_split_stats
from mlbstatsapi.models.stats.pitching import AdvancedPitchingSplit, SimplePitchingSplit


# Recorded from /api/v1/people/669373/stats?stats=season&group=pitching&season=2025
SKUBAL_2025_SEASON = {
    "age": 28,
    "gamesPlayed": 31,
    "gamesStarted": 31,
    "groundOuts": 160,
    "airOuts": 168,
    "runs": 55,
    "doubles": 26,
    "triples": 2,
    "homeRuns": 18,
    "strikeOuts": 241,
    "baseOnBalls": 33,
    "intentionalWalks": 0,
    "hits": 141,
    "hitByPitch": 5,
    "avg": ".200",
    "atBats": 706,
    "obp": ".240",
    "slg": ".319",
    "ops": ".559",
    "caughtStealing": 4,
    "stolenBases": 3,
    "stolenBasePercentage": ".429",
    "caughtStealingPercentage": ".571",
    "groundIntoDoublePlay": 10,
    "numberOfPitches": 2849,
    "era": "2.21",
    "inningsPitched": "195.1",
    "wins": 13,
    "losses": 6,
    "saves": 0,
    "saveOpportunities": 0,
    "holds": 0,
    "blownSaves": 0,
    "earnedRuns": 48,
    "whip": "0.89",
    "battersFaced": 748,
    "outs": 586,
    "gamesPitched": 31,
    "completeGames": 1,
    "shutouts": 1,
    "strikes": 2003,
    "strikePercentage": ".700",
    "hitBatsmen": 5,
    "balks": 2,
    "wildPitches": 3,
    "pickoffs": 1,
    "totalBases": 225,
    "groundOutsToAirouts": "0.95",
    "winPercentage": ".684",
    "pitchesPerInning": "14.59",
    "gamesFinished": 0,
    "strikeoutWalkRatio": "7.30",
    "strikeoutsPer9Inn": "11.10",
    "walksPer9Inn": "1.52",
    "hitsPer9Inn": "6.50",
    "runsScoredPer9": "2.53",
    "homeRunsPer9": "0.83",
    "inheritedRunners": 0,
    "inheritedRunnersScored": 0,
    "catchersInterference": 0,
    "sacBunts": 2,
    "sacFlies": 2,
}

# Recorded from /api/v1/people/669373/stats?stats=seasonAdvanced&group=pitching&season=2025
SKUBAL_2025_SEASON_ADVANCED = {
    "age": 28,
    "winningPercentage": ".684",
    "runsScoredPer9": "2.53",
    "battersFaced": 748,
    "babip": ".274",
    "obp": ".240",
    "slg": ".319",
    "ops": ".559",
    "strikeoutsPer9": "11.10",
    "baseOnBallsPer9": "1.52",
    "homeRunsPer9": "0.83",
    "hitsPer9": "6.50",
    "strikesoutsToWalks": "7.30",
    "inheritedRunners": 0,
    "inheritedRunnersScored": 0,
    "bequeathedRunners": 12,
    "bequeathedRunnersScored": 4,
    "stolenBases": 3,
    "caughtStealing": 4,
    "qualityStarts": 21,
    "gamesFinished": 0,
    "doubles": 26,
    "triples": 2,
    "gidp": 10,
    "gidpOpp": 59,
    "wildPitches": 3,
    "balks": 2,
    "pickoffs": 1,
    "totalSwings": 1552,
    "swingAndMisses": 508,
    "strikeoutsMinusWalksPercentage": ".278",
    "gidpPercentage": ".169",
    "battersFacedPerGame": "24.13",
    "inningsPitchedPerGame": "6.30",
    "buntsFailed": 9,
    "buntsMissedTipped": 0,
    "whiffPercentage": ".325",
    "flyBallPercentage": ".273",
    "ballsInPlay": 469,
    "runSupport": 100,
    "strikePercentage": ".700",
    "pitchesPerInning": "14.59",
    "pitchesPerPlateAppearance": "3.809",
    "walksPerPlateAppearance": ".044",
    "strikeoutsPerPlateAppearance": ".322",
    "homeRunsPerPlateAppearance": ".024",
    "walksPerStrikeout": ".137",
    "iso": ".119",
    "flyOuts": 96,
    "popOuts": 36,
    "lineOuts": 36,
    "groundOuts": 160,
    "flyHits": 32,
    "popHits": 0,
    "lineHits": 74,
    "groundHits": 35,
}


def _accepted_keys(model) -> set[str]:
    """Every incoming key that populates some field on ``model``."""
    keys = set()
    for name, info in model.model_fields.items():
        keys.add(info.alias or name)
        alias = info.validation_alias
        if alias is not None:
            keys.update(alias.choices if hasattr(alias, "choices") else [alias])
    return keys


def test_season_payload_populates_groundout_and_airout_fields():
    split = SimplePitchingSplit.model_validate(SKUBAL_2025_SEASON)

    assert split.groundouts == 160
    assert split.airouts == 168
    assert split.groundouts_to_airouts == pytest.approx(0.95)


def test_game_log_payload_populates_simple_flyouts():
    """``flyOuts`` is omitted from ``season`` but sent in ``gameLog`` splits."""
    # Skubal's 2025-03-27 start, from stats=gameLog&group=pitching&season=2025
    split = SimplePitchingSplit.model_validate(
        {"flyOuts": 4, "groundOuts": 7, "airOuts": 6, "groundOutsToAirouts": "1.17"}
    )

    assert split.flyouts == 4
    assert split.groundouts == 7
    assert split.airouts == 6
    assert split.groundouts_to_airouts == pytest.approx(1.17)


def test_season_advanced_payload_populates_batted_ball_out_fields():
    split = AdvancedPitchingSplit.model_validate(SKUBAL_2025_SEASON_ADVANCED)

    assert split.flyouts == 96
    assert split.popouts == 36
    assert split.lineouts == 36
    assert split.groundouts == 160
    assert split.flyball_percentage == pytest.approx(0.273)


def test_season_advanced_accepts_mlb_misspelled_strikeouts_to_walks():
    """MLB sends ``strikesoutsToWalks`` (extra "s")."""
    split = AdvancedPitchingSplit.model_validate(SKUBAL_2025_SEASON_ADVANCED)

    assert split.strikeouts_to_walks == pytest.approx(7.30)


def test_strikeouts_to_walks_also_accepts_the_correct_spelling():
    """Keeps working if MLB ever fixes the typo."""
    split = AdvancedPitchingSplit.model_validate({"strikeoutsToWalks": "7.30"})

    assert split.strikeouts_to_walks == pytest.approx(7.30)


def test_snake_case_field_names_still_populate():
    """populate_by_name must keep working for callers that build splits directly."""
    simple = SimplePitchingSplit(groundouts=1, airouts=2, flyouts=3, groundouts_to_airouts=0.5)
    advanced = AdvancedPitchingSplit(
        strikeouts_to_walks=2.0,
        flyouts=1,
        popouts=2,
        lineouts=3,
        groundouts=4,
        flyball_percentage=0.3,
    )

    assert (simple.groundouts, simple.airouts, simple.flyouts) == (1, 2, 3)
    assert simple.groundouts_to_airouts == pytest.approx(0.5)
    assert advanced.strikeouts_to_walks == pytest.approx(2.0)
    assert (advanced.flyouts, advanced.popouts, advanced.lineouts, advanced.groundouts) == (1, 2, 3, 4)
    assert advanced.flyball_percentage == pytest.approx(0.3)


@pytest.mark.parametrize(
    "model, payload",
    [
        (SimplePitchingSplit, SKUBAL_2025_SEASON),
        (AdvancedPitchingSplit, SKUBAL_2025_SEASON_ADVANCED),
    ],
)
def test_every_recorded_key_maps_to_a_field(model, payload):
    """No key in a real payload should be silently dropped by ``extra="ignore"``."""
    unmapped = sorted(set(payload) - _accepted_keys(model))

    assert unmapped == []


def test_parsed_pitching_season_split_carries_fixed_fields():
    """The fix must hold through the shared stats parser, not just the model."""
    body = {
        "stats": [
            {
                "type": {"displayName": "season"},
                "group": {"displayName": "pitching"},
                "totalSplits": 1,
                "splits": [{"season": "2025", "stat": SKUBAL_2025_SEASON}],
            },
            {
                "type": {"displayName": "seasonAdvanced"},
                "group": {"displayName": "pitching"},
                "totalSplits": 1,
                "splits": [{"season": "2025", "stat": SKUBAL_2025_SEASON_ADVANCED}],
            },
        ]
    }

    stats = parse_split_stats(body)
    season = stats["pitching"]["season"].splits[0].stat
    advanced = stats["pitching"]["seasonAdvanced"].splits[0].stat

    assert season.groundouts == 160
    assert season.airouts == 168
    assert advanced.strikeouts_to_walks == pytest.approx(7.30)


# Each fixed field: (model, attribute, key MLB sends, historical output key).
# The historical key is what model_dump(by_alias=True) produced before this
# fix, so data exported with older versions must keep loading and the output
# shape must not change.
FIXED_FIELDS = [
    (SimplePitchingSplit, "flyouts", "flyOuts", "flyouts"),
    (SimplePitchingSplit, "groundouts", "groundOuts", "groundouts"),
    (SimplePitchingSplit, "airouts", "airOuts", "airouts"),
    (SimplePitchingSplit, "groundouts_to_airouts", "groundOutsToAirouts", "groundoutsToAirouts"),
    (AdvancedPitchingSplit, "flyouts", "flyOuts", "flyouts"),
    (AdvancedPitchingSplit, "popouts", "popOuts", "popouts"),
    (AdvancedPitchingSplit, "lineouts", "lineOuts", "lineouts"),
    (AdvancedPitchingSplit, "groundouts", "groundOuts", "groundouts"),
    (AdvancedPitchingSplit, "flyball_percentage", "flyBallPercentage", "flyballPercentage"),
    (AdvancedPitchingSplit, "strikeouts_to_walks", "strikesoutsToWalks", "strikeoutsToWalks"),
]


@pytest.mark.parametrize("model, field, mlb_key, output_key", FIXED_FIELDS)
def test_older_export_key_still_loads(model, field, mlb_key, output_key):
    split = model.model_validate({output_key: 7})

    assert getattr(split, field) == 7


@pytest.mark.parametrize("model, field, mlb_key, output_key", FIXED_FIELDS)
def test_mlb_key_is_dumped_under_the_historical_output_key(model, field, mlb_key, output_key):
    dumped = model.model_validate({mlb_key: 7}).model_dump(by_alias=True)

    assert dumped[output_key] == 7
    assert mlb_key not in dumped


def test_groundouts_to_airouts_round_trips_through_an_export():
    """The maintainer's example: MLB's key in, the existing key out, and back in."""
    parsed = SimplePitchingSplit.model_validate({"groundOutsToAirouts": "0.95"})
    exported = parsed.model_dump(by_alias=True, exclude_none=True)

    assert exported == {"groundoutsToAirouts": 0.95}
    assert SimplePitchingSplit.model_validate(exported).groundouts_to_airouts == pytest.approx(0.95)


def test_strikeouts_to_walks_reads_mlb_typo_but_writes_correct_spelling():
    parsed = AdvancedPitchingSplit.model_validate({"strikesoutsToWalks": "7.30"})

    assert parsed.model_dump(by_alias=True, exclude_none=True) == {"strikeoutsToWalks": 7.3}


@pytest.mark.parametrize(
    "model, payload",
    [
        (SimplePitchingSplit, SKUBAL_2025_SEASON),
        (AdvancedPitchingSplit, SKUBAL_2025_SEASON_ADVANCED),
    ],
)
def test_full_payload_round_trips_through_by_alias_export(model, payload):
    original = model.model_validate(payload)
    reloaded = model.model_validate(original.model_dump(by_alias=True))

    assert reloaded == original
