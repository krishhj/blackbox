import time
from collections import Counter
from random import SystemRandom

from .machines import SYMBOLS
from .models import Experiment, Round, Team
from .puzzle_generator import generate, levels
from .room_manager import Error, check, participants
from .scoring import score
from .tournament import assign


def majority(votes, eligible):
    threshold = len(eligible) // 2 + 1
    counts = Counter(votes[i] for i in eligible if i in votes)
    return threshold, next((k for k, n in counts.items() if n >= threshold), None)


def eligible(r, t, now):
    return [
        i
        for i in t.ids
        if r.players[i].connected or now - r.players[i].disconnected_at < 15
    ]


def solo(r, now=time.monotonic, rng=SystemRandom()):
    p = r.players[r.host]
    p.team = "Practice"
    r.teams = {p.team: Team(p.team, [p.id])}
    countdown(r, now(), rng)


def countdown(r, now, rng):
    s = r.settings
    num = r.round.number + 1 if r.round else 1
    level = list(levels)[min(num - 1, 2)] if s.difficulty == "ramp" else s.difficulty
    duration = s.duration or levels[level][4]
    puzzle = generate(
        level, max(3, max(len(t.ids) for t in r.teams.values())), rng.getrandbits(128)
    )
    for t in r.teams.values():
        t.puzzle = (
            puzzle.shuffle(rng) if s.mode == "tournament" and s.scramble else puzzle
        )
        t.credits = levels[level][3]
        t.log.clear()
        t.suggestions.clear()
        t.shared.clear()
        t.marks.clear()
        t.votes.clear()
        t.choice = ""
        t.voter_count = len(t.ids)
    r.round = Round(num, level, now + 3, now + 3 + duration)
    r.status = "COUNTDOWN"
    r.deadline = now + 3


def finish_team(r, t, choice, now):
    t.choice = choice
    d = r.round
    t.taken = min(d.ends_at, now) - d.starts_at
    t.points = score(choice == t.puzzle.truth, t.credits, d.ends_at - now)
    t.score += t.points
    t.correct += int(t.points > 0)
    t.used += len(t.log)
    t.elapsed += t.taken
    if all(team.choice for team in r.teams.values()):
        r.status = "ROUND_RESULTS"
        r.deadline = now + 30 if r.settings.mode == "casual" else 0


def advance(r, now, rng):
    if r.round.number == r.settings.rounds:
        r.status = "FINISHED"
        r.deadline = 0
    else:
        countdown(r, now, rng)


def tick(r, now, rng=SystemRandom()):
    host = r.players[r.host]
    event = None
    absent = not host.connected and now - host.disconnected_at >= 30
    if absent and r.settings.mode == "casual":
        new = min(
            (p for p in r.players.values() if p.connected),
            key=lambda p: p.connected_at,
            default=None,
        )
        if new:
            r.host = new.id
            event = "HOST_CHANGED"
    if r.status in ("TEAM_REVEAL", "ROUND_RESULTS") and r.settings.mode == "tournament":
        if absent and not r.deadline:
            r.deadline = now + 20
            event = "ROOM_UPDATED"
        if not absent and r.deadline:
            r.deadline = 0
            event = "ROOM_UPDATED"
    if r.status == "ACTIVE" and now < r.deadline:
        for team in r.teams.values():
            if team.choice:
                continue
            for i in range(len(team.puzzle.clues)):
                owner = r.players[team.ids[i % len(team.ids)]]
                if (
                    not owner.connected
                    and now - owner.disconnected_at >= 10
                    and str(i) not in team.shared
                ):
                    team.shared.add(str(i))
                    event = "ROOM_UPDATED"
            live = eligible(r, team, now)
            if team.voter_count != len(live):
                team.voter_count = len(live)
                event = "ROOM_UPDATED"
            _, winner = majority(team.votes, live)
            if winner or (not live and r.settings.mode == "tournament"):
                finish_team(
                    r, team, winner or "timeout", now if winner else r.round.ends_at
                )
                event = "ROUND_ENDED" if r.status == "ROUND_RESULTS" else "ROOM_UPDATED"
                if r.status == "ROUND_RESULTS":
                    return event
    if not r.deadline or now < r.deadline:
        return event
    if r.status == "TEAM_REVEAL":
        countdown(r, now, rng)
        return "GAME_STARTED"
    if r.status == "COUNTDOWN":
        r.status = "ACTIVE"
        r.deadline = r.round.ends_at
        return "ROUND_STARTED"
    if r.status == "ACTIVE":
        for t in r.teams.values():
            if not t.choice:
                finish_team(r, t, "timeout", now)
        return "ROUND_ENDED"
    if r.status == "ROUND_RESULTS":
        advance(r, now, rng)
        return "GAME_ENDED" if r.status == "FINISHED" else "GAME_STARTED"


