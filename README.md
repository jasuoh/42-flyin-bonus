*This project has been created as part of the 42 curriculum by jawosylu.*

# Fly-In (bonus)

**Multi-drone routing with a space-time A\* search, plus a Pygame replay of
every turn.**

## Description

Fly-In moves a fleet of drones from a start hub to an end hub through a
graph of zones. The goal is to deliver every drone in as **few turns** as
possible. The program must also respect every rule of the subject:

- A zone holds at most `max_drones` drones per turn (1 by default). The start
  and end hubs have no limit.
- A connection carries at most `max_link_capacity` drones per turn.
- `restricted` zones take 2 turns to reach. The drone sits on the connection
  for one turn and must arrive on the next one.
- `priority` zones cost 1 turn and are preferred when two routes tie.
- `blocked` zones can never be entered.

This repository is the bonus version. It replaces the step-by-step simulation
with a **space-time A\*** that plans every drone ahead of time. It reaches
every performance target of the subject, including the challenger map.

## Instructions

Requirements: Python 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
make install                                   # create .venv, install deps
make run                                       # default map, with the visual
make run MAP=maps/hard/03_ultimate_challenge.txt
uv run python main.py maps/medium/02_circular_loop.txt            # text only
uv run python main.py maps/medium/02_circular_loop.txt --visual   # + window
make lint                                      # flake8 + mypy
make lint-strict                               # flake8 + mypy --strict
make clean / make fclean                       # caches / caches + venv
```

On an invalid map, the program prints a single `Error: line N: ...` message
to stderr and exits with code 1. It does the same when there is no path from
start to end.

### Output format

The program prints one line per turn. Each line lists the moves of that
turn. Here is `maps/extra/08_restricted_capacity_relay.txt`: 5 drones, `h1`
is restricted, and the link `h1-h3` takes only one drone per turn:

```
$ uv run python main.py maps/extra/08_restricted_capacity_relay.txt
D1-h0-h1
D1-h1 D2-h0-h1
D1-h3 D2-h1 D3-h0-h1
D2-h3 D3-h1 D4-h0-h1
D3-h3 D4-h1 D5-h0-h1
D4-h3 D5-h1
D5-h3
```

`D<id>-<zone>` means the drone reached that zone. `D<id>-<from>-<to>` means
the drone is on the connection towards a restricted zone. The result is
optimal: the first drone needs 3 turns, after which `h1-h3` lets one drone
through per turn. The drones also leave the start just in time, without
waiting in `h1`.

## Project structure

```
main.py                    CLI: parse -> plan -> print (-> visual)
fly_in/
  models.py                Zone, Connection, DroneMap, ZoneType (cost)
  graph.py                 adjacency without blocked zones, solvability BFS
  errors.py                FlyInError, MapParseError, UnsolvableMapError
  parsing/                 line reader, metadata parser, map parser
  routing/
    astar.py               SpaceTimeAStar: plans one drone at a time
    reservations.py        zone/link usage per turn
    planner.py             runs A* twice (with/without priority), keeps best
    move.py, output.py     Move record and turn-by-turn printer
  visual/                  Pygame app, scenes, replay, layout, assets
