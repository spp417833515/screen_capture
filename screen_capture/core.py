"""
Screen Capture - 主接口类
"""


from .backends.dxgi import DXGIBackend
from .backends.gdi import GDIBackend
from .window import WindowManager


class ScreenCapture:
    """
    屏幕捕获主类

    功能：
    - 高性能屏幕捕获（DXGI/GDI双后端）
    - 窗口管理（枚举、位置获取）
    - 多种输出格式（cv2/numpy/PIL）
    - 多显示器支持

    使用示例：
        >>> capture = ScreenCapture(backend='dxgi', output_format='cv2')
        >>> windows = capture.get_windows()
        >>> frame = capture.grab(0, 0, 1920, 1080)
    """

    def __init__(self, backend='auto', output_format='cv2', monitor_index=0):
        """
        初始化屏幕捕获

        Args:
            backend: 捕获后端 ('auto', 'dxgi', 'gdi')
                - 'auto': 自动选择（优先DXGI）
                - 'dxgi': 高性能DXGI后端（Win8+）
                - 'gdi': 兼容性GDI后端（所有Windows）
            output_format: 输出格式 ('cv2', 'numpy', 'pil')
                - 'cv2': numpy.ndarray BGR格式（兼容OpenCV）
                - 'numpy': numpy.ndarray RGB格式
                - 'pil': PIL.Image对象
            monitor_index: 显示器索引（0为主显示器）
        """
        self.output_format = output_format.lower()
        self.monitor_index = monitor_index
        self.backend = None
        self.backend_name = None

        # 验证输出格式
        if self.output_format not in ['cv2', 'numpy', 'pil']:
            raise ValueError(f"Invalid output_format: {output_format}. "
                           "Must be 'cv2', 'numpy', or 'pil'")

        # 初始化后端
        self._init_backend(backend)

    def _init_backend(self, backend_type):
        """
        初始化捕获后端

        Args:
            backend_type: 后端类型 ('auto', 'dxgi', 'gdi')
        """
        backend_type = backend_type.lower()

        if backend_type == 'auto':
            # 自动选择：优先DXGI
            try:
                self.backend = DXGIBackend(self.monitor_index)
                self.backend_name = 'dxgi'
                return
            except Exception:
                # DXGI失败，回退到GDI
                self.backend = GDIBackend(self.monitor_index)
                self.backend_name = 'gdi'
                return

        elif backend_type == 'dxgi':
            self.backend = DXGIBackend(self.monitor_index)
            self.backend_name = 'dxgi'

        elif backend_type == 'gdi':
            self.backend = GDIBackend(self.monitor_index)
            self.backend_name = 'gdi'

        else:
            raise ValueError(f"Invalid backend: {backend_type}. "
                           "Must be 'auto', 'dxgi', or 'gdi'")

    def grab(self, x=0, y=0, width=None, height=None):
        """
        捕获屏幕区域

        Args:
            x: 起始X坐标
            y: 起始Y坐标
            width: 宽度（None表示到屏幕边缘）
            height: 高度（None表示到屏幕边缘）

        Returns:
            图像数据（格式取决于output_format设置）
        """
        # 从后端获取BGR格式图像
        img_bgr = self.backend.grab(x, y, width, height)

        # 转换为目标格式
        return self._convert_format(img_bgr)

    def grab_screen(self):
        """
        捕获整个屏幕

        Returns:
            图像数据（格式取决于output_format设置）
        """
        return self.grab(0, 0, None, None)

    def grab_window(self, hwnd, client_area=False):
        """
        捕获指定窗口

        Args:
            hwnd: 窗口句柄
            client_area: 是否仅捕获客户区（不包括边框和标题栏）

        Returns:
            图像数据（格式取决于output_format设置）
        """
        if self.backend_name == 'gdi':
            # GDI后端有专门的窗口捕获方法
            if client_area:
                img_bgr = self.backend.grab_client_area(hwnd)
            else:
                img_bgr = self.backend.grab_window(hwnd)
        else:
            # DXGI后端：获取窗口位置，然后捕获屏幕对应区域
            if client_area:
                rect = WindowManager.get_client_rect(hwnd)
            else:
                rect = WindowManager.get_window_rect(hwnd)

            img_bgr = self.backend.grab(rect['x'], rect['y'],
                                       rect['width'], rect['height'])

        return self._convert_format(img_bgr)

    def grab_region_from_window(self, hwnd, x, y, width, height, client_area=False):
        """
        捕获窗口内的指定区域

        Args:
            hwnd: 窗口句柄
            x: 相对窗口的X坐标
            y: 相对窗口的Y坐标
            width: 宽度
            height: 高度
            client_area: 坐标是否相对于客户区

        Returns:
            图像数据（格式取决于output_format设置）
        """
        # 获取窗口位置
        if client_area:
            rect = WindowManager.get_client_rect(hwnd)
        else:
            rect = WindowManager.get_window_rect(hwnd)

        # 转换为屏幕绝对坐标
        abs_x = rect['x'] + x
        abs_y = rect['y'] + y

        # 捕获
        img_bgr = self.backend.grab(abs_x, abs_y, width, height)
        return self._convert_format(img_bgr)

    def _convert_format(self, img_bgr):
        """
        转换图像格式

        Args:
            img_bgr: BGR格式的numpy数组

        Returns:
            目标格式的图像
        """
        if self.output_format == 'cv2':
            # OpenCV使用BGR，直接返回
            return img_bgr

        elif self.output_format == 'numpy':
            # 转换为RGB
            return img_bgr[:, :, ::-1]  # BGR -> RGB

        elif self.output_format == 'pil':
            # 转换为PIL Image
            from PIL import Image
            img_rgb = img_bgr[:, :, ::-1]  # BGR -> RGB
            return Image.fromarray(img_rgb)

    # 窗口管理方法（委托给WindowManager）
    @staticmethod
    def get_windows(visible_only=True, filter_empty=True):
        """
        获取所有窗口列表

        Args:
            visible_only: 仅返回可见窗口
            filter_empty: 过滤掉标题为空的窗口

        Returns:
            list: 窗口信息列表 [{'hwnd', 'title', 'pid', 'class_name'}, ...]
        """
        return WindowManager.get_windows(visible_only, filter_empty)

    @staticmethod
    def get_window_rect(hwnd):
        """
        获取窗口位置和尺寸

        Args:
            hwnd: 窗口句柄

        Returns:
            dict: {'x', 'y', 'width', 'height'}
        """
        return WindowManager.get_window_rect(hwnd)

    @staticmethod
    def get_client_rect(hwnd):
        """
        获取窗口客户区位置和尺寸

        Args:
            hwnd: 窗口句柄

        Returns:
            dict: {'x', 'y', 'width', 'height'}
        """
        return WindowManager.get_client_rect(hwnd)

    @staticmethod
    def find_window(title=None, class_name=None, partial_match=True):
        """
        查找窗口

        Args:
            title: 窗口标题
            class_name: 窗口类名
            partial_match: 是否部分匹配标题

        Returns:
            int: 窗口句柄，未找到返回None
        """
        return WindowManager.find_window(title, class_name, partial_match)

    @staticmethod
    def get_monitor_info():
        """
        获取所有显示器信息

        Returns:
            list: [{'index', 'x', 'y', 'width', 'height', 'is_primary'}, ...]
        """
        return WindowManager.get_monitor_info()

    @property
    def screen_size(self):
        """获取当前监视器尺寸"""
        return self.backend.screen_size

    def cleanup(self):
        """清理资源"""
        if self.backend:
            self.backend.cleanup()

    def __del__(self):
        """析构函数"""
        self.cleanup()

    def __repr__(self):
        """字符串表示"""
        return (f"ScreenCapture(backend='{self.backend_name}', "
                f"output_format='{self.output_format}', "
                f"monitor={self.monitor_index}, "
                f"size={self.screen_size})")
