# Screen Capture 使用指南

## 📖 概念说明

### GUI vs 后端的区别

```
┌─────────────────────────────────────────────────────────────┐
│                    Screen Capture 架构                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────┐         ┌──────────────────┐        │
│  │   GUI工具        │         │   核心库          │        │
│  │ (测试/演示用)    │         │ (实际调用)        │        │
│  │                  │         │                  │        │
│  │ screen_capture   │  调用   │ ScreenCapture    │        │
│  │ _gui.py          │ ────→  │ 类               │        │
│  │                  │         │                  │        │
│  │ - 可视化界面     │         │ 支持3种后端:     │        │
│  │ - 参数配置       │         │ ├─ auto (自动)   │        │
│  │ - 实时预览       │         │ ├─ dxgi (快)     │        │
│  │ - 性能监控       │         │ └─ gdi  (兼容)   │        │
│  └──────────────────┘         └──────────────────┘        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 三个核心概念

| 概念 | 说明 | 用途 |
|------|------|------|
| **GUI工具** | 可视化测试界面 | 快速测试、演示、调参 |
| **DXGI后端** | 高性能捕获方式（基于mss） | 实际项目中使用 |
| **GDI后端** | 兼容性捕获方式（纯ctypes） | 实际项目中使用 |

## 🚀 使用方式对比

### 方式1：GUI工具（测试用）

**用途：** 快速测试、参数调优、功能演示

```bash
# 启动GUI界面
python screen_capture_gui.py
```

**优点：**
- ✅ 可视化操作，无需写代码
- ✅ 实时预览捕获效果
- ✅ 快速切换后端对比性能
- ✅ 保存截图

**缺点：**
- ❌ 不适合集成到项目中
- ❌ 需要人工操作

---

### 方式2：直接调用核心库（项目用）

**用途：** 集成到实际项目代码中

#### 2.1 基础一键调用

```python
from screen_capture import ScreenCapture

# 一键调用：自动选择最佳后端
capture = ScreenCapture(backend='auto', output_format='cv2')

# 捕获屏幕区域
frame = capture.grab(x=0, y=0, width=1920, height=1080)

# 使用帧数据（frame是numpy数组）
# ... 你的处理代码 ...

# 清理
capture.cleanup()
```

#### 2.2 指定DXGI后端

```python
# 明确使用DXGI（高性能）
capture = ScreenCapture(backend='dxgi', output_format='cv2')
frame = capture.grab(0, 0, 1920, 1080)
capture.cleanup()
```

#### 2.3 指定GDI后端

```python
# 明确使用GDI（兼容性）
capture = ScreenCapture(backend='gdi', output_format='cv2')
frame = capture.grab(0, 0, 1920, 1080)
capture.cleanup()
```

## 🎯 后端对比

### DXGI vs GDI

| 特性 | DXGI后端 | GDI后端 |
|------|----------|---------|
| **性能** | 60+ FPS | 60+ FPS |
| **依赖** | 需要mss库 | 仅需pywin32 |
| **系统要求** | Windows 8+ | 所有Windows |
| **线程安全** | ✅ (子线程创建) | ✅ (完全安全) |
| **实现** | mss库封装 | 纯ctypes |
| **窗口捕获** | ❌ 不支持 | ✅ 支持 |
| **推荐场景** | 高性能全屏捕获 | 需要窗口捕获 |

### 如何选择？

```python
# 推荐：使用auto自动选择
capture = ScreenCapture(backend='auto')
# 逻辑：优先DXGI，失败则回退GDI

# 明确需求：
# 1. 需要最高性能 → backend='dxgi'
# 2. 需要窗口捕获 → backend='gdi'
# 3. 最大兼容性   → backend='gdi'
# 4. 不确定       → backend='auto'
```

## 📦 一键调用模板

### 模板1：简单捕获

```python
from screen_capture import ScreenCapture

def quick_capture():
    """一键捕获屏幕"""
    capture = ScreenCapture(backend='auto', output_format='cv2')
    frame = capture.grab(0, 0, 1920, 1080)
    capture.cleanup()
    return frame

