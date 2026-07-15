"""Tournament dataset for the 2026 FIFA World Cup final: Spain vs Argentina.

All match results are real and sourced from FIFA/ESPN reporting as of 2026-07-15,
after both semi-finals had been played.

Elo ratings are World Football Elo (eloratings.net). Four are confirmed values as
of 2026-07-07; the rest are estimates, flagged per-team via `elo_confirmed`. The
model's opponent-strength adjustment leans on these, so the estimates are a real
source of uncertainty -- see `model.sensitivity_to_elo`.
"""

from dataclasses import dataclass, field, asdict
from typing import Literal

Round = Literal["group", "r32", "r16", "qf", "sf"]

# Reference Elo: roughly a mid-table World Cup qualifier. The model is invariant
# to this choice (it is absorbed into the intercept); it exists to keep the
# fitted coefficients human-readable.
ELO_REF = 1800.0


@dataclass(frozen=True)
class Opponent:
    name: str
    elo: float
    elo_confirmed: bool


# Elo as of 2026-07-07. Spain 2177, Argentina 2151, France 2143, England 2076 are
# reported values; the others are estimates consistent with each side's ranking
# band and tournament run.
OPPONENTS: dict[str, Opponent] = {
    "France": Opponent("France", 2143, True),
    "England": Opponent("England", 2076, True),
    "Portugal": Opponent("Portugal", 2050, False),
    "Belgium": Opponent("Belgium", 1960, False),
    "Uruguay": Opponent("Uruguay", 1950, False),
    "Switzerland": Opponent("Switzerland", 1860, False),
    "Austria": Opponent("Austria", 1810, False),
    "Algeria": Opponent("Algeria", 1760, False),
    "Egypt": Opponent("Egypt", 1755, False),
    "Cape Verde": Opponent("Cape Verde", 1700, False),
    "Saudi Arabia": Opponent("Saudi Arabia", 1610, False),
    "Jordan": Opponent("Jordan", 1560, False),
}

FINALIST_ELO: dict[str, float] = {"Spain": 2177.0, "Argentina": 2151.0}


@dataclass(frozen=True)
class Match:
    team: str
    opponent: str
    goals_for: int
    goals_against: int
    round: Round
    date: str
    minutes: int = 90  # 120 when the tie went to extra time
    note: str = ""

    @property
    def went_to_extra_time(self) -> bool:
        return self.minutes > 90


# --- Spain: 13 scored, 1 conceded in 7 matches. No match beyond 90 minutes. ---
SPAIN_MATCHES: list[Match] = [
    Match("Spain", "Cape Verde", 0, 0, "group", "2026-06-15",
          note="Flat opener; Yamal only fit enough for the bench."),
    Match("Spain", "Saudi Arabia", 4, 0, "group", "2026-06-21"),
    Match("Spain", "Uruguay", 1, 0, "group", "2026-06-26"),
    Match("Spain", "Austria", 3, 0, "r32", "2026-07-02"),
    Match("Spain", "Portugal", 1, 0, "r16", "2026-07-06"),
    Match("Spain", "Belgium", 2, 1, "qf", "2026-07-10",
          note="Only goal Spain has conceded all tournament."),
    Match("Spain", "France", 2, 0, "sf", "2026-07-14",
          note="Oyarzabal 22' pen, Porro 58'. Oyarzabal's 5th of the tournament."),
]

# --- Argentina: 19 scored, 7 conceded in 7 matches. Two ties went to extra time. ---
ARGENTINA_MATCHES: list[Match] = [
    Match("Argentina", "Algeria", 3, 0, "group", "2026-06-16",
          note="Messi hat-trick."),
    Match("Argentina", "Austria", 2, 0, "group", "2026-06-22",
          note="Messi brace; became the all-time World Cup top scorer."),
    Match("Argentina", "Jordan", 3, 1, "group", "2026-06-27",
          note="Messi off the bench, free-kick 80'."),
    Match("Argentina", "Cape Verde", 3, 2, "r32", "2026-07-03", minutes=120,
          note="Needed extra time against a debutant side."),
    Match("Argentina", "Egypt", 3, 2, "r16", "2026-07-07",
          note="Came back from 2-0 down. Messi scored in a record 6th straight knockout match."),
    Match("Argentina", "Switzerland", 3, 1, "qf", "2026-07-11", minutes=120,
          note="Alvarez 112', Lautaro 121'. Messi assist only."),
    Match("Argentina", "England", 2, 1, "sf", "2026-07-15",
          note="Gordon 55' for England; Fernandez 85' and 90' (Messi assist) to win it."),
]

