import { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { Machine } from "./components/Machine";
import { sound } from "./lib/sound";
import { Play, Volume2, VolumeX, CircleHelp, Plus, LogIn } from "lucide-react";
import { Room } from "./pages/Room";
import { useRoom } from "./hooks/useRoom";
import "./style.css";
const how = [
  "Gather your team. Share the room code. Everyone joins on their own phone.",
  "Compare clues. Each of you has different evidence about the same machine.",
  "Experiment carefully. Your team shares a few credits. Test what you don't know yet.",
  "Decide together. Vote for the rule that explains everything. A majority locks it in.",
];
function App() {
  const [, page, code] = useLocation().pathname.split("/"),
    go = useNavigate();
  const { s, err, busy, pending, error, connect, send, last } = useRoom(
    page,
    code,
  );
  const [tournament, mode] = useState(false);
  const create = page === "create";
  const [audio, mute] = useState(localStorage.bbAudio === "on");
  async function createRoom(data: object) {
    pending(true);
    error("");
    try {
      const res = await fetch("/api/rooms", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      if (!res.ok) throw Error();
      const info = await res.json();
      sessionStorage[info.code] = info.token;
      connect(info.code);
    } catch {
      pending(false);
      error("Check the name and try again.");
    }
  }
  return (
    <main
      onClickCapture={(e) => {
        if ((e.target as Element).closest("button,a")) sound("tap");
      }}
    >
      <header className="row justify-between">
        <Link to="/" className="row">
          <img width="28" src="/favicon.svg" alt="" />
          BlackBox
        </Link>
        <div className="row">
          <Link to="/how">
            <CircleHelp size={17} /> How to play
          </Link>
          <button
            aria-label="Sound"
            aria-pressed={audio}
            onClick={() => {
              localStorage.bbAudio = audio ? "off" : "on";
              mute(!audio);
              if (!audio) sound("tap");
            }}
          >
            {audio ? <Volume2 size={19} /> : <VolumeX size={19} />}
          </button>
        </div>
      </header>
      {err && (
        <button className="error" role="alert" onClick={() => error("")}>
          ⚠ {err} ×
        </button>
      )}
      {busy && (
        <>
          <progress aria-label="Waiting" />
          {!s && (
            <p className="wake">
              Waking up the lab. This can take about a minute.
            </p>
          )}
        </>
      )}
      {page === "room" ? (
        s ? (
          <fieldset className="contents" disabled={busy} aria-busy={busy}>
            <Room s={s} send={send} />
          </fieldset>
        ) : (
          <p>{!err && "Waking up the lab. This can take about a minute."}</p>
        )
      ) : create || page === "join" ? (
        <form
          className="sheet"
          onSubmit={async (e) => {
            e.preventDefault();
            error("");
            pending(true);
            const data = Object.fromEntries(new FormData(e.currentTarget));
            if (!create)
              return connect(
                String(data.code).trim().toUpperCase(),
                String(data.nickname),
              );
            const host_only = data.role !== "Host and play",
              scramble = data.shuffle !== "Off";
            delete data.role;
            delete data.shuffle;
            await createRoom({
              ...data,
              host_only,
              scramble,
              rounds: +data.rounds,
              duration: +data.duration,
            });
          }}
        >
          <h2>{create ? "Create game" : "Join game"}</h2>
          {!create && (
            <label>
              Room code
              <input required name="code" defaultValue={code} maxLength={6} />
            </label>
          )}
          <label>
            Nickname
            <input name="nickname" required minLength={2} maxLength={16} />
          </label>
          {create && (
            <>
              <label>
                Mode
                <select
                  name="mode"
                  value={tournament ? "tournament" : "casual"}
                  onChange={(e) => mode(e.target.value === "tournament")}
                >
                  <option value="casual">Casual</option>
                  <option value="tournament">Office tournament</option>
                </select>
              </label>
              {tournament && (
                <>
                  <label>
                    Host role
                    <select name="role">
                      <option>Host only</option>
                      <option>Host and play</option>
                    </select>
                  </label>
                  <label>
                    Shuffle symbols and cards
                    <select name="shuffle">
                      <option>On</option>
                      <option>Off</option>
                    </select>
                  </label>
                </>
              )}
              <label>
                Rounds
                <select name="rounds" defaultValue="3">
                  {!tournament && <option>1</option>}
                  <option>3</option>
                  <option>5</option>
                </select>
              </label>
              <label>
                Difficulty
                <select name="difficulty">
                  {["ramp", "beginner", "intermediate", "advanced"].map((d) => (
                    <option key={d}>{d}</option>
                  ))}
                </select>
              </label>
              <label>
                Duration
                <select name="duration">
                  <option value="0">Automatic</option>
                  {[60, 90, 120].map((n) => (
                    <option key={n} value={n}>
                      {n} seconds
                    </option>
                  ))}
                </select>
              </label>
            </>
          )}
          <button className="main" disabled={busy}>
            {create ? "Create room" : "Join room"}
          </button>
        </form>
      ) : page === "how" ? (
        <div className="sheet">
          <h2>How to play</h2>
          {how.map((x, i) => (
            <article key={x}>
              {i + 1}. {x}
            </article>
          ))}
          <Link className="btn" to="/">
            Back home
          </Link>
        </div>
      ) : (
        <div className="home">
          <div className="eyebrow">Reverse engineer the unknown.</div>
          <h1>BlackBox</h1>
          <p>Different clues. Limited experiments. One hidden truth.</p>
          <Machine hero />
          <div className="actions">
            <Link className="btn main" to="/create">
              <Plus />
              Create game
            </Link>
            <Link className="btn" to="/join">
              <LogIn />
              Join game
            </Link>
          </div>
          <button
            className="solo row"
            disabled={busy}
            onClick={() =>
              createRoom({ nickname: "Investigator", mode: "solo" })
            }
          >
            <Play size={17} />
            Try solo
          </button>
          {last && (
            <button
              onClick={() => {
                sessionStorage.setItem(last.code, last.token);
                go("/room/" + last.code);
              }}
            >
              Rejoin as {last.name}
            </button>
          )}
        </div>
      )}
    </main>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
