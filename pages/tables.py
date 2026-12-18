"""Shared Tkinter widgets for the dashboards."""

import tkinter as tk
from tkinter import ttk


def make_dashboard_header(parent, title, email, logout):
    header = tk.Frame(parent, bg="white")
    header.pack(fill="x")
    ttk.Button(header, text="Sign Out", command=logout).pack(side="right")
    tk.Label(header, text=title, bg="white", fg="#18344b", font=("Arial", 20, "bold")).pack(side="left")
    tk.Label(parent, text=email, bg="white").pack(anchor="w")


def make_table(parent, title, columns):
    group = ttk.LabelFrame(parent, text=title, padding=6)
    group.pack(fill="both", expand=True, pady=(10, 0))

    # The code uses column keys and the user sees the matching labels.
    keys = []
    for key, label in columns:
        keys.append(key)
    table = ttk.Treeview(group, columns=keys, show="headings", selectmode="browse", height=4)
    for key, label in columns:
        table.heading(key, text=label, anchor="w")
        table.column(key, width=140, minwidth=70, anchor="w")

    scrollbar = ttk.Scrollbar(group, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)
    return table


def clear_table(table):
    # Remove the displayed rows without changing the database.
    table.delete(*table.get_children())


def selected_row(table):
    selection = table.selection()
    if not selection:
        return None
    return selection[0]
