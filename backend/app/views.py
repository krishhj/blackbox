from dataclasses import asdict

from .game_engine import eligible, majority
from .machines import SYMBOLS
from .tournament import ranking


def view(r, p, now):
    s = r.status
    d = r.round
    t = r.teams.get(p.team)
    data = dict(
        code=r.code,
        me=p.id,
        host=r.host,
        status=s,
        mode=r.settings.mode,
        hostOnly=r.settings.mode == "tournament" and r.settings.host_only,
        dashboard=[
            dict(
                name=team.name,
                phase=(
                    "Locked"
                    if team.choice
                    else "Voting"
                    if team.votes
                    else "Experimenting"
                )
                if s == "ACTIVE"
                else "",
            )
            for team in r.teams.values()
        ]
        if p.id == r.host or s == "TEAM_REVEAL"
        else [],
        rounds=r.settings.rounds,
        players=[
            dict(
                id=q.id, name=q.name, team=q.team, ready=q.ready, connected=q.connected
            )
            for q in r.players.values()
        ],
        round_id=d.id if d else None,
        number=d.number if d else 0,
        server_now=now,
        ends_at=r.deadline,
        difficulty=d.difficulty if d else r.settings.difficulty,
    )
    reveal = s in ("ROUND_RESULTS", "FINISHED")
    if s == "FINISHED":
        data["awards"] = {}
        for award in p.awards:
            top = max(q.awards[award] for q in r.players.values())
            if top:
                data["awards"][award] = [
                    q.name for q in r.players.values() if q.awards[award] == top
                ]
    if reveal:
        data["ranking"] = ranking(r.teams.values())
    if not t or s not in ("ACTIVE", "ROUND_RESULTS"):
        return data
    h = t.puzzle
    truth = h.cards[h.truth]
    clues = []
    for i, x in enumerate(h.clues):
        owner = t.ids[i % len(t.ids)]
        shared = str(i) in t.shared
        if reveal or shared or owner == p.id:
            clue = dict(
                id=str(i),
                inputs=[SYMBOLS[j] for j in x],
                output=truth.run(x),
                shared=shared,
                name=r.players[owner].name,
            )
            if reveal:
                clue["math"] = truth.explain(x)
            clues.append(clue)
    data.update(
        team=t.name,
        cards=[dict(id=k, **card.public()) for k, card in h.cards.items()],
        clues=clues,
        suggestions=[
            dict(id=k, **{**v, "likes": list(v["likes"])})
            for k, v in t.suggestions.items()
        ],
        marks=sorted(t.marks),
        votes={i: t.votes[i] for i in eligible(r, t, now) if i in t.votes},
        needed=majority(t.votes, eligible(r, t, now))[0],
        credits=t.credits,
        log=[asdict(e) for e in t.log],
        locked=bool(t.choice),
    )
    if reveal:
        data.update(
            answer=h.truth,
            choice=t.choice,
            points=t.points,
            taken=round(t.taken, 1),
            best=[SYMBOLS[i] for i in h.best()],
        )
    return data
