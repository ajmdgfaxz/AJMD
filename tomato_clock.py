"""
🍅 桌面番茄钟 (Tomato Clock)
一个功能完整的 Pomodoro 计时器桌面应用

功能:
- 番茄工作法计时（工作/短休息/长休息）
- 圆形进度动画
- 完成统计（每日/累计）
- 自定义时间设置
- 声音通知
- 系统托盘
"""

import tkinter as tk
from tkinter import ttk, font
import math
import json
import os
import time as time_module
from datetime import datetime, date
import threading


# ============================================================
# 配置
# ============================================================

APP_NAME = "TomatoClock"
APP_TITLE = "🍅 番茄钟"

# 默认时间（秒）
DEFAULT_WORK_TIME = 25 * 60
DEFAULT_SHORT_BREAK = 5 * 60
DEFAULT_LONG_BREAK = 15 * 60
DEFAULT_LONG_BREAK_INTERVAL = 4  # 每 N 个番茄后长休息

# 颜色方案
COLORS = {
    "work": {
        "primary": "#E74C3C",
        "secondary": "#FADBD8",
        "bg": "#FFF5F5",
        "text": "#C0392B",
        "light": "#FDEDEC",
    },
    "short_break": {
        "primary": "#2ECC71",
        "secondary": "#D5F5E3",
        "bg": "#F0FFF4",
        "text": "#27AE60",
        "light": "#E8F8F5",
    },
    "long_break": {
        "primary": "#3498DB",
        "secondary": "#D6EAF8",
        "bg": "#F0F8FF",
        "text": "#2980B9",
        "light": "#EBF5FB",
    },
    "neutral": {
        "primary": "#7F8C8D",
        "secondary": "#EAECEE",
        "bg": "#FAFAFA",
        "text": "#2C3E50",
        "light": "#F4F6F7",
    },
}

# 获取数据目录
def get_data_dir():
    """获取应用数据存储目录"""
    if os.name == "nt":  # Windows
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    elif sys.platform == "darwin":  # macOS
        base = os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    else:  # Linux
        base = os.environ.get("XDG_DATA_HOME", os.path.join(os.path.expanduser("~"), ".local", "share"))

    data_dir = os.path.join(base, APP_NAME)
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


# ============================================================
# 设置管理器
# ============================================================

