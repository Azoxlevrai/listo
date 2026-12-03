import tkinter as tk
from tkinter import messagebox, simpledialog
import json
import os
import sys

DATA_FILE = os.path.join(os.path.expanduser("~"), "todo_lists.json")

# ── Palette ──────────────────────────────────────────────────────────────────
BG_SIDEBAR   = "#1E1E2E"   # deep navy
BG_MAIN      = "#13131F"   # near-black
BG_CARD      = "#25253A"   # card / input surface
ACCENT       = "#7C6AF7"   # violet
ACCENT_HOVER = "#9B8EFF"
TEXT_PRIMARY = "#E8E6FF"
TEXT_MUTED   = "#7B7A9E"
DANGER       = "#F76A6A"
DONE_COLOR   = "#3E8E6E"

if sys.platform.startswith("win"):
    FONT_FAMILY = "Segoe UI"
elif sys.platform == "darwin":
    FONT_FAMILY = "Helvetica Neue"
else:
    FONT_FAMILY = "DejaVu Sans"

FONT_TITLE   = (FONT_FAMILY, 11, "bold")
FONT_BODY    = (FONT_FAMILY, 10)
FONT_SMALL   = (FONT_FAMILY, 9)
FONT_HEADING = (FONT_FAMILY, 14, "bold")


# ── Helpers ───────────────────────────────────────────────────────────────────

def load_data(path=DATA_FILE):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        # Keep the corrupt file around instead of losing it silently.
        try:
            os.replace(path, path + ".corrupt")
        except OSError:
            pass
        return {}
    return data if isinstance(data, dict) else {}


def save_data(data, path=DATA_FILE):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


# ── Main App ──────────────────────────────────────────────────────────────────

class TodoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Listo")
        self.geometry("860x580")
        self.minsize(680, 420)
        self.configure(bg=BG_MAIN)
        self.resizable(True, True)

        self.data = load_data()           # { list_name: [{"text": ..., "done": bool}] }
        self.current_list = None
        self.sidebar_buttons = {}         # name → (frame, label widgets)

        # Mouse-wheel scrolling: Windows and macOS use <MouseWheel> with
        # different delta scales; Linux/X11 sends <Button-4>/<Button-5>.
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        if sys.platform.startswith("linux"):
            self.bind_all("<Button-4>", self._on_mousewheel_linux)
            self.bind_all("<Button-5>", self._on_mousewheel_linux)

        self._build_layout()

        # Select first list if any
        if self.data:
            first = next(iter(self.data))
            self._select_list(first)
        else:
            self._show_empty_state()

    # ── Layout skeleton ───────────────────────────────────────────────────────

    def _build_layout(self):
        # ---- Sidebar ----
        self.sidebar = tk.Frame(self, bg=BG_SIDEBAR, width=200)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        sidebar_header = tk.Frame(self.sidebar, bg=BG_SIDEBAR, pady=14)
        sidebar_header.pack(fill=tk.X, padx=14)

        tk.Label(
            sidebar_header, text="✦  Listo",
            bg=BG_SIDEBAR, fg=ACCENT,
            font=(FONT_FAMILY, 13, "bold")
        ).pack(side=tk.LEFT)

        # New list button
        add_btn = tk.Label(
            sidebar_header, text="+",
            bg=BG_SIDEBAR, fg=TEXT_PRIMARY,
            font=(FONT_FAMILY, 18, "bold"),
            cursor="hand2"
        )
        add_btn.pack(side=tk.RIGHT)
        add_btn.bind("<Button-1>", lambda e: self._new_list())
        add_btn.bind("<Enter>", lambda e: add_btn.configure(fg=ACCENT))
        add_btn.bind("<Leave>", lambda e: add_btn.configure(fg=TEXT_PRIMARY))

        tk.Frame(self.sidebar, bg=ACCENT, height=1).pack(fill=tk.X, padx=14)

        # Scrollable list area
        self.list_canvas = tk.Canvas(
            self.sidebar, bg=BG_SIDEBAR, bd=0,
            highlightthickness=0, yscrollcommand=lambda *a: None
        )
        self.list_canvas.pack(fill=tk.BOTH, expand=True, pady=6)

        self.lists_frame = tk.Frame(self.list_canvas, bg=BG_SIDEBAR)
        self.list_canvas.create_window((0, 0), window=self.lists_frame, anchor="nw", tags="inner")
        self.lists_frame.bind("<Configure>", self._on_lists_resize)
        self.list_canvas.bind("<Configure>", self._on_canvas_resize)

        # ---- Main area ----
        self.main = tk.Frame(self, bg=BG_MAIN)
        self.main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._rebuild_sidebar_items()

    def _on_lists_resize(self, event):
        self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))

    def _on_canvas_resize(self, event):
        self.list_canvas.itemconfig("inner", width=event.width)

    # ── Mouse-wheel scrolling ─────────────────────────────────────────────────

    def _canvas_under_pointer(self, event):
        widget = event.widget
        while widget is not None and not isinstance(widget, tk.Canvas):
            widget = getattr(widget, "master", None)
        return widget if isinstance(widget, tk.Canvas) else None

    def _on_mousewheel(self, event):
        canvas = self._canvas_under_pointer(event)
        if canvas is None:
            return
        try:
            if sys.platform == "darwin":
                # macOS reports raw pixel deltas; small values are normal.
                canvas.yview_scroll(-1 * event.delta, "units")
            else:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except tk.TclError:
            pass

    def _on_mousewheel_linux(self, event):
        canvas = self._canvas_under_pointer(event)
        if canvas is None:
            return
        try:
            canvas.yview_scroll(-1 if event.num == 4 else 1, "units")
        except tk.TclError:
            pass

    # ── Sidebar items ─────────────────────────────────────────────────────────

    def _rebuild_sidebar_items(self):
        for widget in self.lists_frame.winfo_children():
            widget.destroy()
        self.sidebar_buttons.clear()

        for name in self.data:
            self._add_sidebar_item(name)

    def _add_sidebar_item(self, name):
        row = tk.Frame(self.lists_frame, bg=BG_SIDEBAR, cursor="hand2")
        row.pack(fill=tk.X, padx=6, pady=2)

        bullet = tk.Label(row, text="●", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=FONT_SMALL)
        bullet.pack(side=tk.LEFT, padx=(8, 4))

        lbl = tk.Label(
            row, text=name, bg=BG_SIDEBAR, fg=TEXT_PRIMARY,
            font=FONT_BODY, anchor="w"
        )
        lbl.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=6)

        del_btn = tk.Label(row, text="✕", bg=BG_SIDEBAR, fg=BG_SIDEBAR, font=FONT_SMALL, cursor="hand2")
        del_btn.pack(side=tk.RIGHT, padx=6)

        self.sidebar_buttons[name] = (row, lbl, bullet, del_btn)

        # Events
        for widget in (row, lbl, bullet):
            widget.bind("<Button-1>", lambda e, n=name: self._select_list(n))
            widget.bind("<Enter>", lambda e, r=row, d=del_btn: self._hover_row(r, d, True))
            widget.bind("<Leave>", lambda e, r=row, d=del_btn: self._hover_row(r, d, False))

        del_btn.bind("<Button-1>", lambda e, n=name: self._delete_list(n))
        del_btn.bind("<Enter>", lambda e, d=del_btn: d.configure(fg=DANGER))
        del_btn.bind("<Leave>", lambda e, d=del_btn: d.configure(fg=TEXT_MUTED if d.cget("fg") != BG_SIDEBAR else BG_SIDEBAR))
        row.bind("<Enter>", lambda e, r=row, d=del_btn: self._hover_row(r, d, True))
        row.bind("<Leave>", lambda e, r=row, d=del_btn: self._hover_row(r, d, False))

    def _hover_row(self, row, del_btn, entering):
        if entering:
            row.configure(bg="#2D2D45")
            for child in row.winfo_children():
                child.configure(bg="#2D2D45")
            del_btn.configure(fg=TEXT_MUTED)
        else:
            is_selected = (self.current_list is not None and
                           row == self.sidebar_buttons.get(self.current_list, (None,))[0])
            bg = ACCENT if is_selected else BG_SIDEBAR
            row.configure(bg=bg)
            for child in row.winfo_children():
                child.configure(bg=bg)
            del_btn.configure(fg=BG_SIDEBAR)

    def _highlight_selected(self, name):
        for n, (row, lbl, bullet, del_btn) in self.sidebar_buttons.items():
            if n == name:
                row.configure(bg=ACCENT)
                for child in row.winfo_children():
                    child.configure(bg=ACCENT)
                lbl.configure(fg="#FFFFFF")
                bullet.configure(fg="#FFFFFF")
            else:
                row.configure(bg=BG_SIDEBAR)
                for child in row.winfo_children():
                    child.configure(bg=BG_SIDEBAR)
                lbl.configure(fg=TEXT_PRIMARY)
                bullet.configure(fg=TEXT_MUTED)

    # ── List management ───────────────────────────────────────────────────────

    def _new_list(self):
        name = simpledialog.askstring(
            "New list", "List name:", parent=self
        )
        if not name:
            return
        name = name.strip()
        if not name:
            return
        if name in self.data:
            messagebox.showwarning("Duplicate", f'A list named "{name}" already exists.')
            return
        self.data[name] = []
        save_data(self.data)
        self._add_sidebar_item(name)
        self._select_list(name)

    def _delete_list(self, name):
        if not messagebox.askyesno("Delete list", f'Delete "{name}" and all its tasks?', parent=self):
            return
        del self.data[name]
        save_data(self.data)
        self._rebuild_sidebar_items()
        if self.data:
            self._select_list(next(iter(self.data)))
        else:
            self.current_list = None
            self._show_empty_state()

    def _select_list(self, name):
        self.current_list = name
        self._highlight_selected(name)
        self._render_main()

    # ── Main panel ───────────────────────────────────────────────────────────

    def _clear_main(self):
        for widget in self.main.winfo_children():
            widget.destroy()

    def _show_empty_state(self):
        self._clear_main()
        outer = tk.Frame(self.main, bg=BG_MAIN)
        outer.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(outer, text="✦", bg=BG_MAIN, fg=ACCENT, font=(FONT_FAMILY, 36)).pack()
        tk.Label(outer, text="No lists yet", bg=BG_MAIN, fg=TEXT_PRIMARY, font=FONT_HEADING).pack(pady=(6, 4))
        tk.Label(outer, text='Press  +  in the sidebar to create your first list.',
                 bg=BG_MAIN, fg=TEXT_MUTED, font=FONT_BODY).pack()

    def _render_main(self):
        self._clear_main()
        name = self.current_list
        tasks = self.data.get(name, [])

        # Header
        header = tk.Frame(self.main, bg=BG_MAIN, pady=18)
        header.pack(fill=tk.X, padx=28)

        tk.Label(header, text=name, bg=BG_MAIN, fg=TEXT_PRIMARY, font=FONT_HEADING).pack(side=tk.LEFT)

        count_text = f"{sum(1 for t in tasks if t['done'])}/{len(tasks)} done"
        tk.Label(header, text=count_text, bg=BG_MAIN, fg=TEXT_MUTED, font=FONT_SMALL).pack(side=tk.LEFT, padx=12, pady=4)

        # Clear done button
        if any(t["done"] for t in tasks):
            cb = tk.Label(header, text="Clear done", bg=BG_MAIN, fg=ACCENT, font=FONT_SMALL, cursor="hand2")
            cb.pack(side=tk.RIGHT)
            cb.bind("<Button-1>", lambda e: self._clear_done())
            cb.bind("<Enter>", lambda e: cb.configure(fg=ACCENT_HOVER))
            cb.bind("<Leave>", lambda e: cb.configure(fg=ACCENT))

        tk.Frame(self.main, bg=BG_CARD, height=1).pack(fill=tk.X, padx=28)

        # Scrollable task list
        wrapper = tk.Frame(self.main, bg=BG_MAIN)
        wrapper.pack(fill=tk.BOTH, expand=True, padx=28, pady=(10, 0))

        canvas = tk.Canvas(wrapper, bg=BG_MAIN, bd=0, highlightthickness=0)
        scrollbar = tk.Scrollbar(wrapper, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tasks_frame = tk.Frame(canvas, bg=BG_MAIN)
        canvas.create_window((0, 0), window=tasks_frame, anchor="nw", tags="tasks")
        tasks_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig("tasks", width=e.width))

        if not tasks:
            tk.Label(tasks_frame, text="No tasks yet — add one below.",
                     bg=BG_MAIN, fg=TEXT_MUTED, font=FONT_BODY).pack(pady=30)
        else:
            for i, task in enumerate(tasks):
                self._render_task_row(tasks_frame, i, task)

        # Input bar at bottom
        input_bar = tk.Frame(self.main, bg=BG_CARD, pady=12)
        input_bar.pack(fill=tk.X, padx=28, pady=14)

        entry = tk.Entry(
            input_bar, bg=BG_CARD, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY,
            font=FONT_BODY, relief=tk.FLAT, bd=0
        )
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(14, 8))
        entry.insert(0, "")
        entry.bind("<Return>", lambda e: self._add_task(entry))

        add_btn = tk.Label(
            input_bar, text="Add  ↵", bg=ACCENT, fg="#FFFFFF",
            font=FONT_SMALL, padx=12, pady=4, cursor="hand2"
        )
        add_btn.pack(side=tk.RIGHT, padx=(0, 8))
        add_btn.bind("<Button-1>", lambda e: self._add_task(entry))
        add_btn.bind("<Enter>", lambda e: add_btn.configure(bg=ACCENT_HOVER))
        add_btn.bind("<Leave>", lambda e: add_btn.configure(bg=ACCENT))

        entry.focus_set()

    def _render_task_row(self, parent, index, task):
        row = tk.Frame(parent, bg=BG_MAIN, pady=3)
        row.pack(fill=tk.X, pady=2)

        done = task["done"]

        # Checkbox
        check_symbol = "☑" if done else "☐"
        check_lbl = tk.Label(
            row, text=check_symbol,
            bg=BG_MAIN, fg=ACCENT if done else TEXT_MUTED,
            font=(FONT_FAMILY, 13), cursor="hand2"
        )
        check_lbl.pack(side=tk.LEFT, padx=(4, 8))

        # Task text (editable on double-click)
        fg = TEXT_MUTED if done else TEXT_PRIMARY
        text_lbl = tk.Label(
            row, text=task["text"], bg=BG_MAIN, fg=fg,
            font=FONT_BODY, anchor="w", cursor="hand2"
        )
        if done:
            text_lbl.configure(font=(FONT_FAMILY, 10, "overstrike"))
        text_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Delete button
        del_lbl = tk.Label(row, text="✕", bg=BG_MAIN, fg=BG_MAIN, font=FONT_SMALL, cursor="hand2")
        del_lbl.pack(side=tk.RIGHT, padx=6)

        # Hover
        def on_enter(e):
            row.configure(bg=BG_CARD)
            for w in row.winfo_children():
                w.configure(bg=BG_CARD)
            del_lbl.configure(fg=DANGER)

        def on_leave(e):
            row.configure(bg=BG_MAIN)
            for w in row.winfo_children():
                w.configure(bg=BG_MAIN)
            del_lbl.configure(fg=BG_MAIN)

        for w in (row, check_lbl, text_lbl, del_lbl):
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

        # Toggle done
        def toggle(e, i=index):
            self.data[self.current_list][i]["done"] = not self.data[self.current_list][i]["done"]
            save_data(self.data)
            self._render_main()

        check_lbl.bind("<Button-1>", toggle)
        text_lbl.bind("<Button-1>", toggle)

        # Delete
        del_lbl.bind("<Button-1>", lambda e, i=index: self._delete_task(i))

        # Double-click to rename
        text_lbl.bind("<Double-Button-1>", lambda e, i=index: self._rename_task(i))

    # ── Task management ───────────────────────────────────────────────────────

    def _add_task(self, entry):
        text = entry.get().strip()
        if not text:
            return
        self.data[self.current_list].append({"text": text, "done": False})
        save_data(self.data)
        entry.delete(0, tk.END)
        self._render_main()

    def _delete_task(self, index):
        del self.data[self.current_list][index]
        save_data(self.data)
        self._render_main()

    def _rename_task(self, index):
        old = self.data[self.current_list][index]["text"]
        new = simpledialog.askstring("Edit task", "Task text:", initialvalue=old, parent=self)
        if new and new.strip():
            self.data[self.current_list][index]["text"] = new.strip()
            save_data(self.data)
            self._render_main()

    def _clear_done(self):
        self.data[self.current_list] = [t for t in self.data[self.current_list] if not t["done"]]
        save_data(self.data)
        self._render_main()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = TodoApp()
    app.mainloop()