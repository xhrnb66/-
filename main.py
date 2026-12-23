import tkinter as tk
from tkinter import messagebox
import random
import time
import os
import json
import threading

class FloatingQuoteApp:
    def __init__(self):
        # 中文语句库
        self.chinese_quotes = [
            "打瓦来",
            "堵桥来",
            "yue?",
            "该月了",
            "今天导了吗",
            "🦌鸡巴",
            "🦌鹿",
            "该导了",
            "导了",
            "Do you like van youxi?",
            "BOY NEXT DOOR",
            "FUCKING COMING",
            "VAN♂?",
            "OH YEAH",
            "♂",
            "给自己放松一下",
            "这道提醒我了",
            "我去，不早说",
            "天堂时间到",
            "洗脚走",
            "月？",
            "君子坦荡荡，小人没鸡鸡",
            "09427zjh78",
            "有格调",
            "91",
            "他说为了中非友谊",
            "她说为了中非友谊",
            "小美，你！！！",
            "NINE ONE",
            "配猪一天20来？"
        ]
        
        # 存储当前窗口的列表
        self.windows = []
        # 累计已创建的窗口数量（用于判断是否达到暂停阈值）
        self.window_count = 0

        # 暂停控制相关
        self.paused = False         # 当前是否处于自动暂停状态
        self.force_resume = False  # 用户是否选择强制继续（覆盖自动暂停）
        # 可调节阈值，达到该累计创建数时触发暂停
        self.pause_threshold = 500
        # 最大同时存在的随机窗口数量（可由控制面板调整）
        self.max_simultaneous_windows = 300
        # 生成弹窗的时间间隔范围（毫秒）
        self.interval_min_ms = 10
        self.interval_max_ms = 180
        # 基准速度（ms），用于基于此值 +/-80 范围内随机化生成间隔
        self.interval_base_ms = 100
        # 最小生成间隔（毫秒），防止设置过小导致系统负载过高
        self.min_interval_ms = 20
        # UI 配色（用于弹窗背景的柔和调色板）
        self.pastel_colors = [
            "#FFF9C4",  # 淡黄
            "#C8E6C9",  # 淡绿
            "#BBDEFB",  # 淡蓝
            "#F8BBD0",  # 淡粉
            "#FFE0B2",  # 淡橙
            "#E1BEE7",  # 淡紫
            "#E0F7FA",  # 浅青
        ]
        # 控制面板整体背景与字体（默认白色背景）
        self.control_bg = "#FFFFFF"
        self.control_fg = "#222222"
        self.ui_font = ("微软雅黑", 10)
        
        # 加载持久化配置（如果存在）
        self.load_config()

        # 创建主控制窗口（右下角特殊窗口）
        self.create_control_window()
        # 尝试播放背景音乐（如果文件与依赖存在）
        try:
            self.play_music()
        except Exception:
            pass

        # 开始生成随机窗口
        self.generate_random_window()
    
    def create_control_window(self):
        """创建右下角的控制窗口"""
        self.control_window = tk.Tk()
        self.control_window.title("控制窗口")
        # 放大高度以便显示所有控件
        window_width = 200
        window_height = 180
        # 先设置大小，再移动到右下角
        self.control_window.geometry(f"{window_width}x{window_height}")
        self.control_window.attributes('-topmost', True)  # 保持窗口在最前面
        # 控制窗口样式
        try:
            self.control_window.configure(bg=self.control_bg)
        except Exception:
            pass
        
        # 获取屏幕尺寸并设置窗口位置到右下角
        screen_width = self.control_window.winfo_screenwidth()
        screen_height = self.control_window.winfo_screenheight()
    # 使用前面设置的控制窗口尺寸 window_width/window_height
        x = screen_width - window_width - 20
        y = screen_height - window_height - 50
        # 保存控制窗口的目标右下角位置，恢复时会移动到这里
        self.control_window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        try:
            self.control_width = window_width
            self.control_height = window_height
            self.control_x = x
            self.control_y = y
        except Exception:
            # 如果赋值失败也不要中断
            pass
        
        
        
        # 添加输入框
        self.entry = tk.Entry(self.control_window, font=("微软雅黑", 12), 
                             justify='center')
        self.entry.pack(pady=5)
        self.entry.bind('<Return>', self.check_exit_code)  # 绑定回车键
        # Entry 视觉调整（白色背景主题）
        self.safe_configure(self.entry, bg='white', fg=self.control_fg, relief='solid', bd=1, insertbackground=self.control_fg)

        
        # 添加状态标签
        self.status_label = tk.Label(self.control_window, 
                                   text=f"窗口数: {len(self.windows)}", 
                                   font=self.ui_font,
                                   bg=self.control_bg,
                                   fg=self.control_fg)
        self.status_label.pack(pady=5)
        # 统一状态更新方法
        # 按钮区调整：把继续/清除放在一行，阈值、最大窗口控件各占一行
        # 添加继续和清除并继续按钮
        btn_frame = tk.Frame(self.control_window)
        btn_frame.pack(pady=5)
        self.safe_configure(btn_frame, bg=self.control_bg)

        # 初始为“暂停”按钮，点击切换为暂停/继续
        self.resume_button = tk.Button(btn_frame, text="暂停", command=self.on_resume)
        self.resume_button.pack(side=tk.LEFT, padx=5)
        self.safe_configure(self.resume_button, bg='#4CAF50', fg='white', activebackground='#45A049', relief='raised')

        # 改为只清屏按钮（不改变暂停/继续状态）
        self.clear_resume_button = tk.Button(btn_frame, text="清屏", command=self.on_clear_and_resume)
        self.clear_resume_button.pack(side=tk.LEFT, padx=5)
        self.safe_configure(self.clear_resume_button, bg='#F44336', fg='white', activebackground='#D32F2F', relief='raised')
        # 速度控件（基准毫秒），放在清屏按钮右侧
        tk.Label(btn_frame, text="速度(ms):", bg=self.control_bg, fg=self.control_fg, font=self.ui_font).pack(side=tk.LEFT, padx=(6,2))
        self.speed_spin = tk.Spinbox(btn_frame, from_=0, to=10000, increment=10, width=6)
        self.speed_spin.delete(0, tk.END)
        self.speed_spin.insert(0, str(self.interval_base_ms))
        self.speed_spin.pack(side=tk.LEFT, padx=2)
        self.safe_configure(self.speed_spin, bg='white', fg=self.control_fg, buttonbackground='#f0f0f0')

        self.set_speed_btn = tk.Button(btn_frame, text="设置", command=self.on_set_speed)
        self.set_speed_btn.pack(side=tk.LEFT, padx=4)
        self.safe_configure(self.set_speed_btn, bg='#607D8B', fg='white', activebackground='#546E7A')
        # 阈值调节控件
        thresh_frame = tk.Frame(self.control_window)
        thresh_frame.pack(pady=5)
        self.safe_configure(thresh_frame, bg=self.control_bg)
        tk.Label(thresh_frame, text="暂停阈值:", bg=self.control_bg, fg=self.control_fg, font=self.ui_font).pack(side=tk.LEFT)
        # 使用 Spinbox 允许用户快速调整阈值
        self.threshold_spin = tk.Spinbox(thresh_frame, from_=10, to=10000, increment=10, width=6)
        self.threshold_spin.delete(0, tk.END)
        self.threshold_spin.insert(0, str(self.pause_threshold))
        self.threshold_spin.pack(side=tk.LEFT, padx=5)

        self.set_thresh_btn = tk.Button(thresh_frame, text="设置", command=self.on_set_threshold)
        self.set_thresh_btn.pack(side=tk.LEFT, padx=5)
        self.safe_configure(self.set_thresh_btn, bg='#2196F3', fg='white', activebackground='#1976D2')
        # 阈值 Spinbox 初始值已经在构建时插入；确保展示加载后的值
        try:
            self.threshold_spin.delete(0, tk.END)
            self.threshold_spin.insert(0, str(self.pause_threshold))
        except Exception:
            pass
        # Spinbox 主题调整（白底）
        self.safe_configure(self.threshold_spin, bg='white', fg=self.control_fg, buttonbackground='#f0f0f0')
        # 最大同时窗口控件（新）
        max_frame = tk.Frame(self.control_window)
        max_frame.pack(pady=5)
        self.safe_configure(max_frame, bg=self.control_bg)

        tk.Label(max_frame, text="最大同时窗口:", bg=self.control_bg, fg=self.control_fg, font=self.ui_font).pack(side=tk.LEFT)
        self.max_spin = tk.Spinbox(max_frame, from_=1, to=2000, increment=1, width=6)
        self.max_spin.delete(0, tk.END)
        self.max_spin.insert(0, str(self.max_simultaneous_windows))
        self.max_spin.pack(side=tk.LEFT, padx=5)
        self.safe_configure(self.max_spin, bg='white', fg=self.control_fg, buttonbackground='#f0f0f0')

        self.set_max_btn = tk.Button(max_frame, text="设置", command=self.on_set_max_windows)
        self.set_max_btn.pack(side=tk.LEFT, padx=5)
        self.safe_configure(self.set_max_btn, bg='#9C27B0', fg='white', activebackground='#7B1FA2')
        # 确保控制窗口在所有窗口前面
        try:
            # 默认最小化控制窗口，用户可通过点击任意弹窗或任务栏图标恢复
            self.control_window.iconify()
        except Exception:
            pass

    def update_status_label(self, extra: str = None):
        """更新控制窗口的状态标签文本。"""
        text = f"当前同时窗口: {len(self.windows)} / 最大: {self.max_simultaneous_windows}  已创建: {self.window_count}"
        if extra:
            text = f"{extra}  |  " + text
        try:
            self.status_label.config(text=text)
        except Exception:
            pass

    def play_music(self):
        """尝试播放位于 ./musics/mythmusic_youaredick.mp3 的音乐。

        优先使用 pygame (支持 loop & 停止)，若不可用回退到 playsound（在后台线程播放）。
        如果都不可用，会用 messagebox 提示用户安装依赖。
        """
        music_file = os.path.join(os.path.dirname(__file__), 'musics', 'mythmusic_youaredick.mp3')
        if not os.path.exists(music_file):
            return

        # 首选 pygame（可停止、循环）
        try:
            import pygame
            try:
                pygame.mixer.init()
                pygame.mixer.music.load(music_file)
                pygame.mixer.music.play(-1)  # 循环播放
                self._music_backend = 'pygame'
                return
            except Exception:
                # 如果 pygame 初始化或加载失败，尝试下一种
                try:
                    pygame.mixer.quit()
                except Exception:
                    pass
        except Exception:
            pass

        # 回退到 playsound 在后台线程播放（无法停止）
        try:
            from playsound import playsound
            def _ps_play():
                try:
                    playsound(music_file)
                except Exception:
                    pass
            t = threading.Thread(target=_ps_play, daemon=True)
            t.start()
            self._music_backend = 'playsound'
            return
        except Exception:
            pass

        # 如果没有可用后端，提示用户（只提示一次）
        try:
            messagebox.showinfo('提示', '未检测到可用的音频播放库。\n建议安装 pygame 或 playsound (pip install pygame 或 pip install playsound)。')
        except Exception:
            pass

    
    def generate_random_window(self):
        """生成随机位置的窗口显示中文语句"""
        # 如果目前处于手动/自动暂停，直接等待并定期检查（不创建新窗口）
        if self.paused:
            try:
                # 保证暂停时按钮显示为“继续”以提示用户可以恢复
                self.resume_button.config(text="继续")
            except Exception:
                pass
            try:
                self.status_label.config(text=f"已暂停 - 已创建窗口: {self.window_count} (阈值:{self.pause_threshold}) 最大同时:{self.max_simultaneous_windows}")
            except Exception:
                pass
            # 每秒检查一次是否解除暂停
            self.control_window.after(1000, self.generate_random_window)
            return
        # 如果累计创建窗口数量达到或超过阈值，并且用户没有强制继续，则进入自动暂停状态
        if self.window_count >= self.pause_threshold and not self.force_resume:
            self.paused = True
            # 更新状态标签以提示用户，并把按钮改为“继续”
            try:
                self.resume_button.config(text="继续")
            except Exception:
                pass
            try:
                self.status_label.config(text=f"已暂停 - 已创建窗口: {self.window_count} (阈值:{self.pause_threshold}) 最大同时:{self.max_simultaneous_windows}")
            except Exception:
                pass
            # 定期检查是否解除暂停（不创建新窗口）
            self.control_window.after(1000, self.generate_random_window)
            return

        if len(self.windows) >= self.max_simultaneous_windows:
            # 如果已达到100个窗口，移除最早的一个
            old_window = self.windows.pop(0)
            old_window.destroy()
        
        # 创建新窗口并使用随机背景色
        bg_color = random.choice(self.pastel_colors)
        window = tk.Toplevel()
        window.attributes('-topmost', True)  # 窗口置顶
        try:
            window.configure(bg=bg_color)
        except Exception:
            pass

        # 不再在随机弹窗上绑定恢复控制窗口的行为，控制窗口保持最小化需用户手动恢复

        # 随机选择一句话
        quote = random.choice(self.chinese_quotes)

        # 选择对比色以保证文字清晰
        try:
            text_color = self.get_contrast_text(bg_color)
        except Exception:
            text_color = '#222222'

        # 随机选择文字效果：阴影、描边或彩虹动画（使用加权选择使彩虹更常见）
        # 权重：shadow=1, outline=1, rainbow=6（约75%概率为彩虹）
        try:
            # 降低彩虹效果权重以减少动画开销（原来权重大约 75%）
            effect = random.choices(['shadow', 'outline', 'rainbow'], weights=[1, 1, 2], k=1)[0]
        except Exception:
            effect = random.choice(['shadow', 'outline', 'rainbow'])

        # 指定弹窗尺寸
        window_width = 250
        window_height = 80

        # 使用 Canvas 绘制文字，可实现阴影/描边与动画
        canvas = tk.Canvas(window, width=window_width, height=window_height, bg=bg_color, highlightthickness=0)
        canvas.pack()

        x = window_width // 2
        y = window_height // 2
        wrap = window_width - 30

        if effect == 'shadow':
            # 阴影颜色为背景的暗色调或固定灰色
            shadow_color = self.adjust_brightness(bg_color, 0.5) if text_color == '#FFFFFF' else self.adjust_brightness(bg_color, 0.6)
            # 先画阴影
            canvas.create_text(x+2, y+2, text=quote, font=("微软雅黑", 12, 'bold'), fill=shadow_color, width=wrap)
            # 主文字
            canvas.create_text(x, y, text=quote, font=("微软雅黑", 12, 'bold'), fill=text_color, width=wrap)

        elif effect == 'outline':
            outline_color = self.adjust_brightness(bg_color, 0.2) if text_color == '#FFFFFF' else self.adjust_brightness(bg_color, 0.6)
            # 绘制多方向的小偏移形成描边
            offsets = [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1),(-1,1),(1,1)]
            for dx, dy in offsets:
                canvas.create_text(x+dx, y+dy, text=quote, font=("微软雅黑", 12, 'bold'), fill=outline_color, width=wrap)
            canvas.create_text(x, y, text=quote, font=("微软雅黑", 12, 'bold'), fill=text_color, width=wrap)

        else:  # rainbow
            # 初始色相基于随机选择，动画循环改变色相
            hue = random.random()
            sat = 0.8
            val = 0.9
            text_id = canvas.create_text(x, y, text=quote, font=("微软雅黑", 12, 'bold'), fill=self.hsv_to_hex(hue, sat, val), width=wrap)

            def animate(i=0, h=hue):
                try:
                    new_h = (h + i*0.01) % 1.0
                    color = self.hsv_to_hex(new_h, sat, val)
                    canvas.itemconfig(text_id, fill=color)
                    # 100ms 刷新一次以降低 CPU 负载
                    window.after(100, lambda: animate(i+1, h))
                except Exception:
                    pass

            animate()
        
        # 随机设置窗口位置
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        window_width = 250
        window_height = 80
        
        x = random.randint(0, max(0, screen_width - window_width - 50))
        y = random.randint(0, max(0, screen_height - window_height - 100))
        
        window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        window.title(f"语录 {self.window_count + 1}")
        
        # 添加到窗口列表
        self.windows.append(window)
        self.window_count += 1
        
        # 更新状态标签
        # 如果之前处于暂停并且现在用户强制继续，则保留提示
        if self.paused:
            # 用户之前触发了暂停，恢复时重置 paused 标志
            self.paused = False
        self.status_label.config(text=f"窗口数: {len(self.windows)}  已创建: {self.window_count}")
        # 创建完新窗口后再次把控制窗口置顶，防止弹窗覆盖控制窗口
        # 仅在控制窗口未最小化时才尝试置顶，避免频繁无效调用
        try:
            try:
                state = self.control_window.state()
            except Exception:
                state = None
            if state != 'iconic' and state != 'withdrawn':
                try:
                    self.bring_control_to_front()
                except Exception:
                    pass
        except Exception:
            pass
        
        # 使用速度基准值 ±80 毫秒生成随机间隔（若基准 < 80，则取 0 到 base+80）
        try:
            base = int(getattr(self, 'interval_base_ms', 100))
        except Exception:
            base = 100
        if base < 80:
            low = 0
            high = base + 80
        else:
            low = base - 80
            high = base + 80
        try:
            interval = random.randint(max(0, low), max(low, high))
        except Exception:
            interval = 100
        # 以毫秒为单位调用 next
        self.control_window.after(interval, self.generate_random_window)

    def on_resume(self):
        """按钮行为：在“暂停”和“继续”之间切换。

        - 若当前处于暂停（手动或自动），则继续生成（paused=False），按钮文本变为“暂停”。
        - 若当前正在运行，则进入手动暂停（paused=True），按钮文本变为“继续”。
        手动暂停会清除 force_resume，确保能真正暂停。
        """
        try:
            if self.paused:
                # 从暂停恢复
                self.paused = False
                # 恢复按钮文本为“暂停”
                try:
                    self.resume_button.config(text="暂停")
                except Exception:
                    pass
                self.update_status_label("已手动继续")
            else:
                # 进入手动暂停
                self.paused = True
                # 清除任何强制继续标志，确保暂停生效
                self.force_resume = False
                try:
                    self.resume_button.config(text="继续")
                except Exception:
                    pass
                self.update_status_label("已手动暂停")
        except Exception:
            pass
        try:
            self.bring_control_to_front()
        except Exception:
            pass

    def on_clear_and_resume(self):
        """清除所有现有窗口并重置计数，然后继续生成"""
        # 仅销毁当前显示的弹窗（清屏），但保留历史计数与暂停/强制继续状态不变
        for w in list(self.windows):
            try:
                w.destroy()
            except:
                pass
        self.windows.clear()
        # 保持 self.window_count 不变；不改变 paused/force_resume
        self.update_status_label("已清屏")
        try:
            self.bring_control_to_front()
        except Exception:
            pass

    def on_set_threshold(self):
        """从 Spinbox 读取阈值并应用"""
        try:
            val = int(self.threshold_spin.get())
            if val < 1:
                raise ValueError()
            # 把新的阈值保存（特殊值 2778 也会被保存为阈值），并根据是否为特殊值设置覆盖标志
            self.pause_threshold = val
            if val == 2778:
                self.force_resume = True
                self.update_status_label("特殊码 2778 已启用：忽略阈值，继续生成")
            else:
                self.force_resume = False
                self.update_status_label(f"已设置阈值: {self.pause_threshold}")
            try:
                self.bring_control_to_front()
            except Exception:
                pass
            # 保存配置
            try:
                self.save_config()
            except Exception:
                pass
        except Exception:
            messagebox.showwarning("错误", "请输入有效的整数阈值（>=1）")

    def on_set_max_windows(self):
        """从 Spinbox 读取最大同时窗口数并应用"""
        try:
            val = int(self.max_spin.get())
            if val < 1:
                raise ValueError()
            self.max_simultaneous_windows = val
            self.update_status_label(f"已设置最大同时窗口: {self.max_simultaneous_windows}")
            try:
                self.bring_control_to_front()
            except Exception:
                pass
            # 保存配置
            try:
                self.save_config()
            except Exception:
                pass
        except Exception:
            messagebox.showwarning("错误", "请输入有效的整数（>=1）")

    def on_set_speed(self):
        """从速度 Spinbox 读取基准毫秒并应用（持久化）。"""
        try:
            val = int(self.speed_spin.get())
            if val < 0:
                raise ValueError()
            self.interval_base_ms = val
            self.update_status_label(f"已设置速度基准: {self.interval_base_ms} ms")
            try:
                self.save_config()
            except Exception:
                pass
        except Exception:
            messagebox.showwarning("错误", "请输入有效的非负整数（ms）")

    def get_contrast_text(self, hex_color: str) -> str:
        """返回与给定十六进制背景色对比度高的文字颜色（'#FFFFFF' 或 '#222222'）。

        使用加权亮度计算（近似感知亮度），阈值取 186（常用经验值）。
        """
        try:
            c = hex_color.lstrip('#')
            if len(c) == 3:
                c = ''.join([ch*2 for ch in c])
            r = int(c[0:2], 16)
            g = int(c[2:4], 16)
            b = int(c[4:6], 16)
            # 感知亮度
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            return '#222222' if lum > 186 else '#FFFFFF'
        except Exception:
            return '#222222'

    def hex_to_rgb(self, hex_color: str):
        c = hex_color.lstrip('#')
        if len(c) == 3:
            c = ''.join([ch*2 for ch in c])
        return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))

    def rgb_to_hex(self, rgb):
        return '#{:02x}{:02x}{:02x}'.format(*rgb)

    def adjust_brightness(self, hex_color: str, factor: float):
        """调整颜色亮度：factor>1 变亮，factor<1 变暗"""
        try:
            r, g, b = self.hex_to_rgb(hex_color)
            r = max(0, min(255, int(r * factor)))
            g = max(0, min(255, int(g * factor)))
            b = max(0, min(255, int(b * factor)))
            return self.rgb_to_hex((r, g, b))
        except Exception:
            return hex_color

    def hsv_to_rgb(self, h, s, v):
        # h:0-1, s:0-1, v:0-1
        if s == 0.0:
            v_i = int(v*255)
            return (v_i, v_i, v_i)
        i = int(h*6.0)  # assume floor
        f = (h*6.0) - i
        p = v*(1.0 - s)
        q = v*(1.0 - s*f)
        t = v*(1.0 - s*(1.0-f))
        i = i % 6
        if i == 0:
            r, g, b = v, t, p
        elif i == 1:
            r, g, b = q, v, p
        elif i == 2:
            r, g, b = p, v, t
        elif i == 3:
            r, g, b = p, q, v
        elif i == 4:
            r, g, b = t, p, v
        else:
            r, g, b = v, p, q
        return (int(r*255), int(g*255), int(b*255))

    def hsv_to_hex(self, h, s, v):
        return self.rgb_to_hex(self.hsv_to_rgb(h, s, v))

    def bring_control_to_front(self):
        """尝试把控制窗口置于所有应用内窗口之前。

        有些平台需要先设置 topmost False 再 True 才能刷新置顶状态。
        """
        try:
            # 如果控制窗口被最小化（iconic），不要自动恢复——由用户手动从任务栏恢复
            try:
                state = self.control_window.state()
                if state == 'iconic' or state == 'withdrawn':
                    # 不做任何恢复操作
                    return
            except Exception:
                # 如果无法读取状态，则继续尝试置顶（保守策略）
                pass
            # 如果已知右下角坐标，移动窗口到该位置
            try:
                cx = getattr(self, 'control_x', None)
                cy = getattr(self, 'control_y', None)
                cw = getattr(self, 'control_width', None)
                ch = getattr(self, 'control_height', None)
                if all(v is not None for v in (cx, cy, cw, ch)):
                    try:
                        self.control_window.geometry(f"{cw}x{ch}+{cx}+{cy}")
                    except Exception:
                        pass
            except Exception:
                pass
            # 先取消再设置以强制刷新置顶
            self.control_window.attributes('-topmost', False)
            self.control_window.attributes('-topmost', True)
            self.control_window.lift()
        except Exception:
            pass
    def safe_configure(self, widget, **kwargs):
        """安全地调用 widget.configure，避免在某些平台造成异常。"""
        try:
            widget.configure(**kwargs)
        except Exception:
            # 回退到逐项设置（部分平台可能不支持 buttonbackground 等）
            for k, v in kwargs.items():
                try:
                    widget.configure(**{k: v})
                except Exception:
                    pass

    def config_file_path(self):
        return os.path.join(os.path.dirname(__file__), 'config.json')

    def load_config(self):
        """从本地 config.json 加载持久化设置（如果存在）。"""
        path = self.config_file_path()
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.pause_threshold = int(data.get('pause_threshold', self.pause_threshold))
                self.max_simultaneous_windows = int(data.get('max_simultaneous_windows', self.max_simultaneous_windows))
                self.force_resume = bool(data.get('force_resume', self.force_resume))
                # 读取速度基准（ms）
                try:
                    self.interval_base_ms = int(data.get('interval_base_ms', self.interval_base_ms))
                except Exception:
                    pass
        except Exception:
            # 忽略加载错误，使用默认设置
            pass

    def save_config(self):
        """把当前设置写入本地 config.json。"""
        path = self.config_file_path()
        data = {
            'pause_threshold': int(self.pause_threshold),
            'max_simultaneous_windows': int(self.max_simultaneous_windows),
            'force_resume': bool(self.force_resume)
        }
        # 保存速度基准
        try:
            data['interval_base_ms'] = int(self.interval_base_ms)
        except Exception:
            data['interval_base_ms'] = 100
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    
    def check_exit_code(self, event=None):
        """检查退出密码"""
        code = self.entry.get()
        if code == "2778":
            self.exit_program()
        else:
            messagebox.showwarning("错误", "密码错误！")
            self.entry.delete(0, tk.END)
    
    def exit_program(self):
        """退出程序"""
        # 关闭所有窗口
        for window in self.windows:
            try:
                window.destroy()
            except:
                pass
        
        try:
            self.control_window.destroy()
        except:
            pass

        # 停止播放音乐（如果使用 pygame 可停止）
        try:
            if getattr(self, '_music_backend', None) == 'pygame':
                try:
                    import pygame
                    pygame.mixer.music.stop()
                    pygame.mixer.quit()
                except Exception:
                    pass
        except Exception:
            pass
        
        # 完全退出程序
        import sys
        sys.exit()

def main():
    # 创建应用实例
    app = FloatingQuoteApp()
    
    # 启动主循环
    try:
        app.control_window.mainloop()
    except:
        pass

if __name__ == "__main__":
    main()