class SettingsManager:
    """管理应用设置和统计数据"""

    def __init__(self):
        self.data_dir = get_data_dir()
        self.settings_file = os.path.join(self.data_dir, "settings.json")
        self.stats_file = os.path.join(self.data_dir, "stats.json")
        self.settings = self._load_settings()
        self.stats = self._load_stats()

    def _load_settings(self):
        """加载设置"""
        defaults = {
            "work_time": DEFAULT_WORK_TIME,
            "short_break": DEFAULT_SHORT_BREAK,
            "long_break": DEFAULT_LONG_BREAK,
            "long_break_interval": DEFAULT_LONG_BREAK_INTERVAL,
            "auto_start_break": False,
            "auto_start_work": False,
            "sound_enabled": True,
            "always_on_top": False,
        }
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    defaults.update(loaded)
        except (json.JSONDecodeError, IOError):
            pass
        return defaults

    def save_settings(self):
        """保存设置"""
        try:
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except IOError:
            pass

    def _load_stats(self):
        """加载统计数据"""
        defaults = {
            "total_completed": 0,
            "daily_stats": {},
            "today": str(date.today()),
            "today_count": 0,
            "total_work_seconds": 0,
        }
        try:
            if os.path.exists(self.stats_file):
                with open(self.stats_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    defaults.update(loaded)
        except (json.JSONDecodeError, IOError):
            pass

        # 检查是否是同一天
        today = str(date.today())
        if defaults.get("today") != today:
            defaults["today"] = today
            defaults["today_count"] = 0

        return defaults

    def save_stats(self):
        """保存统计数据"""
        try:
            with open(self.stats_file, "w", encoding="utf-8") as f:
                json.dump(self.stats, f, indent=2, ensure_ascii=False)
        except IOError:
            pass

    def record_completion(self, work_seconds):
        """记录一个番茄完成"""
        self.stats["total_completed"] += 1
        self.stats["today_count"] += 1
        self.stats["today"] = str(date.today())
        self.stats["total_work_seconds"] += work_seconds

        # 更新日统计
        today = str(date.today())
        if today not in self.stats["daily_stats"]:
            self.stats["daily_stats"][today] = 0
        self.stats["daily_stats"][today] = self.stats.get("daily_stats", {}).get(today, 0) + 1

        self.save_stats()

    @property
    def work_time(self):
        return self.settings.get("work_time", DEFAULT_WORK_TIME)

    @property
    def short_break(self):
        return self.settings.get("short_break", DEFAULT_SHORT_BREAK)

    @property
    def long_break(self):
        return self.settings.get("long_break", DEFAULT_LONG_BREAK)

    @property
    def long_break_interval(self):
        return self.settings.get("long_break_interval", DEFAULT_LONG_BREAK_INTERVAL)


# ============================================================
# 音效
# ============================================================

class SoundManager:
    """管理声音通知"""

    @staticmethod
    def play_done():
        """播放完成音效"""
        try:
            if os.name == "nt":
                import winsound
                # 播放悦耳的提示音序列
                frequencies = [800, 1000, 1200, 1500]
                for freq in frequencies:
                    winsound.Beep(freq, 150)
                winsound.Beep(1800, 300)
            else:
                # Linux/macOS 使用终端 bell
                print("\a", end="", flush=True)
                threading.Thread(target=SoundManager._beep_linux, daemon=True).start()
        except Exception:
            pass  # 静默失败

    @staticmethod
    def _beep_linux():
        """Linux 下的蜂鸣（需系统支持）"""
        try:
            for _ in range(3):
                print("\a", end="", flush=True)
                time_module.sleep(0.2)
        except Exception:
            pass


# ============================================================
# 番茄钟主应用
# ============================================================

class TomatoClock:
    """番茄钟桌面应用主类"""

    # 模式
    MODE_WORK = "work"
    MODE_SHORT_BREAK = "short_break"
    MODE_LONG_BREAK = "long_break"

    # 状态
    STATE_IDLE = "idle"
    STATE_RUNNING = "running"
    STATE_PAUSED = "paused"
    STATE_DONE = "done"

    def __init__(self):
        self.settings = SettingsManager()
        self.sound = SoundManager()

        # 计时状态
        self.mode = self.MODE_WORK
        self.state = self.STATE_IDLE
        self.time_remaining = self.settings.work_time
        self.total_time = self.settings.work_time
        self.completed_pomodoros = 0
        self.session_work_seconds = 0  # 当前工作时段累计
        self._timer_id = None
        self._last_update = None

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.configure(bg=COLORS["work"]["bg"])

        # 窗口大小和位置
        window_width = 420
        window_height = 580
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = (screen_w - window_width) // 2
        y = (screen_h - window_height) // 2
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.resizable(False, False)
        self.root.minsize(380, 520)

        # 图标（使用字符图标）
        try:
            self.root.iconbitmap(default="")
        except Exception:
            pass

        # 设置 always-on-top
        self.root.attributes("-topmost", self.settings.settings.get("always_on_top", False))

        # 设置样式
        self._setup_styles()

        # 构建 UI
        self._build_ui()

        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # 键盘快捷键
        self.root.bind("<space>", lambda e: self.toggle_start_pause())
        self.root.bind("<Escape>", lambda e: self.reset_timer())
        self.root.bind("<Control-s>", lambda e: self._open_settings())
        self.root.bind("<Control-q>", lambda e: self._on_close())

        # 更新界面
        self._update_display()

    # --------------------------------------------------------
    # 样式
    # --------------------------------------------------------

    def _setup_styles(self):
        """配置 ttk 样式"""
        style = ttk.Style()
        style.theme_use("clam")

        # 按钮样式
        style.configure(
            "Primary.TButton",
            font=("Microsoft YaHei UI", 12, "bold"),
            padding=(20, 8),
            borderwidth=0,
            relief="flat",
            background=COLORS["work"]["primary"],
            foreground="white",
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#C0392B"), ("pressed", "#A93226")],
            foreground=[("active", "white")],
        )

        style.configure(
            "Secondary.TButton",
            font=("Microsoft YaHei UI", 11),
            padding=(15, 6),
            borderwidth=1,
            relief="solid",
            background="white",
            foreground=COLORS["neutral"]["text"],
        )
        style.map(
            "Secondary.TButton",
            background=[("active", COLORS["neutral"]["light"])],
            relief=[("active", "solid")],
        )

        # 标签样式
        style.configure(
            "Timer.TLabel",
            font=("Microsoft YaHei UI", 56, "bold"),
            background=COLORS["work"]["bg"],
            foreground=COLORS["work"]["primary"],
        )
        style.configure(
            "Mode.TLabel",
            font=("Microsoft YaHei UI", 14, "bold"),
            background=COLORS["work"]["bg"],
            foreground=COLORS["work"]["text"],
        )
        style.configure(
            "Stats.TLabel",
            font=("Microsoft YaHei UI", 10),
            background=COLORS["work"]["bg"],
            foreground=COLORS["neutral"]["text"],
        )
        style.configure(
            "Title.TLabel",
            font=("Microsoft YaHei UI", 18, "bold"),
            background=COLORS["work"]["bg"],
            foreground=COLORS["work"]["primary"],
        )

    def _get_colors(self):
        """获取当前模式的配色"""
        return COLORS.get(self.mode, COLORS["work"])

    def _update_theme(self):
        """根据当前模式更新主题色"""
        colors = self._get_colors()

        # 窗口背景
        self.root.configure(bg=colors["bg"])

        # 更新各组件背景
        for widget in [self.header_frame, self.timer_frame, self.control_frame,
                       self.stats_frame, self.bottom_frame]:
            try:
                widget.configure(bg=colors["bg"])
            except Exception:
                pass

        # 更新模式标签
        mode_names = {
            self.MODE_WORK: "🎯 工作时间",
            self.MODE_SHORT_BREAK: "☕ 短休息",
            self.MODE_LONG_BREAK: "🌿 长休息",
        }
        self.mode_label.configure(
            text=mode_names.get(self.mode, ""),
            foreground=colors["text"],
            background=colors["bg"],
        )

        # 重置样式
        style = ttk.Style()

        # 重新配置样式
        style.configure(
            "Timer.TLabel",
            foreground=colors["primary"],
            background=colors["bg"],
        )
        style.configure(
            "Stats.TLabel",
            background=colors["bg"],
        )
        style.configure(
            "Title.TLabel",
            foreground=colors["primary"],
            background=colors["bg"],
        )

    # --------------------------------------------------------
    # 构建 UI
    # --------------------------------------------------------

    def _build_ui(self):
        """构建用户界面"""
        colors = self._get_colors()
        bg = colors["bg"]

        # 主容器
        self.main_frame = tk.Frame(self.root, bg=bg, padx=30, pady=20)
        self.main_frame.pack(fill="both", expand=True)

        # ---- 顶部：标题 + 模式切换 ----
        self.header_frame = tk.Frame(self.main_frame, bg=bg)
        self.header_frame.pack(fill="x", pady=(0, 10))

        self.title_label = ttk.Label(
            self.header_frame,
            text="🍅 番茄钟",
            style="Title.TLabel",
        )
        self.title_label.pack()

        # 模式切换按钮
        self.mode_btn_frame = tk.Frame(self.header_frame, bg=bg)
        self.mode_btn_frame.pack(pady=(8, 0))

        self._mode_buttons = {}
        modes = [
            (self.MODE_WORK, "🎯 工作"),
            (self.MODE_SHORT_BREAK, "☕ 短休"),
            (self.MODE_LONG_BREAK, "🌿 长休"),
        ]
        for mode_key, mode_text in modes:
            btn = tk.Button(
                self.mode_btn_frame,
                text=mode_text,
                font=("Microsoft YaHei UI", 10),
                bg=bg,
                fg=COLORS["neutral"]["text"],
                relief="flat",
                padx=12,
                pady=4,
                cursor="hand2",
                command=lambda m=mode_key: self.switch_mode(m),
            )
            btn.pack(side="left", padx=3)
            self._mode_buttons[mode_key] = btn

        # ---- 计时器显示区 ----
        self.timer_frame = tk.Frame(self.main_frame, bg=bg)
        self.timer_frame.pack(expand=True, fill="both", pady=10)

        # 画布 - 圆形计时器
        self.canvas_size = 260
        self.canvas = tk.Canvas(
            self.timer_frame,
            width=self.canvas_size,
            height=self.canvas_size,
            bg=bg,
            highlightthickness=0,
            relief="flat",
        )
        self.canvas.pack(expand=True)

        # 绘制圆形背景
        self._draw_circle_bg()

        # 模式标签（在圆内上方）
        self.mode_label = tk.Label(
            self.timer_frame,
            text="🎯 工作时间",
            font=("Microsoft YaHei UI", 14, "bold"),
            bg=bg,
            fg=colors["text"],
        )
        self.mode_label.place(relx=0.5, rely=0.38, anchor="center")

        # 时间显示（在圆内中间）
        self.time_label = tk.Label(
            self.timer_frame,
            text="25:00",
            font=("Microsoft YaHei UI", 52, "bold"),
            bg=bg,
            fg=colors["primary"],
        )
        self.time_label.place(relx=0.5, rely=0.52, anchor="center")

        # 状态标签（在圆内下方）
        self.status_label = tk.Label(
            self.timer_frame,
            text="点击「开始」专注工作",
            font=("Microsoft YaHei UI", 10),
            bg=bg,
            fg=COLORS["neutral"]["text"],
        )
        self.status_label.place(relx=0.5, rely=0.68, anchor="center")

        # ---- 控制按钮 ----
        self.control_frame = tk.Frame(self.main_frame, bg=bg)
        self.control_frame.pack(fill="x", pady=(5, 10))

        # 主按钮：开始/暂停
        self.start_pause_btn = tk.Button(
            self.control_frame,
            text="▶ 开始",
            font=("Microsoft YaHei UI", 14, "bold"),
            bg=colors["primary"],
            fg="white",
            relief="flat",
            padx=40,
            pady=8,
            cursor="hand2",
            command=self.toggle_start_pause,
            borderwidth=0,
        )
        self.start_pause_btn.pack(pady=(0, 8))

        # 次要按钮行
        self.secondary_frame = tk.Frame(self.control_frame, bg=bg)
        self.secondary_frame.pack()

        self.reset_btn = tk.Button(
            self.secondary_frame,
            text="⟳ 重置",
            font=("Microsoft YaHei UI", 10),
            bg="white",
            fg=COLORS["neutral"]["text"],
            relief="solid",
            bd=1,
            padx=18,
            pady=4,
            cursor="hand2",
            command=self.reset_timer,
        )
        self.reset_btn.pack(side="left", padx=5)

        self.skip_btn = tk.Button(
            self.secondary_frame,
            text="⏭ 跳过",
            font=("Microsoft YaHei UI", 10),
            bg="white",
            fg=COLORS["neutral"]["text"],
            relief="solid",
            bd=1,
            padx=18,
            pady=4,
            cursor="hand2",
            command=self.skip_phase,
        )
        self.skip_btn.pack(side="left", padx=5)

        self.settings_btn = tk.Button(
            self.secondary_frame,
            text="⚙ 设置",
            font=("Microsoft YaHei UI", 10),
            bg="white",
            fg=COLORS["neutral"]["text"],
            relief="solid",
            bd=1,
            padx=18,
            pady=4,
            cursor="hand2",
            command=self._open_settings,
        )
        self.settings_btn.pack(side="left", padx=5)

        # ---- 底部：统计信息 ----
        self.bottom_frame = tk.Frame(self.main_frame, bg=bg)
        self.bottom_frame.pack(fill="x", pady=(5, 0))

        # 分隔线
        sep = tk.Frame(self.bottom_frame, bg=COLORS["neutral"]["secondary"], height=1)
        sep.pack(fill="x", pady=(5, 10))

        self.stats_frame = tk.Frame(self.bottom_frame, bg=bg)
        self.stats_frame.pack(fill="x")

        self.today_label = ttk.Label(
            self.stats_frame,
            text="今日完成: 0 个 🍅",
            style="Stats.TLabel",
        )
        self.today_label.pack()

        self.total_label = ttk.Label(
            self.stats_frame,
            text="累计完成: 0 个 🍅",
            style="Stats.TLabel",
        )
        self.total_label.pack(pady=(2, 0))

        self.cycle_label = ttk.Label(
            self.stats_frame,
            text="",
            style="Stats.TLabel",
        )
        self.cycle_label.pack(pady=(2, 0))

        # ---- 提示信息 ----
        self.hint_label = tk.Label(
            self.main_frame,
            text="Space: 开始/暂停  |  Esc: 重置  |  Ctrl+S: 设置",
            font=("Microsoft YaHei UI", 8),
            bg=bg,
            fg=COLORS["neutral"]["primary"],
        )
        self.hint_label.pack(pady=(5, 0))

        # 初始按钮样式更新
        self._update_button_styles()

    def _draw_circle_bg(self):
        """绘制圆形背景"""
        colors = self._get_colors()
        c = self.canvas_size // 2
        r = c - 15

        # 外圈背景（浅色）
        self.canvas.delete("bg")
        self.canvas.create_oval(
            c - r, c - r, c + r, c + r,
            outline=colors["secondary"],
            width=12,
            tags="bg",
        )

        # 进度弧（初始为空）
        self._progress_arc = None

    def _update_circle_progress(self, fraction):
        """更新圆形进度条"""
        colors = self._get_colors()
        c = self.canvas_size // 2
        r = c - 15

        # 删除旧进度弧
        self.canvas.delete("progress")

        if fraction <= 0:
            return

        # 绘制进度弧（从12点方向顺时针）
        # create_arc 使用 0-360 度，0 度是 3 点方向
        # 我们从 -90 度（12点方向）开始，顺时针
        start_angle = 90  # 从12点方向开始
        extent = 360 * fraction  # 顺时针角度

        self.canvas.create_arc(
            c - r, c - r, c + r, c + r,
            start=start_angle,
            extent=extent,
            outline=colors["primary"],
            width=12,
            style="arc",
            tags="progress",
        )

    # --------------------------------------------------------
    # 计时器逻辑
    # --------------------------------------------------------

    def _get_current_time(self):
        """获取当前模式的总时间"""
        if self.mode == self.MODE_WORK:
            return self.settings.work_time
        elif self.mode == self.MODE_SHORT_BREAK:
            return self.settings.short_break
        else:
            return self.settings.long_break

    def _format_time(self, seconds):
        """格式化时间显示"""
        m, s = divmax(seconds, 60)
        return f"{m:02d}:{s:02d}"

    def _update_display(self):
        """更新所有显示"""
        colors = self._get_colors()

        # 更新时间文本
        time_str = self._format_time(self.time_remaining)
        self.time_label.config(text=time_str, fg=colors["primary"])

        # 更新进度条
        if self.total_time > 0:
            fraction = self.time_remaining / self.total_time
            self._update_circle_progress(fraction)

        # 更新统计
        self.today_label.config(
            text=f"今日完成: {
                self.settings.stats['today_count']
            } 个 🍅"
        )
        self.total_label.config(
            text=f"累计完成: {
                self.settings.stats['total_completed']
            } 个 🍅"
        )

        # 更新循环提示
        remaining = self.settings.long_break_interval - (
            self.completed_pomodoros % self.settings.long_break_interval
        )
        if remaining == self.settings.long_break_interval:
            remaining = 0
        if remaining > 0:
            self.cycle_label.config(
                text=f"距长休息还有 {remaining} 个番茄",
                foreground=COLORS["neutral"]["primary"],
            )
        else:
            self.cycle_label.config(
                text="🎉 该长休息了！",
                foreground=COLORS["long_break"]["primary"],
            )

        # 更新状态文本
        if self.state == self.STATE_IDLE:
            if self.mode == self.MODE_WORK:
                self.status_label.config(text="准备好开始专注工作")
            else:
                self.status_label.config(text="休息一下吧 ☕")
        elif self.state == self.STATE_RUNNING:
            if self.mode == self.MODE_WORK:
                self.status_label.config(text="专注中... 🎯")
            else:
                self.status_label.config(text="休息中... ☕")
        elif self.state == self.STATE_PAUSED:
            self.status_label.config(text="已暂停 ⏸")
        elif self.state == self.STATE_DONE:
            if self.mode == self.MODE_WORK:
                self.status_label.config(text="🎉 番茄完成！休息一下吧")
            else:
                self.status_label.config(text="✨ 休息结束！开始工作吧")

    def _update_button_styles(self):
        """更新按钮样式"""
        colors = self._get_colors()

        # 主按钮
        self.start_pause_btn.configure(bg=colors["primary"])
        if self.state == self.STATE_RUNNING:
            self.start_pause_btn.config(text="⏸ 暂停")
        elif self.state == self.STATE_PAUSED:
            self.start_pause_btn.config(text="▶ 继续")
        else:
            self.start_pause_btn.config(text="▶ 开始")

        # 模式按钮高亮
        for mode_key, btn in self._mode_buttons.items():
            if mode_key == self.mode:
                btn.configure(
                    bg=colors["primary"],
                    fg="white",
                    font=("Microsoft YaHei UI", 10, "bold"),
                )
            else:
                btn.configure(
                    bg=colors["bg"],
                    fg=COLORS["neutral"]["primary"],
                    font=("Microsoft YaHei UI", 10),
                )

    def toggle_start_pause(self):
        """切换开始/暂停"""
        if self.state == self.STATE_RUNNING:
            self.pause_timer()
        elif self.state == self.STATE_PAUSED:
            self.resume_timer()
        elif self.state == self.STATE_IDLE or self.state == self.STATE_DONE:
            self.start_timer()

    def start_timer(self):
        """开始计时"""
        # 如果处于完成状态，先重置
        if self.state == self.STATE_DONE:
            self.reset_timer()
            self.root.after(100, self.start_timer)
            return

        # 如果时间为0，重置
        if self.time_remaining <= 0:
            self.reset_timer()
            self.root.after(100, self.start_timer)
            return

        self.state = self.STATE_RUNNING
        self._last_update = time_module.time()
        self._timer_tick()
        self._update_display()
        self._update_button_styles()

    def pause_timer(self):
        """暂停计时"""
        if self.state == self.STATE_RUNNING:
            self.state = self.STATE_PAUSED
            if self._timer_id:
                self.root.after_cancel(self._timer_id)
                self._timer_id = None
            self._update_display()
            self._update_button_styles()

    def resume_timer(self):
        """继续计时"""
        if self.state == self.STATE_PAUSED:
            self.state = self.STATE_RUNNING
            self._last_update = time_module.time()
            self._timer_tick()
            self._update_button_styles()

    def reset_timer(self):
        """重置计时器"""
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None

        self.state = self.STATE_IDLE
        self.time_remaining = self._get_current_time()
        self.total_time = self.time_remaining
        self._update_display()
        self._update_button_styles()

        # 重置工作时段累计
        if self.mode != self.MODE_WORK:
            self.session_work_seconds = 0

    def skip_phase(self):
        """跳过当前阶段"""
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None
        self._on_timer_complete()

    def switch_mode(self, mode):
        """切换工作模式"""
        if self.state == self.STATE_RUNNING:
            return  # 运行时不允许切换

        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None

        self.mode = mode
        self.state = self.STATE_IDLE
        self.time_remaining = self._get_current_time()
        self.total_time = self.time_remaining

        # 切换工作模式时重置工作时段累计
        if mode != self.MODE_WORK:
            self.session_work_seconds = 0

        self._update_theme()
        self._draw_circle_bg()
        self._update_display()
        self._update_button_styles()

    def _timer_tick(self):
        """计时器滴答"""
        if self.state != self.STATE_RUNNING:
            return

        now = time_module.time()
        elapsed = now - self._last_update
        self._last_update = now

        self.time_remaining -= elapsed

        if self.time_remaining <= 0:
            self.time_remaining = 0
            self._update_display()
            self._on_timer_complete()
            return

        self._update_display()
        self._timer_id = self.root.after(100, self._timer_tick)

    def _on_timer_complete(self):
        """计时完成处理"""
        self.state = self.STATE_DONE
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None

        # 播放声音
        if self.settings.settings.get("sound_enabled", True):
            self.sound.play_done()

        if self.mode == self.MODE_WORK:
            # 记录完成
            work_seconds = self.session_work_seconds or self.settings.work_time
            self.settings.record_completion(work_seconds)
            self.completed_pomodoros += 1

            # 自动切换
            auto_start = self.settings.settings.get("auto_start_break", False)
            if self._should_take_long_break():
                self.mode = self.MODE_LONG_BREAK
            else:
                self.mode = self.MODE_SHORT_BREAK

            self.time_remaining = self._get_current_time()
            self.total_time = self.time_remaining
            self.session_work_seconds = 0

            self._update_theme()
            self._draw_circle_bg()
            self._update_display()
            self._update_button_styles()

            # 弹出通知
            self._show_notification("🍅 番茄完成！", f"已完成 {self.completed_pomodoros} 个番茄，该休息了！")

            if auto_start:
                self.root.after(500, self.start_timer)

        else:
            # 休息结束，回到工作模式
            auto_start = self.settings.settings.get("auto_start_work", False)
            self.mode = self.MODE_WORK
            self.time_remaining = self._get_current_time()
            self.total_time = self.time_remaining

            self._update_theme()
            self._draw_circle_bg()
            self._update_display()
            self._update_button_styles()

            self._show_notification("☕ 休息结束！", "该继续工作了！加油 💪")

            if auto_start:
                self.root.after(500, self.start_timer)

    def _should_take_long_break(self):
        """是否应该长休息"""
        interval = self.settings.long_break_interval
        return interval > 0 and self.completed_pomodoros % interval == 0

    def _show_notification(self, title, message):
        """显示通知"""
        # 使用 tkinter 的 messagebox
        self.root.after(200, lambda: self._notify_dialog(title, message))

    def _notify_dialog(self, title, message):
        """弹出通知对话框"""
        try:
            # 确保窗口在最前
            self.root.attributes("-topmost", True)
            self.root.after(100, lambda: self.root.attributes("-topmost", self.settings.settings.get("always_on_top", False)))

            dialog = tk.Toplevel(self.root)
            dialog.title(title)
            dialog.geometry("300x150")
            dialog.configure(bg="white")
            dialog.resizable(False, False)

            # 居中显示
            dialog.transient(self.root)
            dialog.grab_set()

            x = self.root.winfo_x() + (self.root.winfo_width() - 300) // 2
            y = self.root.winfo_y() + (self.root.winfo_height() - 150) // 2
            dialog.geometry(f"+{x}+{y}")

            tk.Label(
                dialog,
                text=title,
                font=("Microsoft YaHei UI", 16, "bold"),
                bg="white",
                fg=COLORS["work"]["primary"],
            ).pack(pady=(20, 5))

            tk.Label(
                dialog,
                text=message,
                font=("Microsoft YaHei UI", 11),
                bg="white",
                fg=COLORS["neutral"]["text"],
                wraplength=260,
            ).pack(pady=(5, 15))

            tk.Button(
                dialog,
                text="知道了 👍",
                font=("Microsoft YaHei UI", 11),
                bg=COLORS["work"]["primary"],
                fg="white",
                relief="flat",
                padx=20,
                pady=4,
                cursor="hand2",
                command=dialog.destroy,
            ).pack()

        except Exception:
            pass

    # --------------------------------------------------------
    # 设置窗口
    # --------------------------------------------------------

    def _open_settings(self):
        """打开设置窗口"""
        if self.state == self.STATE_RUNNING:
            self.pause_timer()

        win = tk.Toplevel(self.root)
        win.title("⚙ 设置")
        win.geometry("380x480")
        win.configure(bg="white")
        win.resizable(False, False)

        win.transient(self.root)
        win.grab_set()

        # 居中
        x = self.root.winfo_x() + (self.root.winfo_width() - 380) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 480) // 2
        win.geometry(f"+{x}+{y}")

        # 标题
        tk.Label(
            win,
            text="⚙ 番茄钟设置",
            font=("Microsoft YaHei UI", 18, "bold"),
            bg="white",
            fg=COLORS["neutral"]["text"],
        ).pack(pady=(20, 15))

        # 设置内容
        content = tk.Frame(win, bg="white", padx=30)
        content.pack(fill="both", expand=True)

        # 保存当前设置副本
        work_var = tk.IntVar(value=self.settings.settings["work_time"] // 60)
        short_var = tk.IntVar(value=self.settings.settings["short_break"] // 60)
        long_var = tk.IntVar(value=self.settings.settings["long_break"] // 60)
        interval_var = tk.IntVar(value=self.settings.settings["long_break_interval"])
        auto_break_var = tk.BooleanVar(value=self.settings.settings.get("auto_start_break", False))
        auto_work_var = tk.BooleanVar(value=self.settings.settings.get("auto_start_work", False))
        sound_var = tk.BooleanVar(value=self.settings.settings.get("sound_enabled", True))
        topmost_var = tk.BooleanVar(value=self.settings.settings.get("always_on_top", False))

        def add_row(parent, label_text, widget_builder):
            row = tk.Frame(parent, bg="white")
            row.pack(fill="x", pady=5)
            tk.Label(
                row,
                text=label_text,
                font=("Microsoft YaHei UI", 11),
                bg="white",
                fg=COLORS["neutral"]["text"],
                anchor="w",
                width=16,
            ).pack(side="left")
            widget_builder(row)
            return row

        def make_spinner(parent, var, min_val=1, max_val=120):
            frame = tk.Frame(parent, bg="white")
            frame.pack(side="left")

            def decrement():
                if var.get() > min_val:
                    var.set(var.get() - 1)

            def increment():
                if var.get() < max_val:
                    var.set(var.get() + 1)

            tk.Button(
                frame,
                text="−",
                font=("Microsoft YaHei UI", 12, "bold"),
                bg=COLORS["neutral"]["light"],
                fg=COLORS["neutral"]["text"],
                relief="flat",
                width=2,
                cursor="hand2",
                command=decrement,
            ).pack(side="left", padx=(0, 2))

            tk.Label(
                frame,
                textvariable=var,
                font=("Microsoft YaHei UI", 14, "bold"),
                bg="white",
                fg=COLORS["neutral"]["text"],
                width=4,
            ).pack(side="left")

            tk.Label(
                frame,
                text="分钟",
                font=("Microsoft YaHei UI", 10),
                bg="white",
                fg=COLORS["neutral"]["primary"],
            ).pack(side="left", padx=(2, 0))

            tk.Button(
                frame,
                text="+",
                font=("Microsoft YaHei UI", 12, "bold"),
                bg=COLORS["neutral"]["light"],
                fg=COLORS["neutral"]["text"],
                relief="flat",
                width=2,
                cursor="hand2",
                command=increment,
            ).pack(side="left", padx=(2, 0))

            return frame

        def make_spinner_interval(parent, var, min_val=1, max_val=10):
            frame = tk.Frame(parent, bg="white")
            frame.pack(side="left")

            def decrement():
                if var.get() > min_val:
                    var.set(var.get() - 1)

            def increment():
                if var.get() < max_val:
                    var.set(var.get() + 1)

            tk.Button(
                frame,
                text="−",
                font=("Microsoft YaHei UI", 12, "bold"),
                bg=COLORS["neutral"]["light"],
                fg=COLORS["neutral"]["text"],
                relief="flat",
                width=2,
                cursor="hand2",
                command=decrement,
            ).pack(side="left", padx=(0, 2))

            tk.Label(
                frame,
                textvariable=var,
                font=("Microsoft YaHei UI", 14, "bold"),
                bg="white",
                fg=COLORS["neutral"]["text"],
                width=4,
            ).pack(side="left")

            tk.Label(
                frame,
                text="个番茄",
                font=("Microsoft YaHei UI", 10),
                bg="white",
                fg=COLORS["neutral"]["primary"],
            ).pack(side="left", padx=(2, 0))

            tk.Button(
                frame,
                text="+",
                font=("Microsoft YaHei UI", 12, "bold"),
                bg=COLORS["neutral"]["light"],
                fg=COLORS["neutral"]["text"],
                relief="flat",
                width=2,
                cursor="hand2",
                command=increment,
            ).pack(side="left", padx=(2, 0))

            return frame

        def make_checkbox(parent, var):
            cb = tk.Checkbutton(
                parent,
                variable=var,
                bg="white",
                activebackground="white",
                cursor="hand2",
            )
            cb.pack(side="left")
            return cb

        # 时间设置
        tk.Label(
            content,
            text="⏱ 计时设置",
            font=("Microsoft YaHei UI", 13, "bold"),
            bg="white",
            fg=COLORS["neutral"]["text"],
        ).pack(anchor="w", pady=(10, 5))

        add_row(content, "工作时间", lambda p: make_spinner(p, work_var, 1, 120))
        add_row(content, "短休息", lambda p: make_spinner(p, short_var, 1, 60))
        add_row(content, "长休息", lambda p: make_spinner(p, long_var, 1, 120))
        add_row(content, "长休息间隔", lambda p: make_spinner_interval(p, interval_var, 1, 10))

        # 分隔
        tk.Frame(content, bg=COLORS["neutral"]["secondary"], height=1).pack(fill="x", pady=10)

        # 自动设置
        tk.Label(
            content,
            text="🔄 自动切换",
            font=("Microsoft YaHei UI", 13, "bold"),
            bg="white",
            fg=COLORS["neutral"]["text"],
        ).pack(anchor="w", pady=(0, 5))

        add_row(content, "自动开始休息", lambda p: make_checkbox(p, auto_break_var))
        add_row(content, "自动开始工作", lambda p: make_checkbox(p, auto_work_var))

        # 其他设置
        tk.Frame(content, bg=COLORS["neutral"]["secondary"], height=1).pack(fill="x", pady=10)

        tk.Label(
            content,
            text="🔔 其他",
            font=("Microsoft YaHei UI", 13, "bold"),
            bg="white",
            fg=COLORS["neutral"]["text"],
        ).pack(anchor="w", pady=(0, 5))

        add_row(content, "启用声音", lambda p: make_checkbox(p, sound_var))
        add_row(content, "窗口置顶", lambda p: make_checkbox(p, topmost_var))

        # 按钮
        btn_frame = tk.Frame(win, bg="white", padx=30)
        btn_frame.pack(fill="x", pady=(10, 20))

        def save_settings():
            self.settings.settings["work_time"] = work_var.get() * 60
            self.settings.settings["short_break"] = short_var.get() * 60
            self.settings.settings["long_break"] = long_var.get() * 60
            self.settings.settings["long_break_interval"] = interval_var.get()
            self.settings.settings["auto_start_break"] = auto_break_var.get()
            self.settings.settings["auto_start_work"] = auto_work_var.get()
            self.settings.settings["sound_enabled"] = sound_var.get()
            self.settings.settings["always_on_top"] = topmost_var.get()
            self.settings.save_settings()

            # 应用置顶设置
            self.root.attributes("-topmost", topmost_var.get())

            # 重置当前计时器
            if self.state != self.STATE_RUNNING:
                self.time_remaining = self._get_current_time()
                self.total_time = self.time_remaining
                self._update_display()

            win.destroy()

        tk.Button(
            btn_frame,
            text="💾 保存设置",
            font=("Microsoft YaHei UI", 12, "bold"),
            bg=COLORS["work"]["primary"],
            fg="white",
            relief="flat",
            padx=30,
            pady=6,
            cursor="hand2",
            command=save_settings,
        ).pack(side="left", expand=True)

        tk.Button(
            btn_frame,
            text="取消",
            font=("Microsoft YaHei UI", 11),
            bg="white",
            fg=COLORS["neutral"]["text"],
            relief="solid",
            bd=1,
            padx=20,
            pady=6,
            cursor="hand2",
            command=win.destroy,
        ).pack(side="right", padx=(10, 0))

    # --------------------------------------------------------
    # 窗口管理
    # --------------------------------------------------------

    def _on_close(self):
        """关闭窗口"""
        if self.state == self.STATE_RUNNING:
            result = tk.messagebox.askyesno(
                "确认退出",
                "计时器正在运行，确定要退出吗？",
                parent=self.root,
            )
            if not result:
                return

        # 保存数据
        self.settings.save_settings()
        self.settings.save_stats()

        # 清理计时器
        if self._timer_id:
            self.root.after_cancel(self._timer_id)

        self.root.destroy()

    def run(self):
        """运行应用"""
        self.root.mainloop()


# ============================================================
# 辅助函数
# ============================================================

def divmax(a, b):
    """返回 (a // b, a % b)，处理负数"""
    if b == 0:
        return 0, a
    return divmod(int(a), int(b))


# ============================================================
# 入口
# ============================================================

if __name__ == "__main__":
    app = TomatoClock()
    app.run()
