import tkinter as tk
from math import floor

INK = "#19343b"
COLORS = ["#1769c1", "#ce4935", "#078368", "#8848b6"]
GOLD = "#ffbf45"


class Board(tk.Canvas):
    def __init__(self, parent, click):
        super().__init__(parent, bg=INK, highlightthickness=0, width=520, height=520)

        # handle window resizing, mouse clicks and mouse movement
        self.bind("<Configure>", lambda event: self.draw())
        self.bind("<Button-1>", lambda event: click(self.action(event)))
        self.bind("<Motion>", self.preview)
        self.bind("<Leave>", lambda event: self.delete("preview"))

    def show(self, game, tool, active):
        # update the board with the current game state
        self.game = game
        self.tool = tool
        self.active = active
        self.draw()

    def center(self, row, col):
        # calculate the center position of a cell
        return self.left + (col + .5) * self.step, self.top + (row + .5) * self.step

    def action(self, event):
        # convert mouse coordinates into a game action
        x = (event.x - self.left) / self.step
        y = (event.y - self.top) / self.step
        if self.tool == "M":
            return "M", floor(y), floor(x)
        return self.tool, round(y) - 1, round(x) - 1

    def wall(self, action, color, tag=""):
        # draw a horizontal or vertical wall
        direction, row, col = action
        x, y = self.center(row + .5, col + .5)
        length = self.step * .89
        dx, dy = (length, 0) if direction == "H" else (0, length)
        self.create_line(x - dx, y - dy, x + dx, y + dy, fill=color,
                         width=self.step * .135, capstyle="round", tags=tag)

    def preview(self, event):
        # show if a wall can be placed at the current mouse position.
        self.delete("preview")
        if not self.active or self.tool == "M":
            return
        action = self.action(event)
        if all(0 <= i < self.game.size - 1 for i in action[1:]):
            color = "#58eaae" if self.game.play(action) else "#ff605b"
            self.wall(action, color, "preview")

    def dot(self, x, y, radius, color):
        # draw a circular game piece or marker
        self.create_oval(x - radius, y - radius, x + radius, y + radius,
                         fill=color, outline="")

    def draw(self):
        # redraw the board when the game state or window size changes
        self.delete("all")
        game = self.game
        n = game.size
        w, h = self.winfo_width(), self.winfo_height()
        self.step = step = max(1, (min(w, h) - 52) // n)
        self.left = (w - n * step) // 2
        self.top = (h - n * step) // 2
        tile = step * .41

        # draw the board cells and their row/column labels
        for i in range(n):
            x, y = self.center(i, i)
            for label, a, b in [(chr(65 + i), x, self.top - 12),
                                (i + 1, self.left - 13, y)]:
                self.create_text(a, b, text=label, fill="#bad0d1", font=("Segoe UI", -12, "bold"))
            for j in range(n):
                x, y = self.center(i, j)
                self.create_rectangle(x-tile, y-tile, x+tile, y+tile, outline="", fill="#f5edda")

        # draw existing walls
        for wall in game.walls:
            self.wall(wall, GOLD)

        # draw all players in their current positions
        for player, (r, c) in enumerate(game.positions):
            x, y = self.center(r, c)
            self.dot(x, y + 2, step * .33, "#b9ae99")
            self.dot(x, y, step * .33, "#ffffff")
            self.dot(x, y, step * .29, COLORS[player])
            self.dot(x, y, step * .13, "#ffffff")

        # highlight possible pawn moves or wall placement positions
        if self.active and self.tool == "M":
            for _, row, col in game.pawn_moves():
                x, y = self.center(row, col)
                self.dot(x, y, step * .12, COLORS[game.turn])
        elif self.active:
            for r in range(n - 1):
                for c in range(n - 1):
                    x, y = self.center(r + .5, c + .5)
                    self.dot(x, y, 2, "#a0bcba")