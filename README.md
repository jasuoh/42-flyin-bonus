*This project has been created as part of the 42 curriculum by jawosylu.*

# Fly-In (bonus)

**Multi-drone routing with a space-time A\* search, plus a Pygame replay of
every turn.**

## Description

Fly-In moves a fleet of drones from a start hub to an end hub through a
graph of zones. The goal is to deliver every drone in as **few turns** as
possible. The program must also respect every rule of the subject:

- A zone holds at most `max_drones` drones per turn (1 by default). The start
  and end hubs have no limit; `max_drones` on them is ignored.
- A connection carries at most `max_link_capacity` drones per turn.
- All moves of a turn happen at the same time. A drone that leaves a zone
  frees its place for another drone in that same turn, so a single-file
  column can advance one step per turn.
- `restricted` zones take 2 turns to reach. The drone sits on the connection
  for one turn and must arrive on the next one. The connection is free
  again on the turn the drone arrives.
- `priority` zones cost 1 turn and are preferred when two routes tie.
- `blocked` zones can never be entered.

This repository is the bonus version. It replaces the step-by-step simulation
with a **space-time A\*** that plans every drone ahead of time. It reaches
the **exact optimum** on all 9 easy, medium and hard maps and on the
challenger map (43 turns). That is both bonus goals of subject v3.1.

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
to stderr and exits with code 1. A valid map without any path from start to
end is not a parse error. The program reports it as
`Error: no path from '<start>' to '<end>' ...` and also exits with code 1,
without crashing or looping.

### Example input and output

`maps/easy/02_simple_fork.txt`: 4 drones, a `junction` for 2 drones, then two
parallel paths:

```
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

```
$ uv run python main.py maps/easy/02_simple_fork.txt
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```

Each line is one turn. `D<id>-<zone>` means the drone reached that zone.
`D<id>-<from>-<to>` means it is on the connection towards a restricted
zone. Drones that do not move are left out.

The result is 4 turns, which is the optimum. The drones split over both
paths, and D3/D4 move into `junction` in the same turn that D1/D2 leave it.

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
maps/                      the subject maps: easy, medium, hard, challenger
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
each departure turn only. For a restricted zone, this means the connection
is free again on the arrival turn, as the subject requires. It also books
the target zone at each arrival and waiting turn, then returns the `Move`s.
The zone a drone leaves is not booked for its departure turn, so the next
drone can move in during that same turn.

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
starting drones as late as possible (the `away` tie-break) reduces this. On
all subject maps the result is still the exact optimum.

## Performance

Subject v3.1 gives one reference per map: the **optimum**, the fewest turns
physically possible. To pass, every easy, medium and hard map must stay
within 1.25 × optimum. Reaching the exact optimum is the bonus.

| Map | Drones | Optimum | Pass (≤ 1.25×) | Turns | Time |
|---|---:|---:|---:|---:|---:|
| easy/01_linear_path | 2 | 4 | 5 | **4** | < 0.1 s |
| easy/02_simple_fork | 4 | 4 | 5 | **4** | < 0.1 s |
| easy/03_basic_capacity | 4 | 4 | 5 | **4** | < 0.1 s |
| medium/01_dead_end_trap | 5 | 8 | 10 | **8** | < 0.2 s |
| medium/02_circular_loop | 6 | 10 | 12 | **10** | < 0.1 s |
| medium/03_priority_puzzle | 5 | 6 | 7 | **6** | < 0.1 s |
| hard/01_maze_nightmare | 8 | 13 | 16 | **13** | < 0.1 s |
| hard/02_capacity_hell | 12 | 16 | 20 | **16** | < 0.1 s |
| hard/03_ultimate_challenge | 15 | 26 | 32 | **26** | < 0.1 s |
| challenger/01_the_impossible_dream | 25 | 43 | optional | **43** | < 0.2 s |

Every map reaches its optimum. The outputs were also checked against all
movement, occupancy and capacity rules with an independent tester: no
violations.

Run it yourself:

```bash
for map in maps/*/*.txt; do
  echo "$map: $(uv run python main.py "$map" | wc -l) turns"
done
```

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

An AI coding assistant was used for these parts of the project:

- **Algorithm discussion:** as a discussion partner for the space-time A\*
  design (heuristic, horizon, start-wait shortcut) and to walk through the
  search step by step on small maps.
- **Debugging:** to track down a replay bug in the visual (stepping back
  more than one turn).
- **Subject compliance:** to check the parser and the output against
  subject v3.1, which found that `max_drones` on the start and end hub must
  be ignored.
- **Documentation:** to write the PEP 257 docstrings of all modules,
  classes and functions, and to help write this README.

All generated content was reviewed, tested against the subject maps, and
is understood by the author.
