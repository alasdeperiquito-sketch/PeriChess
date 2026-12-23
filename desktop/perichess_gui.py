import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import chess


BG = "#11131b"
PANEL = "#1a1e2b"
ACCENT = "#8b7cff"
TEXT = "#eef0ff"
MUTED = "#a7abc0"
LIGHT = "#e5e1d8"
DARK = "#68758a"
SELECTED = "#f4d35e"
PIECES = {
    chess.WHITE: {chess.KING:"♔", chess.QUEEN:"♕", chess.ROOK:"♖",
                  chess.BISHOP:"♗", chess.KNIGHT:"♘", chess.PAWN:"♙"},
    chess.BLACK: {chess.KING:"♚", chess.QUEEN:"♛", chess.ROOK:"♜",
                  chess.BISHOP:"♝", chess.KNIGHT:"♞", chess.PAWN:"♟"},
}


def engine_path():
    root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    candidates = [
        os.path.join(root, "perichess.exe"),
        os.path.join(root, "build", "Release", "perichess.exe"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "perichess.exe"),
    ]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    raise FileNotFoundError("No se encuentra el motor PeriChess incluido en la aplicación.")


class PeriChessApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PeriChess")
        self.root.geometry("850x720")
        self.root.minsize(720, 650)
        self.root.configure(bg=BG)
        self.board = chess.Board()
        self.selected = None
        self.busy = False
        self.engine = None
        self.engine_log = None
        self.engine_log_path = None
        self.events = queue.Queue()
        self.depth = tk.IntVar(value=4)
        self.buttons = {}
        self._build_ui()
        self._start_engine()
        self.root.after(100, self._poll_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=24, pady=(20, 12))
        tk.Label(header, text="PERICHESS", bg=BG, fg=TEXT,
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(header, text="ENGINE 0.3.0", bg=BG, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=14, pady=8)

        controls = tk.Frame(self.root, bg=PANEL, padx=14, pady=12)
        controls.pack(fill="x", padx=24, pady=(0, 14))
        tk.Label(controls, text="Dificultad", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10)).pack(side="left")
        levels = ttk.Combobox(controls, textvariable=self.depth, width=5,
                              values=(1, 2, 3, 4, 5, 6, 7, 8), state="readonly")
        levels.pack(side="left", padx=(8, 18))
        ttk.Button(controls, text="Nueva partida", command=self.new_game).pack(side="left")
        ttk.Button(controls, text="Deshacer", command=self.undo).pack(side="left", padx=8)
        self.status = tk.Label(controls, text="Iniciando motor…", bg=PANEL, fg=MUTED,
                               font=("Segoe UI", 10))
        self.status.pack(side="right")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        board_frame = tk.Frame(body, bg="#30384a", padx=5, pady=5)
        board_frame.pack(side="left", padx=(0, 18), anchor="n")
        for row in range(8):
            board_frame.grid_rowconfigure(row, weight=1, minsize=68)
            board_frame.grid_columnconfigure(row, weight=1, minsize=68)
            for col in range(8):
                square = chess.square(col, 7-row)
                color = LIGHT if (row + col) % 2 == 0 else DARK
                btn = tk.Button(board_frame, text="", relief="flat", bd=0,
                                bg=color, activebackground=color,
                                fg="#151923", font=("Segoe UI Symbol", 34),
                                command=lambda s=square: self.click_square(s))
                btn.grid(row=row, column=col, sticky="nsew")
                self.buttons[square] = btn

        side = tk.Frame(body, bg=PANEL, padx=16, pady=16, width=220)
        side.pack(side="left", fill="both", expand=True)
        side.pack_propagate(False)
        tk.Label(side, text="PARTIDA", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.turn_label = tk.Label(side, text="Blancas", bg=PANEL, fg=TEXT,
                                   font=("Segoe UI", 17, "bold"))
        self.turn_label.pack(anchor="w", pady=(5, 18))
        tk.Label(side, text="MOVIMIENTOS", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.moves_box = tk.Listbox(side, bg="#121620", fg=TEXT,
                                    selectbackground=ACCENT, relief="flat",
                                    font=("Consolas", 10), height=18)
        self.moves_box.pack(fill="both", expand=True, pady=(8, 14))
        tk.Label(side, text="PeriChess · Motor independiente",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")

        footer = tk.Label(self.root, text="Selecciona una pieza y después su destino. "
                              "El motor juega con negras.",
                          bg=BG, fg=MUTED, font=("Segoe UI", 9))
        footer.pack(pady=(0, 12))
        self._refresh()

    def _start_engine(self):
        try:
            path = engine_path()
            log_dir = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "PeriChess")
            os.makedirs(log_dir, exist_ok=True)
            self.engine_log_path = os.path.join(log_dir, "engine.log")
            self.engine_log = open(self.engine_log_path, "a", encoding="utf-8")
            self.engine = subprocess.Popen(
                [path], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=self.engine_log, text=True, bufsize=1,
                cwd=os.path.dirname(path),
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            self.engine.stdin.write("uci\n")
            self.engine.stdin.flush()
            while True:
                line = self.engine.stdout.readline()
                if not line:
                    raise RuntimeError(self._engine_failure("El motor terminó durante el inicio."))
                if line.strip() == "uciok":
                    break
            self.engine.stdin.write("isready\n")
            self.engine.stdin.flush()
            while self.engine.stdout.readline().strip() != "readyok":
                if self.engine.poll() is not None:
                    raise RuntimeError(self._engine_failure("El motor no pudo inicializarse."))
            self.status.config(text="Motor listo", fg="#77d69b")
            return True
        except Exception as exc:
            self.status.config(text="Error al iniciar el motor", fg="#ff8585")
            messagebox.showerror("PeriChess", str(exc))
            return False

    def _engine_failure(self, reason):
        code = self.engine.poll() if self.engine else "no iniciado"
        details = ""
        try:
            if self.engine_log:
                self.engine_log.flush()
            if self.engine_log_path and os.path.exists(self.engine_log_path):
                with open(self.engine_log_path, "r", encoding="utf-8", errors="replace") as log:
                    details = log.read()[-2500:].strip()
        except OSError:
            pass
        return f"{reason} (código de salida: {code}).\nRegistro: {self.engine_log_path}\n{details}"

    def _refresh(self):
        for square, btn in self.buttons.items():
            piece = self.board.piece_at(square)
            btn.config(text=PIECES[piece.color][piece.piece_type] if piece else "")
            row, col = 7-chess.square_rank(square), chess.square_file(square)
            color = LIGHT if (row+col) % 2 == 0 else DARK
            if square == self.selected:
                color = SELECTED
            btn.config(bg=color, activebackground=color)
        self.turn_label.config(text="Blancas" if self.board.turn else "Negras")
        self.moves_box.delete(0, tk.END)
        sans = []
        temp = chess.Board()
        for move in self.board.move_stack:
            sans.append(temp.san(move))
            temp.push(move)
        for i in range(0, len(sans), 2):
            black = sans[i+1] if i+1 < len(sans) else ""
            self.moves_box.insert(tk.END, f"{i//2+1:>2}. {sans[i]:<8} {black}")
        if self.board.is_game_over():
            self.status.config(text=self.board.result(), fg=ACCENT)

    def click_square(self, square):
        if self.busy or self.board.is_game_over() or self.board.turn != chess.WHITE:
            return
        piece = self.board.piece_at(square)
        if self.selected is None:
            if piece and piece.color == chess.WHITE:
                self.selected = square
                self._refresh()
            return
        move = chess.Move(self.selected, square)
        if self.board.piece_at(self.selected).piece_type == chess.PAWN and chess.square_rank(square) == 7:
            move.promotion = chess.QUEEN
        if move in self.board.legal_moves:
            self.board.push(move)
            self.selected = None
            self._refresh()
            if not self.board.is_game_over():
                self._engine_move()
        elif piece and piece.color == chess.WHITE:
            self.selected = square
            self._refresh()
        else:
            self.selected = None
            self._refresh()

    def _engine_move(self):
        if not self.engine or self.engine.poll() is not None:
            self.status.config(text="Reiniciando motor…", fg=ACCENT)
            if not self._start_engine() or not self.engine or self.engine.poll() is not None:
                self.status.config(text="Motor no disponible", fg="#ff8585")
                messagebox.showerror("PeriChess", self._engine_failure(
                    "No se pudo iniciar el motor."))
                return
        self.busy = True
        self.status.config(text="PeriChess está pensando…", fg=ACCENT)
        fen = self.board.fen()
        depth = int(self.depth.get())

        def worker():
            try:
                self.engine.stdin.write(f"position fen {fen}\n")
                self.engine.stdin.write(f"go depth {depth}\n")
                self.engine.stdin.flush()
                best = None
                while True:
                    line = self.engine.stdout.readline()
                    if not line:
                        raise RuntimeError(self._engine_failure("El motor dejó de responder."))
                    if line.startswith("bestmove "):
                        best = line.split()[1]
                        break
                self.events.put(("move", best))
            except Exception as exc:
                self.events.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                self.busy = False
                if kind == "move":
                    if value and value != "0000":
                        move = chess.Move.from_uci(value)
                        if move in self.board.legal_moves:
                            self.board.push(move)
                            self.status.config(text="Tu turno", fg="#77d69b")
                        else:
                            self.status.config(text="El motor devolvió una jugada no válida",
                                               fg="#ff8585")
                    self._refresh()
                else:
                    self.status.config(text="Error del motor", fg="#ff8585")
                    messagebox.showerror("PeriChess", value)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def new_game(self):
        if self.busy:
            return
        self.board.reset()
        self.selected = None
        self.status.config(text="Tu turno", fg="#77d69b")
        self._refresh()

    def undo(self):
        if self.busy or not self.board.move_stack:
            return
        self.board.pop()
        if self.board.move_stack and not self.board.turn:
            self.board.pop()
        self.selected = None
        self.status.config(text="Jugada deshecha", fg=MUTED)
        self._refresh()

    def close(self):
        try:
            if self.engine and self.engine.poll() is None:
                self.engine.stdin.write("quit\n")
                self.engine.stdin.flush()
                self.engine.wait(timeout=2)
        except Exception:
            if self.engine:
                self.engine.kill()
        if self.engine_log:
            try:
                self.engine_log.close()
            except Exception:
                pass
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = PeriChessApp(window)
    window.mainloop()
