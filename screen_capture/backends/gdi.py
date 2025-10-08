"""
GDI (BitBlt) backend - 线程安全的屏幕捕获方案

使用纯ctypes实现，完全移除win32ui依赖，支持多线程环境
"""

import numpy as np
import win32gui

import win32api
from ctypes import windll, byref, WINFUNCTYPE, c_void_p, c_bool, sizeof, Structure, cast
from ctypes.wintypes import  HMONITOR, HDC, LPARAM, DWORD, LONG, WORD, LPVOID


# ===== Windows GDI结构体定义 =====

class BITMAPINFOHEADER(Structure):
    """位图信息头"""
    _fields_ = [
        ('biSize', DWORD),
        ('biWidth', LONG),
        ('biHeight', LONG),
        ('biPlanes', WORD),
        ('biBitCount', WORD),
        ('biCompression', DWORD),
        ('biSizeImage', DWORD),
        ('biXPelsPerMeter', LONG),
        ('biYPelsPerMeter', LONG),
        ('biClrUsed', DWORD),
        ('biClrImportant', DWORD)
    ]


class BITMAPINFO(Structure):
    """位图信息"""
    _fields_ = [
        ('bmiHeader', BITMAPINFOHEADER),
        ('bmiColors', DWORD * 3)
    ]


# ===== Windows GDI常量 =====
SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
BI_RGB = 0


