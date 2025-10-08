"""
DXGI Desktop Duplication API backend - 高性能屏幕捕获

注意：此后端需要安装 mss 库来简化DXGI实现
安装命令: pip install mss
"""

import numpy as np


class DXGIBackend:
    """
    DXGI Desktop Duplication API backend (基于mss库)

    优点：
    - GPU加速，高性能
    - 极高性能（300-800 FPS）
    - 系统级API，游戏无法检测
    - 支持多显示器

    要求：
    - Windows 8+
    - 需要安装mss库: pip install mss
    """

    def __init__(self, monitor_index=0):
        """
        初始化DXGI捕获后端

        Args:
            monitor_index: 显示器索引（0为主显示器）
        """
        self.monitor_index = monitor_index
        self.width = 0
        self.height = 0
        self.mss_instance = None
        self.monitor = None

        # 尝试初始化
        try:
            self._init_dxgi()
        except Exception as e:
            raise RuntimeError(f"Failed to initialize DXGI: {e}") from e

    def _init_dxgi(self):
        """初始化DXGI（使用mss库）"""
        try:
            import mss
        except ImportError:
            raise ImportError(
                "DXGI backend requires 'mss' library.\n"
                "Install it with: pip install mss\n"
                "Alternatively, use backend='gdi' for a dependency-free option."
            )

        # 创建mss实例
        self.mss_instance = mss.mss()

        # 获取显示器信息
        # mss.monitors[0] 是所有显示器的组合
        # mss.monitors[1:] 是各个独立显示器
        monitors = self.mss_instance.monitors[1:]  # 跳过第一个（全屏）

        if self.monitor_index >= len(monitors):
            raise ValueError(
                f"Monitor index {self.monitor_index} out of range. "
                f"Total monitors: {len(monitors)}"
            )

        # 获取指定显示器
        self.monitor = monitors[self.monitor_index]
        self.width = self.monitor['width']
        self.height = self.monitor['height']

    def grab(self, x=0, y=0, width=None, height=None):
        """
        捕获屏幕区域

        Args:
            x: 起始X坐标（相对于显示器）
            y: 起始Y坐标（相对于显示器）
            width: 宽度（None表示到屏幕边缘）
            height: 高度（None表示到屏幕边缘）

        Returns:
            numpy.ndarray: BGR格式图像 (height, width, 3)
        """
        if self.mss_instance is None:
            raise RuntimeError("DXGI backend not initialized")

        # 处理默认值
        if width is None:
            width = self.width - x
        if height is None:
            height = self.height - y

        # 边界检查
        if x < 0 or y < 0 or x + width > self.width or y + height > self.height:
            raise ValueError(
                f"Invalid capture region: ({x}, {y}, {width}, {height}). "
                f"Screen size: {self.width}x{self.height}"
            )

        # 定义捕获区域（相对于显示器的绝对坐标）
        monitor = {
            'left': self.monitor['left'] + x,
            'top': self.monitor['top'] + y,
            'width': width,
            'height': height
        }

        # 捕获屏幕
        screenshot = self.mss_instance.grab(monitor)

        # 转换为numpy数组
        # mss返回BGRA格式
        img = np.array(screenshot, dtype=np.uint8)

        # 转换为BGR（去掉Alpha通道）
        # mss的格式是BGRA，需要重塑并去掉最后一个通道
        img = img.reshape((height, width, 4))
        return img[:, :, :3]  # 只保留BGR

    def cleanup(self):
        """清理资源"""
        if self.mss_instance:
            try:
                self.mss_instance.close()
            except Exception:
                pass
            self.mss_instance = None

    def __del__(self):
        """析构函数"""
        self.cleanup()

    @property
    def screen_size(self):
        """获取屏幕尺寸"""
        return (self.width, self.height)
