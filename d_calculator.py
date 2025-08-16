import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, StringVar, Listbox, END, MULTIPLE, Label, ttk
import tkinter as tk
import csv
from datetime import datetime
import sys
import os

# --- 获取资源路径 ---
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS  # PyInstaller 打包后的临时路径
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# ===================== 数据表（拆分数字类和其他类道具）=====================
d_values = {
    "伤害道具": {
        "8": 70, "7": 150, "6": 200, "5": 300, "4": 400,
        "3": 500, "1": 600, "2": 600
    },
    "其他道具": {
        "飞机": 0, "POW": 0, "PASS": 100, "隐身": 200, "群隐身": 400,
        "愤怒": 450, "引导": 500, "天使": 500, "穿甲": 500,
        "免坑": 550, "生命恢复": 600, "冰": 700, "原子弹": 700,
        "团队恢复": 800, "盾牌": 950
    },
    "武器": {
        "神风": 90,
        "烈火": 200,
        "手术刀": 120,
        "司马": 200,
        "小鸡": 120,
        "牛头怪": 200,
        "伯爵": 150,
        "竹枪": 150,
        "水果": 150,
        "镰刀": 150,
        "宠物球": 150,
        "圣诞树": 150,
        "飞翔之神": 150,
        "火炮": 150,
        "好声音": 200,
        "家电": 160,
        "天天向上": 200,
        "魔琴": 160,
        "工作狂": 200,
        "飞天跑车": 160,
        "法杖": 160,
        "轰天": 180,
        "扫把": 160,
        "雷霆": 180,
        "花之恋": 180,
        "水枪": 180,
        "加农炮": 180,
        "马桶": 180,
        "棒棒糖": 180,
        "爱心回力标": 190,
        "雪之爱": 180,
        "幸运神": 190,
        "玛雅": 190,
        "冰雪": 190,
        "飞机, 冰": 320,
        "捣蛋鬼": 190,
        "原子弹": 320,
        "天使之赐": 700,
    },

    "宠物技能": {
        "越打越硬 Lv1": 300,
        "越打越硬 Lv2": 500,
        "越打越硬 Lv3": 800,
        "啵咕小剑 Lv1": 300,
        "啵咕小剑 Lv2": 500,
        "啵咕小剑 Lv3": 800,
        "啵咕小盾 Lv1": 300,
        "啵咕小盾 Lv2": 500,
        "啵咕小盾 Lv3": 800,
        "不动如山 Lv1": 300,
        "不动如山 Lv2": 500,
        "不动如山 Lv3": 800,
        "一轮花开 Lv1": 300,
        "一轮花开 Lv2": 500,
        "一轮花开 Lv3": 800,
        "神之雨 Lv1": 800,
        "神之雨 Lv2": 1000,
        "百轮花开 Lv1": 800,
        "百轮花开 Lv2": 1000,
        "定点射击 Lv1": 800,
        "定点射击 Lv2": 1000,
        "蚂蚁刺针 Lv1": 800,
        "蚂蚁刺针 Lv2": 1000,
        "宠物球 Lv1": 1000,
        "宠物球 Lv2": 1200,
        "宠物球 Lv3": 1400,
        "V3炮台 Lv1": 1000,
        "V3炮台 Lv2": 1500,
        "全人类干杯 Lv1": 1000,
        "全人类干杯 Lv2": 1500,
        "飞翔之种 Lv1": 1000,
        "飞翔之种 Lv2": 1500,
        "无限接近无敌 Lv1": 2000,
        "无限接近无敌 Lv2": 2500
    }

}

# 对数字类道具进行排序
sorted_number_items = sorted(d_values["伤害道具"].keys(), key=lambda x: int(x))


