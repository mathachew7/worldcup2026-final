# World Cup 2026 Final — Spain vs Argentina

A prediction model and a one-page frontend for the 2026 World Cup final at MetLife Stadium, 19 July 2026.

**The call: Spain, 61.3%.**
**The honest version: 45%–67%, and 32%–76% on the tournament data alone.**

That gap is the point of the project. Most prediction pages publish the point estimate and stop.
Seven matches per team is a tiny sample, and the interval around a number built from it is enormous.
The page leads with the number and then spends a whole section explaining why you should hold it loosely.

## The finalists

Both arrived unbeaten. They got there completely differently.

| | Spain | Argentina |
|---|---|---|
| Record | 6W 1D | 7W |
| Goals | 13 scored, **1 conceded** | 19 scored, 7 conceded |
| Extra time played | 0 min | 60 min |
| Rest before the final | 5 days | 4 days |
| Elo (7 Jul) | 2177 | 2151 |
| FIFA rank | 2 | 1 |
| Titles | 1 (2010) | 3 (1978, 1986, 2022) |

Spain conceded a single goal in seven matches — to Belgium in the quarter-final — while beating
Portugal, Belgium and France in the knockouts.
Argentina won all seven but needed extra time twice and came back from 2–0 down against Egypt.

## How the model works

Raw goal totals are misleading: Spain's 13–1 came partly against Saudi Arabia and Cape Verde,
and two of Argentina's wins ran to 120 minutes, which inflates their counts. The model corrects both.

1. **Poisson regression** on all 14 matches. Each team gets an attack and a defence coefficient.
2. **Opponent adjustment** via Elo, so beating France counts for more than beating Jordan.
3. **Minutes as an exposure offset**, so a 3–2 over 120′ isn't scored as a 3–2 over 90′.
4. **Ridge prior** shrinking team effects toward average — essential with seven matches per side.
5. **Scoreline distribution** → resolve draws through extra time → penalties, the way a real final resolves.
6. **Blend 50/50 with the betting market**, which prices the team news and tactics the model can't see.

### The one number that isn't fitted

The opponent-strength slope is **pinned at 0.10 per 100 Elo, not estimated**. We tried fitting it and
it came back negative — implying stronger opponents score *fewer* goals against you. That isn't a real
effect. With two finalists and twelve opponents there is almost no independent variation to estimate it
from: Spain happened to draw the harder opponents and conceded once all tournament, while Argentina's
goals-against came mostly against Jordan, Cape Verde and Egypt. The slope was absorbing team identity.
So it's pinned to an externally calibrated value, and `sensitivity_to_elo_slope` reports what a wrong
pin would cost (about 2.6 points across a plausible 0.05–0.20 — the lean survives, the margin moves).

### What it found

Adjusted for opposition, **Argentina have the better attack** (2.13 vs 1.76 goals per 90 against an
average opponent). Spain's defence is the difference: 0.54 conceded per 90 against Argentina's 1.00.
The final is Spain's defence against Argentina's attack.

| Signal | Spain | Argentina |
|---|---|---|
| This model | 64.2% | 35.8% |
| Betting market | 58.5% | 41.5% |
| Raw Elo (26 pts) | 53.7% | 46.3% |
| **Published (50/50 blend)** | **61.3%** | **38.7%** |

Likeliest scoreline: **Spain 1–0, at 13.2%**. Nothing is close to certain — 26.3% of the time
it's level after 90 minutes and 14.8% of the time it goes to penalties.

### What it can't see

Messi. Team news. Tactics. And it treats the two teams' goals as independent, which real matches aren't.
That's exactly why the market gets half the weight.

## Running it

```bash
# Backend — http://localhost:8000
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn backend.app.main:app --port 8000

# Frontend — http://localhost:5173
cd frontend && npm install && npm run dev
```

The backend fits the model and runs a 1,500-sample bootstrap once at startup (~4s), then serves
from cache, so responses are deterministic.

### API

| Endpoint | Returns |
|---|---|
| `GET /api/health` | liveness + the final's details |
| `GET /api/dataset` | both teams' runs, history, head-to-head, market odds |
| `GET /api/prediction` | the call plus every intermediate quantity |
| `GET /api/uncertainty` | bootstrap bands and sensitivity checks |
| `GET /api/everything` | all of the above in one call (what the frontend uses) |

### Tests

```bash
.venv/bin/python -m pytest backend/tests -q
```

29 tests, covering the things that fail silently: probabilities summing to 1, the Elo sign convention,
the extra-time offset, the blend staying between its inputs, and the bootstrap restoring the real
results after mutating them.

## Layout

```
backend/app/data.py     the dataset — every match, Elo, odds, with sources
backend/app/model.py    the model — fitting, resolution, bootstrap, sensitivity
backend/app/main.py     FastAPI
backend/tests/          29 tests
frontend/src/           React + Framer Motion, one page, six sections
```

## Notes on the data

Match results are real, via FIFA and ESPN, correct as of 15 July 2026 — after both semi-finals
(Spain 2–0 France; Argentina 2–1 England, Fernández 85' and 90').
Elo via eloratings.net: Spain, Argentina, France and England are reported values; the other eight
opponent ratings are estimates, flagged as `elo_confirmed: false`. Shifting all of them ±50 points
moves the call by under a point, so nothing hinges on those guesses.
Odds from Paddy Power, ESPN BET and BetMGM, with the overround removed.

Not betting advice. The whole point of the uncertainty section is that it isn't good enough to be.
