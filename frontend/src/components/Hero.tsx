import { motion, useReducedMotion } from "motion/react";
import type { Everything } from "../api";
import { pct } from "../api";
import { CountUp } from "./primitives";

/** The probability split bar. Animates out from an even 50/50 to the model's
 *  call, which is the whole story of the page in one gesture. */
function SplitBar({ spain }: { spain: number }) {
  const reduced = useReducedMotion();
  const argentina = 1 - spain;

  return (
    <div className="split">
      <div className="split-labels">
        <span className="split-label" style={{ color: "var(--spain)" }}>
          Spain <strong><CountUp to={spain * 100} format={(v) => `${v.toFixed(1)}%`} /></strong>
        </span>
        <span className="split-label" style={{ color: "var(--argentina)" }}>
          <strong><CountUp to={argentina * 100} format={(v) => `${v.toFixed(1)}%`} /></strong> Argentina
        </span>
      </div>

      <div className="split-track" role="img"
           aria-label={`Spain ${pct(spain, 1)} to lift the trophy, Argentina ${pct(argentina, 1)}`}>
        <motion.div
          className="split-fill spain"
          initial={reduced ? { width: `${spain * 100}%` } : { width: "50%" }}
          animate={{ width: `${spain * 100}%` }}
          transition={{ duration: 1.3, delay: 0.5, ease: [0.22, 0.61, 0.36, 1] }}
        />
        <motion.div
          className="split-fill argentina"
          initial={reduced ? { width: `${argentina * 100}%` } : { width: "50%" }}
          animate={{ width: `${argentina * 100}%` }}
          transition={{ duration: 1.3, delay: 0.5, ease: [0.22, 0.61, 0.36, 1] }}
        />
        {/* The coin-flip reference. If the bar barely clears it, that is the point. */}
        <div className="split-ref" aria-hidden="true"><span>even</span></div>
      </div>
    </div>
  );
}

export default function Hero({ data }: { data: Everything }) {
  const { prediction, dataset, uncertainty } = data;
  const spain = prediction.prediction.probabilities.Spain;
  const b = uncertainty.bootstrap;

  return (
    <header className="hero">
      <div className="hero-wash" aria-hidden="true" />
      <div className="hero-inner">
        <motion.div
          className="hero-meta"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.7 }}
        >
          <span className="pill">FIFA World Cup 2026 · Final</span>
          <span className="hero-meta-sep" aria-hidden="true">/</span>
          <span>Sunday 19 July · {dataset.final.kickoff_et} ET</span>
          <span className="hero-meta-sep" aria-hidden="true">/</span>
          <span>MetLife Stadium</span>
        </motion.div>

        <motion.h1
          className="hero-title"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.1, ease: [0.22, 0.61, 0.36, 1] }}
        >
          <span className="t-spain">Spain</span>
          <span className="hero-v">v</span>
          <span className="t-arg">Argentina</span>
        </motion.h1>

        <motion.p
          className="hero-sub"
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.2 }}
        >
          The best defence anyone has brought to a World Cup in a generation, against the
          best player who has ever played in one. Here is what the numbers say — and how
          much of it you should actually believe.
        </motion.p>

        <SplitBar spain={spain} />

        <motion.div
          className="hero-caveat"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.6, delay: 1.6 }}
        >
          <span className="caveat-dot" aria-hidden="true" />
          <p>
            Spain are favourites — but on seven matches per side, the honest 90% range for
            that number is <strong>{pct(b.blended.p05)}–{pct(b.blended.p95)}</strong>, and
            on the tournament data alone it is{" "}
            <strong>{pct(b.model_only.p05)}–{pct(b.model_only.p95)}</strong>. Which means:
            a lean, not a lock.
          </p>
        </motion.div>
      </div>

      <motion.a
        href="#road"
        className="scroll-cue"
        aria-label="Scroll to the analysis"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 2 }}
      >
        <motion.span
          animate={{ y: [0, 6, 0] }}
          transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
        >
          ↓
        </motion.span>
      </motion.a>
    </header>
  );
}