# ===================== 带搜索的列表框组件 =====================
class SearchListbox(tb.Frame):
    def __init__(self, parent, title, values=[], **kwargs):
        super().__init__(parent,** kwargs)

        self.title = title
        self.values = values
        self.filtered_values = values
        self.selected_item = None

        # 创建标题（减小字体）
        tb.Label(self, text=title, bootstyle=INFO, font=("微软雅黑", 9, "bold")).pack(anchor=W, pady=(0, 3))

        # 搜索框
        self.search_var = StringVar()
        self.search_var.trace_add("write", self.filter_values)

        search_frame = tb.Frame(self)
        search_frame.pack(fill=X, pady=(0, 3))

        self.search_entry = tb.Entry(search_frame, textvariable=self.search_var, font=("微软雅黑", 9))
        self.search_entry.pack(fill=X, side=LEFT, expand=True)

        self.placeholder_label = Label(search_frame, text="搜索...", fg="gray", font=("微软雅黑", 8))
        self.placeholder_label.place(relx=0.05, rely=0.5, anchor="w")

        # 绑定事件
        self.search_entry.bind("<FocusIn>", self.hide_placeholder)
        self.search_entry.bind("<FocusOut>", self.show_placeholder)
        self.search_var.trace_add("write", self.check_placeholder)

        # 创建列表框和滚动条（减小高度）
        frame = tb.Frame(self)
        frame.pack(fill=BOTH, expand=True)

        self.listbox = Listbox(frame, selectmode=SINGLE, height=6, exportselection=False, font=("微软雅黑", 9))
        self.listbox.pack(side=LEFT, fill=BOTH, expand=True)

        scrollbar = tb.Scrollbar(frame, orient=VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.listbox.config(yscrollcommand=scrollbar.set)

        # 初始化列表
        self.set_values(values)

        # 绑定双击事件
        self.listbox.bind("<Double-1>", self.on_double_click)
        self.check_placeholder()

    def hide_placeholder(self, event=None):
        self.placeholder_label.place_forget()

    def show_placeholder(self, event=None):
        if not self.search_var.get():
            self.placeholder_label.place(relx=0.05, rely=0.5, anchor="w")

    def check_placeholder(self, *args):
        if self.search_var.get():
            self.placeholder_label.place_forget()
        else:
            if not self.search_entry.focus_get() == self.search_entry:
                self.placeholder_label.place(relx=0.05, rely=0.5, anchor="w")

    def set_values(self, values):
        self.values = values
        self.filter_values()

    def filter_values(self, *args):
        search_term = self.search_var.get().lower()
        self.filtered_values = [v for v in self.values if search_term in v.lower()]

        self.listbox.delete(0, END)
        for item in self.filtered_values:
            self.listbox.insert(END, item)

    def on_double_click(self, event):
        if self.listbox.curselection():
            index = self.listbox.curselection()[0]
            self.selected_item = self.listbox.get(index)
            self.event_generate("<<ItemSelected>>")

    def get_selected(self):
        return self.selected_item


# ===================== 已选项目列表框 =====================
class SelectedListbox(tb.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent,** kwargs)

        # 减小标题字体和间距
        tb.Label(self, text="已选项目（双击移除）", bootstyle=PRIMARY, font=("微软雅黑", 9, "bold")).pack(anchor=W, pady=(0, 3))

        frame = tb.Frame(self)
        frame.pack(fill=BOTH, expand=True)

        # 减小列表高度和字体
        self.listbox = Listbox(frame, selectmode=MULTIPLE, height=8, exportselection=False, font=("微软雅黑", 9))
        self.listbox.pack(side=LEFT, fill=BOTH, expand=True)

        scrollbar = tb.Scrollbar(frame, orient=VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.listbox.config(yscrollcommand=scrollbar.set)

        self.listbox.bind("<Double-1>", self.on_double_click)

    def add_item(self, item):
        for i in range(self.listbox.size()):
            if self.listbox.get(i) == item:
                return False
        self.listbox.insert(END, item)
        return True

    def remove_selected(self):
        for i in reversed(self.listbox.curselection()):
            self.listbox.delete(i)

    def clear_all(self):
        self.listbox.delete(0, END)

    def get_all_items(self):
        return [self.listbox.get(i) for i in range(self.listbox.size())]

    def on_double_click(self, event):
        if self.listbox.curselection():
            self.listbox.delete(self.listbox.curselection()[0])


# ===================== 计算函数 =====================
def calculate_d_value(base_d, agility, attack):
    try:
        agility = float(agility) if agility else 0
        attack = float(attack) if attack else 0
        result = base_d + (1600 - (1200 * agility) / (1200 + agility) + attack / 10)
        return round(result, 2)
    except (ValueError, TypeError):
        return None


def calculate_multiple_items_d(items, use_berserk=False):
    total_base_d = 0
    for item in items:
        found = False
        for category, items_dict in d_values.items():
            if item in items_dict:
                # 如果是武器且启用了必杀，额外加140
                if category == "武器" and use_berserk:
                    total_base_d += items_dict[item] + 140
                else:
                    total_base_d += items_dict[item]
                found = True
                break
        if not found:
            return None
    return total_base_d


def calculate_final_d(total_base_d, agility, attack):
    return calculate_d_value(total_base_d, agility, attack)


def save_to_csv(record):
    filename = "d_value_records.csv"
    try:
        with open(filename, mode='a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(record)
        return True
    except Exception as e:
        messagebox.showerror("保存失败", str(e))
        return False


# ===================== 计算面板类（支持切换角色）=====================
class CalculationPanel(tb.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent,** kwargs)

        # 存储双方数据的字典，新增必杀状态
        self.side_data = {
            "我方": {
                "agility": StringVar(),
                "attack": StringVar(),
                "use_berserk": tk.BooleanVar(value=False),  # 必杀状态
                "selected_items": [],
                "total_base_d": StringVar(value="0"),
                "total_d": StringVar(value="--")
            },
            "敌方": {
                "agility": StringVar(),
                "attack": StringVar(),
                "use_berserk": tk.BooleanVar(value=False),  # 必杀状态
                "selected_items": [],
                "total_base_d": StringVar(value="0"),
                "total_d": StringVar(value="--")
            }
        }

        self.current_side = "我方"  # 默认显示我方

        self.create_widgets()
        self.bind_calculation_events()

    def create_widgets(self):
        # 创建角色选择区域
        side_frame = tb.Frame(self)
        side_frame.pack(fill=X, pady=(0, 5))

        tb.Label(side_frame, text="选择角色:", font=("微软雅黑", 10)).pack(side=LEFT, padx=(0, 10))

        # 自定义 ttk 样式，美化 Combobox
        style = ttk.Style(self)
        style.configure("Custom.TCombobox",
                        fieldbackground=tb.Style().lookup(".", "background"),
                        background=tb.Style().lookup(".", "background"),
                        foreground=tb.Style().lookup(".", "foreground"),
                        bordercolor=tb.Style().lookup("Primary.TButton", "bordercolor"),
                        focusthickness=1,
                        focuscolor=tb.Style().lookup("Primary.TButton", "hoverbackground")
                        )
        style.map("Custom.TCombobox",
                  fieldbackground=[("readonly", tb.Style().lookup(".", "background"))],
                  background=[("readonly", tb.Style().lookup(".", "background"))],
                  foreground=[("readonly", tb.Style().lookup(".", "foreground"))],
                  bordercolor=[("focus", tb.Style().lookup("Primary.TButton", "bordercolor"))],
                  focuscolor=[("focus", tb.Style().lookup("Primary.TButton", "hoverbackground"))]
                  )

        self.side_var = StringVar(value=self.current_side)
        side_combobox = ttk.Combobox(
            side_frame,
            textvariable=self.side_var,
            values=["我方", "敌方"],
            state="readonly",
            width=10,
            font=("微软雅黑", 10),
            style="Custom.TCombobox"
        )
        side_combobox.pack(side=LEFT)
        side_combobox.bind("<<ComboboxSelected>>", self.on_side_changed)

        # 添加必杀选项
        berserk_check = tb.Checkbutton(
            side_frame,
            text="使用必杀",
            variable=self.side_data[self.current_side]["use_berserk"],
            bootstyle="success-round-toggle",
            command=self.calculate_all
        )
        berserk_check.pack(side=RIGHT, padx=10)
        self.berserk_check = berserk_check  # 保存引用以便后续更新

        # 角色标题（根据选择变化）
        self.side_title = tb.Label(
            self,
            text=self.current_side,
            bootstyle=SUCCESS if self.current_side == "我方" else DANGER,
            font=("微软雅黑", 10, "bold")
        )
        self.side_title.pack(anchor=W, pady=(0, 3))

        # 创建主框架
        main_frame = tb.Frame(self)
        main_frame.pack(fill=BOTH, expand=True)

        # 左侧：道具选择区域
        left_frame = tb.Frame(main_frame)
        left_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 5))

        # 道具网格
        props_frame = tb.Frame(left_frame)
        props_frame.pack(fill=BOTH, expand=True)

        # 调整顺序：武器 → 伤害道具 → 其他道具 → 宠物技能（含宠物球）
        # 武器
        self.weapon_list = SearchListbox(
            props_frame, "武器",
            list(d_values["武器"].keys())
        )
        self.weapon_list.grid(row=0, column=0, padx=3, pady=3, sticky=NSEW)
        self.weapon_list.bind("<<ItemSelected>>", self.add_selected_item)

        # 伤害道具（已排序）
        self.number_props_list = SearchListbox(
            props_frame, "伤害道具",
            sorted_number_items
        )
        self.number_props_list.grid(row=0, column=1, padx=3, pady=3, sticky=NSEW)
        self.number_props_list.bind("<<ItemSelected>>", self.add_selected_item)

        # 其他道具
        self.other_props_list = SearchListbox(
            props_frame, "其他道具",
            list(d_values["其他道具"].keys())
        )
        self.other_props_list.grid(row=1, column=0, padx=3, pady=3, sticky=NSEW)
        self.other_props_list.bind("<<ItemSelected>>", self.add_selected_item)

        # 宠物技能
        self.pet_skill_list = SearchListbox(
            props_frame, "宠物技能",
            list(d_values["宠物技能"].keys())
        )
        self.pet_skill_list.grid(row=1, column=1, padx=3, pady=3, sticky=NSEW)
        self.pet_skill_list.bind("<<ItemSelected>>", self.add_selected_item)

        # 设置网格权重
        props_frame.grid_rowconfigure(0, weight=1)
        props_frame.grid_rowconfigure(1, weight=1)
        props_frame.grid_columnconfigure(0, weight=1)
        props_frame.grid_columnconfigure(1, weight=1)

        # 中间：已选项目区域
        middle_frame = tb.Frame(main_frame)
        middle_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 5))

        # 已选项目列表
        self.selected_list = SelectedListbox(middle_frame)
        self.selected_list.pack(fill=BOTH, expand=True)

        # 右侧：属性输入和结果区域
        right_frame = tb.Frame(main_frame)
        right_frame.pack(side=RIGHT, fill=BOTH, expand=True)

        # 属性卡片
        attr_card = tb.LabelFrame(right_frame, text=f"{self.current_side}属性",
                                  bootstyle=SUCCESS if self.current_side == "我方" else DANGER, padding=5)
        self.attr_card = attr_card  # 保存引用以便后续更新
        attr_card.pack(fill=X, pady=(0, 5))

        # 敏捷输入
        agility_frame = tb.Frame(attr_card)
        agility_frame.pack(fill=X, pady=(0, 3))
        tb.Label(agility_frame, text="敏捷:", bootstyle=SUCCESS if self.current_side == "我方" else DANGER,
                 font=("微软雅黑", 9)).pack(side=LEFT, padx=(0, 5), fill=X, expand=True)

        # 敏捷输入框引用
        self.agility_entry = tb.Entry(agility_frame, textvariable=self.side_data[self.current_side]["agility"],
                                      font=("微软雅黑", 9))
        self.agility_entry.pack(side=LEFT, fill=X, expand=True)

        # 攻击输入
        attack_frame = tb.Frame(attr_card)
        attack_frame.pack(fill=X, pady=(0, 3))
        tb.Label(attack_frame, text="攻击:", bootstyle=SUCCESS if self.current_side == "我方" else DANGER,
                 font=("微软雅黑", 9)).pack(side=LEFT, padx=(0, 5), fill=X, expand=True)

        # 攻击输入框引用
        self.attack_entry = tb.Entry(attack_frame, textvariable=self.side_data[self.current_side]["attack"],
                                     font=("微软雅黑", 9))
        self.attack_entry.pack(side=LEFT, fill=X, expand=True)

        # 计算结果卡片
        result_card = tb.LabelFrame(right_frame, text="计算结果",
                                    bootstyle=PRIMARY, padding=5)
        result_card.pack(fill=BOTH, expand=True, pady=(0, 5))

        # 结果显示
        tb.Label(result_card, text="基础总d值:", font=("微软雅黑", 10)).pack(anchor=W, pady=1)
        self.total_base_d_label = tb.Label(result_card,
                                           textvariable=self.side_data[self.current_side]["total_base_d"],
                                           font=("微软雅黑", 11, "bold"),
                                           bootstyle=SUCCESS if self.current_side == "我方" else DANGER)
        self.total_base_d_label.pack(anchor=W, pady=1)

        tb.Label(result_card, text="计算后总d值:", font=("微软雅黑", 10)).pack(anchor=W, pady=1)
        self.total_d_label = tb.Label(result_card,
                                      textvariable=self.side_data[self.current_side]["total_d"],
                                      font=("微软雅黑", 11, "bold"),
                                      bootstyle=SUCCESS if self.current_side == "我方" else DANGER)
        self.total_d_label.pack(anchor=W, pady=1)

        # 底部按钮区域
        btn_frame = tb.Frame(right_frame)
        btn_frame.pack(fill=X, pady=5)

        # 保存按钮
        tb.Button(btn_frame, text="保存记录", bootstyle=PRIMARY,
                  command=self.save_current_record, width=8).pack(side=RIGHT, padx=3)

        # 重置按钮
        tb.Button(btn_frame, text="重置", bootstyle=SECONDARY,
                  command=self.reset_fields, width=8).pack(side=RIGHT, padx=3)

    def on_side_changed(self, event=None):
        # 保存当前角色的数据
        current_data = self.side_data[self.current_side]
        current_data["selected_items"] = self.selected_list.get_all_items()

        # 切换到新角色
        self.current_side = self.side_var.get()
        new_data = self.side_data[self.current_side]

        # 更新UI显示
        self.side_title.config(
            text=self.current_side,
            bootstyle=SUCCESS if self.current_side == "我方" else DANGER
        )
        self.attr_card.config(
            text=f"{self.current_side}属性",
            bootstyle=SUCCESS if self.current_side == "我方" else DANGER
        )
        self.agility_entry.config(textvariable=new_data["agility"])
        self.attack_entry.config(textvariable=new_data["attack"])
        self.berserk_check.config(variable=new_data["use_berserk"])
        self.total_base_d_label.config(
            textvariable=new_data["total_base_d"],
            bootstyle=SUCCESS if self.current_side == "我方" else DANGER
        )
        self.total_d_label.config(
            textvariable=new_data["total_d"],
            bootstyle=SUCCESS if self.current_side == "我方" else DANGER
        )

        # 恢复新角色的已选项目
        self.selected_list.clear_all()
        for item in new_data["selected_items"]:
            self.selected_list.add_item(item)

        # 重新计算
        self.calculate_all()

    def add_selected_item(self, event):
        listbox = event.widget
        item = listbox.get_selected()
        if item:
            self.selected_list.add_item(item)
            self.calculate_all()

    def bind_calculation_events(self):
        # 为双方都绑定事件
        for side in ["我方", "敌方"]:
            self.side_data[side]["agility"].trace_add("write", self.calculate_all)
            self.side_data[side]["attack"].trace_add("write", self.calculate_all)
            self.side_data[side]["use_berserk"].trace_add("write", self.calculate_all)

    def calculate_all(self, *args):
        current_data = self.side_data[self.current_side]
        selected_items = self.selected_list.get_all_items()
        use_berserk = current_data["use_berserk"].get()  # 获取必杀状态

        if not selected_items:
            current_data["total_base_d"].set("0")
            current_data["total_d"].set("--")
            return

        # 计算总基础d值，传入必杀状态
        total_base_d = calculate_multiple_items_d(selected_items, use_berserk)
        if total_base_d is None:
            current_data["total_base_d"].set("0")
            current_data["total_d"].set("错误")
            return

        current_data["total_base_d"].set(str(total_base_d))

        total_d = calculate_final_d(
            total_base_d,
            current_data["agility"].get(),
            current_data["attack"].get()
        )

        if total_d is not None:
            current_data["total_d"].set(str(total_d))
        else:
            current_data["total_d"].set("--")

    def save_current_record(self):
        current_data = self.side_data[self.current_side]

        if current_data["total_d"].get() == "--" or current_data["total_d"].get() == "错误":
            messagebox.showwarning("提示", "请先添加装备并完成计算")
            return

        selected_items = self.selected_list.get_all_items()
        if not selected_items:
            messagebox.showwarning("提示", "请先添加装备")
            return

        # 记录中包含必杀状态
        record = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            self.current_side,
            "是" if current_data["use_berserk"].get() else "否",  # 必杀状态
            ", ".join(selected_items),
            current_data["agility"].get() or "0",
            current_data["attack"].get() or "0",
            current_data["total_base_d"].get(),
            current_data["total_d"].get()
        ]

        if save_to_csv(record):
            messagebox.showinfo("保存成功", "记录已保存到 d_value_records.csv")

    def reset_fields(self):
        current_data = self.side_data[self.current_side]
        current_data["agility"].set("")
        current_data["attack"].set("")
        current_data["use_berserk"].set(False)  # 重置必杀状态
        self.selected_list.clear_all()
        current_data["total_base_d"].set("0")
        current_data["total_d"].set("--")
