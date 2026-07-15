import type { Everything } from "../api";
import { pct } from "../api";
import { Reveal, Section } from "./primitives";

export default function Verdict({ data }: { data: Everything }) {
  const p = data.prediction.prediction;
  const spain = p.probabilities.Spain;
  const h2h = data.dataset.head_to_head;
  const top = data.prediction.top_scorelines;

  // The two likeliest Spain wins, straight from the distribution -- never hard-code
  // a scoreline in prose, it drifts the moment the model is refit.
  const spainWins = top.filter((s) => s.spain > s.argentina);
  const spainBest = spainWins[0];
  const spainSecond = spainWins[1];
  const asScore = (s: { spain: number; argentina: number }) => `${s.spain}–${s.argentina}`;

  return (
    <Section
      id="verdict"
      eyebrow="06 — The call"
      title="So who wins?"
      lede="Putting the whole thing in one place."
    >
      <Reveal>
        <div className="verdict-card">
          <div className="verdict-main">
            <span className="eyebrow">The pick</span>
            <h3 className="verdict-team t-spain">Spain</h3>
            <p className="verdict-prob">
              {pct(spain, 1)} <span>to lift the trophy</span>
            </p>
            <p className="verdict-line">
              Most likely winning scoreline <strong>{asScore(spainBest)}</strong> ·
              confidence <strong>{p.confidence}</strong>
            </p>
          </div>

          <div className="verdict-why">
            <h4>The case for Spain</h4>
            <ul>
              <li>
                <strong>One goal conceded in seven matches.</strong> Not against
                minnows either — Portugal, Belgium and France all failed to break them
                down. Argentina need to do what nobody has managed in a month.
              </li>
              <li>
                <strong>They have not been stretched.</strong> Zero minutes of extra
                time, five days' rest, 37 matches unbeaten. Argentina have 60 extra
                minutes in their legs and a day less to recover.
              </li>
              <li>
                <strong>Argentina's wins were narrow.</strong> Seven from seven, but two
                needed extra time and one needed a comeback from 2–0 down against Egypt.
                Great sides find a way; the model reads it as a side riding variance.
              </li>
            </ul>
          </div>

          <div className="verdict-why alt">
            <h4>The case against — and it is real</h4>
            <ul>
              <li>
                <strong>The sample is tiny.</strong> The 90% range on that {pct(spain, 1)}{" "}
                runs from {pct(data.uncertainty.bootstrap.blended.p05)} to{" "}
                {pct(data.uncertainty.bootstrap.blended.p95)} — and on the tournament data
                alone, {pct(data.uncertainty.bootstrap.model_only.p05)} to{" "}
                {pct(data.uncertainty.bootstrap.model_only.p95)}. Anyone quoting the point
                estimate without the range is overselling.
              </li>
              <li>
                <strong>Argentina keep winning anyway.</strong> Three one-goal wins is
                either luck or a knack. The model assumes luck. It has been wrong about
                that before — this is the defending champion.
              </li>
              <li>
                <strong>Messi.</strong> The all-time World Cup top scorer, a goal in six
                straight knockout matches, and the assist that put Argentina here. The
                model has no term for him — it only counts what he has already done.
              </li>
              <li>
                <strong>No history to lean on.</strong> {h2h.world_cup_note} All-time they
                are {h2h.spain_wins}–{h2h.draws}–{h2h.argentina_wins}, dead level.
              </li>
              <li>
                <strong>26 Elo points.</strong> On rating alone this is {pct(data.prediction.signals.elo.Spain, 1)}/
                {pct(1 - data.prediction.signals.elo.Spain, 1)} — very nearly nothing.
              </li>
            </ul>
          </div>
        </div>
      </Reveal>

      <Reveal delay={0.1}>
        <div className="closer">
          <p>
            <strong>
              Spain, narrowly, and probably {asScore(spainBest)} or {asScore(spainSecond)}.
            </strong>{" "}
            The defence is the best thing in the tournament, and Argentina's route here
            suggests a side that has been living close to the edge. But {pct(spain, 0)} is
            barely more than a coin flip, the honest range runs down to{" "}
            {pct(data.uncertainty.bootstrap.blended.p05)}, and the one variable the model
            cannot price is wearing number 10. If Argentina win it, nobody should be
            shocked — and the honest version of this page says so out loud rather than
            hiding behind the point estimate.
          </p>
        </div>
      </Reveal>
    </Section>
  );
}
