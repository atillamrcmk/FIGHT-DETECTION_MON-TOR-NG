from __future__ import annotations

import tkinter as tk
from tkinter import ttk

BG = "#101318"
PANEL = "#171C24"
PANEL_2 = "#20262E"
TEXT = "#E5E7EB"
MUTED = "#94A3B8"
ACCENT = "#60A5FA"
WARN = "#F59E0B"
CRITICAL = "#EF4444"
BORDER = "#2C3440"


def apply_theme(root: tk.Misc) -> ttk.Style:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    root.configure(bg=BG)
    style.configure(".", background=BG, foreground=TEXT, bordercolor=BORDER, troughcolor=PANEL_2)
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
    style.configure("Muted.TLabel", background=BG, foreground=MUTED)
    style.configure("PanelMuted.TLabel", background=PANEL, foreground=MUTED)
    style.configure("TButton", background=PANEL_2, foreground=TEXT, borderwidth=0, padding=(8, 4))
    style.map("TButton", background=[("active", "#2A3340")])
    style.configure("Accent.TButton", background="#1D4E89", foreground=TEXT, padding=(8, 4))
    style.map("Accent.TButton", background=[("active", "#2563EB")])
    style.configure("Warn.TButton", background="#7C4A03", foreground=TEXT, padding=(8, 4))
    style.configure("TCheckbutton", background=PANEL, foreground=TEXT)
    style.configure("TEntry", fieldbackground=PANEL_2, foreground=TEXT, insertcolor=TEXT)
    style.configure("TCombobox", fieldbackground=PANEL_2, foreground=TEXT, background=PANEL_2)
    style.configure("TLabelframe", background=PANEL, foreground=MUTED)
    style.configure("TLabelframe.Label", background=PANEL, foreground=MUTED)
    return style
