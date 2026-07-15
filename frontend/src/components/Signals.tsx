import { motion, useInView } from "motion/react";
import { useRef } from "react";
import type { Everything } from "../api";
import { pct } from "../api";
import { Section } from "./primitives";

const SIGNAL_COPY: Record<string, { name: string; blurb: string }> = {
  model: {
    name: "This model",
    blurb: "Opponent-adjusted Poisson on all 14 matches. Sees the pitch, not the squad.",
  },
  market: {
    name: "Betting market",
    blurb: "Three books, overround removed. Prices in team news and tactics.",
  },
  elo: {
    name: "Raw Elo",
    blurb: "The 26-point rating gap alone. Ignores this tournament entirely.",
  },
};

function SignalRow({
  id,
  spain,
  index,
}: {
  id: string;
  spain: number;
  index: number;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });
  const copy = SIGNAL_COPY[id];

  return (
    <div className="signal" ref={ref}>
      <div className="signal-meta">
        <h4>{copy.name}</h4>
        <p>{copy.blurb}</p>
      </div>

      <div className="signal-chart">
        <div
          className="signal-track"
          role="img"
          aria-label={`${copy.name}: Spain ${pct(spain, 1)}, Argentina ${pct(1 - spain, 1)}`}
        >
          <motion.div
            className="signal-fill spain"
            initial={{ width: 0 }}
            animate={inView ? { width: `${spain * 100}%` } : undefined}
            transition={{ duration: 0.9, delay: 0.15 + index * 0.12, ease: [0.22, 0.61, 0.36, 1] }}
          />
          <motion.div
            className="signal-fill argentina"
            initial={{ width: 0 }}
            animate={inView ? { width: `${(1 - spain) * 100}%` } : undefined}
            transition={{ duration: 0.9, delay: 0.15 + index * 0.12, ease: [0.22, 0.61, 0.36, 1] }}
          />
          <div className="signal-ref" aria-hidden="true" />
        </div>
        <div className="signal-nums">
          <span style={{ color: "var(--spain)" }}>{pct(spain, 1)}</span>
          <span style={{ color: "var(--argentina)" }}>{pct(1 - spain, 1)}</span>
        </div>
      </div>
    </div>
  );
}

export default function Signals({ data }: { data: Everything }) {
  const s = data.prediction.signals;
  const rows = [
    { id: "model", spain: s.model.Spain },
    { id: "market", spain: s.market.Spain },
    { id: "elo", spain: s.elo.Spain },
  ];

  return (
    <Section
      id="signals"
      eyebrow="02 — Three opinions"
      title="Everything agrees on Spain. Nothing agrees on by how much."
      lede={
        <>
          Three independent ways of asking the same question. All three lean Spain, which
          is reassuring. But they spread across{" "}
          <strong>{pct(s.elo.Spain, 1)} to {pct(s.model.Spain, 1)}</strong> — and that
          spread is itself information. The model is the most bullish because it is the
          only one that has actually watched Spain concede one goal in a month.
        </>
      }
    >
      <div className="legend" aria-hidden="true">
        <span><i className="sw" style={{ background: "var(--spain)" }} /> Spain</span>
        <span><i className="sw" style={{ background: "var(--argentina)" }} /> Argentina</span>
        <span className="legend-note">dashed line = even odds</span>
      </div>

      <div className="signals">
        {rows.map((r, i) => (
          <SignalRow key={r.id} id={r.id} spain={r.spain} index={i} />
        ))}
      </div>

      <div className="blend-note">
        <p>
          The published call weights the model and the market <strong>50/50</strong>. The
          model is the independent signal; the market is the informed prior. Neither
          deserves to win outright, so neither does.
        </p>
      </div>
    </Section>
  );
}
