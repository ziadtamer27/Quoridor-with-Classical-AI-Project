"""Computer players for the two-player game. All decisions use Game.play."""

import random
from time import perf_counter


def random_move(game):
    # The first legal action in a shuffled list is uniform over legal actions.
    actions = game.pawn_moves()
    if game.remaining[game.turn]:
        for row in range(game.size - 1):
            for col in range(game.size - 1):
                actions.extend([("H", row, col), ("V", row, col)])
    random.shuffle(actions)
    return next(action for action in actions if game.play(action) is not None)


def greedy_move(game):
    moves = game.pawn_moves()
    random.shuffle(moves)  # Break shortest-path ties at random.
    return min(moves, key=lambda move: len(game.path(game.turn, move[1:])))


def evaluate(game, player, wall_weight=12):
    """A positive score favors the player who started the search."""
    other = 1 - player
    lead = len(game.path(other)) - len(game.path(player))
    extra_walls = game.remaining[player] - game.remaining[other]
    return 100 * lead + wall_weight * extra_walls


def candidates(game):
    """Try every pawn move and walls on the next two edges of one enemy route."""
    moves = game.pawn_moves()
    if game.remaining[game.turn]:
        path = game.path(1 - game.turn)
        for (r, c), (y, x) in zip(path[:2], path[1:3]):
            if r != y:
                moves.extend([("H", min(r, y), c - 1), ("H", min(r, y), c)])
            else:
                moves.extend([("V", r - 1, min(c, x)), ("V", r, min(c, x))])
    for move in dict.fromkeys(moves):  # Remove duplicates at bends.
        child = game.play(move)
        if child is not None:
            yield move, child


def search(game, depth, pruning=True, deadline=None, wall_weight=12,
           shuffle_root=False):
    """Return the best action, its minimax score, and the number of nodes visited."""
    player = game.turn
    nodes = 0

    def minimax(state, left, alpha, beta):
        nonlocal nodes
        if deadline is not None and perf_counter() >= deadline:
            raise TimeoutError
        nodes += 1
        if state.winner is not None:
            # Prefer an earlier win or, if forced to lose, a later loss.
            win = 10000 + left
            return None, win if state.winner == player else -win
        if left == 0:
            return None, evaluate(state, player, wall_weight)

        maximizing = state.turn == player
        best = -float("inf") if maximizing else float("inf")
        choice = None
        children = candidates(state)
        if shuffle_root and left == depth:
            # Avoid cycling between the same few squares when another move exists.
            children = list(children)
            recent = state.history[-2:-13:-2]  # This player's last six actions.
            fresh = [pair for pair in children if recent.count(pair[0]) < 2]
            children = fresh or children
            # Minimax keeps the first best move. Vary ties in actual matches.
            random.shuffle(children)
        for action, child in children:
            _, score = minimax(child, left - 1, alpha, beta)
            if (maximizing and score > best) or (not maximizing and score < best):
                choice, best = action, score
            if maximizing:
                alpha = max(alpha, best)
            else:
                beta = min(beta, best)
            if pruning and alpha >= beta:
                break
        return choice, best

    move, score = minimax(game, depth, -float("inf"), float("inf"))
    return move, score, nodes


def choose(game, level, seconds=2):
    """Return an action, the last completed depth, and nodes in completed searches."""
    if level == "Easy":
        return random_move(game), 0, 0
    if level == "Greedy":  # Used as a baseline in experiments.py.
        return greedy_move(game), 0, 0
    if level == "Medium":
        action, _, nodes = search(game, 3, pruning=False, shuffle_root=True)
        return action, 3, nodes
    if level != "Hard":
        raise ValueError("Unknown difficulty")

    # Reserve time for returning the move. Never use a half-finished iteration.
    deadline = perf_counter() + seconds * 0.90
    action = game.pawn_moves()[0]
    completed = nodes = 0
    for depth in range(1, 7):
        try:
            move, score, count = search(game, depth, deadline=deadline, shuffle_root=True)
        except TimeoutError:
            break
        action, completed = move, depth
        nodes += count
        if abs(score) >= 10000:
            break
    return action, completed, nodes
