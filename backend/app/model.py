"""Prediction model for the 2026 World Cup final.

The approach, in one paragraph
------------------------------
Raw tournament goal totals are misleading: Spain's 13-1 came partly against Saudi
Arabia and Cape Verde, and two of Argentina's wins ran to 120 minutes, which
inflates their goal counts. So we fit a Poisson regression that adjusts for both.
Each team gets an attack and a defence coefficient; every opponent's strength is
proxied by its Elo rating; minutes played enter as an exposure offset so a
120-minute win is not scored as if it were a 90-minute one. We fit by penalised
maximum likelihood (a ridge prior shrinks the coefficients toward average, which
matters a lot with only seven matches per side), then turn the two fitted goal
rates into a scoreline distribution, resolve draws through extra time and
penalties the way a real final resolves them, and finally blend the result with
the betting market.

Why blend with the market
-------------------------
Fourteen matches is a thin sample and the model cannot see team news, tactics, or
the fact that Argentina's manager has four days to plan for Yamal. The market
prices all of that. The model is the independent signal; the market is the
prior. We publish both, and the blend, rather than hiding the disagreement.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.optimize import minimize
from scipy.stats import poisson

from . import data as D

MAX_GOALS = 10          # scoreline grid: 0..10 covers >99.99% of the mass
RIDGE = 2.0             # ridge prior on the team effects; see `fit`

# How much opponent strength moves goal rates, per 100 Elo points, on the log
# scale. This is FIXED rather than fitted, deliberately.
#
# We tried fitting it. With two finalists and twelve opponents, the sample has
# almost no independent variation in it: Spain happened to draw the harder
# opponents and conceded once all tournament, while Argentina's goals-against
# came largely against Jordan, Cape Verde and Egypt. Fitted freely, the
# goals-conceded slope came out NEGATIVE -- i.e. "stronger opponents score less
# against you" -- which is not a real effect, it is the slope absorbing team
# identity. Seven matches per side cannot separate the two.
#
# So we pin it to an externally calibrated value instead. 0.10 per 100 Elo
# implies a top side (Elo ~2150) scores ~45% fewer goals against another top
# side than against an Elo-1800 opponent, and is consistent with the historical
# relationship between Elo gap and goal margin in international football.
# `sensitivity_to_elo_slope` reports what happens if this is wrong.
ELO_SLOPE = 0.10
EXTRA_TIME_SCALE = 30 / 90   # extra time is 30 minutes
# Goals are scored at a slightly lower rate in extra time than in regulation --
# tired legs, and both sides are usually managing the tie toward penalties.
EXTRA_TIME_INTENSITY = 0.85


# ---------------------------------------------------------------------------
# Fitting
# ---------------------------------------------------------------------------

@dataclass
class Fit:
    """Fitted coefficients. All on a log-goal-rate scale."""
    intercept: float
    attack: dict[str, float]     # Spain / Argentina
    defence: dict[str, float]    # Spain / Argentina
    elo_slope: float             # fixed, not fitted -- see ELO_SLOPE
    log_likelihood: float
    n_obs: int

    @property
    def n_params(self) -> int:
        return 5


def _design() -> tuple[np.ndarray, ...]:
    """Unpack the match list into arrays.

    Every match contributes two Poisson observations: goals the finalist scored,
    and goals it conceded.
    """
    teams, elos, gf, ga, minutes = [], [], [], [], []
    for m in D.ALL_MATCHES:
        teams.append(m.team)
        elos.append(D.OPPONENTS[m.opponent].elo)
        gf.append(m.goals_for)
        ga.append(m.goals_against)
        minutes.append(m.minutes)
    is_spain = np.array([t == "Spain" for t in teams], dtype=float)
    elo_c = (np.array(elos) - D.ELO_REF) / 100.0     # centred, per-100-Elo units
    offset = np.log(np.array(minutes) / 90.0)        # exposure: 120' games count as 120'
    return is_spain, elo_c, np.array(gf), np.array(ga), offset


def _rates(theta: np.ndarray, is_spain, elo_c, offset, elo_slope: float):
    mu, atk_e, atk_a, def_e, def_a = theta
    atk = np.where(is_spain == 1, atk_e, atk_a)
    dfn = np.where(is_spain == 1, def_e, def_a)
    # Goals we score: our attack, suppressed by a stronger opponent.
    log_gf = mu + atk - elo_slope * elo_c + offset
    # Goals we concede: our defence, punished by a stronger opponent.
    log_ga = mu + dfn + elo_slope * elo_c + offset
    return log_gf, log_ga


def _neg_penalised_ll(theta, is_spain, elo_c, gf, ga, offset, ridge, elo_slope) -> float:
    log_gf, log_ga = _rates(theta, is_spain, elo_c, offset, elo_slope)
    # Guard against overflow during the search.
    log_gf = np.clip(log_gf, -20, 3)
    log_ga = np.clip(log_ga, -20, 3)
    ll = np.sum(gf * log_gf - np.exp(log_gf)) + np.sum(ga * log_ga - np.exp(log_ga))
    # Ridge on the team effects only -- shrink toward "an average finalist".
    # The intercept is left unpenalised.
    penalty = ridge * np.sum(theta[1:5] ** 2)
    return -(ll - penalty)


def fit(ridge: float = RIDGE, elo_slope: float = ELO_SLOPE) -> Fit:
    is_spain, elo_c, gf, ga, offset = _design()
    theta0 = np.zeros(5)
    res = minimize(
        _neg_penalised_ll, theta0,
        args=(is_spain, elo_c, gf, ga, offset, ridge, elo_slope),
        method="L-BFGS-B", options={"maxiter": 5000, "ftol": 1e-12},
    )
    mu, atk_e, atk_a, def_e, def_a = res.x
    # Report the unpenalised log-likelihood at the fitted point.
    ll = -_neg_penalised_ll(res.x, is_spain, elo_c, gf, ga, offset, 0.0, elo_slope)
    return Fit(
        intercept=float(mu),
        attack={"Spain": float(atk_e), "Argentina": float(atk_a)},
        defence={"Spain": float(def_e), "Argentina": float(def_a)},
        elo_slope=elo_slope,
        log_likelihood=float(ll),
        n_obs=len(gf) * 2,
    )


def expected_goals(f: Fit, fatigue: bool = True) -> dict[str, float]:
    """Expected goals for each side in the final, over 90 minutes.

    In the final both attack and defence are known quantities, so we use the
    fitted coefficients directly rather than the Elo proxy.
    """
    lam_spain = np.exp(f.intercept + f.attack["Spain"] + f.defence["Argentina"])
    lam_arg = np.exp(f.intercept + f.attack["Argentina"] + f.defence["Spain"])
    if fatigue:
        adj = fatigue_adjustment()
        lam_spain *= adj["Spain"]
        lam_arg *= adj["Argentina"]
    return {"Spain": float(lam_spain), "Argentina": float(lam_arg)}


def fatigue_adjustment() -> dict[str, float]:
    """A small, explicit penalty for legs and rest.

    Argentina played 60 minutes of extra time and has one fewer rest day. This is
    the one adjustment in the model that is a judgement call rather than a fitted
    quantity, so it is deliberately small and kept in one place where it can be
    argued with. The size is anchored on published estimates that congested
    fixtures cost roughly 1-3% of output per extra 90 minutes played.
    """
    penalty_per_90 = 0.02
    penalty_per_rest_day = 0.015
    out = {}
    for t in (D.SPAIN, D.ARGENTINA):
        legs = (t.extra_time_minutes / 90.0) * penalty_per_90
        rest = (5 - t.rest_days) * penalty_per_rest_day
        out[t.name] = float(1.0 - legs - rest)
    return out


# ---------------------------------------------------------------------------
# From goal rates to a result
# ---------------------------------------------------------------------------

def scoreline_matrix(lam_spain: float, lam_arg: float) -> np.ndarray:
    """P(Spain scores i, Argentina scores j), independent Poisson."""
    ps = poisson.pmf(np.arange(MAX_GOALS + 1), lam_spain)
    pa = poisson.pmf(np.arange(MAX_GOALS + 1), lam_arg)
    m = np.outer(ps, pa)
    return m / m.sum()


def _wdl(matrix: np.ndarray) -> dict[str, float]:
    spain = float(np.tril(matrix, -1).sum())   # i > j
    arg = float(np.triu(matrix, 1).sum())      # j > i
    draw = float(np.trace(matrix))
    return {"Spain": spain, "Argentina": arg, "draw": draw}


def penalty_probability() -> dict[str, float]:
    """Shootouts are close to a coin flip and resist modelling.

    We nudge marginally toward Argentina: they have won their last three World Cup
    shootouts (2022 x2, 2026 has none yet), Dibu Martinez is the strongest
    shootout reputation in the sport, and Spain's shootout history is poor. This
    is worth a couple of points at most, and we cap it there.
    """
    return {"Spain": 0.47, "Argentina": 0.53}


def resolve_final(lam_spain: float, lam_arg: float) -> dict:
    """A final cannot end in a draw. Resolve 90' -> extra time -> penalties."""
    reg = scoreline_matrix(lam_spain, lam_arg)
    reg_wdl = _wdl(reg)

    et_lam_s = lam_spain * EXTRA_TIME_SCALE * EXTRA_TIME_INTENSITY
    et_lam_a = lam_arg * EXTRA_TIME_SCALE * EXTRA_TIME_INTENSITY
    et = scoreline_matrix(et_lam_s, et_lam_a)
    et_wdl = _wdl(et)

    pens = penalty_probability()

    # P(win) = win in 90 + draw*(win in ET) + draw*ET draw*(win on pens)
    d = reg_wdl["draw"]
    spain = reg_wdl["Spain"] + d * (et_wdl["Spain"] + et_wdl["draw"] * pens["Spain"])
    arg = reg_wdl["Argentina"] + d * (et_wdl["Argentina"] + et_wdl["draw"] * pens["Argentina"])
    total = spain + arg

    return {
        "regulation": reg_wdl,
        "extra_time_reached": d,
        "penalties_reached": d * et_wdl["draw"],
        "lift_trophy": {"Spain": spain / total, "Argentina": arg / total},
        "scoreline_matrix": reg.tolist(),
    }


