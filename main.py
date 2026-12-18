import tkinter as tk

from acoustics.window import Analyzer


def main():
    root = tk.Tk()
    app = Analyzer(root)
    root.mainloop()


if __name__ == '__main__':
    main()
