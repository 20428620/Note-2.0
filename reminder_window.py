# reminder_window.py
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta
import winsound
# 从本地模块导入工具函数
from utils import resource_path


class ReminderWindow:
    """全屏弹窗提醒窗口类。

    当闹钟事项到达设定时间时，弹出一个全屏、置顶、强制聚焦的提醒窗口。
    支持关闭提醒（标记为完成）或延后提醒（5分钟至次日）。
    窗口文字会闪烁，并播放系统提示音。

    Attributes:
        root (tk.Toplevel): 弹窗的 Tkinter 顶级窗口对象。
        task_id (str): 被提醒任务的唯一 ID。
        task_name (str): 任务名称（显示在窗口中央）。
        remind_time (datetime): 原始设定的提醒时间。
        todo_app (TodoApp): 主应用控制器实例，用于回调更新任务状态。
        blink_on (bool): 控制文字是否继续闪烁。
        blink_id (str or None): Tkinter 的 after 调度 ID，用于取消闪烁动画。
    """

    def __init__(self, master, task_id: str, task_name: str, remind_time: datetime, todo_app):
        """初始化全屏提醒窗口。

        创建一个无边框、置顶、全屏的模态窗口，显示任务名称并提供操作按钮。

        Args:
            master (tk.Tk or tk.Toplevel): 父窗口，通常为主应用窗口。
            task_id (str): 任务的唯一标识符。
            task_name (str): 要提醒的任务名称。
            remind_time (datetime): 原始设定的提醒时间（用于参考，实际使用当前时间延后）。
            todo_app (TodoApp): 主应用控制器实例，用于调用任务更新方法。
        """
        self.root = tk.Toplevel(master)
        self.root.title(" ⏰ 提醒!!!")

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        # 设置全屏、无边框、置顶
        self.root.attributes("-fullscreen", True)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.focus_force()

        # 尝试设置窗口图标
        try:
            self.root.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass

        self.task_id = task_id
        self.task_name = task_name
        self.remind_time = remind_time
        self.todo_app = todo_app

        # 主内容框架（黑色背景）
        main_frame = tk.Frame(self.root, bg="black")
        main_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=30)

        # 任务名称标签（大字体、可换行）
        self.label = tk.Label(
            main_frame,
            text=task_name,
            font=("微软雅黑", 42),
            fg="white",
            bg="black",
            wraplength=int(screen_width * 0.75)
        )
        self.label.grid(row=0, column=0, columnspan=3, sticky="nsew", pady=(0, 10))

        # 关闭提醒按钮
        stop_button = tk.Button(
            main_frame,
            text=" 关闭提醒！",
            command=lambda: self.stop(mark_completed=True),
            font=("微软雅黑", 10)
        )
        stop_button.grid(row=1, column=0, columnspan=3, pady=10)
        stop_button.focus_set()

        # 延后提醒按钮区域
        delay_frame = tk.Frame(main_frame, bg="black")
        delay_frame.grid(row=2, column=0, columnspan=3)

        delays = [
            (5, "5分钟后"),
            (10, "10分钟后"),
            (30, "30分钟后"),
            (60, "1小时后"),
            (120, "2小时后"),
            (24 * 60, "明天")
        ]
        for i, (mins, label) in enumerate(delays):
            row, col = divmod(i, 3)
            btn = tk.Button(
                delay_frame,
                text=label,
                command=lambda m=mins: self.postpone(m),
                font=("微软雅黑", 9),
                width=10
            )
            btn.grid(row=row, column=col, padx=5, pady=5)

        # 配置网格权重以居中内容
        main_frame.grid_rowconfigure(0, weight=1)
        for i in range(3):
            main_frame.grid_columnconfigure(i, weight=1)

        # 启动闪烁动画
        self.blink_on = True
        self.blink_id = None
        self.blink()

        # 播放系统提示音
        try:
            winsound.Beep(1000, 800)
        except Exception:
            pass

        # 绑定窗口关闭事件和 Escape 键
        self.root.protocol("WM_DELETE_WINDOW", self.stop)
        self.root.bind("<Escape>", lambda e: self.stop(mark_completed=True))
        self.root.grab_set()  # 模态锁定

    def blink(self):
        """启动文字闪烁动画。

        每 500 毫秒切换一次文字颜色（白 ↔ 红），营造闪烁效果。
        仅在 `blink_on` 为 True 时执行颜色切换。
        """
        if self.blink_on:
            current = self.label.cget("fg")
            self.label.config(fg="red" if current == "white" else "white")
        self.blink_id = self.root.after(500, self.blink)

    def postpone(self, minutes: int):
        """延后提醒指定分钟数。

        计算新的提醒时间（当前时间 + minutes），调用主应用更新任务，
        关闭当前窗口，并弹出确认提示。

        Args:
            minutes (int): 延后分钟数（如 5、60、1440 等）。
        """
        new_time = datetime.now() + timedelta(minutes=minutes)
        self.todo_app.update_reminder_task(self.task_id, new_time)
        self.stop(mark_completed=False)
        messagebox.showinfo("提醒已延后", f"已将提醒延后{minutes}分钟")

    def stop(self, mark_completed: bool = True):
        """关闭提醒窗口并清理资源。

        停止闪烁动画，根据参数决定是否将任务标记为已完成，
        然后销毁窗口。

        Args:
            mark_completed (bool, optional): 是否将任务标记为已完成。默认为 True。
        """
        if self.blink_id:
            self.root.after_cancel(self.blink_id)
        self.blink_on = False
        if mark_completed:
            self.todo_app.mark_task_completed(self.task_id)
        self.root.destroy()