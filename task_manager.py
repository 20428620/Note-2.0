# task_manager.py
import threading
import json
import os
from datetime import datetime
import uuid
from typing import List, Dict, Optional, Any
from utils import get_data_file_path


class TaskManager:
    """任务数据管理器，负责任务的增删改查、持久化和线程安全。

    该类维护一个任务列表，每个任务是一个包含 ID、名称、提醒时间、完成状态等字段的字典。
    所有公共方法均为线程安全，使用内部锁（`threading.Lock`）保护共享数据。
    任务数据会持久化到本地 JSON 文件（默认为 `tasks.json`）。

    Attributes:
        tasks (List[Dict]): 当前内存中的任务列表。
        lock (threading.Lock): 用于保护任务列表的线程锁。
        DATA_FILE (str): 任务数据文件的完整路径。
    """

    def __init__(self):
        """初始化任务管理器。

        创建空任务列表，初始化线程锁，并确定数据文件路径。
        注意：此时尚未加载文件数据，需显式调用 `load_from_file()`。
        """
        self.tasks: List[Dict[str, Any]] = []
        self.lock = threading.Lock()
        self.DATA_FILE = get_data_file_path("tasks.json")

    def add_task(self, name: str, remind_time: Optional[datetime] = None) -> Dict[str, Any]:
        """添加一个新任务。

        生成唯一 ID，设置初始状态（未完成、未提醒），并加入任务列表。

        Args:
            name (str): 任务名称，不能为空。
            remind_time (Optional[datetime], optional): 提醒时间。若为 None，则为普通备忘事项。

        Returns:
            Dict[str, Any]: 新创建的任务字典副本。
        """
        task = {
            'id': str(uuid.uuid4()),
            'name': name,
            'remind_time': remind_time,
            'completed': False,
            'reminded': False
        }
        with self.lock:
            self.tasks.append(task)
        return task

    def delete_task(self, task_id: str) -> None:
        """删除指定 ID 的任务。

        从任务列表中移除匹配的任务（若有多个同 ID 任务，仅保留非匹配项）。

        Args:
            task_id (str): 要删除的任务唯一标识符。
        """
        with self.lock:
            self.tasks = [t for t in self.tasks if t['id'] != task_id]

    def toggle_completed(self, task_id: str) -> None:
        """切换指定任务的完成状态。

        若任务被标记为完成，则同时设置 `reminded=True`。

        Args:
            task_id (str): 任务唯一标识符。
        """
        with self.lock:
            for task in self.tasks:
                if task['id'] == task_id:
                    task['completed'] = not task['completed']
                    if task['completed']:
                        task['reminded'] = True
                    break

    def mark_completed(self, task_id: str) -> None:
        """将指定任务标记为已完成。

        同时设置 `completed=True` 和 `reminded=True`。

        Args:
            task_id (str): 任务唯一标识符。
        """
        with self.lock:
            for task in self.tasks:
                if task['id'] == task_id:
                    task['completed'] = True
                    task['reminded'] = True
                    break

    def update_remind_time(self, task_id: str, new_time: datetime) -> Optional[str]:
        """更新任务的提醒时间，并重置其状态。

        将任务的 `remind_time` 更新为新时间，并重置 `completed` 和 `reminded` 为 False。
        返回任务名称（用于外部使用），若任务不存在则返回 None。

        Args:
            task_id (str): 任务唯一标识符。
            new_time (datetime): 新的提醒时间。

        Returns:
            Optional[str]: 任务名称；若任务不存在，返回 None。
        """
        task_name = None
        with self.lock:
            for task in self.tasks:
                if task['id'] == task_id:
                    task['remind_time'] = new_time
                    task['completed'] = False
                    task['reminded'] = False
                    task_name = task['name']
                    break
        return task_name

    def get_task_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        """根据 ID 获取任务的副本。

        用于提醒线程等后台操作，避免外部修改原始数据。

        Args:
            task_id (str): 任务唯一标识符。

        Returns:
            Optional[Dict[str, Any]]: 任务字典的深拷贝；若未找到，返回 None。
        """
        with self.lock:
            for task in self.tasks:
                if task['id'] == task_id:
                    return task.copy()
        return None

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """获取所有任务的副本列表。

        用于 UI 刷新等场景，确保外部无法直接修改内部任务数据。

        Returns:
            List[Dict[str, Any]]: 所有任务字典的拷贝列表。
        """
        with self.lock:
            return [task.copy() for task in self.tasks]

    def get_future_unreminded_tasks(self) -> List[Dict[str, Any]]:
        """获取所有未来未提醒的提醒型任务。

        用于应用启动时恢复后台提醒线程。

        Returns:
            List[Dict[str, Any]]: 满足以下条件的任务拷贝列表：
                - `remind_time` 不为 None；
                - `reminded` 为 False；
                - `remind_time` 大于当前时间。
        """
        current_time = datetime.now()
        with self.lock:
            return [
                task.copy() for task in self.tasks
                if (task['remind_time'] is not None and
                    not task.get('reminded', False) and
                    task['remind_time'] > current_time)
            ]

    def save_to_file(self) -> None:
        """将当前任务列表保存到 JSON 文件。

        序列化任务数据（将 `datetime` 转为 ISO 格式字符串），并写入磁盘。
        若发生权限错误或其他异常，会打印错误信息但不抛出异常。
        """
        try:
            serializable = []
            with self.lock:
                for t in self.tasks:
                    serializable.append({
                        'id': t['id'],
                        'name': t['name'],
                        'remind_time': t['remind_time'].isoformat() if t['remind_time'] else None,
                        'completed': t['completed'],
                        'reminded': t.get('reminded', False)
                    })
            with open(self.DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(serializable, f, ensure_ascii=False, indent=2)
        except PermissionError:
            print(f"无法保存任务数据：无写入权限 ({self.DATA_FILE})")
        except Exception as e:
            print(f"保存任务失败：{e}")

    def load_from_file(self) -> None:
        """从 JSON 文件加载任务数据到内存。

        若文件不存在，则初始化为空列表。
        若文件存在但格式错误（如 JSON 损坏、字段缺失），则跳过无效任务或清空列表。
        加载过程中会自动修复缺失的 `id` 字段，并过滤空名称任务。
        """
        if not os.path.exists(self.DATA_FILE):
            self.tasks = []
            return

        try:
            with open(self.DATA_FILE, 'r', encoding='utf-8') as f:
                raw_data = json.load(f)
            loaded_tasks = []
            for item in raw_data:
                try:
                    task_id = item.get('id')
                    if not task_id:
                        task_id = str(uuid.uuid4())
                    name = item.get('name', '').strip()
                    if not name:
                        continue  # 跳过空名称任务
                    rt_str = item.get('remind_time')
                    remind_time = datetime.fromisoformat(rt_str) if rt_str else None
                    completed = bool(item.get('completed', False))
                    reminded = bool(item.get('reminded', False))
                    loaded_tasks.append({
                        'id': task_id,
                        'name': name,
                        'remind_time': remind_time,
                        'completed': completed,
                        'reminded': reminded
                    })
                except (ValueError, TypeError, KeyError) as e:
                    print(f"跳过无效任务: {item}, 错误: {e}")
                    continue

            with self.lock:
                self.tasks = loaded_tasks

        except json.JSONDecodeError as e:
            print(f"任务文件损坏: {e}")
            self.tasks = []
        except Exception as e:
            print(f"加载任务失败：{e}")
            self.tasks = []