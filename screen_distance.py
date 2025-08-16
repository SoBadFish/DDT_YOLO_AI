import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, StringVar, Text, ttk
import tkinter as tk
import cv2
import numpy as np
import win32gui
import win32ui
import win32con
import os
import warnings
import sys
import torch
from datetime import datetime



# --- 配置 ---
class Config:
    # 训练的PT模型
    MODEL_FILENAME = "ddt.pt"

    # 检测阈值
    JM_CONF_THRESHOLD = 0.6 # 进入对战的左上角界面
    KUANG_CONF_THRESHOLD = 0.6 # 界面中可以拖动的框
    DAMAGER_CONF_THRESHOLD = 0.4 # 红方
    ME_CONF_THRESHOLD = 0.4 #蓝方

    # 识别优化参数
    KUANG_STABLE_THRESHOLD = 3  # 识别稳定次数阈值
    OVERLAP_THRESHOLD = 0.5  # 目标重叠阈值
    TARGET_OVERLAP_THRESHOLD = 0.7  # 目标间重叠阈值（用于去重）
    TARGET_DISTANCE_THRESHOLD = 2500  # 目标距离阈值（平方）

    # 弹弹堂力度值数据
    ANGLE_POWER_DATA = {
        20: {1: 10, 2: 19, 3: 25, 4: 30, 5: 36, 6: 40, 7: 44, 8: 48, 9: 51, 10: 54,
             11: 57, 12: 60, 13: 63, 14: 66, 15: 69, 16: 72, 17: 74, 18: 76, 19: 78, 20: 80},
        30: {1: 14, 2: 20, 3: 24.7, 4: 28.7, 5: 32.3, 6: 35.7, 7: 38.8, 8: 41.8, 9: 44.7, 10: 47.5,
             11: 50.2, 12: 52.8, 13: 55.3, 14: 57.9, 15: 60.3, 16: 62.7, 17: 65.7, 18: 67.5, 19: 69.8, 20: 72.1},
        50: {1: 14.1, 2: 20, 3: 24.8, 4: 28.8, 5: 32.5, 6: 35.9, 7: 39, 8: 42, 9: 44.9, 10: 48.3,
             11: 50.5, 12: 53, 13: 55.5, 14: 58, 15: 60.5, 16: 63, 17: 65.5, 18: 68, 19: 70, 20: 72.5},
        65: {1: 13, 2: 21, 3: 26, 4: 31.5, 5: 37, 6: 41, 7: 44, 8: 48.5, 9: 53, 10: 56,
             11: 58, 12: 61, 13: 64, 14: 67, 15: 70, 16: 73, 17: 76, 18: 79, 19: 82, 20: 85}
    }

    # 颜色配置
    COLORS = {
        "red_team": {
            "box": (0, 0, 255),  # 红方框：红色 (BGR格式)
            "text_bg": (0, 0, 255),  # 红方文本背景：红色
            "text": (255, 255, 255)  # 红方文本：白色
        },
        "blue_team": {
            "box": (255, 0, 0),  # 蓝方框：蓝色 (BGR格式)
            "text_bg": (255, 0, 0),  # 蓝方文本背景：蓝色
            "text": (255, 255, 255)  # 蓝方文本：白色
        },
        "selected": {
            "box": (0, 255, 255)  # 选中状态：黄色边框 (BGR格式)
        }
    }

    # 文本颜色
    TEXT_COLORS = {
        "angles": {
            20: "#FF3333",  # 红色
            30: "#3333FF",  # 蓝色
            50: "#33CC33",  # 绿色
            65: "#CC33CC"  # 紫色
        },
        "power": "#FF6600",  # 橙色（力度值）
        "normal": "#000000",  # 黑色（普通文本）
        "warning": "#FF9900",  # 警告色
        "error": "#FF0000",  # 错误色
        "last_record": "#888888"  # 上次记录灰色
    }


