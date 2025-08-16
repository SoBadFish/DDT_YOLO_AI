from tkinter import ttk, PhotoImage
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from d_calculator import CalculationPanel
from screen_distance import DetectionPanel
import os
import sys
from screen_distance import resource_path  # 复用资源路径函数


class MainApplication(tb.Window):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 设置窗口标题和样式
        self.title("弹弹堂辅助工具")

        # 设置窗口初始大小和最小尺寸
        self.geometry("1300x800")
        self.minsize(1200, 750)

        # 改进的窗口图标设置
        self.set_window_icon()

        self.create_widgets()

        # 窗口关闭事件处理
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def set_window_icon(self):
        """设置窗口图标，兼容多种情况并处理常见错误"""
        try:
            # 确保文件名完整（检查是否缺少扩展名）
            ico_filename = "logo.ico"
            ico_path = resource_path(ico_filename)

            # 检查文件是否存在
            if not os.path.exists(ico_path):
                print(f"图标文件不存在: {ico_path}")
                # 尝试查找相似文件名（处理可能的拼写错误）
                similar_files = [f for f in os.listdir(os.path.dirname(ico_path))
                                 if f.lower().startswith("logo") and f.lower().endswith((".ico", ".png", ".jpg"))]
                if similar_files:
                    print(f"找到相似文件: {', '.join(similar_files)}")
                return

            # 检查文件扩展名是否正确
            if not ico_path.lower().endswith(".ico"):
                print(f"警告: 图标文件不是.ico格式 - {ico_path}")
                return

            # 尝试读取文件验证其有效性
            try:
                with open(ico_path, 'rb') as f:
                    header = f.read(4)  # 读取文件头验证
                    if header[:3] != b'BMZ':  # ICO文件典型头标识
                        print(f"警告: 图标文件可能损坏或不是有效的ICO文件")
            except Exception as e:
                print(f"无法读取图标文件: {str(e)}")
                return

            # 方法1: 使用iconbitmap (适用于Windows)
            self.iconbitmap(ico_path)


            # 方法2: 使用wm iconphoto (更通用的方法)
            try:
                icon_img = PhotoImage(file=ico_path)
                self.tk.call('wm', 'iconphoto', self._w, icon_img)
                self.window_icon = icon_img  # 保留引用
            except Exception as e:
                print(f"使用PhotoImage设置图标失败: {str(e)}")
                # 失败时不中断，继续尝试其他方法

            print("窗口图标设置成功")

        except Exception as e:
            print(f"设置图标失败: {str(e)}")

    def create_widgets(self):
        # 创建主框架，添加内边距
        main_frame = tb.Frame(self, padding=10)
        main_frame.pack(fill=BOTH, expand=True)

        # 创建标签页控件
        self.tab_control = ttk.Notebook(main_frame)
        self.tab_control.pack(fill=BOTH, expand=True, pady=5)

        # 创建d值计算标签页
        d_calculator_tab = tb.Frame(self.tab_control)
        self.tab_control.add(d_calculator_tab, text="D值计算")

        # 创建屏距测算标签页
        screen_distance_tab = tb.Frame(self.tab_control)
        self.tab_control.add(screen_distance_tab, text="屏距测算辅助")

        # 在对应标签页中添加功能面板
        self.calculation_panel = CalculationPanel(d_calculator_tab)
        self.calculation_panel.pack(fill=BOTH, expand=True, padx=3, pady=3)

        self.detection_panel = DetectionPanel(screen_distance_tab)
        self.detection_panel.pack(fill=BOTH, expand=True, padx=3, pady=3)

        # 添加状态栏
        self.status_bar = tb.Label(
            self,
            text="就绪",
            anchor=W,
            bootstyle=SECONDARY,
            font=("微软雅黑", 9)
        )
        self.status_bar.pack(side=BOTTOM, fill=X)

        # 绑定标签页切换事件
        self.tab_control.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def on_tab_changed(self, event):
        """处理标签页切换事件，更新状态栏"""
        current_tab = self.tab_control.select()
        tab_index = self.tab_control.index(current_tab)
        tab_names = ["D值计算", "屏距测算辅助"]

        self.status_bar.config(text=f"当前功能: {tab_names[tab_index]}")

    def on_close(self):
        """处理窗口关闭事件，确保资源正确释放"""
        # 停止屏距测算的检测线程
        if hasattr(self, 'detection_panel') and self.detection_panel.detection_running:
            self.detection_panel.toggle_detection()

        self.destroy()


if __name__ == "__main__":
    # 确保中文显示正常
    app = MainApplication()
    app.mainloop()
