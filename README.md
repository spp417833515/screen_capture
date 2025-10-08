# Screen Capture - 高性能屏幕捕获库

一个专为游戏直播和屏幕录制设计的Python屏幕捕获库，具有极高性能、线程安全且不易被游戏检测。

## ✨ 主要特性

- **🚀 极高性能**
  - DXGI后端: 60+ FPS（基于mss库）
  - GDI后端: 60+ FPS（纯ctypes实现）

- **🔒 安全可靠**
  - 使用系统级API（DXGI Desktop Duplication / GDI BitBlt）
  - 不注入游戏进程
  - 不易被反作弊系统检测

- **🧵 线程安全**
  - GDI后端完全重写，使用纯ctypes
  - 移除win32ui依赖，消除线程本地存储问题
  - 支持多线程并发捕获

- **🎯 功能丰富**
  - 支持多显示器
  - 窗口管理（枚举、定位、查找）
  - 多种输出格式（cv2/numpy/PIL）
  - 性能监控工具

- **💡 易于使用**
  - 简洁的API设计
  - 自动后端选择
  - 完整的代码示例

- **🎨 可视化测试工具**
  - GUI图形界面
  - 实时预览（tkinter Canvas，线程安全）
  - 参数快速配置
  - 快捷键支持

## 📦 安装

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 必需依赖

- `numpy` - 图像数组处理
- `pywin32` - Windows API调用（win32gui, win32api等）

### 3. 可选依赖

- `mss` - DXGI高性能后端（推荐安装）
- `opencv-python` - 用于cv2格式和图像处理
- `Pillow` - 用于PIL格式输出和GUI预览

## 🚀 快速开始

### 基础使用

```python
from screen_capture import ScreenCapture

# 初始化（自动选择最佳后端）
capture = ScreenCapture(backend='auto', output_format='cv2')

# 捕获整个屏幕
frame = capture.grab_screen()

# 捕获指定区域
frame = capture.grab(x=0, y=0, width=1920, height=1080)

# 清理资源
capture.cleanup()
```

### 窗口捕获

```python
# 获取窗口列表
windows = ScreenCapture.get_windows()
for win in windows:
    print(f"{win['title']} - {win['hwnd']}")

# 查找窗口
hwnd = ScreenCapture.find_window(title="游戏标题", partial_match=True)

# 获取窗口位置
rect = ScreenCapture.get_window_rect(hwnd)

# 捕获窗口（800x600区域）
frame = capture.grab(rect['x'], rect['y'], 800, 600)
```

### 游戏直播场景

```python
from screen_capture import ScreenCapture, PerformanceMonitor

# 初始化DXGI后端（最高性能）
capture = ScreenCapture(backend='dxgi', output_format='cv2')

# 性能监控
monitor = PerformanceMonitor()

while True:
    monitor.start_frame()

    # 捕获帧
    frame = capture.grab(0, 0, 1920, 1080)

    # 推流或处理
    # your_stream.write(frame)

    monitor.end_frame()

    # 显示统计
    stats = monitor.get_stats()
    print(f"FPS: {stats['fps']:.1f}, 帧时间: {stats['avg_frame_time_ms']:.2f}ms")
```

## 🎨 GUI可视化测试工具

启动图形界面进行快速测试：

```bash
python screen_capture_gui.py
```

**功能特性：**
- ✅ 可视化参数配置（位置、尺寸、后端、FPS）
- ✅ 窗口列表选择，自动填充参数
- ✅ 实时预览捕获画面（tkinter Canvas显示）
- ✅ FPS性能监控
- ✅ 一键保存截图
- ✅ 快捷键支持（Q/ESC停止、S截图）
- ✅ 预设分辨率（1080p/720p/480p）

**使用场景：**
- 快速测试不同参数和后端
- 验证窗口捕获效果
- 性能基准测试
- 功能演示

**技术特点：**
- 线程安全设计：捕获在子线程，显示在主线程
- 使用queue.Queue传递帧数据
- PIL + tkinter Canvas显示，避免OpenCV线程问题

## 📚 API文档

### ScreenCapture

主接口类，用于屏幕捕获。

#### 初始化

```python
ScreenCapture(backend='auto', output_format='cv2', monitor_index=0)
```

**参数：**
- `backend` (str): 捕获后端
  - `'auto'` - 自动选择（优先DXGI，失败回退GDI）
  - `'dxgi'` - 高性能DXGI后端（需要mss库）
  - `'gdi'` - 兼容性GDI后端（无额外依赖，线程安全）

