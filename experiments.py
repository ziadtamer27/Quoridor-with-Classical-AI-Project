import argparse
import csv
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean
from time import perf_counter

from ai import choose, search
from game import Game

# Difficulty pairs used to compare AI performance
PAIRS = [("Easy", "Medium"), ("Easy", "Hard"), ("Medium", "Hard"), ("Greedy", "Hard")]

# Simulate a match between two AI difficulty levels
def play_match(job):
    pair, index, seed = job
    random.seed(seed)
    levels = pair if index % 2 == 0 else pair[::-1] # Alternate which AI plays first
    game = Game()
    hard_moves = depth_sum = 0
    longest = 0.0

    # Limit each game to 150 turns
    for ply in range(1, 151):
        level = levels[game.turn]
        start = perf_counter()
        action, depth, _ = choose(game, level)
        if level == "Hard": # Track search depth and execution time of Hard
            longest = max(longest, perf_counter() - start)
            depth_sum += depth
            hard_moves += 1
        game = game.play(action)
        if game is None:
            raise ValueError(f"Illegal {level} action {action} at seed {seed}, ply {ply}")
        if game.winner is not None:
            break

    winner = "Draw" if game.winner is None else levels[game.winner]
    return dict(pair="-".join(pair), seed=seed, first=levels[0], second=levels[1],
                winner=winner, plies=ply, hard_depth_sum=depth_sum,
                hard_moves=hard_moves, max_hard_seconds=round(longest, 6))

# Compare minimax with and without alpha-beta pruning
def pruning_samples():
    """Build distinct positions by mixing random and greedy play."""
    seen = set()
    seed = 10000
    while len(seen) < 20:
        seed += 1
        random.seed(seed)
        game = Game()
        plies = 3 + len(seen) % 10
        for _ in range(plies):
            action, _, _ = choose(game, random.choice(["Easy", "Greedy"]))
            game = game.play(action)
            if game.winner is not None:
                break
        key = (game.turn, tuple(game.positions), tuple(game.remaining), frozenset(game.walls))
        if game.winner is not None or key in seen:
            continue
        seen.add(key)
        # Check that pruning reduces the search without changing the score
        _, score, plain = search(game, depth=3, pruning=False)
        _, pruned_score, ab = search(game, depth=3, pruning=True)
        assert score == pruned_score, f"Pruning changed the score for seed {seed}"
        yield dict(seed=seed, plies=plies, depth=3, score=score, minimax=plain,
                   alpha_beta=ab)

# Save test results to a CSV file and display progress
def save_rows(path, rows, count):
    records = []
    with path.open("w", newline="", encoding="utf-8") as file:
        for row in rows:
            if not records:
                writer = csv.DictWriter(file, fieldnames=row.keys())
                writer.writeheader()
            writer.writerow(row)
            file.flush()
            records.append(row)
            if len(records) % 10 == 0 or len(records) == count:
                print(f"{path.name}  {len(records)}/{count}", flush=True)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=50, help="games per pairing")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    if args.games < 1 or args.workers < 1:
        parser.error("games and workers must be positive")
    args.output.mkdir(parents=True, exist_ok=True)

    # Run pruning tests and calculate the average nodes visited
    samples = save_rows(args.output / "pruning.csv", pruning_samples(), 20)
    baseline = mean(row["minimax"] for row in samples)
    for column in ("minimax", "alpha_beta"):
        nodes = mean(row[column] for row in samples)
        print(f"{column}  {nodes:.2f} nodes per move, {1 - nodes / baseline:.1%} saved")

    # Prepare matches for all difficulty pairs
    jobs = [(pair, i, i * len(PAIRS) + j)
            for i in range(args.games) for j, pair in enumerate(PAIRS)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool: # Run multiple matches in parallel
        games = save_rows(args.output / "games.csv", pool.map(play_match, jobs), len(jobs))
        
    # Calculate win rates for each pair
    for pair in PAIRS:
        winners = [g["winner"] for g in games if g["pair"] == "-".join(pair)]
        rates = [f"{name} {winners.count(name) / len(winners):.1%}" for name in (*pair, "Draw")]
        print(" | ".join(rates))
    moves = sum(g["hard_moves"] for g in games)
    depth = sum(g["hard_depth_sum"] for g in games) / moves
    print(f"Hard averaged depth {depth:.2f} over {moves} moves")
    print(f"Longest Hard move {max(g['max_hard_seconds'] for g in games):.4f} s")


if __name__ == "__main__":
    main()
