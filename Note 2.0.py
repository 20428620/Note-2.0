#Note 2.0.py
import tkinter as tk
from todo_app import TodoApp
from utils import resource_path


if __name__ == "__main__":
    """程序启动入口
    """
    root = tk.Tk()
    app = TodoApp(root)
    try:
        root.iconbitmap(resource_path("icon.ico"))
    except Exception:
        pass
    root.mainloop()