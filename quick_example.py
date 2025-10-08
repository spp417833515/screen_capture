"""
Screen Capture 一键调用示例
展示如何快速集成到你的项目中
"""

from screen_capture import ScreenCapture
import cv2
import time

print("="*60)
print("Screen Capture 一键调用示例")
print("="*60)

# ========================================
# 示例1：最简单的一键调用
# ========================================
print("\n[示例1] 最简单的一键调用")
print("-" * 60)

def simple_capture():
    """一键捕获屏幕"""
    # 创建实例（自动选择最佳后端）
    capture = ScreenCapture(backend='auto', output_format='cv2')

    # 捕获屏幕区域
    frame = capture.grab(x=0, y=0, width=800, height=600)

    # 清理资源
    capture.cleanup()

    return frame

# 调用
frame = simple_capture()
print(f"[OK] 捕获成功: {frame.shape}, dtype={frame.dtype}")


# ========================================
# 示例2：对比三种后端
# ========================================
print("\n[示例2] 对比三种后端")
print("-" * 60)

backends = ['auto', 'dxgi', 'gdi']

for backend_name in backends:
    try:
        capture = ScreenCapture(backend=backend_name, output_format='cv2')

        # 捕获3帧计算平均时间
        times = []
        for _ in range(3):
            start = time.time()
            frame = capture.grab(0, 0, 800, 600)
            times.append((time.time() - start) * 1000)

        avg_time = sum(times) / len(times)
        fps = 1000 / avg_time if avg_time > 0 else 0

        print(f"后端: {backend_name:6s} | 实际: {capture.backend_name:6s} | "
              f"帧时间: {avg_time:6.2f}ms | FPS: {fps:6.1f}")

        capture.cleanup()

    except Exception as e:
        print(f"后端: {backend_name:6s} | [FAIL] 失败: {e}")


# ========================================
# 示例3：窗口捕获（仅GDI支持）
# ========================================
print("\n[示例3] 窗口捕获")
print("-" * 60)

try:
    # 获取所有窗口
    windows = ScreenCapture.get_windows()
    print(f"找到 {len(windows)} 个窗口")

    if windows:
        # 显示前5个窗口
        print("\n前5个窗口:")
        for i, win in enumerate(windows[:5]):
            print(f"  {i+1}. [{win['hwnd']}] {win['title'][:50]}")

        # 捕获第一个窗口
        first_window = windows[0]
        hwnd = first_window['hwnd']

        # 获取窗口位置
        rect = ScreenCapture.get_window_rect(hwnd)
        print(f"\n选择窗口: {first_window['title'][:40]}")
        print(f"位置: ({rect['x']}, {rect['y']}), 尺寸: {rect['width']}x{rect['height']}")

        # 使用GDI捕获（窗口捕获必须用GDI）
        capture = ScreenCapture(backend='gdi')
        frame = capture.grab(rect['x'], rect['y'],
                            min(rect['width'], 800),
                            min(rect['height'], 600))
        print(f"[OK] 窗口捕获成功: {frame.shape}")
        capture.cleanup()

except Exception as e:
    print(f"[FAIL] 窗口捕获失败: {e}")


# ========================================
# 示例4：连续捕获（模拟游戏录制）
# ========================================
print("\n[示例4] 连续捕获（5秒）")
print("-" * 60)

def continuous_capture(duration=5):
    """连续捕获指定秒数"""
    from screen_capture import PerformanceMonitor

    capture = ScreenCapture(backend='auto', output_format='cv2')
    monitor = PerformanceMonitor()

    start_time = time.time()

    try:
        while time.time() - start_time < duration:
            monitor.start_frame()
            frame = capture.grab(0, 0, 800, 600)
            monitor.end_frame()

            # 控制帧率（30fps）
            time.sleep(1/30)

        # 统计
        stats = monitor.get_stats()
        print(f"后端: {capture.backend_name}")
        print(f"总帧数: {stats['total_frames']}")
        print(f"平均FPS: {stats['fps']:.1f}")
        print(f"平均帧时间: {stats['avg_frame_time_ms']:.2f}ms")

    finally:
        capture.cleanup()

continuous_capture(duration=5)


# ========================================
# 示例5：保存截图
# ========================================
print("\n[示例5] 保存截图")
print("-" * 60)

def save_screenshot(filename="screenshot.png"):
    """截图并保存"""
    capture = ScreenCapture(backend='auto')
    frame = capture.grab(0, 0, 800, 600)
    cv2.imwrite(filename, frame)
    capture.cleanup()
    return filename

filename = save_screenshot("test_screenshot.png")
print(f"[OK] 截图已保存: {filename}")


# ========================================
# 示例6：上下文管理器（推荐）
# ========================================
print("\n[示例6] 上下文管理器（推荐写法）")
print("-" * 60)

class CaptureContext:
    """上下文管理器，自动清理资源"""
    def __init__(self, backend='auto'):
        self.backend = backend
        self.capture = None

    def __enter__(self):
        self.capture = ScreenCapture(backend=self.backend)
        return self.capture

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.capture:
            self.capture.cleanup()

# 使用上下文管理器（推荐）
with CaptureContext(backend='auto') as capture:
    frame = capture.grab(0, 0, 800, 600)
    print(f"[OK] 使用上下文管理器捕获: {frame.shape}")
    # 自动cleanup，无需手动调用


# ========================================
# 总结
# ========================================
print("\n" + "="*60)
print("总结：如何一键集成到你的项目")
print("="*60)
print("""
1. 最简单的方式（3行代码）:

   from screen_capture import ScreenCapture

   capture = ScreenCapture(backend='auto')
   frame = capture.grab(0, 0, 1920, 1080)
   capture.cleanup()

2. 推荐方式（上下文管理器）:

   with CaptureContext(backend='auto') as capture:
       frame = capture.grab(0, 0, 1920, 1080)
       # 自动清理，无需cleanup()

3. 多线程使用（重要）:

   def worker():
       # [OK] 在子线程中创建实例
       capture = ScreenCapture(backend='auto')
       frame = capture.grab(0, 0, 1920, 1080)
       capture.cleanup()

   threading.Thread(target=worker).start()

4. 后端选择建议:
   - backend='auto'  → 推荐（自动选择最佳）
   - backend='dxgi'  → 高性能（需要Windows 8+）
   - backend='gdi'   → 兼容性（支持窗口捕获）
""")
print("="*60)
