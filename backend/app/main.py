"""FastAPI surface for the World Cup 2026 final prediction.

Everything is derived from a fixed dataset, so responses are deterministic and
cached at import. The bootstrap is the one expensive call (~4s), so it is
computed once on startup rather than per-request.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import data as D
from . import model as M

_cache: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    _cache["prediction"] = M.predict()
    _cache["bootstrap"] = M.bootstrap(n=1500)
    _cache["sensitivity"] = {
        "opponent_elo": M.sensitivity_to_elo(),
        "elo_slope": M.sensitivity_to_elo_slope(),
    }
    _cache["dataset"] = D.dataset()
    yield
    _cache.clear()


app = FastAPI(
    title="World Cup 2026 Final Prediction API",
    description="Spain vs Argentina, 19 July 2026, MetLife Stadium.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "final": D.FINAL}


@app.get("/api/dataset")
def dataset():
    """Raw inputs: both teams' runs, history, head-to-head, market odds."""
    return _cache["dataset"]


@app.get("/api/prediction")
def prediction():
    """The headline call, plus every intermediate quantity behind it."""
    return _cache["prediction"]


@app.get("/api/uncertainty")
def uncertainty():
    """Bootstrap spread and sensitivity checks -- how much to trust the above."""
    return {"bootstrap": _cache["bootstrap"], "sensitivity": _cache["sensitivity"]}


@app.get("/api/everything")
def everything():
    """One call for the frontend -- avoids a request waterfall on page load."""
    return {
        "dataset": _cache["dataset"],
        "prediction": _cache["prediction"],
        "uncertainty": {
            "bootstrap": _cache["bootstrap"],
            "sensitivity": _cache["sensitivity"],
        },
    }
