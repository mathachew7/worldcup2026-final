import { motion, useInView } from "motion/react";
import { useRef } from "react";
import type { Everything } from "../api";
import { pct } from "../api";
import { Section } from "./primitives";

/** Maps a probability in [0,1] to a position on the 0-100% axis. */
const x = (p: number) => `${p * 100}%`;

export default function Uncertainty({ data }: { data: Everything }) {
  const b = data.uncertainty.bootstrap;
  const point = data.prediction.prediction.probabilities.Spain;
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });

  const slope = data.uncertainty.sensitivity.elo_slope;
  const oppElo = data.uncertainty.sensitivity.opponent_elo;
  const slopeVals = Object.values(slope);
  const oppVals = Object.values(oppElo);

  return (
    <Section
      id="uncertainty"
      eyebrow="05 — The honest part"
      title="Why you should hold this loosely"
      lede={
        <>
          Most prediction pages stop at the number. The number is the least interesting
          thing here. Seven matches per team is a tiny sample, and a model that pretends
          otherwise is lying to you.
        </>
      }
    >
      <div className="band-card" ref={ref}>
        <div className="band-head">
          <h4>If this tournament were replayed 1,500 times</h4>
          <p>
            Resampling the results from the fitted rates and refitting each time. The two
            bands below are the same quantity at two levels of trust — what this
            tournament's data supports on its own, and what it supports once the market
            is folded in.
          </p>
        </div>

        <div className="band">
          <div className="band-track">
            {/* Two bands, same quantity, different amounts of trust: what the
                tournament data alone supports, and what it supports once the
                market is folded in. The point estimate sits on the blended one. */}
            <motion.div
              className="band-range wide"
              initial={{ opacity: 0, scaleX: 0 }}
              animate={inView ? { opacity: 1, scaleX: 1 } : undefined}
              transition={{ duration: 0.9, ease: [0.22, 0.61, 0.36, 1] }}
              style={{
                left: x(b.model_only.p05),
                width: x(b.model_only.p95 - b.model_only.p05),
                transformOrigin: "left",
              }}
            />
            <motion.div
              className="band-range"
              initial={{ opacity: 0, scaleX: 0 }}
              animate={inView ? { opacity: 1, scaleX: 1 } : undefined}
              transition={{ duration: 0.9, delay: 0.25, ease: [0.22, 0.61, 0.36, 1] }}
              style={{
                left: x(b.blended.p05),
                width: x(b.blended.p95 - b.blended.p05),
                transformOrigin: "left",
              }}
            />
            <motion.div
              className="band-point"
              initial={{ opacity: 0, scale: 0 }}
              animate={inView ? { opacity: 1, scale: 1 } : undefined}
              transition={{ duration: 0.5, delay: 0.9, type: "spring", stiffness: 240 }}
              style={{ left: x(point) }}
            >
              <span className="band-point-label">{pct(point, 1)}</span>
            </motion.div>
            <div className="band-even" style={{ left: "50%" }}>
              <span>coin flip</span>
            </div>
          </div>

          <div className="band-axis" aria-hidden="true">
            {[0, 0.25, 0.5, 0.75, 1].map((t) => (
              <span key={t} style={{ left: x(t) }}>{pct(t)}</span>
            ))}
          </div>

          <div className="band-key">
            <span><i className="band-key-sw solid" /> Published call, blended with the market — {pct(b.blended.p05, 1)} to {pct(b.blended.p95, 1)}</span>
            <span><i className="band-key-sw faint" /> Tournament data alone — {pct(b.model_only.p05, 1)} to {pct(b.model_only.p95, 1)}</span>
          </div>

          <p className="band-caption">
            Read the faint band first: on seven matches per side, this tournament's
            results alone cannot distinguish{" "}
            <strong>{pct(b.model_only.p05, 1)}</strong> from{" "}
            <strong>{pct(b.model_only.p95, 1)}</strong>. The bottom of it is Argentina
            comfortably favoured. Folding in the market roughly halves that spread — but
            only if you trust the market, and the lower edge still sits near a coin flip.
            Either way the honest summary is the same: a lean, not a lock.
          </p>
        </div>
      </div>

      <div className="robust-grid">
        <div className="robust">
          <h4>What barely matters</h4>
          <p className="robust-lead">
            Eight of the twelve opponent Elo ratings are estimates. Shifting them all by
            ±50 points moves Spain by under a point:
          </p>
          <div className="robust-range">
            <span>{pct(Math.min(...oppVals), 1)}</span>
            <div className="robust-bar"><i style={{ width: "6%" }} /></div>
            <span>{pct(Math.max(...oppVals), 1)}</span>
          </div>
          <p className="robust-note">Reassuring — the call does not hinge on our guesses.</p>
        </div>

        <div className="robust">
          <h4>What matters more</h4>
          <p className="robust-lead">
            The opponent-strength slope is pinned at 0.10 per 100 Elo rather than fitted.
            Across a plausible 0.05–0.20 it moves Spain by{" "}
            {((Math.max(...slopeVals) - Math.min(...slopeVals)) * 100).toFixed(1)} points:
          </p>
          <div className="robust-range">
            <span>{pct(Math.min(...slopeVals), 1)}</span>
            <div className="robust-bar"><i style={{ width: "38%" }} /></div>
            <span>{pct(Math.max(...slopeVals), 1)}</span>
          </div>
          <p className="robust-note">
            Every value in that range still says Spain — the lean survives, the margin moves.
          </p>
        </div>
      </div>

      <div className="limits">
        <h4>Four things this model cannot see</h4>
        <ol>
          <li>
            <strong>Messi.</strong> The model counts his goals but has no term for a
            player who has scored in six straight knockout matches and assisted the
            90th-minute winner four days ago. Nothing in a Poisson rate captures that.
          </li>
          <li>
            <strong>Team news.</strong> Romero's knee, Molina's thigh, whether Yamal
            starts. All of it lands after the final whistle of the semis and none of it
            is in here. The market has it; the model does not — which is exactly why we
            blend the two.
          </li>
          <li>
            <strong>Tactics.</strong> Scaloni has four days to design a plan for one
            opponent. Argentina beat Egypt from two down and England from one down; that
            is a side with a coach who solves problems in-game.
          </li>
          <li>
            <strong>Independence.</strong> The Poisson treats the two teams' goals as
            independent. Real matches are not: a goal changes how both sides play. This
            slightly understates draws, which slightly understates Argentina.
          </li>
        </ol>
      </div>
    </Section>
  );
}