# --- 工具函数 ---
def resource_path(relative_path):
    """获取资源文件的绝对路径"""
    try:
        base_path = sys._MEIPASS  # PyInstaller 打包后的临时路径
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# --- YOLOv5检测面板 ---
class DetectionPanel(tb.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.hwnd = None
        self.detection_running = False
        self.timer = None
        self.window_dict = {}

        # 目标选择变量
        self.target1_var = StringVar(value="")
        self.target2_var = StringVar(value="")

        # 手动选择锁定标记
        self.manual_selection = False  # 标记是否已手动选择目标

        # 存储上次有效计算结果
        self.last_valid_info = None  # 格式: {'targets': (t1, t2), 'screen_dist': d, 'height_add': h, 'powers': {}, 'time': datetime}

        # 目标数据
        self.kuang_row = None
        self.kuang_stable_count = 0  # kuang稳定识别计数
        self.damagers = {}  # damager_id -> {'pos':(x,y),'miss':0,'conf':0}
        self.me = {}  # me_id -> {'pos':(x,y),'miss':0,'conf':0}

        # 初始化当前图像属性
        self.current_jm_img = None

        # 模型加载状态
        self.model = None
        self.model_loaded = self._load_model()

        # 创建UI
        self.create_widgets()

    def _load_model(self):
        """加载YOLO模型"""
        try:
            model_path = resource_path(Config.MODEL_FILENAME)
            resolved_model_path = os.path.basename(model_path)
            model_dir = os.path.dirname(model_path)

            model = torch.hub.load(
                model_dir, 'custom', path=resolved_model_path, source='local'
            )
            model.eval()
            print("模型加载成功")
            self.model = model
            return True
        except Exception as e:
            print(f"模型加载失败: {e}")
            self.model = None
            return False

    def create_widgets(self):
        """创建UI组件"""
        # 顶部控制区域
        self._create_control_area()

        # 模型加载失败提示
        if not self.model_loaded:
            self._show_model_error()
            return

        # 主要内容区域
        self._create_main_content_area()

        # 初始化窗口列表
        self.refresh_windows()

        # 启动窗口置顶机制
        self._start_window_management()

    def _create_control_area(self):
        """创建顶部控制区域"""
        control_frame = tb.LabelFrame(self, text="控制中心", bootstyle=PRIMARY, padding=10)
        control_frame.pack(fill=X, pady=5, padx=5)

        tb.Label(control_frame, text="选择窗口:", font=("微软雅黑", 10, "bold")).pack(side=LEFT, padx=(0, 5))

        self.window_list = ttk.Combobox(
            control_frame, state="readonly", width=30, font=("微软雅黑", 10)
        )
        self.window_list.pack(side=LEFT, padx=(0, 10))

        tb.Button(
            control_frame, text="刷新窗口", bootstyle=SECONDARY, command=self.refresh_windows
        ).pack(side=LEFT, padx=(0, 10))

        # 正确的按钮创建方式：先创建按钮，再单独调用pack()
        self.bind_btn = tb.Button(
            control_frame, text="绑定窗口", bootstyle=SUCCESS, command=self.toggle_detection, width=10
        )
        self.bind_btn.pack(side=LEFT)  # 这里单独调用pack()，不赋值给变量

        self.status_var = StringVar(value="未绑定窗口")
        status_label = tb.Label(
            control_frame, textvariable=self.status_var, bootstyle=INFO,
            font=("微软雅黑", 10, "bold"), padding=(10, 0)
        )
        status_label.pack(side=RIGHT, padx=10)

        # 检测状态指示器
        self.status_indicator = tb.Label(
            self, text="未检测", bootstyle=DANGER, font=("微软雅黑", 9), width=10
        )
        self.status_indicator.pack(side=RIGHT, pady=5, padx=5)

    def _show_model_error(self):
        """显示模型加载错误提示"""
        tb.Label(
            self, text="警告: YOLOv5模型加载失败，检测功能不可用",
            bootstyle=DANGER, font=("微软雅黑", 10), padding=5
        ).pack(fill=X, pady=5, padx=5)

    def _create_main_content_area(self):
        """创建主要内容区域"""
        main_content_frame = tb.Frame(self)
        main_content_frame.pack(fill=BOTH, expand=True, pady=5, padx=5)

        # 左侧：识别信息和力度表
        left_frame = tb.Frame(main_content_frame, width=400)
        left_frame.pack(side=LEFT, fill=BOTH, expand=False, padx=(0, 5))
        left_frame.pack_propagate(False)
        left_frame.grid_rowconfigure(0, weight=4)
        left_frame.grid_rowconfigure(1, weight=5)
        left_frame.grid_columnconfigure(0, weight=1)

        # 识别信息区域
        self._create_info_area(left_frame)

        # 力度值参考表格
        self._create_power_table(left_frame)

        # 右侧：图像显示区域
        self._create_image_display_area(main_content_frame)

    def _create_info_area(self, parent):
        """创建信息显示区域"""
        info_frame = tb.LabelFrame(parent, text="识别信息", bootstyle=PRIMARY, padding=5)
        info_frame.grid(row=0, column=0, sticky=NSEW, pady=(0, 5))

        info_split_frame = tb.Frame(info_frame)
        info_split_frame.pack(fill=BOTH, expand=True)

        # 左侧：信息显示区
        self.info_left_frame = tb.Frame(info_split_frame)
        self.info_left_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 2))
        self.info_text = tk.Text(
            self.info_left_frame, wrap=tk.WORD, font=("微软雅黑", 10),
            padx=2, pady=2, relief=tk.FLAT, height=10, width=22
        )
        self.info_text.pack(fill=BOTH, expand=True)
        self.info_text.config(state=tk.DISABLED)

        # 右侧：目标选择区
        self._create_target_selector(info_split_frame)

        # 配置文本标签样式
        self._configure_text_tags()

        # 初始化显示文本
        self._update_info_text("等待识别...\n", "normal")

    def _create_target_selector(self, parent):
        """创建目标选择器"""
        self.info_right_frame = tb.Frame(parent)
        self.info_right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(2, 0))

        # 目标1选择
        tb.Label(self.info_right_frame, text="目标1:", font=("微软雅黑", 9, "bold")).pack(anchor=W, pady=(0, 2))
        self.target1_combobox = ttk.Combobox(
            self.info_right_frame, textvariable=self.target1_var, state="readonly",
            font=("微软雅黑", 9), width=10
        )
        self.target1_combobox.pack(fill=X, pady=(0, 5))
        self.target1_combobox['values'] = []
        self.target1_combobox.bind("<<ComboboxSelected>>", self.on_target_selected)

        # 目标2选择
        tb.Label(self.info_right_frame, text="目标2:", font=("微软雅黑", 9, "bold")).pack(anchor=W, pady=(0, 2))
        self.target2_combobox = ttk.Combobox(
            self.info_right_frame, textvariable=self.target2_var, state="readonly",
            font=("微软雅黑", 9), width=10
        )
        self.target2_combobox.pack(fill=X, pady=(0, 5))
        self.target2_combobox['values'] = []
        self.target2_combobox.bind("<<ComboboxSelected>>", self.on_target_selected)

        # 说明文字
        tb.Label(
            self.info_right_frame, text="选择两个目标计算屏距和力度（不包含风向与高差）",
            font=("微软雅黑", 8), wraplength=120, justify=LEFT
        ).pack(anchor=W, pady=(10, 0))

    def _configure_text_tags(self):
        """配置文本标签样式"""
        for angle, color in Config.TEXT_COLORS["angles"].items():
            self.info_text.tag_config(f"angle_{angle}", foreground=color, font=("微软雅黑", 10, "bold"))
        self.info_text.tag_config("power", foreground=Config.TEXT_COLORS["power"], font=("微软雅黑", 10, "bold"))
        self.info_text.tag_config("normal", foreground=Config.TEXT_COLORS["normal"])
        self.info_text.tag_config("warning", foreground=Config.TEXT_COLORS["warning"], font=("微软雅黑", 10, "bold"))
        self.info_text.tag_config("error", foreground=Config.TEXT_COLORS["error"], font=("微软雅黑", 10, "bold"))
        self.info_text.tag_config("last_record", foreground=Config.TEXT_COLORS["last_record"], font=("微软雅黑", 9))

    def _create_power_table(self, parent):
        """创建力度参考表格"""
        power_frame = tb.LabelFrame(parent, text="力度值参考 (角度/屏距)", bootstyle=INFO, padding=5)
        power_frame.grid(row=1, column=0, sticky=NSEW)

        style = ttk.Style()
        style.configure("Power.Treeview", rowheight=28, fieldbackground="#ffffff",
                        background="white", font=("微软雅黑", 10))
        style.configure("Power.Treeview.Heading", font=("微软雅黑", 10, "bold"),
                        background="#e9ecef", foreground="#2d3436", relief="ridge")

        columns = ["屏距"] + [f"{angle}度" for angle in Config.ANGLE_POWER_DATA.keys()]
        self.power_tree = ttk.Treeview(power_frame, columns=columns, show="headings",
                                       height=12, style="Power.Treeview")

        for col in columns:
            self.power_tree.heading(col, text=col)
            self.power_tree.column(col, width=80, anchor="center")

        # 填充表格数据
        for distance in range(1, 21):
            values = [distance]
            for angle in Config.ANGLE_POWER_DATA.keys():
                values.append(Config.ANGLE_POWER_DATA[angle].get(distance, ""))
            item = self.power_tree.insert("", END, values=values)
            if distance % 2 == 0:
                self.power_tree.item(item, tags=('evenrow',))

        self.power_tree.tag_configure('evenrow', background='#f1f8e9')

        # 添加滚动条
        scrollbar = ttk.Scrollbar(power_frame, orient=VERTICAL, command=self.power_tree.yview)
        self.power_tree.configure(yscrollcommand=scrollbar.set)
        self.power_tree.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

    def _create_image_display_area(self, parent):
        """创建图像显示区域"""
        right_frame = tb.Frame(parent)
        right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(5, 0), ipadx=5, ipady=5)

        image_frame = tb.LabelFrame(right_frame, text="检测画面", bootstyle=PRIMARY, padding=10)
        image_frame.pack(fill=BOTH, expand=True)

        style = ttk.Style()
        style.configure("ImageLabel.TLabel", background="#f8f9fa")
        self.image_label = tb.Label(image_frame, style="ImageLabel.TLabel", relief=SUNKEN)
        self.image_label.pack(fill=BOTH, expand=True)

    def _start_window_management(self):
        """启动窗口管理机制（置顶等）"""

        def move_to_top():
            try:
                self.master.master.master.wm_attributes('-topmost', 1)
                self.master.master.master.wm_attributes('-topmost', 0)
            except:
                pass
            self.after(100, move_to_top)

        move_to_top()

    def _update_info_text(self, text, tag="normal"):
        """更新信息文本区域"""
        self.info_text.config(state=tk.NORMAL)
        self.info_text.insert(tk.END, text, tag)
        self.info_text.config(state=tk.DISABLED)
        self.info_text.see(tk.END)

    def refresh_windows(self):
        """刷新窗口列表"""
        self.window_list['values'] = []
        self.window_dict = {}

        def enum_handler(hwnd, ctx):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title.strip():
                    self.window_dict[title] = hwnd

        win32gui.EnumWindows(enum_handler, None)
        self.window_list['values'] = list(self.window_dict.keys())
        if self.window_list['values']:
            self.window_list.current(0)

    def toggle_detection(self):
        """切换检测状态"""
        if not self.model_loaded:
            messagebox.showerror("错误", "模型加载失败，无法启动检测功能")
            return

        if not self.detection_running:
            selected_title = self.window_list.get()
            if not selected_title:
                messagebox.showwarning("警告", "请先选择一个窗口")
                return

            self.hwnd = self.window_dict[selected_title]
            self.detection_running = True
            # 更新按钮为"停止检测"
            self.bind_btn.config(text="停止检测", bootstyle=DANGER)
            self.status_var.set(f"正在检测: {selected_title}")
            self.status_indicator.config(text="检测中", bootstyle=SUCCESS)
            self.timer = self.after(500, self.update_frame)
        else:
            self.detection_running = False
            # 更新按钮为"绑定窗口"
            self.bind_btn.config(text="绑定窗口", bootstyle=SUCCESS)
            self.status_var.set("已停止检测")
            self.status_indicator.config(text="已停止", bootstyle=WARNING)
            if self.timer:
                self.after_cancel(self.timer)
                self.timer = None

    def grab_window(self, hwnd):
        """捕获指定窗口的图像"""
        try:
            # 获取窗口客户区坐标并转换为屏幕坐标
            left, top, right, bot = win32gui.GetClientRect(hwnd)
            left, top = win32gui.ClientToScreen(hwnd, (left, top))
            right, bot = win32gui.ClientToScreen(hwnd, (right, bot))
            width, height = right - left, bot - top

            if width <= 0 or height <= 0:
                return None

            # 捕获窗口图像
            hwndDC = win32gui.GetDC(hwnd)
            mfcDC = win32ui.CreateDCFromHandle(hwndDC)
            saveDC = mfcDC.CreateCompatibleDC()
            saveBitMap = win32ui.CreateBitmap()
            saveBitMap.CreateCompatibleBitmap(mfcDC, width, height)
            saveDC.SelectObject(saveBitMap)
            saveDC.BitBlt((0, 0), (width, height), mfcDC, (0, 0), win32con.SRCCOPY)

            # 转换为OpenCV格式
            bmpinfo = saveBitMap.GetInfo()
            bmpstr = saveBitMap.GetBitmapBits(True)
            img = np.frombuffer(bmpstr, dtype=np.uint8)
            img.shape = (bmpinfo['bmHeight'], bmpinfo['bmWidth'], 4)

            # 清理资源
            win32gui.ReleaseDC(hwnd, hwndDC)
            saveDC.DeleteDC()
            win32gui.DeleteObject(saveBitMap.GetHandle())

            return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        except Exception as e:
            print(f"窗口捕获异常: {e}")
            return None

    @staticmethod
    def union_rects(rects):
        """合并多个矩形为一个边界矩形"""
        if not rects:
            return None
        x1 = min(r[0] for r in rects)
        y1 = min(r[1] for r in rects)
        x2 = max(r[2] for r in rects)
        y2 = max(r[3] for r in rects)
        return (x1, y1, x2, y2)

    @staticmethod
    def box_center(x1, y1, x2, y2):
        """计算矩形中心坐标"""
        return (int((x1 + x2) // 2), int((y1 + y2) // 2))

    def update_target_comboboxes(self):
        """更新两个目标选择框，添加手动选择判断"""
        all_targets = self.get_all_targets()
        current_target1 = self.target1_var.get()
        current_target2 = self.target2_var.get()

        # 筛选红方和蓝方目标
        red_targets = [t for t in all_targets if "红方" in t]
        blue_targets = [t for t in all_targets if "蓝方" in t]

        # 目标选项去重
        target2_values = [target for target in all_targets if target != current_target1]
        target1_values = [target for target in all_targets if target != current_target2]

        # 更新下拉框选项
        self.target1_combobox['values'] = target1_values
        self.target2_combobox['values'] = target2_values

        # 只有在没有手动选择的情况下才执行自动选择
        auto_selected = False
        if not self.manual_selection:
            auto_selected = self._auto_select_targets(red_targets, blue_targets, all_targets,
                                                      target1_values, target2_values)

        if auto_selected:
            self.update_display_info()

    def _auto_select_targets(self, red_targets, blue_targets, all_targets,
                             target1_values, target2_values):
        """自动选择目标的逻辑实现"""
        auto_selected = False

        # 检查当前选择是否仍然有效
        current_t1_valid = self.target1_var.get() in target1_values
        current_t2_valid = self.target2_var.get() in target2_values

        # 如果当前选择有效，不进行自动选择
        if current_t1_valid and current_t2_valid:
            return False

        # 有红方和蓝方目标时，优先选择
        if len(red_targets) > 0 and len(blue_targets) > 0:
            if not current_t1_valid:
                self.target1_var.set(red_targets[0])
                auto_selected = True

            if not current_t2_valid:
                self.target2_var.set(blue_targets[0])
                auto_selected = True
        else:
            # 只有单一类型目标时的处理
            if len(all_targets) >= 2:
                if not current_t1_valid:
                    self.target1_var.set(all_targets[0])
                    auto_selected = True
                if not current_t2_valid:
                    self.target2_var.set(all_targets[1])
                    auto_selected = True
            elif len(all_targets) == 1:
                if not current_t1_valid:
                    self.target1_var.set(all_targets[0])
                    auto_selected = True
                self.target2_var.set("")

        # 处理目标重复情况
        if self.target1_var.get() == self.target2_var.get() and len(target2_values) > 0:
            for t in target2_values:
                if t != self.target1_var.get():
                    self.target2_var.set(t)
                    auto_selected = True
                    break

        return auto_selected

    def get_all_targets(self):
        """获取所有目标列表（红方+蓝方），确保红方在前"""
        targets = []
        # 添加红方目标（按ID排序）
        for kid in sorted(self.damagers.keys()):
            targets.append(f"红方{kid}")
        # 添加蓝方目标（按ID排序）
        for kid in sorted(self.me.keys()):
            targets.append(f"蓝方{kid}")
        return targets

    def parse_target(self, target_str):
        """解析目标字符串为类型和ID"""
        if not target_str:
            return None, None  # (类型, ID)
        if "红方" in target_str:
            try:
                tid = int(target_str.replace("红方", ""))
                return "red", tid
            except:
                return None, None
        if "蓝方" in target_str:
            try:
                tid = int(target_str.replace("蓝方", ""))
                return "blue", tid
            except:
                return None, None
        return None, None

    def on_target_selected(self, event=None):
        """目标选择变化时更新显示，标记手动选择状态"""
        # 用户手动选择时锁定，禁用自动选择
        self.manual_selection = True
        self.update_target_comboboxes()  # 确保选项联动
        self.update_display_info()

    def update_display_info(self):
        """更新显示信息，优先显示上次有效记录"""
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)

        num_red = len(self.damagers)
        num_blue = len(self.me)
        unit = self._calculate_unit()

        valid_data = unit is not None and (num_red > 0 or num_blue > 0)
        valid_found = False
        detected_distances = []

        if valid_data:
            valid_found, detected_distances = self._process_valid_data(num_red, num_blue, unit)

        # 无当前有效数据时，显示上次记录
        if not valid_found:
            self._display_last_record()

        # 添加更新时间
        self.info_text.insert(tk.END, "-" * 29 + "\n", "normal")
        self.info_text.insert(tk.END, f"⏱️ 更新: {datetime.now().strftime('%H:%M:%S')}", "normal")

        self.info_text.config(state=tk.DISABLED)
        self.info_text.see(tk.END)

        # 高亮屏距表格
        self._highlight_power_table(detected_distances)

    def _calculate_unit(self):
        #计算单位长度（基于框选区域）
        if self.kuang_row is not None:
            try:
                kx1, ky1, kx2, ky2 = int(self.kuang_row['xmin']), int(self.kuang_row['ymin']), \
                                     int(self.kuang_row['xmax']), int(self.kuang_row['ymax'])
                kuang_width = max(1, kx2 - kx1)  # 确保宽度至少为1
                unit = kuang_width / 10.0
                return unit if unit > 0 else None
            except (KeyError, ValueError, TypeError):
                return None
        return None

    def _process_valid_data(self, num_red, num_blue, unit):
        """处理有效数据并显示"""
        # 解析目标
        t1_type, t1_id = self.parse_target(self.target1_var.get())
        t2_type, t2_id = self.parse_target(self.target2_var.get())

        # 基础信息
        self.info_text.insert(tk.END, f"检测到 {num_red} 个红方, {num_blue} 个蓝方\n\n", "normal")

        targets = []
        # 收集目标位置
        if t1_type == "red" and t1_id in self.damagers:
            targets.append(("红方", t1_id, self.damagers[t1_id]['pos']))
        elif t1_type == "blue" and t1_id in self.me:
            targets.append(("蓝方", t1_id, self.me[t1_id]['pos']))

        if t2_type == "red" and t2_id in self.damagers:
            targets.append(("红方", t2_id, self.damagers[t2_id]['pos']))
        elif t2_type == "blue" and t2_id in self.me:
            targets.append(("蓝方", t2_id, self.me[t2_id]['pos']))

        # 计算屏距并更新上次记录
        if len(targets) == 2 and unit > 0:
            (t1_name, t1_id, t1_pos) = targets[0]
            (t2_name, t2_id, t2_pos) = targets[1]
            dx = abs(t1_pos[0] - t2_pos[0])
            dy = abs(t1_pos[1] - t2_pos[1])

            try:
                screen_dist = round(dx / unit)
                height_add = int(dy / unit)
            except (ZeroDivisionError, TypeError):
                screen_dist = 0
                height_add = 0

            if 1 <= screen_dist <= 20:
                # 显示当前有效信息
                self.info_text.insert(tk.END,
                                      f"【{t1_name}{t1_id} → {t2_name}{t2_id}】 屏距: {screen_dist:2d} 高差: {height_add:2d}",
                                      "normal")
                self.info_text.insert(tk.END, "推荐力度:\n", "normal")

                # 存储力度数据
                current_powers = {}
                for angle in sorted(Config.ANGLE_POWER_DATA.keys()):
                    p = Config.ANGLE_POWER_DATA[angle].get(screen_dist, "N/A")
                    current_powers[angle] = p
                    self.info_text.insert(tk.END, f" ", "normal")
                    self.info_text.insert(tk.END, f"{angle}°", f"angle_{angle}")
                    self.info_text.insert(tk.END, ": ", "normal")
                    self.info_text.insert(tk.END, f"{p}\n", "power")

                self.info_text.insert(tk.END, "\n", "normal")

                # 更新上次有效记录
                self.last_valid_info = {
                    'targets': (f"{t1_name}{t1_id}", f"{t2_name}{t2_id}"),
                    'screen_dist': screen_dist,
                    'height_add': height_add,
                    'powers': current_powers,
                    'time': datetime.now()
                }

                return True, [screen_dist]

        return False, []

    def _display_last_record(self):
        """显示上次有效记录"""
        if self.last_valid_info:
            t1, t2 = self.last_valid_info['targets']
            self.info_text.insert(tk.END, f"【上次记录】{t1} → {t2}\n\n", "last_record")
            self.info_text.insert(tk.END,
                                  f"屏距: {self.last_valid_info['screen_dist']} 高差: {self.last_valid_info['height_add']}",
                                  "last_record")
            self.info_text.insert(tk.END, "推荐力度:\n", "last_record")

            for angle in sorted(self.last_valid_info['powers'].keys()):
                p = self.last_valid_info['powers'][angle]
                self.info_text.insert(tk.END, f" ", "last_record")
                self.info_text.insert(tk.END, f"{angle}°", f"angle_{angle}")
                self.info_text.insert(tk.END, ": ", "last_record")
                self.info_text.insert(tk.END, f"{p}\n", "power")

            self.info_text.insert(tk.END, "\n", "last_record")
            self.info_text.insert(tk.END, f"记录时间: {self.last_valid_info['time'].strftime('%H:%M:%S')}\n",
                                  "last_record")
        else:
            # 无任何记录时显示提示
            if not self.target1_var.get() or not self.target2_var.get():
                self.info_text.insert(tk.END, "等待目标出现...\n", "warning")
            else:
                self.info_text.insert(tk.END, "未找到选中的目标组合，请检查选择\n", "warning")

    def _highlight_power_table(self, detected_distances):
        """高亮屏距表格中对应的行"""
        highlighted_dists = set(d for d in detected_distances if 1 <= d <= 20)
        for item in self.power_tree.get_children():
            distance = int(self.power_tree.item(item, "values")[0])
            tag = ('highlight', 'evenrow') if distance % 2 == 0 else ('highlight',)

            if distance in highlighted_dists:
                self.power_tree.item(item, tags=tag)
            else:
                self.power_tree.item(item, tags=('evenrow',) if distance % 2 == 0 else ())

        # 确保标签样式已配置
        if not self.power_tree.tag_has('highlight'):
            self.power_tree.tag_configure('highlight', background='#ffebcd')
        if not self.power_tree.tag_has('evenrow'):
            self.power_tree.tag_configure('evenrow', background='#f9f9f9')

    def calculate_iou(self, box1, box2):
        """计算两个边界框的交并比(IoU)"""
        x1, y1, x2, y2 = box1
        x1g, y1g, x2g, y2g = box2

        # 计算交集区域
        x1i = max(x1, x1g)
        y1i = max(y1, y1g)
        x2i = min(x2, x2g)
        y2i = min(y2, y2g)

        # 计算交集面积
        inter_area = max(0, x2i - x1i + 1) * max(0, y2i - y1i + 1)

        # 计算两个框的面积
        box1_area = (x2 - x1 + 1) * (y2 - y1 + 1)
        box2_area = (x2g - x1g + 1) * (y2g - y1g + 1)

        # 计算并集面积
        union_area = box1_area + box2_area - inter_area

        # 计算IoU
        return inter_area / union_area if union_area > 0 else 0

    def remove_overlapping_boxes(self, boxes):
        """移除重叠的边界框，保留置信度最高的"""
        if not boxes:
            return []

        # 按置信度排序
        boxes_sorted = sorted(boxes, key=lambda x: x['confidence'], reverse=True)
        keep = []

        while boxes_sorted:
            # 保留置信度最高的框
            current = boxes_sorted[0]
            keep.append(current)

            # 移除与当前框重叠度高的框
            boxes_sorted = [
                box for box in boxes_sorted[1:]
                if self.calculate_iou(
                    (current['xmin'], current['ymin'], current['xmax'], current['ymax']),
                    (box['xmin'], box['ymin'], box['xmax'], box['ymax'])
                ) < Config.OVERLAP_THRESHOLD
            ]

        return keep

    def update_frame(self):
        """更新检测帧"""
        if not self.detection_running or self.hwnd is None:
            return

        try:
            # 重置当前图像
            self.current_jm_img = None

            # 捕获窗口图像
            frame = self.grab_window(self.hwnd)
            if frame is None:
                self._handle_detection_error(f"无法捕获窗口画面 - {datetime.now().strftime('%H:%M:%S')}")
                return

            # 检测游戏界面
            results = self.model(frame)
            df = results.pandas().xyxy[0]
            jm_df = df[(df['name'] == 'jm') & (df['confidence'] >= Config.JM_CONF_THRESHOLD)]

            # 无法识别对局时的处理
            if len(jm_df) == 0:
                self._reset_detection_data()
                self._handle_detection_warning(f"未检测到对战界面 - {datetime.now().strftime('%H:%M:%S')}")
                return

            # 处理游戏界面区域
            jm_img = self._process_game_area(frame, jm_df)
            if jm_img is None:
                self._handle_detection_error(f"检测区域为空 - {datetime.now().strftime('%H:%M:%S')}")
                return

            # 设置当前图像
            self.current_jm_img = jm_img

            # 二次检测目标
            results2 = self.model(jm_img)
            df2 = results2.pandas().xyxy[0]

            # 处理框选区域
            self._process_kuang_area(df2)

            # 获取选中目标ID
            selected_ids = self._get_selected_target_ids()

            # 处理红方和蓝方目标
            self._process_targets(df2, selected_ids)

            # 更新目标选择框和显示信息
            self.update_target_comboboxes()
            self.update_display_info()

            # 显示处理后的图像
            self._display_image(jm_img)

        except Exception as e:
            print("更新帧异常:", e)
            self.info_text.config(state=tk.NORMAL)
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, f"❌ 错误: {str(e)[:50]}...\n", "error")
            self.info_text.insert(tk.END, f"⏱️ 时间: {datetime.now().strftime('%H:%M:%S')}\n", "normal")
            self.info_text.config(state=tk.DISABLED)

        # 继续循环
        if self.detection_running:
            self.timer = self.after(300, self.update_frame)

    def _process_game_area(self, frame, jm_df):
        """处理游戏界面区域"""
        rects = [(int(r['xmin']), int(r['ymin']), int(r['xmax']), int(r['ymax'])) for _, r in jm_df.iterrows()]
        x1, y1, x2, y2 = self.union_rects(rects)

        if not x1 or not y1 or not x2 or not y2:
            return None

        h, w = frame.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w - 1, x2), min(h - 1, y2)

        jm_img = frame[y1:y2, x1:x2].copy()
        return jm_img if jm_img.size > 0 else None

    def _process_kuang_area(self, df2):
        """处理框选区域"""
        kuang_all = df2[(df2['name'] == 'kuang') & (df2['confidence'] >= Config.KUANG_CONF_THRESHOLD)]

        if len(kuang_all) > 0 and self.kuang_stable_count < Config.KUANG_STABLE_THRESHOLD:
            best_kuang = kuang_all.sort_values('confidence', ascending=False).iloc[0]

            # 检查是否需要更新框选区域
            if (self.kuang_row is None) or (best_kuang['confidence'] > self.kuang_row['confidence']) or \
                    (abs(best_kuang['xmin'] - self.kuang_row['xmin']) > 1 or
                     abs(best_kuang['ymin'] - self.kuang_row['ymin']) > 1):
                self.kuang_row = best_kuang
                self.kuang_stable_count = 1  # 重置计数
            else:
                # 连续识别到相同位置，增加稳定计数
                self.kuang_stable_count += 1

        # 绘制框选区域（仅在未稳定且图像存在时）
        if self.current_jm_img is not None and self.kuang_row is not None and self.kuang_stable_count < Config.KUANG_STABLE_THRESHOLD:
            kx1, ky1, kx2, ky2 = int(self.kuang_row['xmin']), int(self.kuang_row['ymin']), \
                                 int(self.kuang_row['xmax']), int(self.kuang_row['ymax'])
            cv2.rectangle(self.current_jm_img, (kx1, ky1), (kx2, ky2), (255, 255, 0), 2)

    def _get_selected_target_ids(self):
        """获取选中的目标ID"""
        t1_type, t1_id = self.parse_target(self.target1_var.get())
        t2_type, t2_id = self.parse_target(self.target2_var.get())

        selected_ids = set()
        if t1_type == "red" and t1_id is not None:
            selected_ids.add(("red", t1_id))
        if t1_type == "blue" and t1_id is not None:
            selected_ids.add(("blue", t1_id))
        if t2_type == "red" and t2_id is not None:
            selected_ids.add(("red", t2_id))
        if t2_type == "blue" and t2_id is not None:
            selected_ids.add(("blue", t2_id))

        return selected_ids

    def _process_targets(self, df2, selected_ids):
        """处理红方和蓝方目标"""
        # 处理红方目标
        damager_df = df2[(df2['name'] == 'damager') & (df2['confidence'] >= Config.DAMAGER_CONF_THRESHOLD)]
        damager_list = [row for _, row in damager_df.iterrows()]
        filtered_damagers = self.remove_overlapping_boxes(damager_list)
        self._update_target_data(filtered_damagers, "red", self.damagers, selected_ids, self.current_jm_img)

        # 处理蓝方目标
        me_df = df2[(df2['name'] == 'me') & (df2['confidence'] >= Config.ME_CONF_THRESHOLD)]
        me_list = [row for _, row in me_df.iterrows()]
        filtered_me = self.remove_overlapping_boxes(me_list)
        self._update_target_data(filtered_me, "blue", self.me, selected_ids, self.current_jm_img)

    def _update_target_data(self, targets, team, target_dict, selected_ids, jm_img):
        """更新目标数据并绘制"""
        current_targets = {}
        next_id = 0
        used_ids = set()

        for row in targets:
            x1, y1, x2, y2 = int(row['xmin']), int(row['ymin']), int(row['xmax']), int(row['ymax'])
            cx, cy = self.box_center(x1, y1, x2, y2)
            conf = row['confidence']

            # 检查是否与低序号目标重叠
            if self._check_overlap_with_lower(target_dict, next_id, cx, cy):
                continue

            # 匹配已有目标
            match_id = self._find_matching_target(target_dict, cx, cy)

            # 确定最终ID
            final_id = self._determine_final_id(match_id, used_ids, next_id, target_dict)

            # 更新目标数据
            target_dict[final_id] = {
                'pos': (cx, cy),
                'miss': 0,
                'conf': max(target_dict.get(final_id, {}).get('conf', 0), conf)
            }
            current_targets[final_id] = target_dict[final_id]
            used_ids.add(final_id)

            # 绘制目标
            self._draw_target(jm_img, x1, y1, x2, y2, final_id, team,
                              (team, final_id) in selected_ids)

        # 清理丢失的目标
        self._cleanup_missing_targets(target_dict, current_targets)

    def _check_overlap_with_lower(self, target_dict, next_id, cx, cy):
        """检查是否与低序号目标重叠"""
        for kid in sorted(target_dict.keys()):
            if kid >= next_id:
                continue
            kid_pos = target_dict[kid]['pos']
            dist = (kid_pos[0] - cx) ** 2 + (kid_pos[1] - cy) ** 2
            if dist < Config.TARGET_DISTANCE_THRESHOLD:
                return True
        return False

    def _find_matching_target(self, target_dict, cx, cy):
        """寻找匹配的已有目标"""
        match_id = None
        min_dist = float('inf')

        for kid, info in target_dict.items():
            dist = (info['pos'][0] - cx) ** 2 + (info['pos'][1] - cy) ** 2
            if dist < min_dist and dist < Config.TARGET_DISTANCE_THRESHOLD:
                min_dist = dist
                match_id = kid

        return match_id

    def _determine_final_id(self, match_id, used_ids, next_id, target_dict):
        """确定目标的最终ID"""
        if match_id is not None and match_id not in used_ids:
            return match_id
        else:
            while next_id in target_dict or next_id in used_ids:
                next_id += 1
            return next_id

    def _draw_target(self, jm_img, x1, y1, x2, y2, target_id, team, is_selected):
        """绘制目标框和信息"""
        color_config = Config.COLORS["red_team"] if team == "red" else Config.COLORS["blue_team"]

        # 绘制基础框
        cv2.rectangle(jm_img, (x1, y1), (x2, y2), color_config["box"], 1)

        # 绘制文本背景
        cv2.rectangle(jm_img, (x1, max(0, y1 - 16)), (x1 + 30, y1), color_config["text_bg"], -1)

        # 绘制ID文本
        cv2.putText(jm_img, f"{target_id}", (x1 + 3, max(0, y1 - 3)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, color_config["text"], 1)

        # 如果选中，叠加黄色边框
        if is_selected:
            cv2.rectangle(jm_img, (x1 - 1, y1 - 1), (x2 + 1, y2 + 1),
                          Config.COLORS["selected"]["box"], 2)

    def _cleanup_missing_targets(self, target_dict, current_targets):
        """清理丢失的目标"""
        remove_ids = [kid for kid in target_dict if kid not in current_targets]
        for kid in remove_ids:
            target_dict[kid]['miss'] += 1
            if target_dict[kid]['miss'] >= 3:
                del target_dict[kid]

    def _display_image(self, jm_img):
        """显示处理后的图像"""
        h, w = jm_img.shape[:2]

        # 计算缩放比例
        label_w = self.image_label.winfo_width() or 600
        label_h = self.image_label.winfo_height() or 400
        scale = min(label_w / w, label_h / h)
        new_w = max(1, int(w * scale))
        new_h = max(1, int(h * scale))

        # 缩放并转换图像格式
        resized = cv2.resize(jm_img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        rgb_img = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        img_data = cv2.imencode('.png', rgb_img)[1].tobytes()

        # 显示图像
        img = tb.PhotoImage(width=new_w, height=new_h, data=img_data, format='png')
        self.image_label.config(image=img)
        self.image_label.image = img

    def _handle_detection_error(self, message):
        """处理检测错误"""
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(tk.END, f"{message}\n", "error")
        self.info_text.config(state=tk.DISABLED)
        self.timer = self.after(500, self.update_frame)

    def _handle_detection_warning(self, message):
        """处理检测警告"""
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(tk.END, f"{message}\n", "warning")
        self.info_text.config(state=tk.DISABLED)
        self.timer = self.after(500, self.update_frame)

    def _reset_detection_data(self):
        """重置检测数据，同时重置手动选择标记"""
        self.kuang_row = None
        self.kuang_stable_count = 0
        self.damagers = {}
        self.me = {}
        # 当目标数据重置时，清除手动选择标记，允许重新自动选择
        self.manual_selection = False
        self.update_target_comboboxes()
