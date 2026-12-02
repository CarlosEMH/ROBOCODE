"""Polished Tkinter game window for ROBOCODE."""

from __future__ import annotations

import re
import ctypes
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from tkinter import ttk
from typing import Optional

from compiler import RobotState
from .controller import PreparedRun, compile_and_prepare
from .levels import LEVELS, Level, get_level, project_root
from .world import reached_goal, validate_event
#-
try:
    # Para Windows 8.1 y 10/11
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:
    try:
        # Para versiones más antiguas de Windows
        ctypes.windll.user32.SetProcessDPIAware()
    except:
        pass
#-
COLORS = {
    "background": "#0a1020",
    "panel": "#111b2e",
    "panel_alt": "#16243a",
    "panel_soft": "#1b2c45",
    "border": "#263750",
    "text": "#e8f0ff",
    "muted": "#8fa3c2",
    "blue": "#4da3ff",
    "cyan": "#49E4F8",
    "green": "#47d7a0",
    "yellow": "#f7c75c",
    "red": "#ff7185",
    "purple": "#b99cff",
    "editor": "#0c1526",
}


FONT = "OCR A Extended"
MONO = "Std"


class RoboCodeApp:
    """Interactive grid game that compiles and replays MiniBot programs."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("ROBOCODE — Project Adventure")
        self.root.geometry("1920x1080")
        self.root.minsize(640, 480)
        self.root.configure(bg=COLORS["background"])

        self.project = project_root()
        self.level: Level = LEVELS[0]
        self.robot = self.level.initial_robot
        self.trail = []
        self.move_count = 0
        self.action_count = 0
        self.prepared: Optional[PreparedRun] = None
        self.pending_events = []
        self.event_index = 0
        self.playing = False
        self.after_id: Optional[str] = None
        self.source_dirty = False
        self.completed_levels = set()
        self.current_console_tab = "console"
        self.board_cell = 48

        self._configure_styles()
        self._build_layout()
        self._load_level(self.level.level_id)
        self.root.after(120, self.draw_board)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<F5>", lambda _event: self.run_program())
        self.root.bind("<F6>", lambda _event: self.step_program())
        self.root.bind("<Control-Return>", lambda _event: self.compile_program())

    # ------------------------------------------------------------------ UI
    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Dark.TCombobox",
            fieldbackground=COLORS["panel_alt"],
            background=COLORS["panel_alt"],
            foreground=COLORS["text"],
            arrowcolor=COLORS["muted"],
            bordercolor=COLORS["border"],
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", COLORS["panel_alt"])],
            foreground=[("readonly", COLORS["text"])],
        )

    def _build_layout(self) -> None:
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self._build_header()

        self.main = tk.Frame(self.root, bg=COLORS["background"])
        self.main.grid(row=1, column=0, sticky="nsew", padx=16, pady=(10, 8))
        self.main.grid_rowconfigure(0, weight=1)
        self.main.grid_columnconfigure(0, minsize=205, weight=0)
        self.main.grid_columnconfigure(1, minsize=500, weight=5)
        self.main.grid_columnconfigure(2, minsize=410, weight=4)

        self._build_sidebar()
        self._build_game_panel()
        self._build_editor_panel()
        self._build_console()
        
    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=COLORS["panel"], height=70,
                          highlightthickness=1, highlightbackground=COLORS["border"])
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        brand = tk.Frame(header, bg=COLORS["panel"])
        brand.grid(row=0, column=0, sticky="w", padx=22, pady=10)
        tk.Label(brand, text="⇲", font=(FONT, 26, "bold"), fg=COLORS["cyan"],
                 bg=COLORS["panel"]).pack(side="left", padx=(0, 9))
        title_box = tk.Frame(brand, bg=COLORS["panel"])
        title_box.pack(side="left")
        tk.Label(title_box, text="ROBOCODE", font=(FONT, 17, "bold"),
                 fg=COLORS["text"], bg=COLORS["panel"]).pack(anchor="w")
        tk.Label(title_box, text="PROJECT ADVENTURE", font=(FONT, 8, "bold"),
                 fg=COLORS["muted"], bg=COLORS["panel"]).pack(anchor="w")

        tk.Label(header, text="MINI LANGUAGE COMPILER", font=(FONT, 9, "bold"),
                 fg=COLORS["muted"], bg=COLORS["panel"]).grid(row=0, column=1, sticky="w", padx=18)
        self.header_status = tk.Label(
            header, text="●  SYSTEM READY", font=(FONT, 9, "bold"),
            fg=COLORS["green"], bg=COLORS["panel"]
        )
        self.header_status.grid(row=0, column=2, sticky="e", padx=24)

    def _card(self, parent: tk.Widget, **kwargs) -> tk.Frame:
        frame = tk.Frame(
            parent,
            bg=kwargs.pop("bg", COLORS["panel"]),
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            **kwargs,
        )
        return frame

    def _section_label(self, parent: tk.Widget, text: str) -> tk.Label:
        return tk.Label(parent, text=text.upper(), font=(FONT, 8, "bold"),
                        fg=COLORS["muted"], bg=parent.cget("bg"))

    def _build_sidebar(self) -> None:
        self.sidebar = tk.Frame(self.main, bg=COLORS["background"], width=205)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.sidebar.grid_propagate(False)

        mission = self._card(self.sidebar)
        mission.pack(fill="x", pady=(0, 10))
        tk.Label(mission, text="Mission Start", font=(FONT, 8, "bold"),
                 fg=COLORS["muted"], bg=COLORS["panel"]).pack(anchor="w", padx=13, pady=(13, 7))
        self.level_number_label = tk.Label(mission, text="LEVEL 01", font=(FONT, 10, "bold"),
                                            fg=COLORS["cyan"], bg=COLORS["panel"])
        self.level_number_label.pack(anchor="w", padx=13)
        self.level_title_label = tk.Label(mission, text="First Steps", font=(FONT, 16, "bold"),
                                          fg=COLORS["text"], bg=COLORS["panel"], wraplength=170,
                                          justify="left")
        self.level_title_label.pack(anchor="w", padx=13, pady=(2, 4))
        self.level_subtitle_label = tk.Label(mission, text="Have Fun !!!",
                                             font=(FONT, 9), fg=COLORS["muted"],
                                             bg=COLORS["panel"], wraplength=170, justify="left")
        self.level_subtitle_label.pack(anchor="w", padx=13, pady=(0, 12))                                  
                                          
        objective = self._card(self.sidebar, bg=COLORS["panel_alt"])
        objective.pack(fill="x", pady=(0, 10))
        tk.Label(objective, text="✠  OBJECTIVE", font=(FONT, 9, "bold"),
                 fg=COLORS["yellow"], bg=COLORS["panel_alt"]).pack(anchor="w", padx=12, pady=(12, 6))
        self.objective_label = tk.Label(objective, text="Guide the robot to the energy.",
                                        font=(FONT, 9), fg=COLORS["text"],
                                        bg=COLORS["panel_alt"], wraplength=170, justify="left")
        self.objective_label.pack(anchor="w", padx=12, pady=(0, 13))

        levels = self._card(self.sidebar)
        levels.pack(fill="x", pady=(0, 10))
        tk.Label(levels, text="SELECT LEVEL", font=(FONT, 8, "bold"),
                 fg=COLORS["muted"], bg=COLORS["panel"]).pack(anchor="w", padx=12, pady=(12, 7))
        self.level_buttons = {}
        for level in LEVELS:
            button = tk.Button(
                levels,
                text=f"  {level.level_id}   {level.title}",
                anchor="w",
                command=lambda item=level: self._load_level(item.level_id),
                font=(FONT, 9, "bold"),
                bg=COLORS["panel_alt"], fg=COLORS["text"],
                activebackground=COLORS["panel_soft"], activeforeground=COLORS["cyan"],
                relief="flat", bd=0, padx=6, pady=9, cursor="hand2",
            )
            button.pack(fill="x", padx=6, pady=2)
            self.level_buttons[level.level_id] = button

    def _build_game_panel(self) -> None:
        self.game_panel = tk.Frame(self.main, bg=COLORS["background"])
        self.game_panel.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        self.game_panel.grid_rowconfigure(1, weight=1)
        self.game_panel.grid_columnconfigure(0, weight=1)

        top = self._card(self.game_panel)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        top.grid_columnconfigure(0, weight=1)
        tk.Label(top, text="GAME WORLD", font=(FONT, 8, "bold"),
                 fg=COLORS["muted"], bg=COLORS["panel"]).grid(row=0, column=0, sticky="w", padx=14, pady=(11, 2))
        self.board_subtitle = tk.Label(top, text="9 × 9 GRID  •  NORTH IS UP", font=(FONT, 9, "bold"),
                                       fg=COLORS["cyan"], bg=COLORS["panel"])
        self.board_subtitle.grid(row=1, column=0, sticky="w", padx=14, pady=(0, 10))
        self.position_badge = tk.Label(top, text="x: 1   y: 7", font=(MONO, 9, "bold"),
                                       fg=COLORS["text"], bg=COLORS["panel_alt"], padx=10, pady=6)
        self.position_badge.grid(row=0, column=1, rowspan=2, sticky="e", padx=12)

        board_card = self._card(self.game_panel, bg=COLORS["editor"])
        board_card.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        board_card.grid_rowconfigure(0, weight=1)
        board_card.grid_columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(board_card, bg=COLORS["editor"], highlightthickness=0,
                                width=500, height=500)
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.canvas.bind("<Configure>", lambda _event: self.draw_board())

        stats = tk.Frame(self.game_panel, bg=COLORS["background"])
        stats.grid(row=2, column=0, sticky="ew")
        for col in range(4):
            stats.grid_columnconfigure(col, weight=1)
        self.stat_values = {}
        stat_specs = [("POSITION", "1, 7"), ("DIRECTION", "NORTH"), ("MOVES", "0"), ("STATUS", "READY")]
        for col, (label, value) in enumerate(stat_specs):
            box = self._card(stats)
            box.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 4, 4 if col < 3 else 0))
            tk.Label(box, text=label, font=(FONT, 7, "bold"), fg=COLORS["muted"],
                     bg=COLORS["panel"]).pack(anchor="w", padx=9, pady=(8, 1))
            value_label = tk.Label(box, text=value, font=(FONT, 9, "bold"),
                                   fg=COLORS["text"], bg=COLORS["panel"])
            value_label.pack(anchor="w", padx=9, pady=(0, 8))
            self.stat_values[label] = value_label

    def _build_editor_panel(self) -> None:
        self.editor_panel = self._card(self.main)
        self.editor_panel.grid(row=0, column=2, sticky="nsew")
        self.editor_panel.grid_rowconfigure(1, weight=1)
        self.editor_panel.grid_columnconfigure(0, weight=1)

        editor_header = tk.Frame(self.editor_panel, bg=COLORS["panel"])
        editor_header.grid(row=0, column=0, sticky="ew", padx=13, pady=(12, 9))
        editor_header.grid_columnconfigure(0, weight=1)
        tk.Label(editor_header, text="MINIBOT Instructions", font=(FONT, 9, "bold"),
                 fg=COLORS["text"], bg=COLORS["panel"]).grid(row=0, column=0, sticky="w")

        editor_wrap = tk.Frame(self.editor_panel, bg=COLORS["editor"],
                               highlightthickness=1, highlightbackground=COLORS["border"])
        editor_wrap.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        editor_wrap.grid_rowconfigure(0, weight=1)
        editor_wrap.grid_columnconfigure(1, weight=1)

        self.line_numbers = tk.Text(
            editor_wrap, width=3, padx=8, pady=12, bd=0, relief="flat",
            bg=COLORS["editor"], fg="#52627c", font=(MONO, 9),
            state="disabled", takefocus=0, wrap="none",
        )
        self.line_numbers.grid(row=0, column=0, sticky="ns")
        self.source_text = tk.Text(
            editor_wrap, padx=8, pady=12, bd=0, relief="flat",
            bg=COLORS["editor"], fg=COLORS["text"], insertbackground=COLORS["cyan"],
            selectbackground="#264a70", font=(MONO, 9), undo=True, wrap="none",
            tabs=(32,), spacing1=1, spacing3=1,
        )
        self.source_text.grid(row=0, column=1, sticky="nsew")
        scroll = ttk.Scrollbar(editor_wrap, orient="vertical", command=self._editor_yview)
        scroll.grid(row=0, column=2, sticky="ns")
        self.source_text.configure(yscrollcommand=scroll.set)
        self.source_text.bind("<<Modified>>", self._on_text_modified)
        self.source_text.bind("<MouseWheel>", lambda _event: self._update_line_numbers())
        self.source_text.bind("<ButtonRelease-1>", lambda _event: self._update_line_numbers())
        self.source_text.bind("<Tab>", self._insert_indent)

        self.source_text.tag_configure("keyword", foreground=COLORS["purple"])
        self.source_text.tag_configure("command", foreground=COLORS["cyan"], font=(MONO, 9, "bold"))
        self.source_text.tag_configure("number", foreground=COLORS["yellow"])
        self.source_text.tag_configure("boolean", foreground=COLORS["yellow"])
        self.source_text.tag_configure("comment", foreground="#71839f")
        self.source_text.tag_configure("operator", foreground="#ff9d76")

        controls = tk.Frame(self.editor_panel, bg=COLORS["panel"])
        controls.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 10))
        controls.grid_columnconfigure((0, 1), weight=1)
        self.compile_button = self._action_button(controls, "CHECK & COMPILE", COLORS["blue"], self.compile_program)
        self.compile_button.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=3)
        self.run_button = self._action_button(controls, "▶  RUN", COLORS["green"], self.run_program, fg="#071b19")
        self.run_button.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=3)
        self.step_button = self._action_button(controls, "STEP →", COLORS["panel_soft"], self.step_program)
        self.step_button.grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=3)
        self.reset_button = self._action_button(controls, "↻  RESET", COLORS["panel_soft"], self.reset_program)
        self.reset_button.grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=3)

        footer = tk.Frame(self.editor_panel, bg=COLORS["panel"])
        footer.grid(row=3, column=0, sticky="ew", padx=13, pady=(0, 11))
        self.editor_status = tk.Label(footer, text="MiniBot", font=(FONT, 8),
                                      fg=COLORS["muted"], bg=COLORS["panel"])
        self.editor_status.pack(side="left")
        self.dirty_label = tk.Label(footer, text="SAVED SAMPLE", font=(FONT, 8, "bold"),
                                    fg=COLORS["green"], bg=COLORS["panel"])
        self.dirty_label.pack(side="right")

    def _build_console(self) -> None:
        self.console_card = self._card(self.root)
        self.console_card.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))
        self.console_card.grid_columnconfigure(0, weight=1)
        self.console_card.grid_rowconfigure(1, weight=1)
        tab_bar = tk.Frame(self.console_card, bg=COLORS["panel"])
        tab_bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 5))
        self.console_tab_buttons = {}
        for key, title in (("console", "CONSOLE"), ("tac", "GENERATED TAC")):
            button = tk.Button(tab_bar, text=title, command=lambda tab=key: self._show_console_tab(tab),
                               font=(FONT, 8, "bold"), bg=COLORS["panel_alt"],
                               fg=COLORS["cyan"] if key == "console" else COLORS["muted"],
                               activebackground=COLORS["panel_soft"], activeforeground=COLORS["text"],
                               relief="flat", bd=0, padx=10, pady=5, cursor="hand2")
            button.pack(side="left", padx=3)
            self.console_tab_buttons[key] = button

        content = tk.Frame(self.console_card, bg=COLORS["editor"])
        content.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)
        self.console_text = tk.Text(content, height=6, bd=0, relief="flat", wrap="word",
                                    bg=COLORS["editor"], fg=COLORS["text"],
                                    font=(MONO, 9), padx=10, pady=8, state="disabled")
        self.tac_text = tk.Text(content, height=6, bd=0, relief="flat", wrap="none",
                                bg=COLORS["editor"], fg="#c7d7f2",
                                font=(MONO, 9), padx=10, pady=8, state="disabled")
        self.console_text.grid(row=0, column=0, sticky="nsew")
        self.tac_text.grid(row=0, column=0, sticky="nsew")
        self.console_text.tag_configure("good", foreground=COLORS["green"])
        self.console_text.tag_configure("warn", foreground=COLORS["yellow"])
        self.console_text.tag_configure("error", foreground=COLORS["red"])
        self.console_text.tag_configure("muted", foreground=COLORS["muted"])
        self.tac_text.tag_configure("label", foreground=COLORS["purple"])
        self.tac_text.tag_configure("robot", foreground=COLORS["cyan"])
        self._show_console_tab("console")

    def _action_button(self, parent: tk.Widget, text: str, bg: str, command, fg: str = "#f7fbff") -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, font=(FONT, 8, "bold"),
            bg=bg, fg=fg, activebackground=COLORS["panel_soft"],
            activeforeground=COLORS["text"], relief="flat", bd=0,
            padx=8, pady=10, cursor="hand2",
        )

    # -------------------------------------------------------------- levels
    def _load_level(self, level_id: str) -> None:
        self._cancel_animation()
        self.level = get_level(level_id)
        source_path = self.project / self.level.source_file
        source = source_path.read_text(encoding="utf-8")
        self.source_text.delete("1.0", "end")
        self.source_text.insert("1.0", source)
        self.source_text.edit_modified(False)
        self.source_dirty = False
        self.prepared = None
        self.pending_events = []
        self.event_index = 0
        self.robot = self.level.initial_robot
        self.trail = []
        self.move_count = 0
        self.action_count = 0
        self._update_level_labels()
        self._update_editor_state()
        self._update_line_numbers()
        self._highlight_source()
        self._update_stats("READY")
        self._clear_console()
        self._log(f"ROBOCODE initialized. Loaded Level {self.level.level_id}: {self.level.title}.", "good")
        self._log(self.level.objective, "muted")
        self._set_header_status("●  SYSTEM READY", COLORS["green"])
        self.run_button.configure(text="▶  RUN")
        self.draw_board()

    def _update_level_labels(self) -> None:
        self.level_number_label.configure(text=f"LEVEL {self.level.level_id}")
        self.level_title_label.configure(text=self.level.title)
        self.level_subtitle_label.configure(text=self.level.subtitle)
        self.objective_label.configure(text=self.level.objective)
        self.board_subtitle.configure(text=f"{self.level.width} × {self.level.height} GRID  •  NORTH IS UP")
        for item in LEVELS:
            button = self.level_buttons.get(item.level_id)
            selected = item.level_id == self.level.level_id
            button.configure(
                bg=COLORS["panel_soft"] if selected else COLORS["panel_alt"],
                fg=COLORS["cyan"] if selected else COLORS["text"],
            )

    # --------------------------------------------------------------- editor
    def _editor_yview(self, *args) -> None:
        self.source_text.yview(*args)
        self.line_numbers.yview(*args)

    def _insert_indent(self, _event=None):
        self.source_text.insert("insert", "    ")
        return "break"

    def _on_text_modified(self, _event=None) -> None:
        if self.source_text.edit_modified():
            self.source_text.edit_modified(False)
            self._on_editor_change()

    def _on_editor_change(self, _event=None) -> None:
        self.source_dirty = True
        self.playing = False
        self._cancel_animation()
        if hasattr(self, "run_button"):
            self.run_button.configure(text="▶  RUN")
        self.prepared = None
        self.pending_events = []
        self.event_index = 0
        self._update_editor_state()
        self._update_line_numbers()
        self._highlight_source()

    def _update_editor_state(self) -> None:
        self.dirty_label.configure(text="GAME STARTED", fg=COLORS["yellow"])

    def _update_line_numbers(self) -> None:
        if not hasattr(self, "source_text"):
            return
        line_count = int(self.source_text.index("end-1c").split(".")[0])
        numbers = "\n".join(str(number) for number in range(0, line_count + 1))
        self.line_numbers.configure(state="normal")
        self.line_numbers.delete("1.0", "end")
        self.line_numbers.insert("1.0", numbers)
        self.line_numbers.configure(state="disabled")
        self.line_numbers.yview_moveto(self.source_text.yview()[0])

    def _highlight_source(self) -> None:
        source = self.source_text.get("1.0", "end-1c")
        for tag in ("keyword", "command", "number", "boolean", "comment", "operator"):
            self.source_text.tag_remove(tag, "1.0", "end")
        patterns = (
            ("comment", r"//[^\n]*|/\*[\s\S]*?\*/"),
            ("command", r"\b(?:move|turn_left|turn_right)(?=\s*\()"),
            ("keyword", r"\b(?:int|bool|if|else|while|print)\b"),
            ("boolean", r"\b(?:true|false)\b"),
            ("number", r"\b\d+\b"),
            ("operator", r"(?:==|!=|<=|>=|&&|\|\||[+*/<>=!%-])"),
        )
        for tag, pattern in patterns:
            for match in re.finditer(pattern, source):
                start = f"1.0 + {match.start()} chars"
                end = f"1.0 + {match.end()} chars"
                self.source_text.tag_add(tag, start, end)
        self.source_text.tag_raise("comment")

    # ------------------------------------------------------------- compiler
    def _current_source(self) -> str:
        return self.source_text.get("1.0", "end-1c")

    def _prepare_program(self) -> bool:
        self._cancel_animation()
        self.robot = self.level.initial_robot
        self.trail = []
        self.move_count = 0
        self.action_count = 0
        self.prepared = None
        self.pending_events = []
        self.event_index = 0
        self.draw_board()
        self._update_stats("COMPILING")
        self._set_header_status("●  COMPILING", COLORS["yellow"])
        try:
            self.prepared = compile_and_prepare(self._current_source(), self.level)
        except Exception as error:
            self._log(f"COMPILATION / RUNTIME ERROR: {error}", "error")
            self._update_stats("ERROR")
            self._set_header_status("●  BUILD ERROR", COLORS["red"])
            self.editor_status.configure(text="Compilation failed", fg=COLORS["red"])
            return False

        self.pending_events = list(self.prepared.result.robot_events)
        self.event_index = 0
        self.source_dirty = False
        self._update_editor_state()
        self.editor_status.configure(text=f"Compiled · {len(self.prepared.tac_program)} TAC instructions",
                                     fg=COLORS["green"])
        self._set_header_status("●  BUILD SUCCESS", COLORS["green"])
        self._log("LEXER ................. OK", "good")
        self._log("PARSER ................ OK", "good")
        self._log("SEMANTIC ANALYSIS ..... OK", "good")
        self._log("TAC GENERATION ........ OK", "good")
        self._log(
            f"Build complete: {self.prepared.token_count} tokens, "
            f"{self.prepared.declaration_count} declarations, "
            f"{len(self.prepared.tac_program)} TAC instructions.", "good"
        )
        self._log(f"TAC saved to {self.prepared.output_path.relative_to(self.project)}", "muted")
        self._set_tac_text(self.prepared.tac_program.render())
        self._show_console_tab("console")
        self._update_stats("COMPILED")
        return True

    def compile_program(self) -> None:
        self.playing = False
        if self._prepare_program():
            self._log("Ready. Press RUN to animate the robot or STEP to advance one action.", "muted")

    # ------------------------------------------------------------ execution
    def run_program(self) -> None:
        if self.playing:
            self.playing = False
            self._cancel_animation()
            self.run_button.configure(text="▶  RESUME")
            self._log("Playback paused.", "warn")
            self._update_stats("PAUSED")
            return

        if self.prepared is None or self.source_dirty or self.event_index >= len(self.pending_events):
            if not self._prepare_program():
                return
        self.playing = True
        self.run_button.configure(text="Ⅱ  PAUSE")
        self._update_stats("RUNNING")
        self._log("Robot execution started.", "good")
        self._animate_next()

    def _animate_next(self) -> None:
        if not self.playing:
            return
        if not self._play_one_event():
            self.playing = False
            self.run_button.configure(text="▶  RUN")
            return
        self.after_id = self.root.after(360, self._animate_next)

    def step_program(self) -> None:
        if self.playing:
            self.playing = False
            self._cancel_animation()
            self.run_button.configure(text="▶  RESUME")
        if self.prepared is None or self.source_dirty or self.event_index >= len(self.pending_events):
            if not self._prepare_program():
                return
        self._update_stats("STEP MODE")
        self._play_one_event()

    def _play_one_event(self) -> bool:
        if self.prepared is None:
            return False
        if self.event_index >= len(self.pending_events):
            self._finish_execution()
            return False

        event = self.pending_events[self.event_index]
        validation = validate_event(self.level, self.robot, event)
        if not validation.valid:
            self._log(f"COLLISION — {validation.reason}", "error")
            self._update_stats("COLLISION")
            self._set_header_status("●  MISSION FAILED", COLORS["red"])
            self.playing = False
            self._cancel_animation()
            self.run_button.configure(text="▶  RUN")
            return False

        self.robot = RobotState(event.x, event.y, event.direction)
        self.action_count += 1
        if event.action == "MOVE":
            self.move_count += 1
            self.trail.append((self.robot.x, self.robot.y))
        self.event_index += 1
        self._log(
            f"{event.instruction:03d}  {event.action:<10}  "
            f"position=({self.robot.x}, {self.robot.y})  direction={self.robot.direction}",
            "good" if event.action == "MOVE" else "muted",
        )
        self.draw_board()
        self._update_stats("RUNNING" if self.playing else "STEP MODE")

        if self.event_index >= len(self.pending_events):
            self._finish_execution()
            return False
        return True

    def _finish_execution(self) -> None:
        if self.prepared is None:
            return
        self.playing = False
        self._cancel_animation()
        self.run_button.configure(text="▶  RUN")
        self._log("— execution output —", "muted")
        if self.prepared.result.output:
            for output_line in self.prepared.result.output:
                self._log(f"PRINT  {output_line}", "good")
        else:
            self._log("(program produced no print output)", "muted")
        self._log(f"TAC instructions executed: {self.prepared.result.instructions_executed}", "muted")
        self._log(f"Robot actions replayed: {self.action_count} ({self.move_count} moves)", "muted")

        if reached_goal(self.level, self.robot):
            self.completed_levels.add(self.level.level_id)
            self._update_stats("LEVEL COMPLETE")
            self._set_header_status("★  MISSION COMPLETE", COLORS["yellow"])
            self._log(f"LEVEL {self.level.level_id} COMPLETE — destination reached!", "good")
            self._show_win_effect()
        else:
            self._update_stats("FINISHED")
            self._set_header_status("●  PROGRAM FINISHED", COLORS["yellow"])
            self._log(
                f"Program finished, but the robot stopped at ({self.robot.x}, {self.robot.y}). "
                f"Goal is {self.level.goal}.", "warn"
            )

    def reset_program(self) -> None:
        self._cancel_animation()
        self.playing = False
        self.prepared = None
        self.pending_events = []
        self.event_index = 0
        self.robot = self.level.initial_robot
        self.trail = []
        self.move_count = 0
        self.action_count = 0
        self.run_button.configure(text="▶  RUN")
        self._update_stats("READY")
        self._set_header_status("●  SYSTEM READY", COLORS["green"])
        self.editor_status.configure(text="MiniBot", fg=COLORS["muted"])
        self._clear_console()
        self._log(f"Level {self.level.level_id} reset. Edit your MiniBot program and compile it.", "muted")
        self.draw_board()

    def _cancel_animation(self) -> None:
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None

    # --------------------------------------------------------------- canvas
    def draw_board(self) -> None:
        if not hasattr(self, "canvas"):
            return
        canvas = self.canvas
        canvas.delete("all")
        canvas.update_idletasks()
        available_w = max(canvas.winfo_width() - 34, 360)
        available_h = max(canvas.winfo_height() - 34, 360)
        cell = max(28, min(52, available_w // self.level.width, available_h // self.level.height))
        self.board_cell = cell
        board_w = self.level.width * cell
        board_h = self.level.height * cell
        origin_x = (canvas.winfo_width() - board_w) // 2
        origin_y = (canvas.winfo_height() - board_h) // 2
        if origin_x < 10:
            origin_x = 16
        if origin_y < 10:
            origin_y = 16

        # Soft board shadow and background.
        canvas.create_rectangle(origin_x - 5, origin_y - 5, origin_x + board_w + 5,
                                origin_y + board_h + 5, fill="#070d18", outline="")
        canvas.create_rectangle(origin_x, origin_y, origin_x + board_w, origin_y + board_h,
                                fill="#122139", outline="#314866", width=2)

        for y in range(self.level.height):
            for x in range(self.level.width):
                x1, y1 = origin_x + x * cell, origin_y + y * cell
                x2, y2 = x1 + cell, y1 + cell
                fill = "#172a43" if (x + y) % 2 == 0 else "#14253c"
                canvas.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1,
                                        fill=fill, outline="#253a57", width=1)

                if (x, y) == self.level.start:
                    canvas.create_rectangle(x1 + 4, y1 + 4, x2 - 4, y2 - 4,
                                            outline="#3a9ea9", width=1, dash=(3, 3))
                    canvas.create_text(x1 + 8, y1 + 7, text="S", fill="#6ce0e5",
                                       font=(FONT, 7, "bold"), anchor="nw")

                if (x, y) == self.level.goal:
                    pad = cell * 0.13
                    canvas.create_rectangle(x1 + pad, y1 + pad, x2 - pad, y2 - pad,
                                            fill="#6e541e", outline="#f6c85f", width=2)
                    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                    self._draw_lightning(canvas, cx, cy, cell * 0.22, "#ffe08a")

                if (x, y) in self.level.walls:
                    pad = cell * 0.12
                    self._rounded_rect(canvas, x1 + pad, y1 + pad + 2, x2 - pad,
                                       y2 - pad + 2, radius=7, fill="#081322", outline="")
                    self._rounded_rect(canvas, x1 + pad, y1 + pad, x2 - pad,
                                       y2 - pad - 2, radius=7, fill="#536984", outline="#8ca2bd", width=1)
                    canvas.create_line(x1 + pad + 4, y1 + pad + 5, x2 - pad - 4,
                                       y1 + pad + 5, fill="#8297b2", width=2)

        for tx, ty in self.trail:
            if (tx, ty) == (self.robot.x, self.robot.y):
                continue
            cx = origin_x + (tx + 0.5) * cell
            cy = origin_y + (ty + 0.5) * cell
            canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4,
                               fill="#4ed6bd", outline="")

        self._draw_robot(origin_x, origin_y, cell)
        self.position_badge.configure(text=f"x: {self.robot.x}   y: {self.robot.y}")

    @staticmethod
    def _rounded_rect(canvas: tk.Canvas, x1, y1, x2, y2, radius=8, **kwargs) -> None:
        points = [
            x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
            x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
            x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1,
        ]
        canvas.create_polygon(points, smooth=True, splinesteps=12, **kwargs)

    @staticmethod
    def _draw_lightning(canvas: tk.Canvas, cx: float, cy: float, size: float, color: str) -> None:
    # Puntos relativos normalizados (x, y) para dar forma a un rayo clásico
        relative_points = [
            (-0.45, -1.0),  # Punta superior izquierda (más separada)
            ( 0.35, -0.2),  # Giro derecho superior
            (-0.15, -0.2),  # Entrante izquierdo
            ( 0.30,  1.0),  # Punta inferior del rayo
            (-0.25,  0.1),  # Giro izquierdo inferior
            ( 0.45,  0.1)   # Entrante derecho superior
        ]
    
        points = []
        for px, py in relative_points:
            points.extend((cx + px * size, cy + py * size))
        
        canvas.create_polygon(points, fill=color, outline="#fff1c4", width=1)

    def _draw_robot(self, origin_x: int, origin_y: int, cell: int) -> None:
        cx = origin_x + (self.robot.x + 0.5) * cell
        cy = origin_y + (self.robot.y + 0.5) * cell
        dxdy = {"NORTH": (0, -1), "EAST": (1, 0), "SOUTH": (0, 1), "WEST": (-1, 0)}
        dx, dy = dxdy[self.robot.direction]
        scale = cell / 48
        canvas = self.canvas
    
    # 1. Sombra base en el suelo
        canvas.create_oval(cx - 16 * scale, cy + 12 * scale, cx + 16 * scale,
                       cy + 22 * scale, fill="#04090e", outline="")
    
    # 2. Chasis exterior blindado (Bloque geométrico principal)
        self._rounded_rect(canvas, cx - 15 * scale, cy - 15 * scale,
                       cx + 15 * scale, cy + 15 * scale, radius=5 * scale,
                       fill="#111c2e", outline="#05d9e8", width=2 * scale)
    
    # 3. Placa de circuito interior
        self._rounded_rect(canvas, cx - 11 * scale, cy - 11 * scale,
                       cx + 11 * scale, cy + 11 * scale, radius=3 * scale,
                       fill="#1a2b4c", outline="#35b6da", width=1)
    
    # 4. Propulsor o núcleo trasero (opuesto a la dirección de movimiento)
        back_cx = cx - dx * 9 * scale
        back_cy = cy - dy * 9 * scale
        canvas.create_oval(back_cx - 3.5 * scale, back_cy - 3.5 * scale,
                       back_cx + 3.5 * scale, back_cy + 3.5 * scale,
                       fill="#ff007f", outline="#ffffff", width=1)
    
    # 5. Visor / Ojo frontal dinámico (se desplaza hacia donde mira el robot)
        visor_cx = cx + dx * 5 * scale
        visor_cy = cy + dy * 5 * scale
        canvas.create_rectangle(visor_cx - 5 * scale, visor_cy - 5 * scale,
                            visor_cx + 5 * scale, visor_cy + 5 * scale,
                            fill="#05d9e8", outline="#ffffff", width=1.5 * scale)

    def _show_win_effect(self) -> None:
        # Small star burst around the goal, without blocking the board.
        self.canvas.update_idletasks()
        self.draw_board()
        self.canvas.create_text(self.canvas.winfo_width() // 2, 20,
                                text="✦  GOAL REACHED  ✦", fill=COLORS["yellow"],
                                font=(FONT, 12, "bold"))

    # --------------------------------------------------------------- console
    def _log(self, message: str, tag: Optional[str] = None) -> None:
        self.console_text.configure(state="normal")
        self.console_text.insert("end", message + "\n", tag or "")
        self.console_text.see("end")
        self.console_text.configure(state="disabled")

    def _clear_console(self) -> None:
        if hasattr(self, "console_text"):
            self.console_text.configure(state="normal")
            self.console_text.delete("1.0", "end")
            self.console_text.configure(state="disabled")
            self._set_tac_text("")

    def _set_tac_text(self, text: str) -> None:
        if not hasattr(self, "tac_text"):
            return
        self.tac_text.configure(state="normal")
        self.tac_text.delete("1.0", "end")
        self.tac_text.insert("1.0", text)
        for match in re.finditer(r"\b(?:MOVE|TURN_LEFT|TURN_RIGHT)\b", text):
            self.tac_text.tag_add("robot", f"1.0 + {match.start()} chars", f"1.0 + {match.end()} chars")
        for match in re.finditer(r"(?m)^L\d+:", text):
            self.tac_text.tag_add("label", f"1.0 + {match.start()} chars", f"1.0 + {match.end()} chars")
        self.tac_text.configure(state="disabled")

    def _show_console_tab(self, tab: str) -> None:
        self.current_console_tab = tab
        target = self.console_text if tab == "console" else self.tac_text
        target.tkraise()
        for key, button in self.console_tab_buttons.items():
            button.configure(fg=COLORS["cyan"] if key == tab else COLORS["muted"])

    # ------------------------------------------------------------- status
    def _update_stats(self, status: str) -> None:
        if not hasattr(self, "stat_values"):
            return
        self.stat_values["POSITION"].configure(text=f"{self.robot.x}, {self.robot.y}")
        self.stat_values["DIRECTION"].configure(text=self.robot.direction)
        self.stat_values["MOVES"].configure(text=str(self.move_count))
        self.stat_values["STATUS"].configure(
            text=status,
            fg=COLORS["green"] if status in ("READY", "COMPILED", "LEVEL COMPLETE") else
               COLORS["red"] if status in ("ERROR", "COLLISION") else
               COLORS["yellow"],
        )

    def _set_header_status(self, text: str, color: str) -> None:
        self.header_status.configure(text=text, fg=color)

    def _on_close(self) -> None:
        self._cancel_animation()
        self.root.destroy()


def launch() -> None:
    root = tk.Tk()
    RoboCodeApp(root)
    root.mainloop()
