export type TeamName = "Spain" | "Argentina";

export interface Match {
  team: string;
  opponent: string;
  goals_for: number;
  goals_against: number;
  round: "group" | "r32" | "r16" | "qf" | "sf";
  date: string;
  minutes: number;
  note: string;
}

export interface TeamContext {
  name: string;
  elo: number;
  fifa_rank: number;
  world_cup_titles: number;
  title_years: number[];
  last_final: number;
  unbeaten_run: string;
  rest_days: number;
  extra_time_minutes: number;
  key_notes: string[];
}

export interface Dataset {
  final: { date: string; kickoff_et: string; venue: string; teams: string[] };
  teams: Record<TeamName, TeamContext>;
  matches: Record<TeamName, Match[]>;
  head_to_head: {
    played: number;
    spain_wins: number;
    argentina_wins: number;
    draws: number;
    world_cup_meetings: number;
    world_cup_note: string;
    last_meeting: string;
  };
  opponents: Record<string, { name: string; elo: number; elo_confirmed: boolean }>;
  market: {
    books: { book: string; spain_decimal: number; argentina_decimal: number }[];
    consensus: Record<TeamName, number>;
  };
}

export interface Prediction {
  fit: {
    intercept: number;
    attack: Record<TeamName, number>;
    defence: Record<TeamName, number>;
    elo_slope: number;
    elo_slope_is_fitted: boolean;
    log_likelihood: number;
    n_obs: number;
    n_params: number;
    ridge: number;
  };
  expected_goals: Record<TeamName, number>;
  expected_goals_before_fatigue: Record<TeamName, number>;
  fatigue_adjustment: Record<TeamName, number>;
  regulation: { Spain: number; Argentina: number; draw: number };
  extra_time_reached: number;
  penalties_reached: number;
  top_scorelines: { spain: number; argentina: number; probability: number }[];
  scoreline_matrix: number[][];
  signals: Record<"model" | "market" | "elo", Record<TeamName, number>>;
  prediction: {
    winner: TeamName;
    probabilities: Record<TeamName, number>;
    model_weight: number;
    confidence: string;
  };
}

export interface Spread {
  mean: number;
  p05: number;
  p50: number;
  p95: number;
}

export interface Uncertainty {
  bootstrap: {
    n: number;
    /** The published quantity: model blended 50/50 with the market. */
    blended: Spread;
    /** What the tournament data alone supports. Wider. */
    model_only: Spread;
  };
  sensitivity: {
    opponent_elo: Record<string, number>;
    elo_slope: Record<string, number>;
  };
}

export interface Everything {
  dataset: Dataset;
  prediction: Prediction;
  uncertainty: Uncertainty;
}

const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export async function fetchEverything(): Promise<Everything> {
  const res = await fetch(`${BASE}/api/everything`);
  if (!res.ok) throw new Error(`API returned ${res.status} ${res.statusText}`);
  return res.json();
}

export const pct = (p: number, digits = 0) => `${(p * 100).toFixed(digits)}%`;

export const ROUND_LABEL: Record<Match["round"], string> = {
  group: "Group",
  r32: "Round of 32",
  r16: "Round of 16",
  qf: "Quarter-final",
  sf: "Semi-final",
};
