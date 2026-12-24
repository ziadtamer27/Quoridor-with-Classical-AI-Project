# Quoridor in Python

Race to the opposite edge of a 9×9 board. On each turn, move your pawn or spend one of your ten walls. Each wall covers two edges and must leave every player a route to the goal.

- **Demo video** [https://drive.google.com/file/d/1AscpGJLgzZC7cOz-nU9w9XQKjB_peDIE/view?usp=drive_link]

## Play

Extract the ZIP if needed. Open a terminal in the folder containing `main.py` and run

```sh
python main.py
```


1. Start playing locally or choose **New game → vs Computer** and select Easy, Medium or Hard. Blue goes first.
2. Click a colored dot to move. You can jump over an adjacent pawn. If the straight jump is blocked, legal side steps appear instead.
3. Select **Horizontal** or **Vertical** and point at an intersection. Click a green preview to place the wall. Red means the wall is illegal. The last action names the square above and to the left of a wall's center.
4. **Reset** restarts the current setup. **New game** changes the setup.

![Two-player game showing walls, legal pawn moves and turn controls](screenshots/game.png)

## Game controls

Every installation includes these four features. The New game dialog lets you choose the mode, board size and wall count before you start.

![New game dialog](screenshots/setup.png)

| Control | What it does |
| --- | --- |
| Save and Load | Save a game to a JSON file or resume a saved game. |
| Undo and Redo | Step through human turns. Undo also takes back the computer's reply. |
| Four players | Four local humans play with five walls each by default. A second pawn behind the first prevents a straight jump. |
| Board size and Walls per player | Select 5, 7, 9, 11 or 13 squares per side and 0–20 walls per player. |

## Read the code

- `game.py` checks moves, jumps, wall conflicts and the path rule. Breadth-first search ignores temporary pawn positions. A legal action returns a new game, so the previous position is available for undo or search.
- `board.py` draws the board and converts mouse clicks to actions.
- `main.py` handles buttons, turns and the computer worker.
- `storage.py` manages saved games and the undo and redo history.
- `ai.py` implements Easy (random legal action), Medium (depth-3 minimax) and Hard (iterative deepening with alpha-beta pruning). Hard stops at depth 6, a forced outcome or the time budget.

The search considers pawn moves and walls that cut one of the next two edges of an opponent's shortest path. This keeps Python fast but can miss a useful wall farther away. The computer avoids repeatedly returning to the same square when it has other choices.


## Check the code

```sh
python experiments.py --games 50 --workers 8 --output tmp/new-run
```

The command runs 50 matches per pairing and puts the output in `tmp/new-run/` so the reported results stay intact. Omitting `--output` overwrites the files in `results/`. The experiment alternates starting sides, with Easy as Random and Greedy as an extra shortest-path opponent. A game still in progress after 150 individual turns counts as a draw in the experiment only.

### [games.csv](results/games.csv)

Each of the 200 rows after the header describes one AI match. For example, seed 2 is a Medium–Hard match. Medium moved first and Hard won in 48 individual turns. Hard made 24 moves, with a total completed depth of 135, so its average depth in this game was 135 ÷ 24 = 5.625.

| Column | Meaning |
| --- | --- |
| `pair` | Which two levels played. The label stays the same when sides alternate. |
| `seed` | Number used to repeat the random choices for this game. Timing can vary on different machines. |
| `first`, `second` | Which level moved first and which moved second. |
| `winner` | Winning level or Draw. |
| `plies` | Total individual turns by both players. Moving a pawn or placing a wall counts as one ply. |
| `hard_depth_sum` | Sum of the deepest completed search depths on Hard's turns. |
| `hard_moves` | Number of turns played by Hard. |
| `max_hard_seconds` | Longest Hard decision in this game, in seconds. |

The last three fields are zero if Hard did not play. To calculate Hard's overall mean depth, divide the sum of `hard_depth_sum` by the sum of `hard_moves`. The reported run gives 19,000 ÷ 3,352 = 5.67 plies. For a win rate, filter by `pair`, count the wins for the desired level and divide by all matches in that pairing, including draws.

### [pruning.csv](results/pruning.csv)

Each of the 20 rows after the header represents one board position searched twice at the same depth. This tests how much work alpha-beta pruning saves.

| Column | Meaning |
| --- | --- |
| `seed` | Number used to generate the example position with random and greedy play. |
| `plies` | Individual turns played to reach that position. |
| `depth` | Number of turns the search looks ahead, fixed at 3 here. |
| `score` | Minimax value for the player about to move. The experiment checks that both searches return the same value. |
| `minimax` | Positions visited by plain minimax, including the starting position. |
| `alpha_beta` | Positions visited with alpha-beta pruning. |

In the first row, both methods returned 112. Plain minimax visited 525 positions and alpha-beta visited 128. Across all 20 examples, pruning saved (8,426 − 2,463) ÷ 8,426 = 70.77% of node visits. This percentage measures search work, not elapsed time.

