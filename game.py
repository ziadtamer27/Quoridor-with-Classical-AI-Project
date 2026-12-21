"""Rules:

Coordinates are (row, column) from the top left, starting at zero.
An action is ('M', row, col) for a move or ('H'/'V', row, col) for a
wall centered in the 2 by 2 block whose top-left cell is (row, col).
"""

from copy import copy


class Game:
    def __init__(self, size=9, walls=10, players=2):
        if type(size) is not int or size < 3 or size % 2 == 0:
            raise ValueError("Choose an odd board size of at least 3.")
        if type(walls) is not int or walls < 0:
            raise ValueError("Choose a nonnegative number of walls.")
        if type(players) is not int or players not in (2, 4):
            raise ValueError("Choose 2 or 4 players.")

        self.size = size
        self.players = players
        self.turn = 0
        self.winner = None
        self.history = ()
        self.initial_walls = walls
        self.remaining = [walls] * players
        self.walls = set()
        end, mid = size - 1, size // 2
        self.positions = [(end, mid), (0, mid)]
        self.goals = [
            {(0, i) for i in range(size)},
            {(end, i) for i in range(size)},
        ]
        if players == 4:
            # The extra pawns race from the left and right edges to the opposite side.
            self.positions.extend([(mid, 0), (mid, end)])
            self.goals.extend([
                {(i, end) for i in range(size)},
                {(i, 0) for i in range(size)},
            ])

        # The graph stores open edges. Placing a wall removes two edges.
        self.neighbors = {}
        for r in range(size):
            for c in range(size):
                cells = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
                self.neighbors[r, c] = tuple(
                    (y, x) for y, x in cells if 0 <= y < size and 0 <= x < size
                )
        self._paths = {}

    def is_goal(self, player, pos):
        return pos in self.goals[player]

    def path(self, player, start=None):
        """BFS to the nearest goal. Pawns can move, so only walls block a path."""
        if start is None:
            start = self.positions[player]
        # A pawn move leaves the graph unchanged, so we can reuse its routes.
        key = (player, start)
        if key in self._paths:
            return self._paths[key]

        queue = [start]
        parent = {start: None}
        for cell in queue:
            if cell in self.goals[player]:
                route = []
                while cell is not None:
                    route.append(cell)
                    cell = parent[cell]
                route.reverse()
                self._paths[key] = route
                return route
            for nxt in self.neighbors[cell]:
                if nxt not in parent:
                    parent[nxt] = cell
                    queue.append(nxt)
        return []

    def pawn_moves(self, player=None):
        if self.winner is not None:
            return []
        if player is None:
            player = self.turn
        row, col = self.positions[player]
        moves = []
        for r, c in self.neighbors[row, col]:
            if (r, c) not in self.positions:
                moves.append(("M", r, c))
                continue

            # Try jumping straight over the adjacent pawn first.
            behind = (2 * r - row, 2 * c - col)
            exits = self.neighbors[r, c]
            if behind in exits and behind not in self.positions:
                moves.append(("M", *behind))
            else:
                # A wall, the edge, or another pawn blocks the jump.
                for y, x in exits:
                    if (y, x) not in self.positions and ("M", y, x) not in moves:
                        moves.append(("M", y, x))
        return moves

    def _place_wall(self, kind, r, c):
        """Try a wall on a tentative copy of the game."""
        if not self.remaining[self.turn] or not (0 <= r < self.size - 1 and 0 <= c < self.size - 1):
            return False
        if ("H", r, c) in self.walls or ("V", r, c) in self.walls:
            return False  # Same center means a repeated or crossing wall.

        if kind == "H":
            cuts = [((r, c), (r + 1, c)), ((r, c + 1), (r + 1, c + 1))]
        else:
            cuts = [((r, c), (r, c + 1)), ((r + 1, c), (r + 1, c + 1))]
        if any(b not in self.neighbors[a] for a, b in cuts):
            return False  # A segment would overlap an existing wall.

        self.neighbors = self.neighbors.copy()
        for a, b in cuts:
            self.neighbors[a] = tuple(cell for cell in self.neighbors[a] if cell != b)
            self.neighbors[b] = tuple(cell for cell in self.neighbors[b] if cell != a)
        self._paths = {}
        if not all(self.path(p) for p in range(self.players)):
            return False
        self.walls = self.walls | {(kind, r, c)}
        self.remaining = self.remaining.copy()
        self.remaining[self.turn] -= 1
        return True

    def play(self, action):
        """Return a new game, or None for an illegal action. Keep the old game intact."""
        if self.winner is not None or not isinstance(action, (tuple, list)) or len(action) != 3:
            return None
        kind, r, c = action
        if kind not in ("M", "H", "V") or type(r) is not int or type(c) is not int:
            return None
        action = (kind, r, c)
        game = copy(self)
        if kind == "M":
            if action not in self.pawn_moves():
                return None
            game.positions = self.positions.copy()
            game.positions[self.turn] = (r, c)
            if self.is_goal(self.turn, (r, c)):
                game.winner = self.turn
        elif not game._place_wall(kind, r, c):
            return None
        game.history = self.history + (action,)
        game.turn = (self.turn + 1) % self.players
        return game
