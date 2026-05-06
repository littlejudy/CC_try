import tkinter as tk
import winsound
import threading

FOCUS_MIN = 25
REST_MIN = 5
TICK_MS = 1000

COLORS = {
    "focus": {"bg": "#e74c3c", "btn": "#c0392b", "title": "专注中"},
    "rest":  {"bg": "#27ae60", "btn": "#1e8449", "title": "休息中"},
}


class PomodoroApp:
    def __init__(self, root):
        self.root = root
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.resizable(False, False)

        self.mode = "focus"
        self.total_seconds = FOCUS_MIN * 60
        self.remaining = self.total_seconds
        self.running = False
        self.timer_id = None
        self.minimized = False

        self._build_ui()
        self._apply_mode_color()
        self._update_display()

    # ── UI ──────────────────────────────────────────────

    def _build_ui(self):
        bg = COLORS[self.mode]["bg"]

        # Main frame
        self.frame = tk.Frame(self.root, bg=bg, bd=0, highlightthickness=0)
        self.frame.pack(fill="both", expand=True)

        # Title bar
        self.title_bar = tk.Frame(self.frame, bg=bg, height=28)
        self.title_bar.pack(fill="x")
        self.title_bar.pack_propagate(False)

        self.title_label = tk.Label(
            self.title_bar, text="● 番茄钟", bg=bg, fg="white",
            font=("Microsoft YaHei", 9), anchor="w", padx=8,
        )
        self.title_label.pack(side="left", fill="y")

        btn_cfg = dict(bg=bg, fg="white", bd=0, font=("Arial", 10),
                       activebackground=bg, activeforeground="white", cursor="hand2")

        self.min_btn = tk.Button(self.title_bar, text="—", width=3,
                                 command=self._minimize, **btn_cfg)
        self.min_btn.pack(side="right")

        self.close_btn = tk.Button(self.title_bar, text="×", width=3,
                                   command=self.root.destroy, **btn_cfg)
        self.close_btn.pack(side="right")

        # Drag bindings
        for widget in (self.title_bar, self.title_label):
            widget.bind("<Button-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)

        # Mode switch
        self.mode_frame = tk.Frame(self.frame, bg=bg)
        self.mode_frame.pack(pady=(8, 2))

        self.btn_focus = tk.Button(
            self.mode_frame, text="专注", width=8, font=("Microsoft YaHei", 9),
            fg="white", bd=0, cursor="hand2",
            command=lambda: self._switch_mode("focus"),
        )
        self.btn_focus.pack(side="left", padx=6)

        self.btn_rest = tk.Button(
            self.mode_frame, text="休息", width=8, font=("Microsoft YaHei", 9),
            fg="white", bd=0, cursor="hand2",
            command=lambda: self._switch_mode("rest"),
        )
        self.btn_rest.pack(side="left", padx=6)

        # Countdown display
        self.time_label = tk.Label(
            self.frame, text="25:00", bg=bg, fg="white",
            font=("Consolas", 42, "bold"),
        )
        self.time_label.pack(pady=(4, 8))

        # Control buttons
        self.ctrl_frame = tk.Frame(self.frame, bg=bg)
        self.ctrl_frame.pack(pady=(0, 12))

        self.btn_start = tk.Button(
            self.ctrl_frame, text="▶ 开始", width=8,
            font=("Microsoft YaHei", 9), fg="white", bd=0, cursor="hand2",
            command=self._start,
        )
        self.btn_start.pack(side="left", padx=4)

        self.btn_pause = tk.Button(
            self.ctrl_frame, text="⏸ 暂停", width=8,
            font=("Microsoft YaHei", 9), fg="white", bd=0, cursor="hand2",
            command=self._pause, state="disabled",
        )
        self.btn_pause.pack(side="left", padx=4)

        self.btn_reset = tk.Button(
            self.ctrl_frame, text="↺ 重置", width=8,
            font=("Microsoft YaHei", 9), fg="white", bd=0, cursor="hand2",
            command=self._reset,
        )
        self.btn_reset.pack(side="left", padx=4)

    # ── Mode & Color ────────────────────────────────────

    def _apply_mode_color(self):
        c = COLORS[self.mode]
        bg = c["bg"]
        btn_bg = c["btn"]
        self.root.configure(bg=bg)
        self.frame.configure(bg=bg)
        self.title_bar.configure(bg=bg)
        self.title_label.configure(bg=bg, text=f"● {c['title']}")
        self.min_btn.configure(bg=bg, activebackground=bg)
        self.close_btn.configure(bg=bg, activebackground=bg)
        self.mode_frame.configure(bg=bg)
        self.time_label.configure(bg=bg)
        self.ctrl_frame.configure(bg=bg)

        self.btn_focus.configure(bg=btn_bg if self.mode == "focus" else bg,
                                  activebackground=btn_bg)
        self.btn_rest.configure(bg=btn_bg if self.mode == "rest" else bg,
                                 activebackground=btn_bg)
        self.btn_start.configure(bg=btn_bg, activebackground=btn_bg)
        self.btn_pause.configure(bg=btn_bg, activebackground=btn_bg)
        self.btn_reset.configure(bg=btn_bg, activebackground=btn_bg)

    # ── Timer Logic ─────────────────────────────────────

    def _switch_mode(self, mode):
        if self.mode == mode:
            return
        self._pause()
        self.mode = mode
        self.total_seconds = (FOCUS_MIN if mode == "focus" else REST_MIN) * 60
        self.remaining = self.total_seconds
        self._apply_mode_color()
        self._update_display()

    def _start(self):
        if self.running:
            return
        self.running = True
        self.btn_start.configure(state="disabled")
        self.btn_pause.configure(state="normal")
        self._tick()

    def _pause(self):
        self.running = False
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.btn_start.configure(state="normal")
        self.btn_pause.configure(state="disabled")

    def _reset(self):
        self._pause()
        self.remaining = self.total_seconds
        self._update_display()

    def _tick(self):
        if not self.running:
            return
        if self.remaining <= 0:
            self._on_finish()
            return
        self.remaining -= 1
        self._update_display()
        self.timer_id = self.root.after(TICK_MS, self._tick)

    def _on_finish(self):
        self.running = False
        self.btn_start.configure(state="normal")
        self.btn_pause.configure(state="disabled")
        self._play_alert()
        # Auto switch mode
        if self.mode == "focus":
            self._switch_mode("rest")
        else:
            self._switch_mode("focus")

    def _update_display(self):
        m, s = divmod(max(self.remaining, 0), 60)
        self.time_label.configure(text=f"{m:02d}:{s:02d}")

    # ── Sound ───────────────────────────────────────────

    @staticmethod
    def _play_alert():
        def _beep():
            for _ in range(3):
                winsound.Beep(880, 300)
                winsound.Beep(0, 200)
        threading.Thread(target=_beep, daemon=True).start()

    # ── Drag ────────────────────────────────────────────

    def _drag_start(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _drag_move(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    # ── Minimize / Restore ──────────────────────────────

    def _minimize(self):
        self.minimized = True
        self._pause()
        for w in (self.mode_frame, self.time_label, self.ctrl_frame):
            w.pack_forget()
        self.title_bar.pack_forget()

        bg = COLORS[self.mode]["bg"]
        self.mini_label = tk.Label(
            self.frame, text="●", bg=bg, fg="white",
            font=("Arial", 18), cursor="hand2",
        )
        self.mini_label.pack(padx=10, pady=8)
        self.mini_label.bind("<Button-1>", self._restore)
        self.root.geometry("50x50")

    def _restore(self, event=None):
        self.minimized = False
        self.mini_label.pack_forget()
        self.mini_label.destroy()

        self.title_bar.pack(fill="x")
        self.mode_frame.pack(pady=(8, 2))
        self.time_label.pack(pady=(4, 8))
        self.ctrl_frame.pack(pady=(0, 12))
        self.root.geometry("")


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("260x210")
    app = PomodoroApp(root)
    root.mainloop()