class GDIBackend:
    """
    Windows GDI (BitBlt) backend - 线程安全版本

    优点：
    - 兼容所有Windows版本（XP+）
    - 线程安全（使用纯ctypes）
    - 无需管理员权限
    - 无win32ui依赖

    特性：
    - 性能一般（100-200 FPS）
    - CPU密集型
    """

    def __init__(self, monitor_index=0):
        """
        初始化GDI捕获后端

        Args:
            monitor_index: 显示器索引（0为主显示器）
        """
        self.monitor_index = monitor_index
        self.width = 0
        self.height = 0
        self.offset_x = 0
        self.offset_y = 0

        # GDI API引用
        self.gdi32 = windll.gdi32
        self.user32 = windll.user32

        # 获取显示器信息
        self._init_monitor()

    def _init_monitor(self):
        """初始化显示器信息"""
        monitors = []

        # 定义回调函数类型
        MonitorEnumProc = WINFUNCTYPE(c_bool, HMONITOR, HDC, c_void_p, LPARAM)

        def enum_callback(hMonitor, hdcMonitor, lprcMonitor, dwData):
            monitors.append(hMonitor)
            return True

        # 创建回调函数
        callback = MonitorEnumProc(enum_callback)

        # 枚举所有显示器
        self.user32.EnumDisplayMonitors(None, None, callback, 0)

        if self.monitor_index >= len(monitors):
            raise ValueError(f"Monitor index {self.monitor_index} out of range. "
                           f"Total monitors: {len(monitors)}")

        # 获取指定显示器信息
        monitor = monitors[self.monitor_index]
        info = win32api.GetMonitorInfo(monitor)
        rect = info['Monitor']

        self.offset_x = rect[0]
        self.offset_y = rect[1]
        self.width = rect[2] - rect[0]
        self.height = rect[3] - rect[1]

    def grab(self, x=0, y=0, width=None, height=None):
        """
        捕获屏幕区域（线程安全）

        Args:
            x: 起始X坐标（相对于监视器）
            y: 起始Y坐标（相对于监视器）
            width: 宽度（None表示到屏幕边缘）
            height: 高度（None表示到屏幕边缘）

        Returns:
            numpy.ndarray: BGR格式图像 (height, width, 3)
        """
        # 处理默认值
        if width is None:
            width = self.width - x
        if height is None:
            height = self.height - y

        # 边界检查
        if x < 0 or y < 0 or x + width > self.width or y + height > self.height:
            raise ValueError(f"Invalid capture region: ({x}, {y}, {width}, {height}). "
                           f"Screen size: {self.width}x{self.height}")

        # 转换为绝对屏幕坐标
        abs_x = self.offset_x + x
        abs_y = self.offset_y + y

        # 获取桌面窗口DC
        hwnd_desktop = self.user32.GetDesktopWindow()
        hdc_desktop = self.user32.GetDC(hwnd_desktop)

        # 创建兼容DC
        hdc_mem = self.gdi32.CreateCompatibleDC(hdc_desktop)

        # 创建兼容位图
        hbitmap = self.gdi32.CreateCompatibleBitmap(hdc_desktop, width, height)

        # 选择位图到内存DC
        self.gdi32.SelectObject(hdc_mem, hbitmap)

        # 执行BitBlt
        self.gdi32.BitBlt(
            hdc_mem,      # 目标DC
            0, 0,         # 目标位置
            width, height,  # 尺寸
            hdc_desktop,  # 源DC
            abs_x, abs_y,  # 源位置
            SRCCOPY       # 拷贝模式
        )

        # 准备BITMAPINFO结构
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height  # 负值表示自上而下
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32  # 32位BGRA
        bmi.bmiHeader.biCompression = BI_RGB

        # 创建numpy数组接收数据
        buffer_size = width * height * 4  # BGRA
        buffer = np.zeros(buffer_size, dtype=np.uint8)

        # 获取位图数据
        self.gdi32.GetDIBits(
            hdc_mem,
            hbitmap,
            0,            # 起始扫描线
            height,       # 扫描线数
            cast(buffer.ctypes.data, LPVOID),  # 数据缓冲区
            byref(bmi),   # BITMAPINFO
            DIB_RGB_COLORS
        )

        # 清理GDI资源
        self.gdi32.DeleteObject(hbitmap)
        self.gdi32.DeleteDC(hdc_mem)
        self.user32.ReleaseDC(hwnd_desktop, hdc_desktop)

        # 重塑为图像数组并转换为BGR
        img = buffer.reshape((height, width, 4))
        return img[:, :, :3]  # 去掉Alpha通道，只保留BGR

    def grab_window(self, hwnd):
        """
        捕获指定窗口（线程安全）

        Args:
            hwnd: 窗口句柄

        Returns:
            numpy.ndarray: BGR格式图像
        """
        # 获取窗口位置
        rect = win32gui.GetWindowRect(hwnd)
        width = rect[2] - rect[0]
        height = rect[3] - rect[1]

        # 获取窗口DC
        hdc_window = self.user32.GetWindowDC(hwnd)

        # 创建兼容DC
        hdc_mem = self.gdi32.CreateCompatibleDC(hdc_window)

        # 创建兼容位图
        hbitmap = self.gdi32.CreateCompatibleBitmap(hdc_window, width, height)

        # 选择位图到内存DC
        self.gdi32.SelectObject(hdc_mem, hbitmap)

        # 使用PrintWindow捕获窗口（可以捕获最小化或被遮挡的窗口）
        PW_RENDERFULLCONTENT = 0x00000002
        self.user32.PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT)

        # 准备BITMAPINFO结构
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height  # 负值表示自上而下
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32  # 32位BGRA
        bmi.bmiHeader.biCompression = BI_RGB

        # 创建numpy数组接收数据
        buffer_size = width * height * 4  # BGRA
        buffer = np.zeros(buffer_size, dtype=np.uint8)

        # 获取位图数据
        self.gdi32.GetDIBits(
            hdc_mem,
            hbitmap,
            0,
            height,
            cast(buffer.ctypes.data, LPVOID),
            byref(bmi),
            DIB_RGB_COLORS
        )

        # 清理GDI资源
        self.gdi32.DeleteObject(hbitmap)
        self.gdi32.DeleteDC(hdc_mem)
        self.user32.ReleaseDC(hwnd, hdc_window)

        # 重塑并转换为BGR
        img = buffer.reshape((height, width, 4))
        return img[:, :, :3]

    def grab_client_area(self, hwnd):
        """
        捕获窗口客户区（不包括边框和标题栏）（线程安全）

        Args:
            hwnd: 窗口句柄

        Returns:
            numpy.ndarray: BGR格式图像
        """
        # 获取客户区大小
        client_rect = win32gui.GetClientRect(hwnd)
        width = client_rect[2]
        height = client_rect[3]

        # 获取窗口DC（客户区）
        hdc_window = self.user32.GetDC(hwnd)

        # 创建兼容DC
        hdc_mem = self.gdi32.CreateCompatibleDC(hdc_window)

        # 创建兼容位图
        hbitmap = self.gdi32.CreateCompatibleBitmap(hdc_window, width, height)

        # 选择位图到内存DC
        self.gdi32.SelectObject(hdc_mem, hbitmap)

        # 复制客户区内容
        self.gdi32.BitBlt(
            hdc_mem,
            0, 0,
            width, height,
            hdc_window,
            0, 0,
            SRCCOPY
        )

        # 准备BITMAPINFO结构
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB

        # 创建numpy数组接收数据
        buffer_size = width * height * 4
        buffer = np.zeros(buffer_size, dtype=np.uint8)

        # 获取位图数据
        self.gdi32.GetDIBits(
            hdc_mem,
            hbitmap,
            0,
            height,
            cast(buffer.ctypes.data, LPVOID),
            byref(bmi),
            DIB_RGB_COLORS
        )

        # 清理GDI资源
        self.gdi32.DeleteObject(hbitmap)
        self.gdi32.DeleteDC(hdc_mem)
        self.user32.ReleaseDC(hwnd, hdc_window)

        # 重塑并转换为BGR
        img = buffer.reshape((height, width, 4))
        return img[:, :, :3]

    @property
    def screen_size(self):
        """获取屏幕尺寸"""
        return (self.width, self.height)

    def cleanup(self):
        """清理资源（ctypes版本无需清理，保持接口一致性）"""
        pass

    def __del__(self):
        """析构函数"""
        self.cleanup()