def top_scorelines(matrix: np.ndarray, n: int = 6) -> list[dict]:
    flat = [
        {"spain": i, "argentina": j, "probability": float(matrix[i, j])}
        for i in range(MAX_GOALS + 1)
        for j in range(MAX_GOALS + 1)
    ]
    flat.sort(key=lambda r: r["probability"], reverse=True)
    return flat[:n]


# ---------------------------------------------------------------------------
# Uncertainty
# ---------------------------------------------------------------------------

def bootstrap(n: int = 2000, seed: int = 20260719) -> dict:
    """Parametric bootstrap over the fitted rates.

    With seven matches per team the coefficients are genuinely uncertain, and a
    single point estimate would oversell the model. We resample synthetic
    tournaments from the fitted rates, refit each one, and report the spread.
    """
    rng = np.random.default_rng(seed)
    base = fit()
    is_spain, elo_c, _, _, offset = _design()
    log_gf, log_ga = _rates(
        np.array([base.intercept, base.attack["Spain"], base.attack["Argentina"],
                  base.defence["Spain"], base.defence["Argentina"]]),
        is_spain, elo_c, offset, base.elo_slope,
    )
    mu_gf, mu_ga = np.exp(log_gf), np.exp(log_ga)

    saved_gf = [m.goals_for for m in D.ALL_MATCHES]
    saved_ga = [m.goals_against for m in D.ALL_MATCHES]
    draws = []
    try:
        for _ in range(n):
            sim_gf = rng.poisson(mu_gf)
            sim_ga = rng.poisson(mu_ga)
            for i, m in enumerate(D.ALL_MATCHES):
                object.__setattr__(m, "goals_for", int(sim_gf[i]))
                object.__setattr__(m, "goals_against", int(sim_ga[i]))
            f = fit()
            lam = expected_goals(f)
            r = resolve_final(lam["Spain"], lam["Argentina"])
            draws.append(r["lift_trophy"]["Spain"])
    finally:
        # Always restore the real results, even if a refit blows up.
        for i, m in enumerate(D.ALL_MATCHES):
            object.__setattr__(m, "goals_for", saved_gf[i])
            object.__setattr__(m, "goals_against", saved_ga[i])

    arr = np.array(draws)                      # model-only probabilities
    blended = np.array([blend(p) for p in draws])

    # The published band is the blended one, because the published point
    # estimate is blended. The model-only spread is reported alongside it: it is
    # the wider, more alarming number, and it is what the tournament data on its
    # own can actually support. Blending with a fixed market price halves it,
    # which is a real reduction in uncertainty only to the extent you trust the
    # market -- so we show both rather than quietly picking the flattering one.
    def summary(a: np.ndarray) -> dict:
        return {
            "mean": float(a.mean()),
            "p05": float(np.percentile(a, 5)),
            "p50": float(np.percentile(a, 50)),
            "p95": float(np.percentile(a, 95)),
        }

    return {"n": n, "blended": summary(blended), "model_only": summary(arr)}


