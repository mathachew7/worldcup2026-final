"""Tests for the prediction model.

These target the things that can silently go wrong in a model like this: a
probability that doesn't sum to 1, a sign error in the Elo adjustment, the
extra-time offset being ignored, or the bootstrap corrupting the real dataset.
"""

import numpy as np
import pytest

from backend.app import data as D
from backend.app import model as M


# --- dataset sanity -------------------------------------------------------

def test_tournament_totals_match_reported_results():
    """Spain 13-1, Argentina 19-7. If these drift, the source data was edited."""
    spain_gf = sum(m.goals_for for m in D.SPAIN_MATCHES)
    spain_ga = sum(m.goals_against for m in D.SPAIN_MATCHES)
    arg_gf = sum(m.goals_for for m in D.ARGENTINA_MATCHES)
    arg_ga = sum(m.goals_against for m in D.ARGENTINA_MATCHES)
    assert (spain_gf, spain_ga) == (13, 1)
    assert (arg_gf, arg_ga) == (19, 7)


def test_both_teams_played_seven_and_are_unbeaten():
    for matches in (D.SPAIN_MATCHES, D.ARGENTINA_MATCHES):
        assert len(matches) == 7
        assert all(m.goals_for >= m.goals_against for m in matches)


def test_every_opponent_has_an_elo():
    for m in D.ALL_MATCHES:
        assert m.opponent in D.OPPONENTS


def test_only_argentina_played_extra_time():
    assert all(not m.went_to_extra_time for m in D.SPAIN_MATCHES)
    assert sum(m.minutes - 90 for m in D.ARGENTINA_MATCHES) == 60


def test_market_consensus_is_a_probability_pair():
    c = D.market_consensus()
    assert c["Spain"] + c["Argentina"] == pytest.approx(1.0)
    # Every book had Spain favoured; the consensus must reflect that.
    assert c["Spain"] > 0.5


# --- fitting --------------------------------------------------------------

def test_fit_recovers_the_qualitative_story():
    """Spain's defence better, Argentina's attack better. This is the page's thesis;
    if a refactor flips it, the page is lying."""
    f = M.fit()
    assert f.defence["Spain"] < f.defence["Argentina"]
    assert f.attack["Argentina"] > f.attack["Spain"]


def test_elo_slope_is_not_fitted():
    """It is pinned on purpose -- fitting it inverted the sign. See ELO_SLOPE."""
    assert M.fit().elo_slope == M.ELO_SLOPE
    assert M.fit(elo_slope=0.2).elo_slope == 0.2


def test_stronger_opponents_suppress_goals():
    """A positive Elo slope must mean: harder opponent -> we score less, concede more."""
    is_spain = np.array([1.0])
    offset = np.array([0.0])
    theta = np.array([0.0, 0.5, 0.5, -0.5, -0.5])
    weak = M._rates(theta, is_spain, np.array([-2.0]), offset, 0.10)
    strong = M._rates(theta, is_spain, np.array([+2.0]), offset, 0.10)
    assert strong[0] < weak[0]   # score fewer against a stronger side
    assert strong[1] > weak[1]   # concede more to a stronger side


def test_extra_time_matches_use_a_minutes_offset():
    """A 3-2 over 120' must imply a lower per-90 rate than a 3-2 over 90'."""
    _, _, _, _, offset = M._design()
    aet = [i for i, m in enumerate(D.ALL_MATCHES) if m.went_to_extra_time]
    assert len(aet) == 2
    for i in aet:
        assert offset[i] == pytest.approx(np.log(120 / 90))
    reg = [i for i, m in enumerate(D.ALL_MATCHES) if not m.went_to_extra_time]
    assert all(offset[i] == 0.0 for i in reg)


def test_ridge_shrinks_team_effects_toward_zero():
    loose = M.fit(ridge=0.01)
    tight = M.fit(ridge=50.0)
    assert abs(tight.attack["Spain"]) < abs(loose.attack["Spain"])
    assert abs(tight.defence["Spain"]) < abs(loose.defence["Spain"])


# --- probabilities --------------------------------------------------------

def test_scoreline_matrix_sums_to_one():
    m = M.scoreline_matrix(1.5, 1.0)
    assert m.sum() == pytest.approx(1.0)
    assert (m >= 0).all()


def test_resolve_final_leaves_no_draw():
    """A final must produce a winner: the two win probabilities sum to 1."""
    r = M.resolve_final(1.5, 1.0)
    lift = r["lift_trophy"]
    assert lift["Spain"] + lift["Argentina"] == pytest.approx(1.0)


def test_resolve_final_is_symmetric_under_equal_rates():
    """Equal goal rates must give an even match, tilted only by the penalty nudge.

    The shootout edge applies only on the branch that actually reaches a shootout,
    so the tilt away from 50% is P(pens) * the nudge -- roughly half a point, not
    the full three.
    """
    r = M.resolve_final(1.2, 1.2)
    pens = M.penalty_probability()
    expected = 0.5 - r["penalties_reached"] * (0.5 - pens["Spain"])
    assert r["lift_trophy"]["Spain"] == pytest.approx(expected, abs=1e-6)
    assert r["lift_trophy"]["Spain"] < 0.5      # Argentina's shootout edge shows up
    assert r["lift_trophy"]["Spain"] > 0.49     # ...but only barely


