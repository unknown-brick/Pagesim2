"""PageSim - Page Replacement Simulator (FIFO, LRU, Optimal).  Run:  python main.py"""
import tkinter as tk

from ui.app import App


def main() -> None:
    try:                                   # crisp text on Windows high-DPI screens
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