def sensitivity_to_elo(shift: float = 50.0) -> dict:
    """How much does the answer move if our estimated opponent Elos are wrong?

    Eight of the twelve opponent ratings are estimates. We shift them all up and
    all down and refit, which is the pessimistic case (errors are unlikely to be
    perfectly correlated).
    """
    out = {}
    originals = {k: v.elo for k, v in D.OPPONENTS.items()}
    for label, delta in (("elo_minus_50", -shift), ("elo_plus_50", +shift)):
        for name, opp in D.OPPONENTS.items():
            if not opp.elo_confirmed:
                object.__setattr__(opp, "elo", originals[name] + delta)
        f = fit()
        lam = expected_goals(f)
        model_p = resolve_final(lam["Spain"], lam["Argentina"])["lift_trophy"]["Spain"]
        out[label] = blend(model_p)
    for name, opp in D.OPPONENTS.items():
        object.__setattr__(opp, "elo", originals[name])
    return out


def sensitivity_to_elo_slope() -> dict:
    """The Elo slope is pinned, not fitted, so show what a wrong pin would cost."""
    out = {}
    for slope in (0.05, 0.10, 0.15, 0.20):
        f = fit(elo_slope=slope)
        lam = expected_goals(f)
        model_p = resolve_final(lam["Spain"], lam["Argentina"])["lift_trophy"]["Spain"]
        out[f"slope_{slope:.2f}"] = blend(model_p)
    return out