ALL_MATCHES: list[Match] = SPAIN_MATCHES + ARGENTINA_MATCHES


@dataclass(frozen=True)
class HeadToHead:
    played: int = 14
    spain_wins: int = 6
    argentina_wins: int = 6
    draws: int = 2
    world_cup_meetings: int = 1
    world_cup_note: str = (
        "Met once at a World Cup, in 1966 (England). Argentina won 2-1. "
        "This is their first ever meeting in a final."
    )
    last_meeting: str = "March 2018 friendly: Spain 6-1 Argentina (Messi did not play)."


@dataclass(frozen=True)
class TeamContext:
    name: str
    elo: float
    fifa_rank: int
    world_cup_titles: int
    title_years: list[int]
    last_final: int
    unbeaten_run: str
    rest_days: int
    extra_time_minutes: int  # minutes played beyond regulation this tournament
    key_notes: list[str] = field(default_factory=list)


SPAIN = TeamContext(
    name="Spain",
    elo=2177,
    fifa_rank=2,
    world_cup_titles=1,
    title_years=[2010],
    last_final=2010,
    unbeaten_run="37 matches unbeaten -- the longest run in Spain's history.",
    rest_days=5,   # SF 2026-07-14 -> final 2026-07-19
    extra_time_minutes=0,
    key_notes=[
        "Conceded exactly one goal in seven matches (Belgium, QF).",
        "Outscored the last six opponents 13-1 after the 0-0 opener vs Cape Verde.",
        "Reigning European champions.",
        "Lamine Yamal back to full fitness after an April hamstring injury.",
        "Mikel Oyarzabal leads the side with 5 goals.",
    ],
)

ARGENTINA = TeamContext(
    name="Argentina",
    elo=2151,
    fifa_rank=1,
    world_cup_titles=3,
    title_years=[1978, 1986, 2022],
    last_final=2022,
    unbeaten_run="Unbeaten in this tournament; 7 wins from 7.",
    rest_days=4,   # SF 2026-07-15 -> final 2026-07-19
    extra_time_minutes=60,
    key_notes=[
        "Defending champions and FIFA world no. 1.",
        "Won all seven, but three were one-goal games and two needed extra time.",
        "Trailed Egypt 2-0 in the R16 and still won 3-2.",
        "Messi is the all-time World Cup top scorer and has scored in a record six straight knockout matches.",
        "60 extra minutes in the legs versus Spain's zero.",
        "Romero (knee) and Molina (thigh) have carried knocks through the knockouts.",
    ],
)


@dataclass(frozen=True)
class MarketOdds:
    """Opening prices for the final, collected 2026-07-15."""
    book: str
    spain_decimal: float
    argentina_decimal: float


MARKET: list[MarketOdds] = [
    MarketOdds("Paddy Power", 1.615, 2.375),   # Spain 8/13, Argentina 11/8
    MarketOdds("ESPN BET", 1.641, 2.400),      # Spain -156
    MarketOdds("BetMGM", 1.730, 2.250),        # Spain -137
]


def market_consensus() -> dict[str, float]:
    """Overround-adjusted market probability that each side lifts the trophy."""
    spain, argentina = [], []
    for m in MARKET:
        raw_s, raw_a = 1 / m.spain_decimal, 1 / m.argentina_decimal
        overround = raw_s + raw_a
        spain.append(raw_s / overround)
        argentina.append(raw_a / overround)
    s = sum(spain) / len(spain)
    return {"Spain": s, "Argentina": 1 - s}


FINAL = {
    "date": "2026-07-19",
    "kickoff_et": "15:00",
    "venue": "New York New Jersey Stadium (MetLife), East Rutherford, NJ",
    "teams": ["Spain", "Argentina"],
}


def dataset() -> dict:
    """The whole dataset, JSON-ready."""
    return {
        "final": FINAL,
        "teams": {"Spain": asdict(SPAIN), "Argentina": asdict(ARGENTINA)},
        "matches": {
            "Spain": [asdict(m) for m in SPAIN_MATCHES],
            "Argentina": [asdict(m) for m in ARGENTINA_MATCHES],
        },
        "head_to_head": asdict(HeadToHead()),
        "opponents": {k: asdict(v) for k, v in OPPONENTS.items()},
        "market": {
            "books": [asdict(m) for m in MARKET],
            "consensus": market_consensus(),
        },
    }
