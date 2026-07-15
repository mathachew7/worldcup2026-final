import { motion, useInView } from "motion/react";
import { useRef } from "react";
import type { Everything, TeamName } from "../api";
import { Section } from "./primitives";

/**
 * Attack and defence are shown as goals-per-90 against a common yardstick (an
 * average Elo-1800 opponent), not as raw log coefficients -- the coefficients
 * are what the model fits, but "1.7 goals per 90" is what a person can read.
 */
function toRate(intercept: number, coef: number) {
  return Math.exp(intercept + coef);
}

function Bars({
  label,
  spain,
  argentina,
  max,
  lowerIsBetter = false,
}: {
  label: string;
  spain: number;
  argentina: number;
  max: number;
  lowerIsBetter?: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });
  const better: TeamName =
    lowerIsBetter ? (spain < argentina ? "Spain" : "Argentina") : spain > argentina ? "Spain" : "Argentina";

  const rows: { team: TeamName; v: number }[] = [
    { team: "Spain", v: spain },
    { team: "Argentina", v: argentina },
  ];

  return (
    <div className="metric" ref={ref}>
      <div className="metric-head">
        <h4>{label}</h4>
        <span className="metric-unit">goals per 90′ vs an average opponent</span>
      </div>
      {rows.map((r, i) => (
        <div className="bar-row" key={r.team}>
          <span className="bar-label" style={{ color: `var(--${r.team.toLowerCase()})` }}>
            {r.team}
          </span>
          <div className="bar-track">
            <motion.div
              className="bar-fill"
              style={{ background: `var(--${r.team.toLowerCase()})` }}
              initial={{ width: 0 }}
              animate={inView ? { width: `${(r.v / max) * 100}%` } : undefined}
              transition={{ duration: 0.85, delay: 0.1 + i * 0.1, ease: [0.22, 0.61, 0.36, 1] }}
            />
          </div>
          <span className="bar-value">
            {r.v.toFixed(2)}
            {r.team === better && <span className="bar-flag">best</span>}
          </span>
        </div>
      ))}
    </div>
  );
}

export default function Strengths({ data }: { data: Everything }) {
  const { fit, expected_goals } = data.prediction;
  const atkS = toRate(fit.intercept, fit.attack.Spain);
  const atkA = toRate(fit.intercept, fit.attack.Argentina);
  const defS = toRate(fit.intercept, fit.defence.Spain);
  const defA = toRate(fit.intercept, fit.defence.Argentina);
  const max = Math.max(atkS, atkA, defS, defA) * 1.15;

  return (
    <Section
      id="strengths"
      eyebrow="03 — The engine"
      title="Argentina have the better attack. It probably won't matter."
      lede={
        <>
          This is the finding that surprised me. Once you adjust for who they played,
          Argentina's attack rates <em>higher</em> than Spain's — 19 goals is 19 goals.
          But Spain's defence is not in the same conversation as anyone else's, and a
          final is decided by the collision of the two.
        </>
      }
    >
      <div className="metrics">
        <Bars label="Attack" spain={atkS} argentina={atkA} max={max} />
        <Bars label="Defence" spain={defS} argentina={defA} max={max} lowerIsBetter />
      </div>

      <div className="xg-callout">
        <div className="xg-side">
          <span className="xg-team t-spain">Spain</span>
          <span className="xg-num">{expected_goals.Spain.toFixed(2)}</span>
        </div>
        <div className="xg-mid">
          <span className="eyebrow">Expected goals in the final</span>
          <p>
            Spain's attack meets Argentina's defence, and Argentina's attack meets
            Spain's. That collision — not the raw goal totals — is the prediction.
          </p>
        </div>
        <div className="xg-side">
          <span className="xg-team t-arg">Argentina</span>
          <span className="xg-num">{expected_goals.Argentina.toFixed(2)}</span>
        </div>
      </div>
    </Section>
  );
}