# 使用
frame = quick_capture()
```

### 模板2：连续捕获（游戏/直播）

```python
from screen_capture import ScreenCapture, PerformanceMonitor

def continuous_capture(duration=10):
    """连续捕获指定秒数"""
    capture = ScreenCapture(backend='auto', output_format='cv2')
    monitor = PerformanceMonitor()

    import time
    start_time = time.time()

    try:
        while time.time() - start_time < duration:
            monitor.start_frame()

            # 捕获帧
            frame = capture.grab(0, 0, 1920, 1080)

            # 处理帧（推流、保存等）
            # process_frame(frame)

            monitor.end_frame()

            # 控制帧率（60fps）
            time.sleep(1/60)

        # 打印统计
        stats = monitor.get_stats()
        print(f"平均FPS: {stats['fps']:.1f}")
        print(f"总帧数: {stats['total_frames']}")

    finally:
        capture.cleanup()

# 使用
continuous_capture(duration=5)
```

### 模板3：窗口捕获（仅GDI）

```python
from screen_capture import ScreenCapture

def capture_window(window_title):
    """捕获指定窗口"""
    capture = ScreenCapture(backend='gdi')  # 必须用GDI

    # 查找窗口
    hwnd = ScreenCapture.find_window(title=window_title, partial_match=True)
    if not hwnd:
        print(f"未找到窗口: {window_title}")
        return None

    # 获取窗口位置
    rect = ScreenCapture.get_window_rect(hwnd)

    # 捕获窗口区域
    frame = capture.grab(rect['x'], rect['y'], rect['width'], rect['height'])

    capture.cleanup()
    return frame

# 使用
frame = capture_window("我的游戏")
```

### 模板4：上下文管理器（推荐）

```python
from screen_capture import ScreenCapture

class CaptureContext:
    """上下文管理器，自动清理资源"""
    def __init__(self, backend='auto', output_format='cv2'):
        self.backend = backend
        self.output_format = output_format
        self.capture = None

    def __enter__(self):
        self.capture = ScreenCapture(
            backend=self.backend,
            output_format=self.output_format
        )
        return self.capture

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.capture:
            self.capture.cleanup()

# 使用（推荐方式）
with CaptureContext(backend='auto') as capture:
    frame = capture.grab(0, 0, 1920, 1080)
    # 自动cleanup，无需手动调用
```

## 🔧 实际项目集成示例

### 示例1：截图工具

```python
# screenshot_tool.py
from screen_capture import ScreenCapture
import cv2
from datetime import datetime

def take_screenshot(x=0, y=0, width=1920, height=1080, save_path=None):
    """截图并保存"""
    capture = ScreenCapture(backend='auto', output_format='cv2')

    try:
        # 捕获
        frame = capture.grab(x, y, width, height)

        # 生成文件名
        if save_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = f"screenshot_{timestamp}.png"

        # 保存
        cv2.imwrite(save_path, frame)
        print(f"截图已保存: {save_path}")

        return save_path

    finally:
        capture.cleanup()

# 使用
take_screenshot(0, 0, 1920, 1080)
```

### 示例2：游戏画面推流

```python
# game_streamer.py
from screen_capture import ScreenCapture, PerformanceMonitor
import time

class GameStreamer:
    """游戏推流器"""

    def __init__(self, x=0, y=0, width=1920, height=1080, fps=60):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.target_fps = fps
        self.is_running = False

    def start(self):
        """开始推流"""
        self.is_running = True
        capture = ScreenCapture(backend='auto', output_format='cv2')
        monitor = PerformanceMonitor()

        try:
            while self.is_running:
                monitor.start_frame()

                # 捕获帧
                frame = capture.grab(self.x, self.y, self.width, self.height)

                # 推流（你的推流代码）
                self.stream_frame(frame)

                monitor.end_frame()

                # 控制帧率
                time.sleep(1 / self.target_fps)

                # 每秒打印一次FPS
                stats = monitor.get_stats()
                if stats['total_frames'] % self.target_fps == 0:
                    print(f"FPS: {stats['fps']:.1f}")

        finally:
            capture.cleanup()
            print("推流已停止")

    def stream_frame(self, frame):
        """推流帧（替换为实际推流代码）"""
        # 示例：保存到文件
        # cv2.imwrite(f"frame_{time.time()}.jpg", frame)
        pass

    def stop(self):
        """停止推流"""
        self.is_running = False