def test_a_higher_goal_rate_monotonically_helps():
    base = M.resolve_final(1.2, 1.2)["lift_trophy"]["Spain"]
    better = M.resolve_final(1.8, 1.2)["lift_trophy"]["Spain"]
    worse = M.resolve_final(0.8, 1.2)["lift_trophy"]["Spain"]
    assert worse < base < better


def test_penalties_are_reached_less_often_than_extra_time():
    r = M.resolve_final(1.5, 1.0)
    assert r["penalties_reached"] < r["extra_time_reached"]


def test_fatigue_penalises_argentina_only():
    adj = M.fatigue_adjustment()
    assert adj["Spain"] == pytest.approx(1.0)      # no ET, most rest
    assert adj["Argentina"] < 1.0                   # 60' of ET, one fewer rest day
    assert adj["Argentina"] > 0.9                   # ...but it must stay a small effect


def test_fatigue_lowers_argentinas_expected_goals():
    f = M.fit()
    with_fatigue = M.expected_goals(f, fatigue=True)
    without = M.expected_goals(f, fatigue=False)
    assert with_fatigue["Argentina"] < without["Argentina"]
    assert with_fatigue["Spain"] == pytest.approx(without["Spain"])


# --- blending and reporting ----------------------------------------------

def test_blend_sits_between_model_and_market():
    market = D.market_consensus()["Spain"]
    model_p = 0.90
    b = M.blend(model_p)
    assert min(model_p, market) < b < max(model_p, market)


def test_blend_of_the_market_is_the_market():
    market = D.market_consensus()["Spain"]
    assert M.blend(market) == pytest.approx(market)


def test_predict_reports_spain_and_stays_probabilistic():
    p = M.predict()
    probs = p["prediction"]["probabilities"]
    assert probs["Spain"] + probs["Argentina"] == pytest.approx(1.0)
    assert p["prediction"]["winner"] == "Spain"
    # A 61% call must never be dressed up as certainty.
    assert p["prediction"]["confidence"] in {"slight", "moderate"}


def test_all_three_signals_lean_spain():
    s = M.predict()["signals"]
    assert all(v["Spain"] > 0.5 for v in s.values())


def test_elo_expectation_matches_the_closed_form():
    e = M.elo_expectation()
    diff = D.FINALIST_ELO["Spain"] - D.FINALIST_ELO["Argentina"]
    assert e["Spain"] == pytest.approx(1 / (1 + 10 ** (-diff / 400)))
    assert e["Spain"] + e["Argentina"] == pytest.approx(1.0)


def test_top_scorelines_are_sorted_and_probable():
    p = M.predict()
    tops = p["top_scorelines"]
    probs = [t["probability"] for t in tops]
    assert probs == sorted(probs, reverse=True)
    # The likeliest single scoreline in a tight final should be a modest number.
    assert 0.05 < probs[0] < 0.20


# --- uncertainty ----------------------------------------------------------

def test_bootstrap_restores_the_real_results():
    """The bootstrap mutates the frozen match records in place. If it ever fails to
    put them back, every later call silently reports garbage."""
    before = [(m.goals_for, m.goals_against) for m in D.ALL_MATCHES]
    M.bootstrap(n=25)
    after = [(m.goals_for, m.goals_against) for m in D.ALL_MATCHES]
    assert before == after


def test_bootstrap_blended_band_is_inside_the_model_only_band():
    """Blending with a fixed market price can only shrink the spread."""
    b = M.bootstrap(n=300)
    assert b["model_only"]["p05"] < b["blended"]["p05"]
    assert b["blended"]["p95"] < b["model_only"]["p95"]


def test_bootstrap_band_is_ordered_and_wide():
    b = M.bootstrap(n=300)
    for band in (b["blended"], b["model_only"]):
        assert band["p05"] < band["p50"] < band["p95"]
    # The headline honesty claim: seven matches per side cannot pin this down.
    spread = b["model_only"]["p95"] - b["model_only"]["p05"]
    assert spread > 0.25


def test_sensitivity_to_opponent_elo_is_small():
    """Eight of twelve opponent ratings are guesses; the call must not hinge on them."""
    s = M.sensitivity_to_elo()
    assert max(s.values()) - min(s.values()) < 0.02


def test_sensitivity_to_elo_slope_never_flips_the_call():
    s = M.sensitivity_to_elo_slope()
    assert all(v > 0.5 for v in s.values())


def test_elo_sensitivity_restores_original_ratings():
    before = {k: v.elo for k, v in D.OPPONENTS.items()}
    M.sensitivity_to_elo()
    assert {k: v.elo for k, v in D.OPPONENTS.items()} == before
