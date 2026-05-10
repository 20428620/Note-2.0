# view.py
import tkinter as tk
from tkinter import messagebox, Toplevel
from tkcalendar import Calendar
from datetime import datetime
from utils import resource_path


class TodoView:
    """用户界面视图类（View），负责构建和管理所有 UI 元素。

    该类封装了主窗口布局、任务列表显示、按钮、菜单、对话框等界面组件，
    并提供接口供控制器（Controller）绑定事件回调和更新界面状态。
    所有用户交互（如点击、输入）均通过回调函数通知控制器处理。

    Attributes:
        root (tk.Tk): Tkinter 主窗口实例。
        tasks_listbox (tk.Listbox): 显示任务列表的列表框。
        task_ids_in_order (List[str]): 与列表框顺序一致的任务 ID 列表，用于映射选中项。
        WEEKDAY_MAP (Dict[str, str]): 英文缩写到中文星期的映射字典。
    """

    WEEKDAY_MAP = {
        "Mon": "星期一", "Tue": "星期二", "Wed": "星期三",
        "Thu": "星期四", "Fri": "星期五", "Sat": "星期六", "Sun": "星期日"
    }

    def __init__(self, root: tk.Tk):
        """初始化 TodoView 实例。

        Args:
            root (tk.Tk): Tkinter 主窗口对象。
        """
        self.root = root
        self.root.title("Note")
        self._setup_window()
        self._create_widgets()
        self._bind_events()

    def _setup_window(self):
        """设置主窗口初始位置和大小。

        将窗口居中显示在屏幕中央，尺寸固定为 500x370 像素。
        """
        window_width, window_height = 500, 300
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")

    def _create_widgets(self):
        """创建并布局所有 UI 组件。

        包括标题标签、任务列表框（带滚动条）、操作按钮组和菜单栏。
        """
        tk.Label(self.root, text="📝 备 忘 事 项 列 表", font=("微软雅黑", 12)).pack(pady=5)

        outer_frame = tk.Frame(self.root)
        outer_frame.pack(padx=10, pady=0, fill=tk.BOTH, expand=True)

        list_frame = tk.Frame(outer_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        v_scroll = tk.Scrollbar(list_frame, orient=tk.VERTICAL)
        h_scroll = tk.Scrollbar(list_frame, orient=tk.HORIZONTAL)

        self.tasks_listbox = tk.Listbox(
            list_frame, width=120, height=5, font=("微软雅黑", 10),
            bg="lightyellow", yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set
        )
        v_scroll.config(command=self.tasks_listbox.yview)
        h_scroll.config(command=self.tasks_listbox.xview)

        self.tasks_listbox.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)

        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)

        self.add_plain_btn = tk.Button(
            btn_frame, text="➕ 添加备忘事项 (N)", underline=8, font=("微软雅黑", 10)
        )
        self.add_plain_btn.grid(row=0, column=0, padx=5)

        self.add_remind_btn = tk.Button(
            btn_frame, text="📅 添加提醒事项 (R)", underline=8, font=("微软雅黑", 10)
        )
        self.add_remind_btn.grid(row=0, column=1, padx=5)

        self.delete_btn = tk.Button(
            btn_frame, text="🗑 删除选中事项 (D)", underline=8, font=("微软雅黑", 10)
        )
        self.delete_btn.grid(row=0, column=2, padx=5)

        self.task_ids_in_order = []

        self._create_menu()

    def _create_menu(self):
        """创建初始菜单栏（无回调绑定）。

        仅用于占位，实际回调通过 `set_callbacks` 方法动态绑定。
        """
        menubar = tk.Menu(self.root)
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="➕ 添加备忘事项", accelerator="Ctrl+N")
        edit_menu.add_command(label="📅 添加提醒事项", accelerator="Ctrl+R")
        edit_menu.add_command(label="🗑 删除选中事项", accelerator="Ctrl+D / Delete")
        edit_menu.add_separator()
        edit_menu.add_command(label="❌ 退出程序", accelerator="Ctrl+Q")
        about_menu = tk.Menu(menubar, tearoff=0)
        about_menu.add_command(label="ℹ️ 关于程序", accelerator="F1")
        menubar.add_cascade(label="编辑", menu=edit_menu)
        menubar.add_cascade(label="关于", menu=about_menu)
        self.root.config(menu=menubar)

    def _bind_events(self):
        """绑定任务列表的双击事件。

        将回车键和鼠标双击事件映射到 `_on_task_double_click`。
        """
        self.tasks_listbox.bind("<Return>", lambda e: self._on_task_double_click())
        self.tasks_listbox.bind("<Double-1>", lambda e: self._on_task_double_click())

    def _on_task_double_click(self):
        """触发任务双击事件回调。

        若已设置 `on_task_double_click` 回调，则调用它。
        """
        if hasattr(self, 'on_task_double_click') and self.on_task_double_click:
            self.on_task_double_click()

    def set_callbacks(self, *,
                      on_add_plain,
                      on_add_remind,
                      on_delete,
                      on_task_double_click,
                      on_close,
                      on_about):
        """为所有 UI 交互元素绑定事件回调函数。

        将控制器提供的回调函数绑定到按钮、菜单项和全局快捷键。

        Args:
            on_add_plain (Callable[[], None]): 添加普通任务回调。
            on_add_remind (Callable[[], None]): 添加提醒任务回调。
            on_delete (Callable[[], None]): 删除选中任务回调。
            on_task_double_click (Callable[[], None]): 任务双击回调。
            on_close (Callable[[], None]): 关闭程序回调。
            on_about (Callable[[], None]): 显示关于信息回调。
        """
        self.add_plain_btn.config(command=on_add_plain)
        self.add_remind_btn.config(command=on_add_remind)
        self.delete_btn.config(command=on_delete)
        self.on_task_double_click = on_task_double_click

        # 重建菜单并绑定回调
        self.root.config(menu=None)
        menubar = tk.Menu(self.root)
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="➕ 添加备忘事项", command=on_add_plain, accelerator="Ctrl+N")
        edit_menu.add_command(label="📅 添加提醒事项", command=on_add_remind, accelerator="Ctrl+R")
        edit_menu.add_command(label="🗑 删除选中事项", command=on_delete, accelerator="Ctrl+D / Delete")
        edit_menu.add_separator()
        edit_menu.add_command(label="❌ 退出程序", command=on_close, accelerator="Ctrl+Q")
        about_menu = tk.Menu(menubar, tearoff=0)
        about_menu.add_command(label="ℹ️ 关于程序", command=on_about, accelerator="F1")
        menubar.add_cascade(label="编辑", menu=edit_menu)
        menubar.add_cascade(label="关于", menu=about_menu)
        self.root.config(menu=menubar)

        # 绑定全局快捷键
        self.root.bind_all('<Control-n>', lambda e: on_add_plain())
        self.root.bind_all('<Control-r>', lambda e: on_add_remind())
        self.root.bind_all('<Control-d>', lambda e: on_delete())
        self.root.bind_all('<Delete>', lambda e: on_delete())
        self.root.bind_all('<Control-q>', lambda e: on_close())
        self.root.bind_all('<F1>', lambda e: on_about())

    def refresh_task_list(self, tasks):
        """刷新任务列表显示。

        根据传入的任务列表更新列表框内容，普通任务在前，提醒任务按时间升序排列。

        Args:
            tasks (List[Dict]): 任务字典列表，每个任务包含 'id', 'name', 'remind_time', 'completed' 等字段。
        """
        self.tasks_listbox.delete(0, tk.END)
        self.task_ids_in_order = []

        plain_tasks = [t for t in tasks if t['remind_time'] is None]
        reminder_tasks = [t for t in tasks if t['remind_time'] is not None]
        reminder_tasks.sort(key=lambda x: x['remind_time'])

        for task in plain_tasks + reminder_tasks:
            self.tasks_listbox.insert(tk.END, self._format_task_display(task))
            self.task_ids_in_order.append(task['id'])

    def _format_task_display(self, task):
        """格式化单个任务的显示文本。

        根据任务是否完成、是否有提醒时间生成带格式的字符串。

        Args:
            task (Dict): 任务字典。

        Returns:
            str: 格式化后的显示字符串。
        """
        name = task['name']
        if task['completed']:
            name += " ✔"
        if task['remind_time'] is None:
            return "  " + name
        else:
            rt = task['remind_time']
            weekday = self.WEEKDAY_MAP.get(rt.strftime("%a"), "?")
            time_str = f"{rt.strftime('%Y-%m-%d')} {weekday} {rt.strftime('%H:%M')}"
            if rt < datetime.now():
                time_str += "（已过期）"
            return "  " + f"{name} - 提醒时间: {time_str}"

    def get_selected_task_id(self):
        """获取当前选中任务的 ID。

        Returns:
            Optional[str]: 选中任务的 ID；若无选中项，返回 None。
        """
        selected = self.tasks_listbox.curselection()
        if not selected:
            return None
        return self.task_ids_in_order[selected[0]]

    def ask_custom_string(self, title: str, prompt: str):
        """弹出字符串输入对话框。

        创建一个模态对话框，供用户输入文本。

        Args:
            title (str): 对话框标题。
            prompt (str): 提示文本。

        Returns:
            Optional[str]: 用户输入的非空字符串（已清理 "✔" 字符）；若取消或为空，返回 None。
        """
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("380x120")
        dialog.resizable(False, False)
        dialog.grab_set()
        try:
            dialog.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass
        tk.Label(dialog, text=prompt, font=("微软雅黑", 10)).pack(pady=5)
        entry_var = tk.StringVar()
        entry = tk.Entry(dialog, textvariable=entry_var, font=("微软雅黑", 10), width=40)
        entry.pack(pady=5)
        entry.focus_set()

        result = [None]  # mutable container

        def on_submit():
            text = entry_var.get() or ""
            clean_text = text.replace("✔", "").strip()
            result[0] = clean_text if clean_text else None
            dialog.destroy()

        def on_cancel():
            result[0] = None
            dialog.destroy()

        btn = tk.Button(dialog, text=" 确 定 ", command=on_submit, font=("微软雅黑", 10))
        btn.pack(pady=5)
        dialog.bind('<Return>', lambda e: on_submit())
        dialog.bind('<Escape>', lambda e: on_cancel())
        self.root.wait_window(dialog)
        return result[0]

    def show_remind_task_dialog(self, on_submit):
        """显示添加提醒事项的对话框。

        包含日历选择器、小时/分钟输入框和事项名称输入框。

        Args:
            on_submit (Callable[[str, datetime], None]): 用户提交时的回调函数，
                接收 (任务名称, 提醒时间) 两个参数。
        """
        dialog = Toplevel(self.root)
        dialog.title("设置提醒时间")
        dialog.geometry("300x350")
        dialog.grab_set()
        try:
            dialog.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass

        now = datetime.now()
        cal = Calendar(dialog, selectmode='day', year=now.year, month=now.month, day=now.day,
                       date_pattern='yyyy-mm-dd', locale='zh_CN')
        cal.pack(pady=10)

        time_frame = tk.Frame(dialog)
        time_frame.pack(pady=5)
        tk.Label(time_frame, text="时:", font=("微软雅黑", 10)).grid(row=0, column=0)
        hour_entry = tk.Entry(time_frame, width=5, font=("微软雅黑", 10))
        hour_entry.grid(row=0, column=1)
        tk.Label(time_frame, text="分:", font=("微软雅黑", 10)).grid(row=0, column=2)
        minute_entry = tk.Entry(time_frame, width=5, font=("微软雅黑", 10))
        minute_entry.grid(row=0, column=3)

        tk.Label(dialog, text="事项名称:", font=("微软雅黑", 10)).pack(pady=(10, 0))
        name_var = tk.StringVar()
        name_entry = tk.Entry(dialog, textvariable=name_var, font=("微软雅黑", 10), width=30)
        name_entry.pack(pady=5)
        name_entry.focus_set()

        def submit():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("错误", "请输入事项名称！")
                return

            h, m = hour_entry.get().strip(), minute_entry.get().strip()
            if not (h.isdigit() and m.isdigit()):
                messagebox.showwarning("错误", "请输入合法的小时和分钟。")
                return

            try:
                remind_time = datetime.strptime(
                    cal.get_date() + f" {int(h):02d}:{int(m):02d}",
                    "%Y-%m-%d %H:%M"
                )
            except ValueError:
                messagebox.showerror("错误", "无效的时间格式，请重新输入。")
                return

            if remind_time < datetime.now():
                messagebox.showwarning("错误", "设定的时间不能早于当前时间。")
                return

            on_submit(name, remind_time)
            dialog.destroy()

        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="确定", command=submit, font=("微软雅黑", 10)).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="取消", command=dialog.destroy, font=("微软雅黑", 10)).pack(side=tk.LEFT, padx=5)

        dialog.bind('<Return>', lambda e: submit())
        dialog.bind('<Escape>', lambda e: dialog.destroy())

    def show_about_info(self):
        """显示关于程序的信息对话框。"""
        messagebox.showinfo("关于程序",
                            "📝Note v2.0.1\n"
                            "作者：Jimmy\n"
                            "邮箱：20428620@qq.com\n"
                            "日期：2025-10-08\n")

    def confirm_exit(self) -> bool:
        """弹出退出确认对话框。

        Returns:
            bool: 用户点击“是”返回 True，点击“否”返回 False。
        """
        return messagebox.askyesno("退出程序", "您确定要退出程序吗？\n点击“否”将最小化到系统托盘。")

    def show_info(self, title: str, message: str):
        """显示信息提示框。

        Args:
            title (str): 对话框标题。
            message (str): 提示信息内容。
        """
        messagebox.showinfo(title, message)

    def show_warning(self, title: str, message: str):
        """显示警告提示框。

        Args:
            title (str): 对话框标题。
            message (str): 警告信息内容。
        """
        messagebox.showwarning(title, message)