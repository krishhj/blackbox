# BlackBox interview guide

## A tour from click to answer

Start at `frontend/src/main.tsx`. The URL chooses a screen. Creating a room sends settings to FastAPI. Joining sends a name over the room socket. In `hooks/useRoom.ts` the browser stores a random token per tab and keeps one last-session copy for reopening. An invite contains only the code. The socket sends a full, filtered snapshot on reconnect.

In `backend/app/main.py`, one Uvicorn process serves the compiled interface, room endpoints and a WebSocket route. `room_manager.py` keeps rooms in memory. `protocol.py` validates requests. `websocket.py` handles origins, queueing, rate limits and a shared clock check every tenth of a second. A room has one current deadline. Advancing replaces it, so no old timeout can end a later round.

Follow a Run request through `game_engine.py`. It checks the request ID, round, deadline, membership, ordered symbols, existing shared evidence and balance. The lock protects the deduction and log entry. The server evaluates the true card. Each teammate receives their own version of the new state from `views.py`. The machine can animate queued outputs while the log already shows the results.

Read `machines.py` and `puzzle_generator.py` together. Three symbols give 36 ordered tests and four give 80. A card's full list of results is its signature. Equal signatures cannot be separated by any experiment. The generator builds distinct cards before choosing a truth uniformly. Building wrong cards around a known answer could make the most typical card a giveaway. It selects clues where close alternatives agree and rejects entire decks that are too easy or too hard. The decision tree partitions the survivors by each possible output and checks that every branch can finish within the depth limit. The statistical test checks two simple guessing shortcuts. It does not establish perfect neutrality.

`tournament.py` splits shuffled IDs into balanced teams. Relabeling symbols is a reversible mapping, so every experiment has an equivalent experiment at another table. Each team has independent credits and votes. Early finishers get a waiting screen until everyone locks or time expires. Ranking uses total score, correct rounds, fewer experiments and less elapsed time, in order. Exact ties share rank.

## Demo order

1. Create a casual room. Open the invite on two phones and show both ready indicators.
2. Start a round. Compare the two private clues before sharing one. Find two rules that disagree on a test.
3. Choose those symbols and hold Run. Point to the new entry on the other phone and the missing credit lamp on both.
4. Strike a card and undo it. Vote together. Read the correct rule, substituted numbers and best test. A correct answer with three unused credits and 25 seconds left earns 700 points.
5. Create an office tournament. Gather four or more players. Show team assignments, the projector dashboard, the waiting screen after the first lock and the leaderboard after the second.
6. Explain signatures, choosing the answer after building the deck and checking both guessing strategies. Show why server time, private views and atomic credit changes matter.
7. Close with the one-process limit and the measured local test. Discuss Redis, atomic operations, pub/sub, persistent snapshots and testing across real networks.

## Likely questions

**Why can someone vote without testing?** The clues always leave several plausible cards. A guess can win, but at least one experiment is needed for certainty. Exhausting credits still leaves voting open.

**What makes a good experiment?** For equally likely surviving cards the best test minimizes the sum of squared output-group sizes. This minimizes the expected number left after one test. Generation separately checks the worst case across several tests.

**Can a player inspect the answer?** The browser must receive every candidate, including the winning card. It gets no marker identifying that card before reveal. A determined player could write a solver using the visible evidence. There is no anti-cheat service.

**What if two people spend the final credit?** The team lock serializes their checks. A retry with the same request ID gets the original event outcome and a fresh view. A second distinct request sees the updated balance.

**What if a phone sleeps?** The grace periods start when the server detects the disconnect. Clues become shared after ten seconds. Voting eligibility changes after fifteen. Actual detection can take longer on a broken network.

**Why no database or LLM?** Short sessions need no account history. The finite rule space supports repeatable verification without inference costs. Restarting loses every room. A larger deployment would need shared state, coordination and tested failover.