- `output_format` (str): 输出格式
  - `'cv2'` - numpy数组，BGR格式（兼容OpenCV）
  - `'numpy'` - numpy数组，RGB格式
  - `'pil'` - PIL.Image对象

- `monitor_index` (int): 显示器索引（0为主显示器）

#### 核心方法

##### grab(x, y, width, height)
捕获屏幕指定区域。

**参数：**
- `x, y` (int): 起始坐标（相对于监视器左上角）
- `width, height` (int): 宽度和高度（None表示到屏幕边缘）

**返回：** 图像数据（格式取决于output_format）

**示例：**
```python
# 捕获(100, 100)位置的800x600区域
frame = capture.grab(100, 100, 800, 600)
```

##### grab_screen()
捕获整个屏幕。

**返回：** 全屏图像数据

##### grab_window(hwnd, client_area=False)
捕获指定窗口。

**参数：**
- `hwnd` (int): 窗口句柄
- `client_area` (bool): 是否仅捕获客户区（不包括边框和标题栏）

**注意：** 此方法仅GDI后端支持

#### 静态方法（窗口管理）

##### get_windows(visible_only=True, filter_empty=True)
获取所有窗口列表。

**返回：** 窗口信息列表
```python
[
    {
        'hwnd': 12345,
        'title': '窗口标题',
        'pid': 6789,
        'class_name': 'WindowClass'
    },
    ...
]
```

##### find_window(title=None, class_name=None, partial_match=True)
查找窗口。

**参数：**
- `title` (str): 窗口标题（支持部分匹配）
- `class_name` (str): 窗口类名
- `partial_match` (bool): 是否部分匹配

**返回：** 窗口句柄（未找到返回None）

##### get_window_rect(hwnd)
获取窗口位置和尺寸。

**返回：** 字典 `{'x', 'y', 'width', 'height'}`

### PerformanceMonitor

性能监控工具。

```python
from screen_capture import PerformanceMonitor

monitor = PerformanceMonitor()

monitor.start_frame()
# ... 捕获操作 ...
monitor.end_frame()

# 获取统计数据
stats = monitor.get_stats()
print(f"FPS: {stats['fps']:.1f}")
print(f"平均帧时间: {stats['avg_frame_time_ms']:.2f}ms")
print(f"总帧数: {stats['total_frames']}")
```

### FrameBuffer

帧率控制工具。

```python
from screen_capture import FrameBuffer

buffer = FrameBuffer(target_fps=60)

while True:
    if buffer.should_capture():
        # 捕获新帧
        frame = capture.grab(0, 0, 1920, 1080)
        # 处理帧...
```

## ⚡ 性能表现

测试环境：3440x1440显示器，捕获800x600区域

| 后端 | 实现方式 | FPS | 帧时间 | CPU占用 | 线程安全 |
|------|---------|-----|--------|---------|----------|
| DXGI | mss库 | 60+ | ~16ms | 低 | ✅ |
| GDI  | 纯ctypes | 60+ | ~16ms | 低 | ✅ |

**说明：**
- 两种后端性能接近，都能稳定达到60fps
- DXGI需要Windows 8+和mss库
- GDI兼容所有Windows版本，无额外依赖
- 建议使用`backend='auto'`自动选择

## 🔐 安全性说明

### 为什么不容易被检测？

1. **系统级API** - 使用Windows官方API，游戏无法区分正常系统调用
2. **无进程注入** - 不hook游戏进程，不修改游戏内存
3. **只读操作** - 仅读取屏幕/显存数据，无任何写入操作
4. **无驱动级操作** - 不使用内核驱动

### 建议

- ✅ 使用DXGI或GDI后端（都是系统API）
- ✅ 捕获频率 ≤ 60fps
- ✅ 仅捕获需要的区域
- ❌ 避免频繁枚举窗口
- ❌ 不要使用OBS虚拟摄像头等可能被检测的工具

## 🛠️ 技术细节

### DXGI Backend（基于mss）

- **实现：** 使用mss库封装Windows Desktop Duplication API
- **原理：** GPU直接复制显存数据，零拷贝
- **优点：**
  - GPU加速，性能优异
  - 系统级API，安全性高
  - mss处理了所有COM接口复杂性
- **限制：**
  - 需要Windows 8或更高版本
  - 需要安装mss库
  - 不支持grab_window()方法

### GDI Backend（纯ctypes）

