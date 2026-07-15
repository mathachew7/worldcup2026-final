import { motion, useInView } from "motion/react";
import { useRef, useState } from "react";
import type { Everything } from "../api";
import { pct } from "../api";
import { Section } from "./primitives";

const N = 5; // show 0..4 goals; beyond that the mass is negligible

/**
 * Composite encoding: hue carries identity (who wins that scoreline), opacity
 * carries magnitude. A single sequential ramp would have had to borrow one of
 * the two team hues and would have implied the wrong thing. Every cell is
 * direct-labelled, so colour is never the only channel.
 */
function cellColor(i: number, j: number) {
  if (i > j) return "var(--spain)";
  if (j > i) return "var(--argentina)";
  return "var(--neutral)";
}

export default function Scorelines({ data }: { data: Everything }) {
  const matrix = data.prediction.scoreline_matrix;
  const top = data.prediction.top_scorelines;
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });
  const [hover, setHover] = useState<{ i: number; j: number } | null>(null);

  const shown = matrix.slice(0, N).map((row) => row.slice(0, N));
  const maxP = Math.max(...shown.flat());

  return (
    <Section
      id="scorelines"
      eyebrow="04 — The distribution"
      title="Even the likeliest scoreline is a 1-in-8 shot"
      lede={
        <>
          Here is every plausible result, sized by probability. The single most likely
          outcome is{" "}
          <strong>
            Spain {top[0].spain}–{top[0].argentina}
          </strong>{" "}
          at just {pct(top[0].probability, 1)}, and the next three sit within four points
          of it. That is what a 61% favourite actually looks like up close: a fog, not an
          arrow.
        </>
      }
    >
      <div className="grid-wrap" ref={ref}>
        <div className="grid-axis-y" aria-hidden="true">Spain goals</div>

        <div className="grid-main">
          <table className="score-grid">
            <caption className="sr-only">
              Probability of each scoreline. Rows are Spain's goals, columns are
              Argentina's goals.
            </caption>
            <thead>
              <tr>
                <td />
                {Array.from({ length: N }, (_, j) => (
                  <th key={j} scope="col">{j}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {shown.map((row, i) => (
                <tr key={i}>
                  <th scope="row">{i}</th>
                  {row.map((p, j) => {
                    const isHover = hover?.i === i && hover?.j === j;
                    return (
                      <td key={j}>
                        <motion.div
                          className={`cell ${isHover ? "on" : ""}`}
                          initial={{ scale: 0.85 }}
                          animate={inView ? { scale: 1 } : undefined}
                          transition={{
                            duration: 0.4,
                            delay: 0.05 * (i + j),
                            ease: [0.22, 0.61, 0.36, 1],
                          }}
                          onHoverStart={() => setHover({ i, j })}
                          onHoverEnd={() => setHover(null)}
                          tabIndex={0}
                          onFocus={() => setHover({ i, j })}
                          onBlur={() => setHover(null)}
                          aria-label={`Spain ${i}, Argentina ${j}: ${pct(p, 1)}`}
                        >
                          {/* The tint is its own layer so that fading it toward the
                              surface never drags the label's contrast down with it. */}
                          <motion.span
                            className="cell-bg"
                            style={{ background: cellColor(i, j) }}
                            initial={{ opacity: 0 }}
                            animate={
                              inView ? { opacity: 0.16 + (p / maxP) * 0.84 } : undefined
                            }
                            transition={{
                              duration: 0.4,
                              delay: 0.05 * (i + j),
                              ease: [0.22, 0.61, 0.36, 1],
                            }}
                            aria-hidden="true"
                          />
                          <span className="cell-num">{(p * 100).toFixed(1)}</span>
                        </motion.div>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          <div className="grid-axis-x" aria-hidden="true">Argentina goals</div>
        </div>
      </div>

      <div className="legend" aria-hidden="true">
        <span><i className="sw" style={{ background: "var(--spain)" }} /> Spain win</span>
        <span><i className="sw" style={{ background: "var(--neutral)" }} /> Draw after 90′</span>
        <span><i className="sw" style={{ background: "var(--argentina)" }} /> Argentina win</span>
        <span className="legend-note">stronger fill = more likely · values are %</span>
      </div>

      <div className="stat-row">
        <div className="stat">
          <span className="stat-label">Draw after 90′</span>
          <span className="stat-value">{pct(data.prediction.regulation.draw, 1)}</span>
          <span className="stat-sub">→ extra time</span>
        </div>
        <div className="stat">
          <span className="stat-label">Reaches penalties</span>
          <span className="stat-value">{pct(data.prediction.penalties_reached, 1)}</span>
          <span className="stat-sub">roughly a 1-in-7 shot</span>
        </div>
        <div className="stat">
          <span className="stat-label">Spain win in 90′</span>
          <span className="stat-value">{pct(data.prediction.regulation.Spain, 1)}</span>
          <span className="stat-sub">before ET or pens</span>
        </div>
        <div className="stat">
          <span className="stat-label">Argentina win in 90′</span>
          <span className="stat-value">{pct(data.prediction.regulation.Argentina, 1)}</span>
          <span className="stat-sub">before ET or pens</span>
        </div>
      </div>
    </Section>
  );
}
