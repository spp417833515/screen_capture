"""
Screen Capture - 高性能屏幕捕获库

主要特性：
- 高性能捕获（DXGI: 500-1000 FPS, GDI: 100-200 FPS）
- 不易被游戏检测（使用系统级API）
- 多种输出格式（cv2/numpy/PIL）
- 窗口管理（枚举、定位、查找）
- 多显示器支持

快速开始：
    >>> from screen_capture import ScreenCapture
    >>> capture = ScreenCapture(backend='dxgi', output_format='cv2')
    >>> frame = capture.grab(0, 0, 1920, 1080)

作者: Claude Code
版本: 1.0.0
"""

from .core import ScreenCapture
from .window import WindowManager
from .utils import (
    PerformanceMonitor,
    RegionOfInterest,
    FrameBuffer,
    calculate_image_diff,
    detect_motion,
    resize_image,
    save_image,
    benchmark_capture
)

__version__ = '1.0.0'
__all__ = [
    'ScreenCapture',
    'WindowManager',
    'PerformanceMonitor',
    'RegionOfInterest',
    'FrameBuffer',
    'calculate_image_diff',
    'detect_motion',
    'resize_image',
    'save_image',
    'benchmark_capture'
]
