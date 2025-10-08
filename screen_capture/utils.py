"""
Utility functions for screen capture
"""

import time
import numpy as np


class PerformanceMonitor:
    """性能监控器 - 用于测试FPS和延迟"""

    def __init__(self, window_size=100):
        """
        Args:
            window_size: 滑动窗口大小（用于计算平均FPS）
        """
        self.window_size = window_size
        self.frame_times = []
        self.last_time = None
        self.frame_count = 0

    def start_frame(self):
        """开始一帧"""
        self.last_time = time.perf_counter()

    def end_frame(self):
        """
        结束一帧

        Returns:
            float: 当前帧耗时（秒）
        """
        if self.last_time is None:
            return 0

        current_time = time.perf_counter()
        frame_time = current_time - self.last_time
        self.frame_times.append(frame_time)
        self.frame_count += 1

        # 保持窗口大小
        if len(self.frame_times) > self.window_size:
            self.frame_times.pop(0)

        return frame_time

    @property
    def fps(self):
        """获取当前FPS"""
        if not self.frame_times:
            return 0
        avg_time = sum(self.frame_times) / len(self.frame_times)
        return 1.0 / avg_time if avg_time > 0 else 0

    @property
    def avg_frame_time(self):
        """获取平均帧时间（毫秒）"""
        if not self.frame_times:
            return 0
        return (sum(self.frame_times) / len(self.frame_times)) * 1000

    @property
    def min_frame_time(self):
        """获取最小帧时间（毫秒）"""
        if not self.frame_times:
            return 0
        return min(self.frame_times) * 1000

    @property
    def max_frame_time(self):
        """获取最大帧时间（毫秒）"""
        if not self.frame_times:
            return 0
        return max(self.frame_times) * 1000

    def get_stats(self):
        """
        获取统计信息

        Returns:
            dict: 包含fps, avg_time, min_time, max_time, total_frames
        """
        return {
            'fps': self.fps,
            'avg_frame_time_ms': self.avg_frame_time,
            'min_frame_time_ms': self.min_frame_time,
            'max_frame_time_ms': self.max_frame_time,
            'total_frames': self.frame_count
        }

    def reset(self):
        """重置统计"""
        self.frame_times.clear()
        self.last_time = None
        self.frame_count = 0


class RegionOfInterest:
    """感兴趣区域（ROI）管理器"""

    def __init__(self):
        self.regions = {}

    def add_region(self, name, x, y, width, height):
        """
        添加ROI区域

        Args:
            name: 区域名称
            x, y: 左上角坐标
            width, height: 宽高
        """
        self.regions[name] = {
            'x': x,
            'y': y,
            'width': width,
            'height': height
        }

    def get_region(self, name):
        """获取ROI区域"""
        return self.regions.get(name)

    def remove_region(self, name):
        """删除ROI区域"""
        if name in self.regions:
            del self.regions[name]

    def crop_image(self, image, region_name):
        """
        从图像中裁剪ROI区域

        Args:
            image: numpy数组图像
            region_name: ROI区域名称

        Returns:
            numpy.ndarray: 裁剪后的图像
        """
        region = self.get_region(region_name)
        if region is None:
            raise ValueError(f"Region '{region_name}' not found")

        x, y = region['x'], region['y']
        w, h = region['width'], region['height']

        return image[y:y+h, x:x+w]


def calculate_image_diff(img1, img2):
    """
    计算两张图像的差异

    Args:
        img1: 第一张图像（numpy数组）
        img2: 第二张图像（numpy数组）

    Returns:
        float: 差异百分比（0-100）
    """
    if img1.shape != img2.shape:
        raise ValueError("Images must have the same shape")

    # 计算像素差异
    diff = np.abs(img1.astype(np.int16) - img2.astype(np.int16))
    diff_sum = np.sum(diff)

    # 归一化为百分比
    max_diff = img1.size * 255
    diff_percent = (diff_sum / max_diff) * 100

    return diff_percent


def detect_motion(img1, img2, threshold=5.0):
    """
    检测两帧之间是否有运动

    Args:
        img1: 上一帧
        img2: 当前帧
        threshold: 差异阈值百分比

    Returns:
        bool: 是否检测到运动
    """
    diff = calculate_image_diff(img1, img2)
    return diff > threshold


def resize_image(image, width=None, height=None, keep_aspect=True):
    """
    调整图像大小

    Args:
        image: 输入图像（numpy数组）
        width: 目标宽度
        height: 目标高度
        keep_aspect: 是否保持宽高比

    Returns:
        numpy.ndarray: 调整后的图像
    """
    try:
        import cv2
    except ImportError:
        raise ImportError("resize_image requires opencv-python. Install with: pip install opencv-python")

    h, w = image.shape[:2]

    if width is None and height is None:
        return image

    if keep_aspect:
        if width is not None:
            height = int(h * width / w)
        elif height is not None:
            width = int(w * height / h)

    return cv2.resize(image, (width, height), interpolation=cv2.INTER_LINEAR)


def save_image(image, filepath, format='png'):
    """
    保存图像到文件

    Args:
        image: 图像数据（numpy数组，BGR格式）
        filepath: 保存路径
        format: 图像格式（'png', 'jpg', 'bmp'等）
    """
    try:
        import cv2
    except ImportError:
        # 回退到PIL
        from PIL import Image
        # BGR -> RGB
        img_rgb = image[:, :, ::-1]
        pil_img = Image.fromarray(img_rgb)
        pil_img.save(filepath, format=format.upper())
        return

    cv2.imwrite(filepath, image)


def benchmark_capture(capture_func, duration=5.0, warmup=1.0):
    """
    基准测试捕获性能

    Args:
        capture_func: 捕获函数（无参数）
        duration: 测试时长（秒）
        warmup: 预热时长（秒）

    Returns:
        dict: 性能统计信息
    """
    monitor = PerformanceMonitor()

    # 预热
    print(f"Warming up for {warmup}s...")
    warmup_end = time.time() + warmup
    while time.time() < warmup_end:
        capture_func()

    # 正式测试
    print(f"Benchmarking for {duration}s...")
    test_end = time.time() + duration
    while time.time() < test_end:
        monitor.start_frame()
        capture_func()
        monitor.end_frame()

    stats = monitor.get_stats()
    print(f"\nBenchmark Results:")
    print(f"  FPS: {stats['fps']:.2f}")
    print(f"  Avg Frame Time: {stats['avg_frame_time_ms']:.2f}ms")
    print(f"  Min Frame Time: {stats['min_frame_time_ms']:.2f}ms")
    print(f"  Max Frame Time: {stats['max_frame_time_ms']:.2f}ms")
    print(f"  Total Frames: {stats['total_frames']}")

    return stats


class FrameBuffer:
    """帧缓冲区 - 用于平滑帧率"""

    def __init__(self, target_fps=60):
        """
        Args:
            target_fps: 目标帧率
        """
        self.target_fps = target_fps
        self.frame_interval = 1.0 / target_fps
        self.last_frame_time = 0

    def wait(self):
        """等待到下一帧时间"""
        current_time = time.perf_counter()
        elapsed = current_time - self.last_frame_time

        if elapsed < self.frame_interval:
            time.sleep(self.frame_interval - elapsed)

        self.last_frame_time = time.perf_counter()

    def should_capture(self):
        """
        检查是否应该捕获新帧

        Returns:
            bool: 如果距离上次捕获已经过了一个帧间隔，返回True
        """
        current_time = time.perf_counter()
        elapsed = current_time - self.last_frame_time

        if elapsed >= self.frame_interval:
            self.last_frame_time = current_time
            return True

        return False