def act(r, p, m, now, rng):
    a = m.type
    b = m.payload
    s = r.status
    t = r.teams.get(p.team)
    check(m.round_id == (r.round.id if r.round else None), "STALE")
    if a in ("START_GAME", "NEXT_ROUND", "PLAY_AGAIN", "KICK_PLAYER", "END_GAME"):
        check(p.id == r.host, "HOST")
    if a == "KICK_PLAYER" and s == "LOBBY":
        check(b.id in r.players and b.id != r.host)
        del r.players[b.id]
        return "ROOM_UPDATED"
    if (
        a == "END_GAME"
        and r.settings.mode == "tournament"
        and s not in ("LOBBY", "FINISHED")
    ):
        if s in ("ACTIVE", "COUNTDOWN"):
            for team in r.teams.values():
                if not team.choice:
                    finish_team(r, team, "timeout", r.round.ends_at)
        r.status = "FINISHED"
        r.deadline = 0
        return "GAME_ENDED"
    if a == "NEXT_ROUND" and s == "TEAM_REVEAL":
        countdown(r, now, rng)
        return "GAME_STARTED"
    if a == "PLAYER_READY" and s == "LOBBY":
        check(p.id in participants(r))
        p.ready = not p.ready
        return "ROOM_UPDATED"
    if a == "START_GAME" and s == "LOBBY":
        ids = participants(r)
        tournament = r.settings.mode == "tournament"
        check(len(ids) >= (4 if tournament else 2))
        check(b.confirm or all(r.players[i].ready for i in ids), "READY")
        if tournament:
            r.teams = {
                name: Team(name, members) for name, members in assign(ids, rng).items()
            }
            for name, team in r.teams.items():
                for i in team.ids:
                    r.players[i].team = name
            r.status = "TEAM_REVEAL"
            return "GAME_STARTED"
        r.teams = {"Cipher": Team("Cipher", list(r.players))}
        for q in r.players.values():
            q.team = "Cipher"
        countdown(r, now, rng)
        return "GAME_STARTED"
    if a == "NEXT_ROUND" and s == "ROUND_RESULTS":
        advance(r, now, rng)
        return "GAME_ENDED" if r.status == "FINISHED" else "GAME_STARTED"
    if a == "PLAY_AGAIN" and s == "FINISHED":
        r.status = "LOBBY"
        r.teams = {}
        r.round = None
        for q in r.players.values():
            q.awards = dict.fromkeys(q.awards, 0)
            q.ready = False
            q.team = ""
        if r.settings.mode == "solo":
            solo(r, lambda: now, rng)
        return "ROOM_UPDATED"
    check(s == "ACTIVE" and now < r.round.ends_at and t and not t.choice)
    h = t.puzzle
    key = b.id
    if a == "SHARE_CLUE":
        check(
            key
            in [str(i) for i in range(len(h.clues)) if t.ids[i % len(t.ids)] == p.id]
        )
        if key not in t.shared:
            p.awards["Messenger"] += 1
        t.shared.add(key)
        return "CLUE_SHARED"
    if a == "SUGGEST_EXPERIMENT" and key:
        check(key in t.suggestions)
        t.suggestions[key]["likes"].symmetric_difference_update({p.id})
        return "EXPERIMENT_SUGGESTED"
    if a in ("RUN_EXPERIMENT", "SUGGEST_EXPERIMENT"):
        check(b.inputs)
        x = tuple(SYMBOLS.index(i) for i in b.inputs)
        check(max(x) < levels[r.round.difficulty][0])
        check(
            not any(e.inputs == b.inputs for e in t.log)
            and not any(h.clues[int(k)] == x for k in t.shared),
            "REPEAT",
        )
        check(t.credits > 0, "EMPTY")
        if a == "SUGGEST_EXPERIMENT":
            t.suggestions[p.id] = dict(inputs=b.inputs, likes=set(), name=p.name)
            return "EXPERIMENT_SUGGESTED"
        t.suggestions = {
            i: item for i, item in t.suggestions.items() if item["inputs"] != b.inputs
        }
        live = h.survivors([tuple(SYMBOLS.index(z) for z in e.inputs) for e in t.log])
        if len({card.run(x) for card in live}) > 1:
            p.awards["Experimenter"] += 1
        t.log.append(
            Experiment(b.inputs, h.cards[h.truth].run(x), p.name, now, p.id, t.name)
        )
        t.credits -= 1
        return "EXPERIMENT_RESULT"
    check(key in h.cards, "CARD")
    if a == "TOGGLE_MARK":
        t.marks.symmetric_difference_update([key])
        return "MARKS_UPDATED"
    if a == "CAST_VOTE":
        t.votes[p.id] = key
        _, winner = majority(t.votes, eligible(r, t, now))
        if winner:
            if winner == h.truth:
                p.awards["Closer"] += 1
            finish_team(r, t, winner, now)
            return "ROUND_ENDED" if r.status == "ROUND_RESULTS" else "TEAM_LOCKED"
        return "VOTE_UPDATED"
    raise Error("ILLEGAL")


async def dispatch(r, p, m, clock=time.monotonic, rng=SystemRandom()):
    # Global phase changes also reset votes, locks and credits for all teams.
    from contextlib import AsyncExitStack

    async with AsyncExitStack() as stack:
        if m.type in ("NEXT_ROUND", "END_GAME", "PLAY_AGAIN", "START_GAME"):
            await stack.enter_async_context(r.lock)
            for team in r.teams.values():
                await stack.enter_async_context(team.lock)
        else:
            await stack.enter_async_context(
                r.teams[p.team].lock if p.team in r.teams else r.lock
            )
        if m.request_id in p.seen:
            return (*p.seen[m.request_id], True)
        try:
            result = (act(r, p, m, clock(), rng), None)
        except Error as err:
            result = ("ERROR", str(err))
        p.seen[m.request_id] = result
        return (*result, False)