- **实现：** 纯ctypes调用Windows GDI API（BitBlt, GetDIBits）
- **原理：** 通过设备上下文复制屏幕位图
- **优点：**
  - 兼容所有Windows版本
  - 无额外依赖（仅需pywin32）
  - 完全线程安全（重写移除win32ui）
  - 支持窗口捕获
- **技术亮点：**
  - 手动定义BITMAPINFO结构体
  - 使用cast()正确转换指针类型
  - 完全移除win32ui的TLS问题

**线程安全重写：**
```python
# 使用纯ctypes实现线程安全的GetDIBits调用
from ctypes import windll, cast, byref, POINTER
from ctypes.wintypes import LPVOID

gdi32 = windll.gdi32
gdi32.GetDIBits(
    hdc_mem, hbitmap, 0, height,
    cast(buffer.ctypes.data, LPVOID),  # 关键：正确的指针类型转换
    byref(bmi), DIB_RGB_COLORS
)
```

## ❓ 常见问题

### Q: 如何选择后端？
**A:** 推荐使用`backend='auto'`自动选择：
- 如果安装了mss，自动使用DXGI
- 否则回退到GDI
- 两者性能接近，都能达到60fps

### Q: DXGI初始化失败？
**A:** 确保：
1. Windows 8或更高版本
2. 已安装mss：`pip install mss`
3. 或者使用`backend='gdi'`作为替代

### Q: 如何提高性能？
**A:**
1. 仅捕获需要的区域（而非全屏）
2. 使用cv2输出格式（避免格式转换）
3. 控制捕获频率（60fps足够，使用FrameBuffer）
4. 避免在捕获循环中进行重量级处理

### Q: GUI捕获报错？
**A:** 新版本GUI已完全修复线程安全问题：
- 使用tkinter Canvas替代cv2.imshow
- 捕获在子线程，显示在主线程
- 使用queue传递帧数据
- 如仍有问题，请检查Python和依赖版本

### Q: 会被游戏检测吗？
**A:**
- DXGI和GDI都使用系统级API，理论上不会被检测
- 不保证所有反作弊都无法检测
- **建议仅用于学习和合法用途**

### Q: 支持Linux/Mac吗？
**A:** 不支持。本库专为Windows设计，使用Windows特定API。

## 📁 项目结构

```
obsFlow/
├── screen_capture/              # 核心库
│   ├── __init__.py             # 导出主要类
│   ├── core.py                 # ScreenCapture主类
│   ├── window.py               # WindowManager窗口管理
│   ├── utils.py                # PerformanceMonitor等工具
│   └── backends/               # 后端实现
│       ├── __init__.py
│       ├── dxgi.py            # DXGI后端（基于mss）
│       └── gdi.py             # GDI后端（纯ctypes，线程安全）
├── screen_capture_gui.py       # GUI测试工具
├── requirements.txt            # 依赖配置
└── README.md                   # 本文档
```

## 📝 更新日志

### 2025-01-08 - 重大更新

**🔧 线程安全完全修复：**
- GDI后端完全重写，使用纯ctypes实现
- 移除win32ui依赖，消除线程本地存储(TLS)问题
- 手动定义BITMAPINFO/BITMAPINFOHEADER结构体
- 所有方法均线程安全：grab(), grab_window(), grab_client_area()
- 通过多线程并发测试验证

**🎨 GUI线程安全重构：**
- 移除cv2.imshow（Windows线程不兼容）
- 使用tkinter Canvas + PIL显示预览
- 队列传递帧数据，主线程更新显示
- 添加独立预览窗口，支持快捷键

**📦 项目清理：**
- 删除所有测试脚本
- 合并分散的文档到统一README
- 简化项目结构

### 初始版本

**✨ 核心功能：**
- 双后端架构（DXGI + GDI）
- 多显示器支持
- 窗口管理工具
- 性能监控
- GUI测试工具

## 📄 许可证

本项目仅供学习研究使用。使用本库时请遵守相关法律法规和游戏服务条款。

## 🙏 鸣谢

- Microsoft Windows Desktop Duplication API
- [mss](https://github.com/BoboTiG/python-mss) - 优秀的DXGI封装库
- [PyWin32](https://github.com/mhammond/pywin32) - Windows API绑定

---

**⚠️ 免责声明：** 本库仅供学习和合法用途使用。使用者需自行承担使用本库的风险和责任。作者不对任何使用本库导致的后果负责。
