import { useEffect, useState } from "react";
import { Play, Rule, Symbols, Observation } from "../components/Play";
import type { Props } from "../types";
import { sound } from "../lib/sound";
import { QRCodeSVG } from "qrcode.react";
import { clock } from "../lib/time";
export function Room({ s, send }: Props) {
  const host = s.host === s.me,
    me = s.players.find((p) => p.id === s.me)!,
    url = location.origin + "/join/" + s.code;
  const [seconds, time] = useState(0),
    [copied, copy] = useState(false);
  useEffect(() => {
    const end = performance.now() + (s.ends_at - s.server_now) * 1000;
    function update() {
      time(Math.max(0, Math.ceil((end - performance.now()) / 1000)));
    }
    update();
    const i = setInterval(update, 100);
    return () => clearInterval(i);
  }, [s]);
  useEffect(() => {
    if (s.status === "ACTIVE" && seconds > 0 && seconds <= 10) sound("tick");
  }, [seconds]);
  useEffect(() => {
    if (s.locked && s.choice !== "timeout") navigator.vibrate?.(70);
  }, [s.locked]);
  useEffect(() => {
    if (s.status === "ROUND_RESULTS" && s.team)
      sound(s.points ? "win" : "lose");
  }, [s.status]);
  const tour = s.mode === "tournament",
    players = s.players.filter((p) => !s.hostOnly || p.id !== s.host),
    min = tour ? 4 : 2;
  const end =
    host && tour ? (
      <button
        onClick={() => {
          if (confirm("End tournament for everyone?")) send("END_GAME");
        }}
      >
        End tournament
      </button>
    ) : null;
  const board = (
    <div>
      <h2>Leaderboard</h2>
      {s.ranking?.map((t) => (
        <article key={t.name} className="row justify-between">
          <b>
            #{t.rank} {t.name}
          </b>
          <span>
            {t.score} pts · {t.correct}/{s.number} correct · {t.used} tests
          </span>
        </article>
      ))}
    </div>
  );
  const dashboard = (
    <div className="dashboard">
      <h2>
        {players.length} players · {s.dashboard.length} teams
      </h2>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {s.dashboard.map((t) => (
          <article key={t.name}>
            <h2>
              {t.name} {t.phase}
            </h2>
            {players
              .filter((p) => p.team === t.name)
              .map((p) => (
                <span key={p.id}>
                  {p.id === me.id ? "You" : p.name}{" "}
                  {p.connected ? "●" : "○"}{" "}
                </span>
              ))}
          </article>
        ))}
      </div>
      {end}
    </div>
  );
  if (s.status === "TEAM_REVEAL")
    return (
      <>
        <h1>Find your team</h1>
        {!!s.ends_at && <p>Starting in {seconds}s</p>}
        {dashboard}
        {host && (
          <button className="main" onClick={() => send("NEXT_ROUND")}>
            Start round
          </button>
        )}
      </>
    );
  if (s.status === "LOBBY")
    return (
      <div className="sheet">
        <small>Room code</small>
        <h1>{s.code}</h1>
        <p>
          {tour ? "Tournament" : "Casual"} · {s.rounds}{" "}
          {s.rounds === 1 ? "round" : "rounds"} · {s.difficulty}
        </p>
        <QRCodeSVG value={url} size={148} marginSize={4} title="Scan to join" />
        <div className="row">
          <button
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(url);
                copy(true);
              } catch {
                prompt("Invite link", url);
              }
            }}
          >
            {copied ? "Copied" : "Copy link"}
          </button>
          {!!navigator.share && (
            <button onClick={() => navigator.share({ url }).catch(() => {})}>
              Share
            </button>
          )}
        </div>
        <h2>Players · {players.length}</h2>
        {s.players.map((p) => (
          <article key={p.id}>
            {" "}
            {p.connected ? "●" : "○"} {p.name} {p.id === s.host ? "· Host" : ""}{" "}
            {p.ready ? "· Ready" : ""}
            {host && p.id !== me.id && (
              <button
                onClick={() => {
                  if (confirm("Remove " + p.name + "?"))
                    send("KICK_PLAYER", { id: p.id });
                }}
              >
                Remove
              </button>
            )}
          </article>
        ))}
        {(!host || !s.hostOnly) && (
          <button onClick={() => send("PLAYER_READY")}>
            {me.ready ? "Unready" : "Ready"}
          </button>
        )}
        {host && (
          <>
            <button
              className="main"
              disabled={players.length < min}
              onClick={() => {
                if (
                  players.every((p) => p.ready) ||
                  confirm("Some players are not ready. Start anyway?")
                )
                  send("START_GAME", { confirm: true });
              }}
            >
              Start game
            </button>
            {players.length < min && <p>Need {min} players to start.</p>}
          </>
        )}
      </div>
    );
  if (s.status === "COUNTDOWN")
    return (
      <div className="sheet">
        <h2>
          Round {s.number} · {s.difficulty}
        </h2>
        <h1>{seconds}</h1>
      </div>
    );
  if (s.status === "ACTIVE")
    return (
      <>
        <div className="row bar justify-between">
          <strong>
            Round {s.number}/{s.rounds}
          </strong>
          <strong
            className={seconds <= 10 ? "urgent" : seconds <= 20 ? "soon" : ""}
          >
            {seconds <= 10 ? "⚠ " : ""}
            {clock(seconds)}
          </strong>
          <span className="sr-only" aria-live="polite">
            {seconds === 30 || seconds === 10 ? seconds + " seconds left" : ""}
          </span>
          {s.team && (
            <span className="row" aria-label={s.credits + " credits"}>
              {Array.from(
                { length: s.difficulty === "beginner" ? 5 : 4 },
                (_, i) => (
                  <b key={i} className={i < s.credits ? "led" : "led off"} />
                ),
              )}
            </span>
          )}
        </div>
        {s.team && (
          <div className="teamline">
            {s.team} ·{" "}
            {players
              .filter((p) => p.team === s.team)
              .map((p) => (p.connected ? "● " : "○ ") + p.name)
              .join("  ")}
          </div>
        )}
        {s.team &&
          (s.locked ? (
            <h2 role="status" className="lock">
              Answer locked. Waiting for other teams.
            </h2>
          ) : (
            <Play key={s.round_id} s={s} send={send} />
          ))}
        {host && tour && dashboard}
      </>
    );
  if (s.status === "ROUND_RESULTS")
    return (
      <div className="sheet">
        {tour && (
          <small>
            Round {s.number} of {s.rounds}
          </small>
        )}
        {s.team && (
          <>
            <h2 role="status">
              {s.choice === "timeout"
                ? "Time's up. No answer was locked."
                : s.points
                  ? "Correct!"
                  : "⚠ Incorrect"}
            </h2>
            <h1>+{s.points}</h1>
            <p>
              {s.log.length} experiments · {s.taken}s
            </p>
            <article role="status" className={s.points ? "win" : "loss"}>
              <Rule card={s.cards.find((c) => c.id === s.answer)!} />
            </article>
            {s.clues.map((c) => (
              <article key={c.id}>
                <Observation row={c} />
                {c.math}
              </article>
            ))}
            <div className="row">
              Best test <Symbols items={s.best} />
            </div>
          </>
        )}
        {tour && board}
        {host && (
          <button className="main" onClick={() => send("NEXT_ROUND")}>
            Next
          </button>
        )}
        {!!s.ends_at && <p>Continuing in {seconds}s</p>}
        {end}
      </div>
    );
  return (
    <div className="sheet">
      <h2>
        {tour
          ? s.ranking
              .filter((t) => t.rank === 1)
              .map((t) => t.name)
              .join(" & ") + " · Winner"
          : "Final score"}
      </h2>
      <h1>{s.ranking[0].score}</h1>
      {tour && (
        <div className="podium">
          {s.ranking.slice(0, 3).map((t) => (
            <b key={t.name}>
              #{t.rank} {t.name}
            </b>
          ))}
        </div>
      )}
      {board}
      {Object.entries(s.awards).map(([award, names]) => (
        <div key={award}>
          <small>{award}</small> {names.join(", ")}
        </div>
      ))}
      {host && (
        <button className="main" onClick={() => send("PLAY_AGAIN")}>
          Play again
        </button>
      )}
    </div>
  );
}