# ---------------------------------------------------------------------------
# Blend + headline
# ---------------------------------------------------------------------------

MODEL_WEIGHT = 0.5   # equal weight: the model is independent, the market is informed


def blend(model_spain: float) -> float:
    """Fold a model probability into the published number.

    Everything the page reports is this quantity, so that the point estimate,
    the bootstrap band and the sensitivity ranges are all measuring the same
    thing. Mixing a blended point estimate with a model-only interval would
    quietly overstate the interval.
    """
    market = D.market_consensus()["Spain"]
    return MODEL_WEIGHT * model_spain + (1 - MODEL_WEIGHT) * market


def elo_expectation() -> dict[str, float]:
    """The classic Elo win expectancy, for reference. Ignores draws entirely."""
    diff = D.FINALIST_ELO["Spain"] - D.FINALIST_ELO["Argentina"]
    p = 1.0 / (1.0 + 10 ** (-diff / 400.0))
    return {"Spain": p, "Argentina": 1 - p}


def predict() -> dict:
    f = fit()
    lam = expected_goals(f)
    lam_raw = expected_goals(f, fatigue=False)
    result = resolve_final(lam["Spain"], lam["Argentina"])
    matrix = np.array(result["scoreline_matrix"])

    model_p = result["lift_trophy"]
    market_p = D.market_consensus()
    blended_spain = blend(model_p["Spain"])
    blended = {"Spain": blended_spain, "Argentina": 1 - blended_spain}

    winner = max(blended, key=blended.get)

    return {
        "final": D.FINAL,
        "fit": {
            "intercept": f.intercept,
            "attack": f.attack,
            "defence": f.defence,
            "elo_slope": f.elo_slope,
            "elo_slope_is_fitted": False,
            "log_likelihood": f.log_likelihood,
            "n_obs": f.n_obs,
            "n_params": f.n_params,
            "ridge": RIDGE,
        },
        "expected_goals": lam,
        "expected_goals_before_fatigue": lam_raw,
        "fatigue_adjustment": fatigue_adjustment(),
        "regulation": result["regulation"],
        "extra_time_reached": result["extra_time_reached"],
        "penalties_reached": result["penalties_reached"],
        "top_scorelines": top_scorelines(matrix),
        "scoreline_matrix": result["scoreline_matrix"],
        "signals": {
            "model": model_p,
            "market": market_p,
            "elo": elo_expectation(),
        },
        "prediction": {
            "winner": winner,
            "probabilities": blended,
            "model_weight": MODEL_WEIGHT,
            "confidence": _confidence_label(blended[winner]),
        },
    }


def _confidence_label(p: float) -> str:
    if p >= 0.70:
        return "strong"
    if p >= 0.60:
        return "moderate"
    if p >= 0.55:
        return "slight"
    return "coin-flip"
