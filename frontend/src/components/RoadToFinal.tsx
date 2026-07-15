import { motion, useInView } from "motion/react";
import { useRef } from "react";
import type { Everything, Match, TeamName } from "../api";
import { ROUND_LABEL } from "../api";
import { Section } from "./primitives";

function MatchRow({ m, team, index }: { m: Match; team: TeamName; index: number }) {
  const ref = useRef<HTMLLIElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });
  const won = m.goals_for > m.goals_against;
  const drew = m.goals_for === m.goals_against;

  return (
    <motion.li
      ref={ref}
      className="match"
      initial={{ opacity: 0, x: team === "Spain" ? -14 : 14 }}
      animate={inView ? { opacity: 1, x: 0 } : undefined}
      transition={{ duration: 0.45, delay: index * 0.05, ease: [0.22, 0.61, 0.36, 1] }}
    >
      <span className={`result-dot ${won ? "w" : drew ? "d" : "l"}`} aria-hidden="true" />
      <div className="match-body">
        <div className="match-top">
          <span className="match-opp">{m.opponent}</span>
          <span className="match-score" data-team={team}>
            {m.goals_for}–{m.goals_against}
          </span>
        </div>
        <div className="match-sub">
          <span>{ROUND_LABEL[m.round]}</span>
          {m.minutes > 90 && <span className="tag-aet">AET · 120′</span>}
        </div>
        {m.note && <p className="match-note">{m.note}</p>}
      </div>
    </motion.li>
  );
}

function Column({ team, data }: { team: TeamName; data: Everything }) {
  const matches = data.dataset.matches[team];
  const ctx = data.dataset.teams[team];
  const gf = matches.reduce((s, m) => s + m.goals_for, 0);
  const ga = matches.reduce((s, m) => s + m.goals_against, 0);

  return (
    <div className="road-col" data-team={team}>
      <div className="road-head">
        <h3 className="road-team">{team}</h3>
        <div className="road-stats">
          <div><strong>{gf}</strong><span>scored</span></div>
          <div><strong>{ga}</strong><span>conceded</span></div>
          <div><strong>{ctx.elo}</strong><span>Elo</span></div>
        </div>
      </div>
      <ol className="match-list">
        {matches.map((m, i) => (
          <MatchRow key={m.date} m={m} team={team} index={i} />
        ))}
      </ol>
    </div>
  );
}

export default function RoadToFinal({ data }: { data: Everything }) {
  return (
    <Section
      id="road"
      eyebrow="01 — The evidence"
      title="Two routes to the same Sunday"
      lede={
        <>
          Both sides arrived unbeaten, and that is where the similarity stops. Spain
          strolled; Argentina survived. Read the two columns side by side — the shape of
          the final is already in them.
        </>
      }
    >
      <div className="road-grid">
        <Column team="Spain" data={data} />
        <Column team="Argentina" data={data} />
      </div>
    </Section>
  );
}
