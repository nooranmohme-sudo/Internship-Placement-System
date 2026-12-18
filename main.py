import tkinter as tk

from pages.login import PlacementApp


def main():
    root = tk.Tk()
    PlacementApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
