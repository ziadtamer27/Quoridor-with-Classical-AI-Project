
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import filedialog, messagebox, ttk

import ai
import storage
from board import Board, COLORS, INK
from game import Game

PAPER = "#f6f6f0"
MUTED = "#52676a"
TEAL = "#086b60"
FONT = "Segoe UI"


def button(parent, label, command, bg="white", fg=INK):
    return tk.Button(parent, text=label, command=command, bg=bg, fg=fg,
                     relief="flat", borderwidth=0, cursor="hand2", padx=12, pady=8,
                     activebackground="#c9e5df", font=(FONT, -14, "bold"))


class App:
    def __init__(self, root):
        # Create the main window and set up the game controls.
        self.root = root
        self.worker = ThreadPoolExecutor(max_workers=1)
        root.title("Quoridor")
        root.configure(bg=PAPER, padx=22, pady=16)
        root.minsize(800, 620)
        root.geometry("960x690")

        header = tk.Frame(root, bg=PAPER)
        header.pack(fill="x", pady=(0, 15))
        tk.Label(header, text="Quoridor", font=(FONT, -30, "bold"), fg=INK,
                 bg=PAPER).pack(side="left")
        button(header, "Load", self.load).pack(side="right", padx=2)
        self.save_button = button(header, "Save", self.save)
        self.save_button.pack(side="right", padx=2)
        self.redo_button = button(header, "Redo", lambda: self.rewind(False))
        self.undo_button = button(header, "Undo", lambda: self.rewind(True))
        self.redo_button.pack(side="right", padx=(2, 12))
        self.undo_button.pack(side="right", padx=2)

        side = tk.Frame(root, bg=PAPER, width=292)
        side.pack(side="right", fill="y", padx=(24, 0))
        side.pack_propagate(False)
        self.board = Board(root, self.click)
        self.board.pack(fill="both", expand=True)

        self.mode = tk.Label(side, font=(FONT, -14, "bold"), bg=PAPER, fg=MUTED)
        self.mode.pack(anchor="w", pady=(4, 0))
        self.turn = tk.Label(side, font=(FONT, -25, "bold"), bg=PAPER)
        self.turn.pack(anchor="w", pady=(0, 12))
        self.players = tk.Frame(side, bg=PAPER)
        self.players.pack(fill="x")

        tk.Label(side, text="YOUR ACTION", bg=PAPER, fg=MUTED,
                 font=(FONT, -12, "bold")).pack(anchor="w", pady=(17, 7))
        tools = tk.Frame(side, bg=PAPER)
        tools.pack(fill="x")
        self.buttons = {}
        for key, label in [("M", "Move"), ("H", "Horizontal"), ("V", "Vertical")]:
            control = button(tools, label, lambda k=key: self.select(k))
            control.pack(side="left", fill="x", expand=True, padx=1)
            self.buttons[key] = control
        self.hint = tk.Label(side, wraplength=286, justify="left", fg=MUTED,
                             font=(FONT, -14), bg=PAPER)
        self.hint.pack(anchor="w", pady=10)

        actions = tk.Frame(side, bg=PAPER)
        actions.pack(side="bottom", fill="x")
        button(actions, "Reset", self.reset).pack(side="left", padx=(0, 8))
        button(actions, "New game", self.new_game, TEAL, "white").pack(
            side="left", expand=True, fill="x")
        self.last = tk.Label(side, font=(FONT, -14), fg=MUTED, bg=PAPER)
        self.last.pack(side="bottom", anchor="w", pady=10)
        self.start(Game(), None)

    def start(self, game, level):
        self.level = level
        self.history = storage.History()
        self.show(game)

    def reset(self):
        g = self.game
        self.start(Game(g.size, g.initial_walls, g.players), self.level)

    def name(self, player):
        if self.level:
            return "You" if player == 0 else "Computer"
        return f"Player {player + 1}"

    # Update the screen to match the current game state.
    def show(self, game):
        self.game = game
        self.busy = bool(self.level and game.turn == 1 and game.winner is None)
        active = game.turn if game.winner is None else game.winner
        mode = f"vs Computer  /  {self.level}" if self.level else f"{game.players} players"
        self.mode.config(text=f"{mode}    •    {game.size} × {game.size}")
        title = self.name(active) + "'s turn"
        if game.winner is not None:
            title = "You win!" if self.name(active) == "You" else self.name(active) + " wins!"
        elif self.level and active == 0:
            title = "Your turn"
        self.turn.config(text=title, fg=COLORS[active])
        self.last.config(text="")
        if game.history and game.players == 2:
            kind, r, c = game.history[-1]
            square = f"{chr(65+c)}{r+1}"
            action = {"M": "moved to", "H": "placed a horizontal wall at",
                      "V": "placed a vertical wall at"}[kind]
            who = self.name(1 - game.turn)
            self.last.config(text=f"{who} {action} {square}.", wraplength=285, justify="left")

        for widget in self.players.winfo_children():
            widget.destroy()
        for p in range(game.players):
            border = COLORS[p] if p == active else "#e1e6df"
            card = tk.Frame(self.players, bg="white", highlightbackground=border,
                            highlightthickness=2, padx=10, pady=6 if game.players == 4 else 12)
            card.pack(fill="x", pady=3)
            goal = ["Top", "Bottom", "Right", "Left"][p]
            tk.Label(card, text="●  " + self.name(p), font=(FONT, -16, "bold"),
                     fg=COLORS[p], bg="white").pack(side="left")
            tk.Label(card, text=f"{game.remaining[p]} walls\nGoal  {goal}", justify="right",
                     font=(FONT, -13), bg="white", fg=MUTED).pack(side="right")

        self.undo_button.config(state="normal" if self.history.past and not self.busy else "disabled")
        self.redo_button.config(state="normal" if self.history.future and not self.busy else "disabled")
        self.save_button.config(state="disabled" if self.busy else "normal")
        self.select("M")
        if self.busy:
            # Run the AI in the background so the window doesn't freeze.
            job = self.worker.submit(ai.choose, game, self.level)
            self.root.after(250, self.finish_ai, game, job)

    def finish_ai(self, old_game, job):
        if old_game is not self.game:
            return
        if not job.done():
            self.root.after(30, self.finish_ai, old_game, job)
            return
        action, _, _ = job.result()
        self.show(old_game.play(action))

    def select(self, tool):
        self.tool = tool
        active = not self.busy and self.game.winner is None
        for key, control in self.buttons.items():
            enabled = active and (key == "M" or self.game.remaining[self.game.turn] > 0)
            control.config(bg=INK if key == tool else "white", fg="white" if key == tool else INK,
                           state="normal" if enabled else "disabled")
        hint = "Click a colored dot to move your pawn."
        if tool != "M":
            hint = "Point at a gap between four squares. Click when the wall is green."
        if self.busy:
            hint = "The computer is thinking…"
        if self.game.winner is not None:
            hint = "Goal reached. Reset to play again."
        self.hint.config(text=hint, fg=MUTED)
        self.board.show(self.game, tool, active)

    # Check the player's move and show an error if it isn't valid.
    def click(self, action):
        if self.busy or self.game.winner is not None:
            return
        next_game = self.game.play(action)
        if next_game is None:
            error = "Invalid move. Click a colored dot." if self.tool == "M" else (
                "Invalid wall. Avoid overlap, crossing and blocking the last path.")
            self.hint.config(text=error, fg="#b93826")
            return
        self.history.remember(self.game)
        self.show(next_game)

    def rewind(self, undo):
        self.show(self.history.undo(self.game) if undo else self.history.redo(self.game))

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Game", "*.json")])
        if path:
            try:
                storage.save(path, self.game, self.level)
                self.hint.config(text="Game saved.", fg=TEAL)
            except OSError as error:
                messagebox.showerror("Save failed", str(error))

    def load(self):
        path = filedialog.askopenfilename(filetypes=[("Game", "*.json")])
        if path:
            try:
                game, level = storage.load(path)
                self.start(game, level)
            except (ValueError, OSError) as error:
                messagebox.showerror("Load failed", str(error))

    # Open a small window where the player can choose the game settings.
    def new_game(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("New game")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        frame = ttk.Frame(dialog, padding=22)
        frame.pack()
        modes = ["Two players", "vs Computer", "Four players"]
        current = "vs Computer" if self.level else "Two players"
        if self.game.players == 4:
            current = "Four players"
        mode = tk.StringVar(dialog, current)
        level = tk.StringVar(dialog, self.level or "Medium")
        ttk.Label(frame, text="Game mode").grid(row=0, column=0, sticky="w", padx=(0, 25), pady=8)
        choice = ttk.Combobox(frame, textvariable=mode, values=modes, state="readonly", width=20)
        choice.grid(row=0, column=1)
        ttk.Label(frame, text="AI level").grid(row=1, column=0, sticky="w", pady=8)
        difficulty = ttk.Combobox(frame, textvariable=level, values=["Easy", "Medium", "Hard"])
        difficulty.grid(row=1, column=1, sticky="ew")
        size = tk.IntVar(dialog, self.game.size)
        walls = tk.IntVar(dialog, self.game.initial_walls)
        options = [
            ("Board size", size, [5, 7, 9, 11, 13]),
            ("Walls per player", walls, list(range(21))),
        ]
        for row, (label, value, choices) in enumerate(options, 2):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=8)
            ttk.Combobox(frame, textvariable=value, values=choices, state="readonly").grid(
                row=row, column=1, sticky="ew"
            )

        def update_mode(event=None):
            nonlocal current
            difficulty.config(state="readonly" if mode.get() == "vs Computer" else "disabled")
            if mode.get() != current and "Four players" in (current, mode.get()):
                walls.set(5 if mode.get() == "Four players" else 10)
            current = mode.get()

        def start():
            players = 4 if mode.get() == "Four players" else 2
            selected = level.get() if mode.get() == "vs Computer" else None
            self.start(Game(size.get(), walls.get(), players), selected)
            dialog.destroy()

        update_mode()
        choice.bind("<<ComboboxSelected>>", update_mode)
        button(frame, "Start game", start, TEAL, "white").grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        dialog.geometry(f"+{self.root.winfo_rootx()+220}+{self.root.winfo_rooty()+140}")
        dialog.grab_set()


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
