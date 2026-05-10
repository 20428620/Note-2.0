# utils.py
import sys
import os
from typing import AnyStr


def resource_path(relative_path: AnyStr) -> str:
    """获取 PyInstaller 打包后或开发环境中的资源文件绝对路径。

    该函数用于解决 PyInstaller 打包后资源文件（如图标、图片等）路径变化的问题。
    在打包后的可执行文件中，资源会被解压到临时目录（由 `sys._MEIPASS` 指向）；
    在开发环境中，则使用当前脚本所在目录作为基准。

    Args:
        relative_path (AnyStr): 相对于资源根目录的相对路径（如 "icon.ico"）。

    Returns:
        str: 资源文件的绝对路径，适用于 `open()`、`Image.open()`、`iconbitmap()` 等函数。

    Examples:
        >>> icon_path = resource_path("icon.ico")
        >>> root.iconbitmap(icon_path)
    """
    try:
        # PyInstaller 打包后，资源位于临时解压目录
        base_path = sys._MEIPASS
    except AttributeError:
        # 开发环境中，使用当前脚本所在目录
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def get_data_file_path(filename: AnyStr) -> str:
    """获取应用程序专属的数据文件存储路径。

    该函数根据运行环境（打包/开发）返回合适的用户数据目录：
    - 打包模式（`sys.frozen == True`）：使用 Windows 的 `%LOCALAPPDATA%\\NoteApp` 目录。
    - 开发模式：使用当前脚本所在目录。

    目录会自动创建（若不存在），确保返回路径可直接用于写入文件。

    Args:
        filename (AnyStr): 数据文件名（如 "tasks.json"）。

    Returns:
        str: 完整的、可写入的数据文件绝对路径。

    Examples:
        >>> data_path = get_data_file_path("tasks.json")
        >>> with open(data_path, 'w', encoding='utf-8') as f:
        ...     json.dump(tasks, f)
    """
    if getattr(sys, 'frozen', False):
        # 打包后的可执行文件：使用用户本地应用数据目录（Windows）
        app_data = os.path.join(os.environ['LOCALAPPDATA'], 'NoteApp')
    else:
        # 开发环境：使用当前脚本所在目录
        app_data = os.path.dirname(os.path.abspath(__file__))

    # 确保目录存在
    os.makedirs(app_data, exist_ok=True)
    return os.path.join(app_data, filename)