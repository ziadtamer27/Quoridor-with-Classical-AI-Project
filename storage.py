"""Game saves and undo/redo history."""

import json

from game import Game


# Manage game states for undo and redo operations.
class History:
    """Remember positions at the start of a human turn, including in AI games."""

    def __init__(self):
        self.past = []
        self.future = []

    def remember(self, game):
        self.past.append(game)
        self.future.clear()

    def undo(self, game):
        if not self.past:
            return game
        self.future.append(game)
        return self.past.pop()

    def redo(self, game):
        if not self.future:
            return game
        self.past.append(game)
        return self.future.pop()


# Save game settings and move history to a JSON file.
def save(filename, game, level):
    data = {
        "size": game.size,
        "walls": game.initial_walls,
        "players": game.players,
        "level": level,
        "moves": game.history,
    }
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


# Load and reconstruct a previously saved game.
def load(filename):
    with open(filename, encoding="utf-8") as file:
        data = json.load(file)

    # Validate the save file structure.
    fields = {"size", "walls", "players", "level", "moves"}
    if not isinstance(data, dict) or data.keys() != fields:
        raise ValueError("This is not a game save.")

    # Validate board settings and game mode.
    size, walls, players = data["size"], data["walls"], data["players"]
    level = data["level"]
    if any(type(value) is not int for value in (size, walls, players)):
        raise ValueError("Game settings must be integers.")
    if size not in (5, 7, 9, 11, 13) or not 0 <= walls <= 20 or players not in (2, 4):
        raise ValueError("Unsupported board settings.")
    if level not in (None, "Easy", "Medium", "Hard") or (players == 4 and level is not None):
        raise ValueError("Unsupported game mode.")
    if not isinstance(data["moves"], list):
        raise ValueError("Expected a list of moves.")

    # Reconstruct the game by replaying and validating saved moves.
    game = Game(size, walls, players)
    for number, action in enumerate(data["moves"], start=1):
        game = game.play(action)
        if game is None:
            raise ValueError(f"Illegal move at turn {number}.")
    return game, level