maps/                      easy, medium, hard, challenger, critical, extra
```

## Algorithm

### 1. Graph and solvability

`Graph` builds the adjacency list and leaves out every connection that
touches a blocked zone. Before planning starts, a BFS checks that the end
hub can be reached from the start hub. If not, the program stops with a
clear error.

### 2. Heuristic: turns left to the goal

`SpaceTimeAStar._turns_to_end` runs Dijkstra **backwards from the end hub**.
Entering a zone costs its `ZoneType.cost` (1, or 2 for restricted). The
result `remaining[zone]` is the minimum number of turns from that zone to
the goal, ignoring all other drones. That makes it an admissible and
consistent heuristic for A\*. Zones that cannot reach the goal get no entry
and are never expanded.

### 3. Space-time A\* per drone

Drones are planned **one after another** (prioritized planning). Each new
drone plans around the bookings of the drones before it.

- **State:** `(zone, turn)`. Turn is part of the state, so waiting is a real
  move: `(A, t) -> (A, t+1)`.
- **Successors:**
  - **wait** in place, if the zone still has room at `t+1`;
  - **move** to a neighbour, if the link has room at `t+1` and the target
    zone has room at the arrival turn (`t+1`, or `t+2` for restricted).
- **Priority:** `f = turn + remaining[zone]`. This is the earliest
  possible arrival through this state.
- **Tie-break** `(away, priority)`: when two routes arrive at the same
  time, prefer the one with fewer turns away from the start (leave later,
  block less), then the one with more priority zones.
- **Waiting at the start** is free, because the start hub has no limit. So
  instead of expanding one wait state per turn, the search jumps straight to
  the next turn where a free departure exists (`_next_start_departure`).
  `_first_free` caches that turn per exit, because bookings are only ever
  added.
- **Horizon:** `last_arrival + remaining[start]`. States that can't make it
  before this are pruned. A drone that leaves once all earlier drones have
  landed always reaches the goal by then, so a solution always exists
  inside the horizon.

When the goal is popped, `_book` walks the path back. It books the link at
each departure turn and the target zone at each arrival and waiting turn,
then returns the `Move`s.

### 4. Two runs, keep the best

`RoutePlanner` runs the full plan once with the priority tie-break and once
without it, and keeps the one that finishes in fewer turns. Preferring
priority zones is a rule of the subject, but it can cost turns on some maps.

### Complexity

Per drone, A\* explores at most `|zones| x horizon` states, each with
`deg(zone)` successors, plus a heap: `O(Z·H·log(Z·H))`. In practice the
heuristic keeps the explored set very small. All provided maps are solved in
well under 0.2 s. Reservations are dictionaries keyed by `(zone, turn)` and
`(link, turn)`, so memory grows with the number of booked moves.

### Limits

Prioritized planning is not globally optimal: an early drone can take a
slot that would have suited a later one better. Running two variants and
starting drones as late as possible (the `away` tie-break) reduces this, and
every subject target is met.

## Performance

| Map | Drones | Target | Turns |
|---|---:|---:|---:|
| easy/01_linear_path | 2 | ≤ 6 | 4 |
| easy/02_simple_fork | 3 | ≤ 6 | 5 |
| easy/03_basic_capacity | 4 | ≤ 8 | 6 |
| medium/01_dead_end_trap | 5 | ≤ 15 | 8 |
| medium/02_circular_loop | 6 | ≤ 20 | 11 |
| medium/03_priority_puzzle | 4 | ≤ 12 | 7 |
| hard/01_maze_nightmare | 8 | ≤ 45 | 14 |
| hard/02_capacity_hell | 12 | ≤ 60 | 18 |
| hard/03_ultimate_challenge | 15 | ≤ 35 | 26 |
| challenger/01_the_impossible_dream | 25 | record 45 | **43** |

All outputs were checked against the subject rules with an independent
tester: no violations on any valid map in `maps/`.

## Visual representation

Start it with `--visual`. An intro screen opens first; press any key to
start the replay.

- **Smooth replay:** drones glide between zones with easing. A drone flying
  to a restricted zone stops halfway along the connection during its
  transit turn, so the 2-turn cost is visible.
- **Live capacity:** each zone shows `used/max`. The start shows how many
  drones are waiting, the end how many have been delivered.
- **Map details:** connection width grows with link capacity, zones use
  their map color, blocked zones are crossed out, and special zone types
  are labelled.
- **Side panel:** map name, current turn out of the total, speed, and the
  exact output tokens of the current turn. This lets you match the window
  against the terminal output.

| Key | Action |
|---|---|
| Space | pause / resume |
| ← / → | step one turn back / forward (pauses; repeat to step several) |
| ↑ / ↓ | change speed (0.4 – 4 turns/s) |
| R | restart |
| Esc | quit |

## Resources

- [A\* search algorithm – Wikipedia](https://en.wikipedia.org/wiki/A*_search_algorithm)
- [Dijkstra's algorithm – Wikipedia](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- D. Silver, *Cooperative Pathfinding* (2005): space-time A\* with a
  reservation table.
- [Python `heapq` documentation](https://docs.python.org/3/library/heapq.html)
- [pygame-ce documentation](https://pyga.me/docs/)
- [Sky background pixel art](https://free-game-assets.itch.io/free-sky-with-clouds-background-pixel-art-set)

### AI usage

An AI coding assistant was used as a discussion partner for the space-time
A\* design (heuristic, horizon, start-wait shortcut), to track down a replay
bug in the visual (stepping back more than one turn), and to help write this
README. The author reviewed and understands all code.
