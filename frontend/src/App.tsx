import { useEffect, useState } from "react";
import { motion, useScroll, useSpring } from "motion/react";
import { fetchEverything, type Everything } from "./api";
import Hero from "./components/Hero";
import RoadToFinal from "./components/RoadToFinal";
import Signals from "./components/Signals";
import Strengths from "./components/Strengths";
import Scorelines from "./components/Scorelines";
import Uncertainty from "./components/Uncertainty";
import Verdict from "./components/Verdict";
import "./App.css";

function ScrollProgress() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 120, damping: 28, restDelta: 0.001 });
  return <motion.div className="progress" style={{ scaleX }} aria-hidden="true" />;
}

export default function App() {
  const [data, setData] = useState<Everything | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchEverything().then(setData).catch((e: Error) => setError(e.message));
  }, []);

  if (error) {
    return (
      <main className="state">
        <h1>Can't reach the model</h1>
        <p className="state-sub">{error}</p>
        <p className="state-hint">
          Start the API with <code>uvicorn backend.app.main:app --port 8000</code> from
          the project root, then reload.
        </p>
      </main>
    );
  }

  if (!data) {
    return (
      <main className="state">
        <div className="spinner" aria-hidden="true" />
        <p className="state-sub">Fitting the model…</p>
      </main>
    );
  }

  return (
    <>
      <ScrollProgress />
      <Hero data={data} />
      <main>
        <RoadToFinal data={data} />
        <Signals data={data} />
        <Strengths data={data} />
        <Scorelines data={data} />
        <Uncertainty data={data} />
        <Verdict data={data} />
      </main>
      <footer className="footer">
        <p>
          Match data via FIFA and ESPN, correct as of 15 July 2026, after both semi-finals.
          Elo via eloratings.net — four ratings are reported values, the rest estimated.
          Odds from Paddy Power, ESPN BET and BetMGM, overround removed.
        </p>
        <p className="footer-dim">
          Built for the 2026 final. Not betting advice — the whole point of section 05 is
          that it isn't good enough to be.
        </p>
      </footer>
    </>
  );
}