# 使用
streamer = GameStreamer(x=0, y=0, width=1920, height=1080, fps=60)
streamer.start()
```

### 示例3：多线程捕获（注意事项）

```python
# multi_thread_capture.py
import threading
from screen_capture import ScreenCapture

def capture_worker(worker_id, x, y, width, height):
    """
    工作线程：在子线程中创建ScreenCapture实例
    ⚠️ 重要：必须在子线程中创建实例（TLS问题）
    """
    # ✅ 正确：在子线程中创建
    capture = ScreenCapture(backend='auto', output_format='cv2')

    try:
        for i in range(10):
            frame = capture.grab(x, y, width, height)
            print(f"线程{worker_id}: 捕获第{i+1}帧")
    finally:
        capture.cleanup()

# ❌ 错误示例：主线程创建，子线程使用
# capture = ScreenCapture(backend='dxgi')  # 主线程创建
# threading.Thread(target=lambda: capture.grab(0, 0, 800, 600)).start()  # 会报错！

# ✅ 正确示例：子线程创建和使用
threads = []
for i in range(3):
    t = threading.Thread(
        target=capture_worker,
        args=(i, 0, 0, 800, 600)
    )
    t.start()
    threads.append(t)

for t in threads:
    t.join()

print("所有线程完成")
```

## ⚠️ 重要注意事项

### 线程安全规则

```python
# ✅ 规则1：单线程使用 - 完全安全
capture = ScreenCapture(backend='auto')
frame = capture.grab(0, 0, 1920, 1080)
capture.cleanup()

# ✅ 规则2：多线程 - 每个线程创建自己的实例
def thread_worker():
    capture = ScreenCapture(backend='auto')  # 在本线程创建
    frame = capture.grab(0, 0, 1920, 1080)
    capture.cleanup()

threading.Thread(target=thread_worker).start()

# ❌ 错误：跨线程共享实例（DXGI会报TLS错误）
capture = ScreenCapture(backend='dxgi')  # 主线程创建
def worker():
    frame = capture.grab(0, 0, 1920, 1080)  # 子线程使用 - 报错！
threading.Thread(target=worker).start()
```

### 后端选择建议

```python
# 场景1：不确定用哪个 → auto
capture = ScreenCapture(backend='auto')

# 场景2：需要最高性能 + Windows 8+ → dxgi
capture = ScreenCapture(backend='dxgi')

# 场景3：需要窗口捕获 → gdi
capture = ScreenCapture(backend='gdi')

# 场景4：最大兼容性（支持XP） → gdi
capture = ScreenCapture(backend='gdi')
```

## 🎯 快速决策树

```
开始
  │
  ├─ 需要测试/演示？
  │   └─ Yes → 使用 GUI工具 (python screen_capture_gui.py)
  │
  ├─ 需要集成到代码？
  │   │
  │   ├─ 单线程使用？
  │   │   └─ Yes → ScreenCapture(backend='auto')
  │   │
  │   ├─ 多线程使用？
  │   │   └─ Yes → 每个线程创建自己的实例
  │   │
  │   ├─ 需要窗口捕获？
  │   │   └─ Yes → ScreenCapture(backend='gdi')
  │   │
  │   └─ 追求性能？
  │       └─ Yes → ScreenCapture(backend='dxgi')
  │
  └─ 推荐默认：ScreenCapture(backend='auto')
```

## 📝 总结

### GUI工具

- **是什么：** 可视化测试界面
- **用途：** 快速测试、参数调优
- **启动：** `python screen_capture_gui.py`

### DXGI/GDI后端

- **是什么：** 核心库的两种捕获方式
- **用途：** 集成到实际项目代码
- **调用：** `ScreenCapture(backend='dxgi'|'gdi'|'auto')`

### 一键调用示例

```python
# 最简单的一键调用
from screen_capture import ScreenCapture

capture = ScreenCapture(backend='auto')
frame = capture.grab(0, 0, 1920, 1080)
capture.cleanup()

# 就这么简单！
```
