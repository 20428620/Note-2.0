# tray_manager.py
import pystray
from PIL import Image
from typing import Callable, Optional
from utils import resource_path


class TrayManager:
    """系统托盘管理器。

    负责创建、运行和销毁系统托盘图标，并通过回调函数与主应用程序交互。
    使用 `pystray` 库实现跨平台（Windows/macOS/Linux）托盘支持。
    图标使用项目中的 `icon.ico` 文件，若加载失败则显示系统默认图标。

    Attributes:
        on_restore (Callable[[], None]): “恢复”菜单项被点击时调用的回调函数。
        on_exit (Callable[[], None]): “退出”菜单项被点击时调用的回调函数。
        tray_icon (Optional[pystray.Icon]): 托盘图标对象实例，未创建时为 None。
    """

    def __init__(self, on_restore_callback: Callable[[], None], on_exit_callback: Callable[[], None]):
        """初始化系统托盘管理器。

        创建托盘图标对象（但不立即启动），并绑定菜单回调。

        Args:
            on_restore_callback (Callable[[], None]): 当用户点击“恢复”菜单项时调用的无参函数。
            on_exit_callback (Callable[[], None]): 当用户点击“退出”菜单项时调用的无参函数。
        """
        self.on_restore = on_restore_callback
        self.on_exit = on_exit_callback
        self.tray_icon: Optional[pystray.Icon] = None
        self._create_icon()

    def _create_icon(self) -> None:
        """创建托盘图标对象。

        尝试从 `icon.ico` 加载图标图像；若失败（如文件缺失或格式错误），
        则使用 `None` 让 `pystray` 显示系统默认图标。
        同时构建包含“恢复”和“退出”两项的右键菜单。
        """
        icon_path = resource_path("icon.ico")
        try:
            image = Image.open(icon_path)
        except Exception:
            image = None  # pystray 允许 image=None，将显示默认图标

        menu = pystray.Menu(
            pystray.MenuItem('恢复', self._on_restore_click),
            pystray.MenuItem('退出', self._on_exit_click)
        )
        self.tray_icon = pystray.Icon("note_app", image, "Note", menu)

    def _on_restore_click(self, icon, item) -> None:
        """处理托盘菜单中“恢复”项的点击事件。

        调用用户提供的 `on_restore` 回调函数，通常用于显示主窗口。

        Args:
            icon (pystray.Icon): 触发事件的托盘图标对象（本实现中未使用）。
            item (pystray.MenuItem): 被点击的菜单项对象（本实现中未使用）。
        """
        self.on_restore()

    def _on_exit_click(self, icon, item) -> None:
        """处理托盘菜单中“退出”项的点击事件。

        调用用户提供的 `on_exit` 回调函数，通常用于安全退出应用程序。

        Args:
            icon (pystray.Icon): 触发事件的托盘图标对象（本实现中未使用）。
            item (pystray.MenuItem): 被点击的菜单项对象（本实现中未使用）。
        """
        self.on_exit()

    def start(self) -> None:
        """启动托盘图标并在后台线程中运行。

        调用 `pystray.Icon.run_detached()` 使托盘图标在独立线程中运行，
        不会阻塞主线程。仅在 `tray_icon` 已创建时执行。
        """
        if self.tray_icon:
            self.tray_icon.run_detached()

    def stop(self) -> None:
        """停止并销毁托盘图标。

        调用 `pystray.Icon.stop()` 终止托盘图标线程，并将 `tray_icon` 置为 None。
        可安全重复调用。
        """
        if self.tray_icon:
            self.tray_icon.stop()
            self.tray_icon = None