"""
Screen Capture GUI - 可视化测试工具
使用tkinter Canvas显示预览，支持线程安全
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
import queue
from PIL import Image, ImageTk
import cv2
from datetime import datetime

from screen_capture import ScreenCapture, PerformanceMonitor


class PreviewWindow:
    """预览窗口类 - 在独立窗口显示捕获画面"""

    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Screen Capture Preview")
        self.window.geometry("800x600")

        # 创建Canvas用于显示图像
        self.canvas = tk.Canvas(self.window, bg="black")
        self.canvas.pack(fill="both", expand=True)

        # 提示文本
        self.info_label = tk.Label(self.window, text="快捷键: Q/ESC-停止  S-保存",
                                   bg="black", fg="white", font=("Arial", 10))
        self.info_label.pack(side="bottom", fill="x")

        # 当前显示的图像引用（防止被垃圾回收）
        self.photo_image = None

        # 绑定键盘事件
        self.window.bind('<KeyPress-q>', lambda e: self.on_key('q'))
        self.window.bind('<KeyPress-s>', lambda e: self.on_key('s'))
        self.window.bind('<Escape>', lambda e: self.on_key('esc'))
        self.window.focus_set()

        # 回调函数
        self.on_close_callback = None
        self.on_save_callback = None

        # 绑定关闭事件
        self.window.protocol("WM_DELETE_WINDOW", self.close)

    def on_key(self, key):
        """处理快捷键"""
        if key in ['q', 'esc']:
            if self.on_close_callback:
                self.on_close_callback()
        elif key == 's':
            if self.on_save_callback:
                self.on_save_callback()

    def update_frame(self, frame_bgr):
        """更新显示的帧（BGR格式numpy数组）"""
        try:
            # BGR转RGB
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

            # 转换为PIL Image
            image = Image.fromarray(frame_rgb)

            # 计算缩放以适应窗口
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()

            # 首次显示时canvas大小可能为1，使用窗口大小
            if canvas_width <= 1:
                canvas_width = 800
            if canvas_height <= 1:
                canvas_height = 600

            # 计算缩放比例
            scale_w = canvas_width / image.width
            scale_h = canvas_height / image.height
            scale = min(scale_w, scale_h)

            # 缩放图像
            if scale < 1:
                new_width = int(image.width * scale)
                new_height = int(image.height * scale)
                image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

            # 转换为PhotoImage
            self.photo_image = ImageTk.PhotoImage(image)

            # 在Canvas中心显示
            self.canvas.delete("all")
            x = canvas_width // 2
            y = canvas_height // 2
            self.canvas.create_image(x, y, image=self.photo_image, anchor="center")

        except Exception as e:
            print(f"预览更新错误: {e}")

    def close(self):
        """关闭窗口"""
        try:
            self.window.destroy()
        except:
            pass

    def is_alive(self):
        """检查窗口是否还存在"""
        try:
            return self.window.winfo_exists()
        except:
            return False


class CaptureGUI:
    """屏幕捕获GUI主类"""

    def __init__(self, root):
        self.root = root
        self.root.title("Screen Capture 实时测试工具")
        self.root.geometry("600x580")
        self.root.resizable(False, False)

        # 捕获相关
        self.is_capturing = False
        self.capture_thread = None
        self.current_frame = None

        # 捕获配置（传递给子线程）
        self.capture_config = {
            'backend': None,
            'output_format': None
        }

        # 预览窗口
        self.preview_window = None

        # 帧队列（用于线程间传递图像）
        self.frame_queue = queue.Queue(maxsize=2)

        # 窗口列表缓存
        self.windows_cache = []

        # 创建UI
        self.create_widgets()

        # 绑定关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        """创建UI控件"""
        # ===== 1. 捕获设置区 =====
        settings_frame = tk.LabelFrame(self.root, text="捕获设置", padx=10, pady=10)
        settings_frame.pack(fill="x", padx=10, pady=5)

        # 位置设置
        pos_frame = tk.Frame(settings_frame)
        pos_frame.pack(fill="x", pady=2)

        tk.Label(pos_frame, text="起始X:", width=8).pack(side="left")
        self.x_var = tk.StringVar(value="100")
        tk.Entry(pos_frame, textvariable=self.x_var, width=10).pack(side="left", padx=5)

        tk.Label(pos_frame, text="起始Y:", width=8).pack(side="left", padx=(20, 0))
        self.y_var = tk.StringVar(value="100")
        tk.Entry(pos_frame, textvariable=self.y_var, width=10).pack(side="left", padx=5)

        # 尺寸设置
        size_frame = tk.Frame(settings_frame)
        size_frame.pack(fill="x", pady=2)

        tk.Label(size_frame, text="宽度:", width=8).pack(side="left")
        self.width_var = tk.StringVar(value="800")
        tk.Entry(size_frame, textvariable=self.width_var, width=10).pack(side="left", padx=5)

        tk.Label(size_frame, text="高度:", width=8).pack(side="left", padx=(20, 0))
        self.height_var = tk.StringVar(value="600")
        tk.Entry(size_frame, textvariable=self.height_var, width=10).pack(side="left", padx=5)

        # ===== 2. 后端设置区 =====
        backend_frame = tk.LabelFrame(self.root, text="后端设置", padx=10, pady=10)
        backend_frame.pack(fill="x", padx=10, pady=5)

        options_frame = tk.Frame(backend_frame)
        options_frame.pack(fill="x")

        tk.Label(options_frame, text="后端:", width=8).pack(side="left")
        self.backend_var = tk.StringVar(value="auto")
        backend_combo = ttk.Combobox(options_frame, textvariable=self.backend_var,
                                     values=["auto", "dxgi", "gdi"], width=10, state="readonly")
        backend_combo.pack(side="left", padx=5)

        tk.Label(options_frame, text="格式:", width=8).pack(side="left", padx=(20, 0))
        self.format_var = tk.StringVar(value="cv2")
        format_combo = ttk.Combobox(options_frame, textvariable=self.format_var,
                                    values=["cv2", "numpy", "pil"], width=10, state="readonly")
        format_combo.pack(side="left", padx=5)

        tk.Label(options_frame, text="目标FPS:", width=10).pack(side="left", padx=(20, 0))
        self.fps_var = tk.StringVar(value="30")
        tk.Entry(options_frame, textvariable=self.fps_var, width=8).pack(side="left", padx=5)

        # ===== 3. 预设分辨率 =====
        preset_frame = tk.Frame(backend_frame)
        preset_frame.pack(fill="x", pady=(10, 0))

        tk.Label(preset_frame, text="预设:", width=8).pack(side="left")
        tk.Button(preset_frame, text="1080p", command=lambda: self.set_preset(1920, 1080)).pack(side="left", padx=2)
        tk.Button(preset_frame, text="720p", command=lambda: self.set_preset(1280, 720)).pack(side="left", padx=2)
        tk.Button(preset_frame, text="480p", command=lambda: self.set_preset(854, 480)).pack(side="left", padx=2)

        # ===== 4. 控制按钮区 =====
        control_frame = tk.LabelFrame(self.root, text="控制", padx=10, pady=10)
        control_frame.pack(fill="x", padx=10, pady=5)

        btn_frame = tk.Frame(control_frame)
        btn_frame.pack()

        self.start_btn = tk.Button(btn_frame, text="开始捕获", command=self.start_capture,
                                   bg="#4CAF50", fg="white", width=12)
        self.start_btn.pack(side="left", padx=5)

        self.stop_btn = tk.Button(btn_frame, text="停止捕获", command=self.stop_capture,
                                  bg="#f44336", fg="white", width=12, state="disabled")
        self.stop_btn.pack(side="left", padx=5)

        self.save_btn = tk.Button(btn_frame, text="保存截图", command=self.save_screenshot,
                                  bg="#2196F3", fg="white", width=12, state="disabled")
        self.save_btn.pack(side="left", padx=5)

        # ===== 5. 状态信息区 =====
        status_frame = tk.LabelFrame(self.root, text="状态信息", padx=10, pady=10)
        status_frame.pack(fill="x", padx=10, pady=5)

        self.status_label = tk.Label(status_frame, text="状态: 就绪", anchor="w")
        self.status_label.pack(fill="x")

        self.fps_label = tk.Label(status_frame, text="FPS: 0.0  |  帧时间: 0.00ms", anchor="w")
        self.fps_label.pack(fill="x")

        self.frame_label = tk.Label(status_frame, text="捕获帧数: 0", anchor="w")
        self.frame_label.pack(fill="x")

        # ===== 6. 窗口选择区 =====
        window_frame = tk.LabelFrame(self.root, text="快捷操作", padx=10, pady=10)
        window_frame.pack(fill="x", padx=10, pady=5)

        win_frame = tk.Frame(window_frame)
        win_frame.pack(fill="x")

        tk.Button(win_frame, text="刷新窗口列表", command=self.refresh_windows).pack(side="left", padx=5)

        self.window_var = tk.StringVar()
        self.window_combo = ttk.Combobox(win_frame, textvariable=self.window_var,
                                        width=30, state="readonly")
        self.window_combo.pack(side="left", padx=5, fill="x", expand=True)

        tk.Button(win_frame, text="选择窗口", command=self.select_window).pack(side="left", padx=5)

        # 初始刷新窗口列表
        self.refresh_windows()

    def set_preset(self, width, height):
        """设置预设分辨率"""
        self.width_var.set(str(width))
        self.height_var.set(str(height))

    def refresh_windows(self):
        """刷新窗口列表"""
        try:
            windows = ScreenCapture.get_windows()
            self.windows_cache = windows

            # 更新下拉列表
            window_titles = [f"[{w['hwnd']}] {w['title'][:40]}" for w in windows]
            self.window_combo['values'] = window_titles

            if window_titles:
                self.window_combo.current(0)

        except Exception as e:
            messagebox.showerror("错误", f"刷新窗口列表失败: {e}")

    def select_window(self):
        """选择窗口并自动填充参数"""
        try:
            selected_idx = self.window_combo.current()
            if selected_idx < 0:
                messagebox.showwarning("提示", "请先选择一个窗口")
                return

            # 获取窗口信息
            window = self.windows_cache[selected_idx]
            hwnd = window['hwnd']

            # 获取窗口区域
            rect = ScreenCapture.get_window_rect(hwnd)

            # 填充到输入框
            self.x_var.set(str(rect['x']))
            self.y_var.set(str(rect['y']))
            self.width_var.set(str(rect['width']))
            self.height_var.set(str(rect['height']))

            messagebox.showinfo("成功", f"已自动填充窗口区域:\n"
                                       f"位置: ({rect['x']}, {rect['y']})\n"
                                       f"尺寸: {rect['width']}x{rect['height']}")

        except Exception as e:
            messagebox.showerror("错误", f"获取窗口区域失败: {e}")

    def start_capture(self):
        """开始捕获"""
        try:
            # 获取参数
            x = int(self.x_var.get())
            y = int(self.y_var.get())
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            backend = self.backend_var.get()
            output_format = self.format_var.get()

            # 参数验证
            if width <= 0 or height <= 0:
                messagebox.showerror("错误", "宽度和高度必须大于0")
                return

            # 保存配置（传递给子线程）
            self.capture_config['backend'] = backend
            self.capture_config['output_format'] = output_format

            # 清空帧队列
            while not self.frame_queue.empty():
                try:
                    self.frame_queue.get_nowait()
                except:
                    break

            # 创建预览窗口
            self.preview_window = PreviewWindow(self.root)
            self.preview_window.on_close_callback = self.stop_capture
            self.preview_window.on_save_callback = self.save_screenshot

            # 更新UI状态
            self.is_capturing = True
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            self.save_btn.config(state="normal")
            self.status_label.config(text=f"状态: 捕获中 [{backend}]")

            # 启动捕获线程（在子线程中创建ScreenCapture实例）
            self.capture_thread = threading.Thread(
                target=self.capture_loop,
                args=(x, y, width, height, backend, output_format),
                daemon=True
            )
            self.capture_thread.start()

            # 启动显示更新
            self.update_preview()

        except ValueError:
            messagebox.showerror("错误", "参数必须是有效的数字")
        except Exception as e:
            messagebox.showerror("错误", f"启动捕获失败: {e}")
            import traceback
            traceback.print_exc()

    def stop_capture(self):
        """停止捕获"""
        self.is_capturing = False

        # 等待线程结束（子线程会自己cleanup）
        if self.capture_thread:
            self.capture_thread.join(timeout=2)

        # 关闭预览窗口
        if self.preview_window:
            self.preview_window.close()
            self.preview_window = None

        # 更新UI状态
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.save_btn.config(state="disabled")
        self.status_label.config(text="状态: 已停止")

    def capture_loop(self, x, y, width, height, backend, output_format):
        """捕获循环（在独立线程中运行）"""
        capture = None
        try:
            # ✅ 在子线程中创建ScreenCapture实例（解决TLS问题）
            capture = ScreenCapture(backend=backend, output_format=output_format)
            monitor = PerformanceMonitor()

            # 获取实际使用的后端名称
            actual_backend = capture.backend_name
            self.root.after(0, lambda: self.status_label.config(
                text=f"状态: 捕获中 [{actual_backend}]"
            ))

            target_fps = int(self.fps_var.get())
            frame_interval = 1.0 / target_fps

            while self.is_capturing:
                # 计算帧时间
                monitor.start_frame()

                # 捕获帧
                frame = capture.grab(x, y, width, height)
                self.current_frame = frame

                monitor.end_frame()

                # 添加信息叠加
                stats = monitor.get_stats()
                display_frame = frame.copy()
                cv2.putText(display_frame, f"FPS: {stats['fps']:.1f}",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(display_frame, f"Frame Time: {stats['avg_frame_time_ms']:.2f}ms",
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                # 将帧放入队列（非阻塞）
                try:
                    self.frame_queue.put_nowait((display_frame, stats))
                except queue.Full:
                    # 队列满，丢弃最老的帧
                    try:
                        self.frame_queue.get_nowait()
                        self.frame_queue.put_nowait((display_frame, stats))
                    except:
                        pass

                # 控制帧率
                time.sleep(max(0, frame_interval - monitor.frame_times[-1] if monitor.frame_times else 0))

        except Exception as e:
            print(f"捕获线程错误: {e}")
            import traceback
            traceback.print_exc()
            self.is_capturing = False
            self.root.after(0, lambda: messagebox.showerror("错误", f"捕获过程出错: {e}"))
            self.root.after(0, self.stop_capture)
        finally:
            # 清理资源
            if capture:
                capture.cleanup()

    def update_preview(self):
        """更新预览显示（在主线程中运行）"""
        if not self.is_capturing:
            return

        try:
            # 从队列获取帧
            if not self.frame_queue.empty():
                frame, stats = self.frame_queue.get_nowait()

                # 更新预览窗口
                if self.preview_window and self.preview_window.is_alive():
                    self.preview_window.update_frame(frame)

                # 更新状态
                self.update_status(stats)

            # 继续更新（30fps）
            self.root.after(33, self.update_preview)

        except Exception as e:
            print(f"预览更新错误: {e}")
            if self.is_capturing:
                self.root.after(33, self.update_preview)

    def update_status(self, stats):
        """更新状态显示"""
        self.fps_label.config(
            text=f"FPS: {stats['fps']:.1f}  |  帧时间: {stats['avg_frame_time_ms']:.2f}ms"
        )
        self.frame_label.config(text=f"捕获帧数: {stats['total_frames']}")

    def save_screenshot(self):
        """保存截图"""
        if self.current_frame is None:
            messagebox.showwarning("提示", "没有可保存的图像")
            return

        try:
            # 生成默认文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            default_name = f"screenshot_{timestamp}.png"

            # 打开保存对话框
            filename = filedialog.asksaveasfilename(
                defaultextension=".png",
                initialfile=default_name,
                filetypes=[
                    ("PNG图像", "*.png"),
                    ("JPEG图像", "*.jpg"),
                    ("所有文件", "*.*")
                ]
            )

            if filename:
                cv2.imwrite(filename, self.current_frame)
                messagebox.showinfo("成功", f"截图已保存到:\n{filename}")

        except Exception as e:
            messagebox.showerror("错误", f"保存截图失败: {e}")

    def on_closing(self):
        """关闭窗口时的处理"""
        if self.is_capturing:
            self.stop_capture()
        self.root.destroy()


def main():
    """主函数"""
    print("="*60)
    print("Screen Capture GUI 测试工具")
    print("="*60)
    print("\n功能说明:")
    print("  1. 在界面中设置捕获区域（X, Y, 宽度, 高度）")
    print("  2. 选择后端（auto/dxgi/gdi）")
    print("  3. 点击'开始捕获'进行实时预览")
    print("  4. 或使用'窗口选择'自动填充参数")
    print("\n快捷键:")
    print("  Q/ESC - 停止捕获")
    print("  S     - 保存截图")
    print("\n预设分辨率:")
    print("  1080p - 1920x1080")
    print("  720p  - 1280x720")
    print("  480p  - 854x480")
    print("\n" + "="*60 + "\n")

    root = tk.Tk()
    app = CaptureGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
