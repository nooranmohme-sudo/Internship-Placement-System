from tkinter import ttk


def make_table(parent, title, columns):
    group = ttk.LabelFrame(parent, text=title, padding=6)
    group.pack(fill="both", expand=True, pady=(10, 0))
    table = ttk.Treeview(
        group, columns=[key for key, label in columns], show="headings",
        selectmode="browse", height=4
    )
    for key, label in columns:
        table.heading(key, text=label, anchor="e")
        table.column(key, width=140, minwidth=70, anchor="e")
    scrollbar = ttk.Scrollbar(group, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)
    return table
