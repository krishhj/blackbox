import { useRef, useState, useEffect } from "react";
import type { Props, Row, Card } from "../types";
import { Machine } from "./Machine";
import { ThumbsUp, Delete, FlaskConical } from "lucide-react";
const shapes: Record<string, string> = {
  circle: "M12 1a11 11 0 1 0 .01 0",
  diamond: "M12 0L24 12 12 24 0 12Z",
  triangle: "M12 1L24 23H0Z",
  square: "M2 2H22V22H2Z",
};
export function Shape({ name }: { name: string }) {
  return (
    <svg
      role="img"
      aria-label={name}
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill={"var(--" + name + ")"}
    >
      <title>{name}</title>
      <path d={shapes[name]} />
    </svg>
  );
}
export function Symbols({ items }: { items: string[] }) {
  return (
    <span className="flex gap-1">
      {items.map((x, i) => (
        <Shape key={i} name={x} />
      ))}
    </span>
  );
}
export function Observation({ row }: { row: Row }) {
  return (
    <div className="row">
      <Symbols items={row.inputs} />
      <strong>= {row.output}</strong>
    </div>
  );
}
export function Rule({ card }: { card: Card }) {
  return (
    <>
      <div className="row">
        {Object.entries(card.values).map(([name, v]) => (
          <span className="row" key={name}>
            <Shape name={name} />
            {v}
          </span>
        ))}
      </div>
      <p>{card.rule}</p>
    </>
  );
}
export function Play({ s, send }: Props) {
  useEffect(() => () => clearTimeout(hold.current), []);
  const [items, set] = useState<string[]>([]),
    [rules, tab] = useState(false),
    hold = useRef(0);
  const last = s.log.at(-1),
    solo = s.mode === "solo";
  const [seen, read] = useState(0),
    [seenVotes, readVotes] = useState(0);
  const count =
      s.suggestions.length +
      s.log.length +
      s.clues.filter((c) => c.shared).length,
    votes = Object.keys(s.votes).length;
  useEffect(() => {
    if (!rules) read(count);
    else readVotes(votes);
  }, [rules, count, votes]);
  function run() {
    send("RUN_EXPERIMENT", { inputs: items });
    set([]);
  }
  function cancel() {
    clearTimeout(hold.current);
  }
  return (
    <div className="play">
      <section className="console">
        <Machine items={items} log={s.log} />
        <div className="row justify-center">
          {Object.keys(s.cards[0].values).map((k) => (
            <button
              key={k}
              disabled={items.length === 3}
              onClick={() => set([...items, k])}
            >
              <Shape name={k} />
            </button>
          ))}
          <button
            aria-label="Remove last"
            disabled={!items.length}
            onClick={() => set(items.slice(0, -1))}
          >
            <Delete size={20} />
          </button>
        </div>
        <div className="row">
          <button
            className="main grow run"
            disabled={items.length < 2 || !s.credits}
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture(e.pointerId);
              hold.current = window.setTimeout(run, 600);
            }}
            onPointerCancel={cancel}
            onPointerUp={cancel}
            onClick={(e) => {
              if (!e.detail && confirm("Spend one credit?")) run();
            }}
          >
            <FlaskConical size={18} />
            Hold to run
          </button>
          {!solo && (
            <button
              disabled={items.length < 2 || !s.credits}
              onClick={() => send("SUGGEST_EXPERIMENT", { inputs: items })}
            >
              Suggest
            </button>
          )}
        </div>
        {!s.credits && (
          <p>No experiments left. You can still discuss and vote.</p>
        )}
        <small className="text-center" aria-live="polite">
          {last
            ? last.name + " used a credit · Result " + last.output
            : "Select 2 or 3 symbols · Hold for 0.6s"}
        </small>
        {solo && (
          <p className="coach">
            {last
              ? "Compare the result with Rules. Your vote locks immediately."
              : items.length >= 2
                ? "Hold to run your test. Each run costs one credit."
                : "Compare your clues with Rules. Tap symbols to test a difference."}
          </p>
        )}
      </section>
      <nav className="row">
        <button aria-pressed={!rules} onClick={() => tab(false)}>
          Evidence {count > seen && "(" + (count - seen) + ")"}
        </button>
        <button aria-pressed={rules} onClick={() => tab(true)}>
          Rules (vote) {votes > seenVotes && "●"}
        </button>
      </nav>
      <section className={"evidence " + (rules ? "hide" : "")}>
        <h2>Your clues</h2>
        {!s.clues.some((c) => !c.shared) && <p>All clues shared.</p>}
        {s.clues
          .filter((c) => !c.shared)
          .map((c) => (
            <article key={c.id} className="row justify-between">
              <Observation row={c} />
              {!solo && (
                <button onClick={() => send("SHARE_CLUE", { id: c.id })}>
                  Share with team
                </button>
              )}
            </article>
          ))}
        {s.suggestions.map((v) => (
          <article key={v.id}>
            <small>{v.name} suggests</small>
            <div className="row">
              <Symbols items={v.inputs} />
              <button
                className="row"
                aria-label="Thumb up"
                aria-pressed={v.likes.includes(s.me)}
                onClick={() => send("SUGGEST_EXPERIMENT", { id: v.id })}
              >
                <ThumbsUp size={16} />
                {v.likes.length}
              </button>
              <button
                onClick={() => {
                  set(v.inputs);
                  document
                    .querySelector<HTMLButtonElement>(".run")
                    ?.scrollIntoView({ block: "center" });
                }}
              >
                Load
              </button>
            </div>
          </article>
        ))}
        <h2>{solo ? "Experiments" : "Team log"}</h2>
        {[...s.clues.filter((c) => c.shared), ...s.log].map((c) => (
          <article key={c.id}>
            <small>
              {c.name} · {c.shared ? "Clue" : "Experiment"}
            </small>
            <Observation row={c} />
          </article>
        ))}
        {!s.log.length && !s.clues.some((c) => c.shared) && (
          <p>
            {solo ? "Run an experiment." : "Share a clue or run an experiment."}
          </p>
        )}
      </section>
      <section className={"rules " + (!rules ? "hide" : "")}>
        <h2>
          Rules ·{" "}
          {Math.max(
            0,
            ...s.cards.map(
              (c) => s.players.filter((p) => s.votes[p.id] === c.id).length,
            ),
          )}{" "}
          of {s.needed} needed
        </h2>
        {s.cards.map((c) => (
          <article key={c.id}>
            <div className={s.marks.includes(c.id) ? "line-through" : ""}>
              <Rule card={c} />
            </div>
            <div className="row">
              <button onClick={() => send("TOGGLE_MARK", { id: c.id })}>
                {s.marks.includes(c.id) ? "Undo" : "Strike"}
              </button>
              <button
                aria-pressed={s.votes[s.me] === c.id}
                onClick={() => send("CAST_VOTE", { id: c.id })}
              >
                Vote
              </button>
              <span aria-live="polite">
                {s.players
                  .filter((p) => s.votes[p.id] === c.id)
                  .map((p) => (
                    <span key={p.id} className="chip">
                      {p.name}
                    </span>
                  ))}
              </span>
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}
