"""
Window management utilities
"""

import win32gui
import win32process
import win32api
import win32con


class WindowManager:
    """Windows窗口管理器"""

    @staticmethod
    def get_windows(visible_only=True, filter_empty=True):
        """
        获取所有窗口列表

        Args:
            visible_only: 仅返回可见窗口
            filter_empty: 过滤掉标题为空的窗口

        Returns:
            list: 窗口信息列表，每个元素包含 {'hwnd', 'title', 'pid', 'class_name'}
        """
        windows = []

        def enum_handler(hwnd, ctx):
            if visible_only and not win32gui.IsWindowVisible(hwnd):
                return

            title = win32gui.GetWindowText(hwnd)
            if filter_empty and not title:
                return

            try:
                class_name = win32gui.GetClassName(hwnd)
                _, pid = win32process.GetWindowThreadProcessId(hwnd)

                windows.append({
                    'hwnd': hwnd,
                    'title': title,
                    'pid': pid,
                    'class_name': class_name
                })
            except Exception:
                pass

        win32gui.EnumWindows(enum_handler, None)
        return windows

    @staticmethod
    def get_window_rect(hwnd):
        """
        获取窗口位置和尺寸

        Args:
            hwnd: 窗口句柄

        Returns:
            dict: {'x', 'y', 'width', 'height'}
        """
        try:
            rect = win32gui.GetWindowRect(hwnd)
            return {
                'x': rect[0],
                'y': rect[1],
                'width': rect[2] - rect[0],
                'height': rect[3] - rect[1]
            }
        except Exception as e:
            raise ValueError(f"Invalid window handle: {hwnd}") from e

    @staticmethod
    def get_client_rect(hwnd):
        """
        获取窗口客户区位置和尺寸（不包括边框和标题栏）

        Args:
            hwnd: 窗口句柄

        Returns:
            dict: {'x', 'y', 'width', 'height'}
        """
        try:
            # 获取客户区大小
            client_rect = win32gui.GetClientRect(hwnd)
            # 获取客户区左上角在屏幕上的坐标
            point = win32gui.ClientToScreen(hwnd, (0, 0))

            return {
                'x': point[0],
                'y': point[1],
                'width': client_rect[2],
                'height': client_rect[3]
            }
        except Exception as e:
            raise ValueError(f"Invalid window handle: {hwnd}") from e

    @staticmethod
    def find_window(title=None, class_name=None, partial_match=True):
        """
        根据标题或类名查找窗口

        Args:
            title: 窗口标题（支持部分匹配）
            class_name: 窗口类名
            partial_match: 是否部分匹配标题

        Returns:
            int: 窗口句柄，未找到返回None
        """
        windows = WindowManager.get_windows()

        for win in windows:
            if title:
                if partial_match:
                    if title.lower() in win['title'].lower():
                        return win['hwnd']
                else:
                    if title == win['title']:
                        return win['hwnd']

            if class_name and class_name == win['class_name']:
                return win['hwnd']

        return None

    @staticmethod
    def is_window_valid(hwnd):
        """检查窗口句柄是否有效"""
        return win32gui.IsWindow(hwnd)

    @staticmethod
    def get_foreground_window():
        """获取前台窗口句柄"""
        return win32gui.GetForegroundWindow()

    @staticmethod
    def get_monitor_info():
        """
        获取所有显示器信息

        Returns:
            list: 显示器信息列表，每个元素包含 {'index', 'x', 'y', 'width', 'height', 'is_primary'}
        """
        monitors = []

        def enum_monitor_callback(hMonitor, hdcMonitor, lprcMonitor, dwData):
            monitor_info = win32api.GetMonitorInfo(hMonitor)
            rect = monitor_info['Monitor']
            is_primary = (monitor_info['Flags'] & win32con.MONITORINFOF_PRIMARY) != 0

            monitors.append({
                'index': len(monitors),
                'x': rect[0],
                'y': rect[1],
                'width': rect[2] - rect[0],
                'height': rect[3] - rect[1],
                'is_primary': is_primary
            })
            return True

        win32api.EnumDisplayMonitors(None, None, enum_monitor_callback, 0)
        return monitors
