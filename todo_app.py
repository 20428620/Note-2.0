# todo_app.py
import tkinter as tk
from datetime import datetime
import threading
import time
# 从本地模块导入
from view import TodoView
from reminder_window import ReminderWindow
from task_manager import TaskManager
from tray_manager import TrayManager


class TodoApp:
    """主应用程序控制器（Controller），负责协调任务管理器（Model）与用户界面（View）。

    该类处理用户交互事件、任务生命周期管理、提醒线程调度、系统托盘集成以及应用程序退出逻辑。
    它不直接操作 UI 元素，而是通过调用 `TodoView` 实例完成所有界面更新。

    Attributes:
        root (tk.Tk): Tkinter 主窗口实例。
        is_app_running (bool): 标志位，指示应用是否仍在运行（用于控制提醒线程）。
        task_manager (TaskManager): 任务数据管理器，负责任务的增删改查与持久化。
        _tray_manager (Optional[TrayManager]): 系统托盘管理器实例，仅在最小化到托盘时创建。
        view (TodoView): 用户界面视图实例。
    """

    def __init__(self, root: tk.Tk):
        """初始化 TodoApp 控制器。

        Args:
            root (tk.Tk): Tkinter 主窗口对象。
        """
        self.root = root
        self.is_app_running = True
        self.task_manager = TaskManager()
        self._tray_manager = None

        self.view = TodoView(root)
        self._setup_callbacks()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # 加载已保存的任务并刷新界面
        self.task_manager.load_from_file()
        self._refresh_view()

        # 为所有未来未提醒的任务启动后台提醒线程
        future_tasks = self.task_manager.get_future_unreminded_tasks()
        for task in future_tasks:
            self._start_reminder_thread(task['id'], task['remind_time'], task['name'])

    def _setup_callbacks(self):
        """为视图组件绑定事件回调函数。

        将控制器的方法注册为视图中按钮、菜单项和快捷键的回调。
        """
        self.view.set_callbacks(
            on_add_plain=self.add_plain_task,
            on_add_remind=self.show_remind_task_dialog,
            on_delete=self.delete_selected_task,
            on_task_double_click=self.toggle_selected_task,
            on_close=self.on_close,
            on_about=self.view.show_about_info
        )

    def _refresh_view(self):
        """刷新任务列表视图。

        从任务管理器获取所有任务，并更新视图中的列表框显示。
        """
        tasks = self.task_manager.get_all_tasks()
        self.view.refresh_task_list(tasks)

    def toggle_selected_task(self):
        """切换选中任务的完成状态。

        获取当前选中的任务 ID，调用任务管理器切换其完成状态，
        然后刷新视图并保存数据。
        """
        task_id = self.view.get_selected_task_id()
        if task_id is None:
            return
        self.task_manager.toggle_completed(task_id)
        self._refresh_view()
        self.task_manager.save_to_file()

    def add_plain_task(self):
        """添加无提醒的普通备忘事项。

        弹出输入对话框，获取用户输入的事项名称，
        若名称非空，则创建新任务并保存。
        """
        name = self.view.ask_custom_string("备忘事项", "请输入备忘事项：")
        if name:
            self.task_manager.add_task(name)
            self._refresh_view()
            self.task_manager.save_to_file()

    def show_remind_task_dialog(self):
        """显示添加提醒事项的对话框。

        调用视图弹出带日历和时间输入的对话框，
        用户提交后创建带提醒时间的任务，并启动提醒线程。
        """
        def on_submit(name: str, remind_time: datetime):
            """处理提醒事项提交。

            Args:
                name (str): 任务名称。
                remind_time (datetime): 提醒时间。
            """
            new_task = self.task_manager.add_task(name, remind_time)
            self._refresh_view()
            self.task_manager.save_to_file()
            self._start_reminder_thread(new_task['id'], remind_time, name)

        self.view.show_remind_task_dialog(on_submit)

    def delete_selected_task(self):
        """删除当前选中的任务。

        若无选中项，提示用户；否则从任务管理器中删除该任务，
        刷新视图并保存。
        """
        task_id = self.view.get_selected_task_id()
        if task_id is None:
            self.view.show_info("提示", "请先选择要删除的事项。")
            return
        self.task_manager.delete_task(task_id)
        self._refresh_view()
        self.task_manager.save_to_file()

    def _start_reminder_thread(self, task_id: str, remind_time: datetime, task_name: str):
        """为指定任务启动后台提醒线程。

        Args:
            task_id (str): 任务唯一标识符。
            remind_time (datetime): 目标提醒时间。
            task_name (str): 任务名称（用于提醒窗口显示）。
        """
        thread = threading.Thread(
            target=self._wait_and_remind,
            args=(task_id, remind_time, task_name),
            daemon=True
        )
        thread.start()

    def _wait_and_remind(self, task_id: str, remind_time: datetime, task_name: str):
        """后台线程函数：等待至提醒时间并触发提醒。

        持续检查当前时间是否到达提醒时间。若到达，则通过主线程调度
        创建提醒窗口；若任务被删除或标记为已提醒，则提前退出。

        Args:
            task_id (str): 任务唯一标识符。
            remind_time (datetime): 目标提醒时间。
            task_name (str): 任务名称。
        """
        while self.is_app_running:
            task = self.task_manager.get_task_by_id(task_id)
            if task is None or task.get('reminded', False):
                return
            if datetime.now() >= remind_time:
                # 调度到主线程创建 UI，确保线程安全
                self.root.after(0, lambda: self._show_reminder(task_id, task_name, remind_time))
                break
            time.sleep(1)

    def _show_reminder(self, task_id: str, task_name: str, remind_time: datetime):
        """在主线程中创建并显示提醒窗口。

        Args:
            task_id (str): 任务唯一标识符。
            task_name (str): 任务名称。
            remind_time (datetime): 原始提醒时间。
        """
        ReminderWindow(self.root, task_id, task_name, remind_time, self)

    def update_reminder_task(self, task_id: str, new_time: datetime):
        """更新任务的提醒时间并重启提醒线程。

        Args:
            task_id (str): 任务唯一标识符。
            new_time (datetime): 新的提醒时间。
        """
        task_name = self.task_manager.update_remind_time(task_id, new_time)
        self._refresh_view()
        self.task_manager.save_to_file()
        if new_time > datetime.now() and task_name:
            self._start_reminder_thread(task_id, new_time, task_name)

    def mark_task_completed(self, task_id: str):
        """将指定任务标记为已完成。

        Args:
            task_id (str): 任务唯一标识符。
        """
        self.task_manager.mark_completed(task_id)
        self._refresh_view()
        self.task_manager.save_to_file()

    def on_close(self):
        """处理主窗口关闭事件。

        弹出确认对话框：若用户确认退出，则完全关闭应用；
        若取消，则最小化到系统托盘。
        """
        if self.view.confirm_exit():
            self.exit_app()
        else:
            self.root.withdraw()
            self._tray_manager = TrayManager(
                on_restore_callback=self.restore_window,
                on_exit_callback=self.exit_app_safe
            )
            self._tray_manager.start()

    def exit_app(self):
        """立即退出应用程序。

        停止所有后台活动，保存数据，并销毁主窗口。
        """
        self.is_app_running = False
        self.task_manager.save_to_file()
        if self._tray_manager:
            self._tray_manager.stop()
        try:
            self.root.quit()
            self.root.destroy()
        except tk.TclError:
            pass

    def exit_app_safe(self):
        """安全退出应用程序（由托盘调用）。

        停止后台活动并保存数据，然后通过主线程调度实际退出操作。
        """
        self.is_app_running = False
        self.task_manager.save_to_file()
        if self._tray_manager:
            self._tray_manager.stop()
        self.root.after(0, self._do_actual_exit)

    def _do_actual_exit(self):
        """在主线程中执行实际的窗口销毁操作。

        用于确保在 Tkinter 主循环中安全退出。
        """
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass

    def restore_window(self):
        """从系统托盘恢复主窗口。

        显示主窗口，置于顶层并获取焦点，同时停止托盘图标。
        """
        if self.root.state() == 'withdrawn':
            self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        if self._tray_manager:
            self._tray_manager.stop()
            self._tray_manager = None