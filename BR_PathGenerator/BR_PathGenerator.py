"""
Brief  : tk写的基于B样条的路径生成工具
Author : 傅帅
Date   : 2020.4.16
"""
import os
import sys
import json
from math import *
import customtkinter as ctk
import tkinter as tk
import numpy as np
from shutil import copyfile, rmtree
from tkinter import filedialog
from tkinter import messagebox
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from BR_Bspline import BR_BSpline


def resource_path(relative_path):
    """获取打包内资源文件的绝对路径（只读资源）"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def exe_dir():
    """获取exe所在目录（用于读写用户数据：config.json、paths/）"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


root = None
# 图片相关
field = None  # 这个用于存储最后用于画在canvas上的PhotoImage类型的对象，防止其作为局部变量被回收，canvas画img的大坑-_-|.......
field_path = resource_path("default.jpg")
field_size = [0, 0]
chassis_size = [0, 0]
canvas = None
canvas_menu = None
field_canvas_id = 0
draggingCP_flag = False
draggingCP_index = 0
_last_drag_time = 0  # 上次拖拽重绘时间戳(ms)
# B样条相关
K = 3  # B样条阶数，默认取3
max_acc = 0
max_vel = 0
BSpline = BR_BSpline
ControlPoints = []  # [[x,y], ...] 存储时按canvas内坐标，生成或导入路径时再做转换为实际坐标
path_tbl_sparse = []  # 结构为[[t, x, y, R, a_t, vel, s, time, vel_lim], ...]的稀疏路径表[mm]
path_tbl_fin = []  # 结构为[[vx, vy, x, y, theta(rad)], ...]的最终输出路径表[mm]
path_tbl_config = {}  # 用于存放当前计算路径的各种参数，包括控制点，用于保存和导入路径
# 控件相关
pos_state = None
pos_state_lable = None
cursor_state = None
cursor_state_lable = None
field_size_x_entry = None
field_size_y_entry = None
chassis_size_x_entry = None
chassis_size_y_entry = None
k_entry = None
max_acc_entry = None
max_vel_entry = None
start_theta_entry = None
end_theta_entry = None
points_gap_entry = None
path_name_entry = None
XNegativeCheckVar = None
# 一些配置
CANVAS_WIDTH = 900
CANVAS_HEIGHT = 550
# 颜色常量
BG_COLOR = "#1a1a2e"
PANEL_BG = "#16213e"
INPUT_BG = "#0f3460"
ACCENT_COLOR = "#4fc3f7"
TEXT_COLOR = "#e0e0e0"
LABEL_COLOR = "#90caf9"
SEP_COLOR = "#333333"


def GUI_Init():
    """GUI布局初始化 - 左侧边栏 + 右侧画布布局"""
    global root, field, canvas, canvas_menu, field_canvas_id, pos_state, pos_state_lable, cursor_state, cursor_state_lable, \
        field_size_x_entry, field_size_y_entry, k_entry, max_acc_entry, max_vel_entry, start_theta_entry, end_theta_entry, \
        points_gap_entry, path_name_entry, chassis_size_x_entry, chassis_size_y_entry, XNegativeCheckVar
    # ---------------------------------- 主题设置 ----------------------------------------
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    # ---------------------------------- 根窗体 ----------------------------------------
    root = ctk.CTk()
    root.title('BR_PathGenerator')
    root.geometry('1000x700')
    root.configure(fg_color=BG_COLOR)
    # Esc返回正常模式
    root.bind("<Escape>", OnEsc)
    # ---------------------------------- 顶部状态栏 ----------------------------------------
    status_bar = ctk.CTkFrame(root, fg_color=PANEL_BG, height=30)
    status_bar.pack(fill="x", side="top")
    # 左侧：坐标状态
    pos_state = tk.StringVar(root, "请输入场地尺寸")
    pos_state_lable = ctk.CTkLabel(status_bar, textvariable=pos_state, font=("SimHei", 13), text_color="#ff5555")
    pos_state_lable.pack(side="left", padx=10)
    # 中间：画布标题
    canvas_title_lable = ctk.CTkLabel(status_bar, text="场地/轨迹图", font=("SimHei", 14, "bold"), text_color=ACCENT_COLOR)
    canvas_title_lable.pack(side="left", expand=True)
    # 右侧：光标状态
    cursor_state = tk.StringVar(root, "Normal")
    cursor_state_pre_lable = ctk.CTkLabel(status_bar, text="CursorState:", font=("SimHei", 13), text_color=LABEL_COLOR)
    cursor_state_pre_lable.pack(side="right", padx=(0, 0))
    cursor_state_lable = ctk.CTkLabel(status_bar, textvariable=cursor_state, font=("SimHei", 13), text_color="#55ff55")
    cursor_state_lable.pack(side="right", padx=(0, 10))
    # ---------------------------------- 主体框架（左侧边栏 + 右侧画布） ----------------------------------------
    main_frame = ctk.CTkFrame(root, fg_color="transparent")
    main_frame.pack(fill="both", expand=True, padx=(10, 5), pady=5)
    # ---------------------------------- 左侧可滚动边栏 ----------------------------------------
    sidebar = ctk.CTkScrollableFrame(main_frame, width=240, fg_color=PANEL_BG, corner_radius=6)
    sidebar.pack(side="left", fill="y")

    # ===== 场地设置 =====
    group_title = ctk.CTkLabel(sidebar, text="场地设置", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR)
    group_title.pack(anchor="w", padx=8, pady=(6, 2))
    # 导入场地图片按钮
    btn_import_field = ctk.CTkButton(sidebar, text="导入场地图片", command=fieldBtnCb, width=210, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_import_field.pack(fill="x", padx=8, pady=2)
    # X/Y 场地尺寸
    row_field_size = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_field_size.pack(fill="x", padx=8, pady=2)
    ctk.CTkLabel(row_field_size, text="X:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    field_size_x_entry = ctk.CTkEntry(row_field_size, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    field_size_x_entry.pack(side="left", padx=(2, 6))
    field_size_x_entry.bind("<Return>", lambda e: fieldSizeBtnCb())
    ctk.CTkLabel(row_field_size, text="Y:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    field_size_y_entry = ctk.CTkEntry(row_field_size, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    field_size_y_entry.pack(side="left", padx=(2, 6))
    field_size_y_entry.bind("<Return>", lambda e: fieldSizeBtnCb())
    btn_update_field = ctk.CTkButton(row_field_size, text="更新", command=fieldSizeBtnCb, width=40, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_update_field.pack(side="left", padx=2)
    # 长/宽 底盘尺寸
    row_chassis_size = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_chassis_size.pack(fill="x", padx=8, pady=2)
    ctk.CTkLabel(row_chassis_size, text="长:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    chassis_size_x_entry = ctk.CTkEntry(row_chassis_size, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    chassis_size_x_entry.pack(side="left", padx=(2, 6))
    chassis_size_x_entry.bind("<Return>", lambda e: chassisSizeBtnCb())
    ctk.CTkLabel(row_chassis_size, text="宽:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    chassis_size_y_entry = ctk.CTkEntry(row_chassis_size, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    chassis_size_y_entry.pack(side="left", padx=(2, 6))
    chassis_size_y_entry.bind("<Return>", lambda e: chassisSizeBtnCb())
    btn_update_chassis = ctk.CTkButton(row_chassis_size, text="更新", command=chassisSizeBtnCb, width=40, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_update_chassis.pack(side="left", padx=2)

    # 分隔线
    sep1 = ctk.CTkFrame(sidebar, height=1, fg_color=SEP_COLOR)
    sep1.pack(fill="x", padx=8, pady=6)

    # ===== B样条 =====
    group_title2 = ctk.CTkLabel(sidebar, text="B样条", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR)
    group_title2.pack(anchor="w", padx=8, pady=(2, 2))
    row_bspline = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_bspline.pack(fill="x", padx=8, pady=2)
    ctk.CTkLabel(row_bspline, text="阶数K:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    k_entry = ctk.CTkEntry(row_bspline, width=45, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    k_entry.pack(side="left", padx=(2, 6))
    k_entry.insert(0, "3")
    k_entry.bind("<Return>", lambda e: kBtnCb())
    btn_update_k = ctk.CTkButton(row_bspline, text="更新", command=kBtnCb, width=40, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_update_k.pack(side="left", padx=2)

    # 分隔线
    sep2 = ctk.CTkFrame(sidebar, height=1, fg_color=SEP_COLOR)
    sep2.pack(fill="x", padx=8, pady=6)

    # ===== 运动参数 =====
    group_title3 = ctk.CTkLabel(sidebar, text="运动参数", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR)
    group_title3.pack(anchor="w", padx=8, pady=(2, 2))
    # a(m/s²) / v(m/s)
    row_motion1 = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_motion1.pack(fill="x", padx=8, pady=2)
    ctk.CTkLabel(row_motion1, text="a(m/s²):", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    max_acc_entry = ctk.CTkEntry(row_motion1, width=55, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    max_acc_entry.pack(side="left", padx=(2, 6))
    max_acc_entry.bind("<Return>", lambda e: motionParamBtnCb())
    ctk.CTkLabel(row_motion1, text="v(m/s):", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    max_vel_entry = ctk.CTkEntry(row_motion1, width=55, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    max_vel_entry.pack(side="left", padx=(2, 0))
    max_vel_entry.bind("<Return>", lambda e: motionParamBtnCb())
    # 起角 / 止角
    row_motion2 = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_motion2.pack(fill="x", padx=8, pady=2)
    ctk.CTkLabel(row_motion2, text="起角:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    start_theta_entry = ctk.CTkEntry(row_motion2, width=50, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    start_theta_entry.pack(side="left", padx=(2, 6))
    start_theta_entry.insert(0, "0.0")
    start_theta_entry.bind("<Return>", lambda e: motionParamBtnCb())
    ctk.CTkLabel(row_motion2, text="止角:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    end_theta_entry = ctk.CTkEntry(row_motion2, width=50, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    end_theta_entry.pack(side="left", padx=(2, 0))
    end_theta_entry.insert(0, "0.0")
    end_theta_entry.bind("<Return>", lambda e: motionParamBtnCb())
    # 间距(m)
    row_motion3 = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_motion3.pack(fill="x", padx=8, pady=2)
    ctk.CTkLabel(row_motion3, text="间距(m):", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    points_gap_entry = ctk.CTkEntry(row_motion3, width=50, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    points_gap_entry.pack(side="left", padx=(2, 0))
    points_gap_entry.insert(0, "0.1")
    points_gap_entry.bind("<Return>", lambda e: motionParamBtnCb())

    # 分隔线
    sep3 = ctk.CTkFrame(sidebar, height=1, fg_color=SEP_COLOR)
    sep3.pack(fill="x", padx=8, pady=6)

    # ===== 操作 =====
    group_title4 = ctk.CTkLabel(sidebar, text="操作", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR)
    group_title4.pack(anchor="w", padx=8, pady=(2, 2))
    btn_calc = ctk.CTkButton(sidebar, text="计算路径", command=calBtnCb, width=210, height=28,
                  fg_color=ACCENT_COLOR, text_color="#000000", hover_color="#81d4fa", font=("SimHei", 12, "bold"))
    btn_calc.pack(fill="x", padx=8, pady=2)
    btn_vel = ctk.CTkButton(sidebar, text="速度图像", command=drawVelBtn, width=210, height=26,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_vel.pack(fill="x", padx=8, pady=2)
    btn_acc = ctk.CTkButton(sidebar, text="加速度图像", command=drawAccBtn, width=210, height=26,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_acc.pack(fill="x", padx=8, pady=2)

    # 分隔线
    sep4 = ctk.CTkFrame(sidebar, height=1, fg_color=SEP_COLOR)
    sep4.pack(fill="x", padx=8, pady=6)

    # ===== 路径管理 =====
    group_title5 = ctk.CTkLabel(sidebar, text="路径管理", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR)
    group_title5.pack(anchor="w", padx=8, pady=(2, 2))
    # 路径名
    row_path_name = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_path_name.pack(fill="x", padx=8, pady=2)
    ctk.CTkLabel(row_path_name, text="路径名:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    path_name_entry = ctk.CTkEntry(row_path_name, width=120, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    path_name_entry.pack(side="left", padx=(2, 0))
    # 保存 / 导入 / X取负
    row_path_btns = ctk.CTkFrame(sidebar, fg_color="transparent")
    row_path_btns.pack(fill="x", padx=8, pady=2)
    btn_save = ctk.CTkButton(row_path_btns, text="保存", command=savePathBtn, width=55, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_save.pack(side="left", padx=(0, 4))
    btn_load = ctk.CTkButton(row_path_btns, text="导入", command=loadPathBtn, width=55, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_load.pack(side="left", padx=(0, 8))
    XNegativeCheckVar = tk.IntVar(value=1)
    chk_xneg = ctk.CTkCheckBox(row_path_btns, text="X取负", variable=XNegativeCheckVar, onvalue=-1, offvalue=1,
                    font=("SimHei", 11), text_color=LABEL_COLOR, fg_color=ACCENT_COLOR,
                    hover_color=ACCENT_COLOR, width=20)
    chk_xneg.pack(side="left", padx=4)

    # ---------------------------------- 右侧画布区域 ----------------------------------------
    canvas_frame = ctk.CTkFrame(main_frame, fg_color=BG_COLOR)
    canvas_frame.pack(side="left", fill="both", expand=True)
    # 读入并缩放场地图片
    field_org = Image.open(field_path)
    field_resized = field_org.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
    field = ImageTk.PhotoImage(field_resized)
    # 创建画布（CTk无Canvas，使用tk.Canvas），自适应窗口大小
    canvas = tk.Canvas(canvas_frame, bg=INPUT_BG, highlightthickness=0)
    field_canvas_id = canvas.create_image(0, 0, image=field, anchor="center")
    canvas.pack(fill="both", expand=True)
    # 绑定画布尺寸变化事件，自适应缩放
    canvas.bind('<Configure>', onCanvasResize)
    # 绑定鼠标事件
    canvas.bind('<Button-1>', onCanvasLeftButtonDown)
    canvas.bind('<B1-Motion>', onCanvasLeftButtonMove)
    canvas.bind('<ButtonRelease-1>', onCanvasLeftButtonUp)
    canvas.bind('<ButtonRelease-3>', onCanvasRightButtonUp)
    # 画布下的菜单（CTk无Menu，使用tk.Menu）
    canvas_menu = tk.Menu(canvas, tearoff=0)
    canvas_menu.add_command(label='AddControlPoint', command=AddCpBtnCb)
    canvas_menu.add_command(label='DelControlPoint', command=DelCpBtnCb)
    canvas_menu.add_command(label='BackToNormal', command=Back2NormalBtnCb)
    canvas_menu.add_separator()
    canvas_menu.add_command(label='ClearAll', command=ClearAllBtnCb)

    # ---------------------------------- 启动 ----------------------------------------
    root.protocol("WM_DELETE_WINDOW", OnClose)  # 注册关闭事件
    load_config(os.path.join(exe_dir(), 'config.json'))  # 导入保存的配置
    root.mainloop()


# ---------------------------------- 画布相关回调 ----------------------------------------
CP_BoxSize = 10


def _draw_CP(x, y):
    return canvas.create_rectangle(x - CP_BoxSize / 2, y - CP_BoxSize / 2, \
                                   x + CP_BoxSize / 2, y + CP_BoxSize / 2, fill="#FF4444", outline="#FF6666")


def _draw_BSpline():
    t_list = np.linspace(0, 1, 200)
    x_list, y_list = BSpline(t_list)
    _draw_circles(canvas, x_list, y_list, 1)


def _draw_circles(canvas, x_list, y_list, r):
    for i in range(len(x_list)):
        canvas.create_oval(x_list[i] - r, y_list[i] - r, x_list[i] + r, y_list[i] + r, fill='#4fc3f7', outline="#4fc3f7")


def _draw_chassis_size():
    # 在首末点处画底盘尺寸矩形
    if len(ControlPoints) < 2:
        return
    if field_size[0] == 0 or field_size[1] == 0:
        return
    rect_size_pix = [chassis_size[0] * CANVAS_WIDTH / field_size[0], chassis_size[1] * CANVAS_HEIGHT / field_size[1]]
    for i in [0, -1]:  # 首末点
        p = ControlPoints[i]
        for j in [0, 1]:  # 底盘长和宽
            canvas.create_rectangle(p[0] - rect_size_pix[j] / 2, p[1] - rect_size_pix[j] / 2, \
                                    p[0] + rect_size_pix[j] / 2, p[1] + rect_size_pix[j] / 2, outline="#4fc3f7")


def update_canvas():
    """清空画布，然后根据field、控制点、BSpline三个全局变量重新渲染画布"""
    global field_canvas_id
    if len(ControlPoints) == 0: return
    canvas.delete("all")
    field_canvas_id = canvas.create_image(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, image=field)
    _draw_BSpline()
    for cp in ControlPoints:
        _draw_CP(cp[0], cp[1])
    _draw_chassis_size()


def onCanvasLeftButtonDown(event):
    state = cursor_state.get()
    if state == "Normal":  # 若在点上，进入拖动状态
        global draggingCP_flag, draggingCP_index
        for index, cp in enumerate(ControlPoints):  # 若在cpBox范围内
            if event.x > cp[0] - CP_BoxSize / 2 and event.x < cp[0] + CP_BoxSize / 2 and \
                    event.y > cp[1] - CP_BoxSize / 2 and event.y < cp[1] + CP_BoxSize / 2:
                draggingCP_flag = True
                draggingCP_index = index
    elif state == "AddCP":
        pass
    elif state == "DelCP":
        pass


def onCanvasLeftButtonMove(event):
    """ 按下左键移动，若图片尺寸已确定，则显示x,y在图中的实际坐标
        以及若有控制点处于被拖动状态，则不断更新控制点、BSpline和canvas
    """
    global ControlPoints, BSpline, _last_drag_time
    if field_size[0] != 0 and field_size[1] != 0:
        cur_x = event.x * field_size[0] / CANVAS_WIDTH
        cur_y = event.y * field_size[1] / CANVAS_HEIGHT
        if cur_x > field_size[0] or cur_y > field_size[1] or cur_x < 0 or cur_y < 0: return
        pos_state_lable.configure(text_color='green')
        pos_state.set("X:{:.2f} Y:{:.2f}".format(cur_x, cur_y))
    if draggingCP_flag == True:
        ControlPoints[draggingCP_index][0] = event.x  # 更新控制点
        ControlPoints[draggingCP_index][1] = event.y
        # 防抖：限制重绘频率约30fps
        now = event.time
        if now - _last_drag_time >= 33:
            _last_drag_time = now
            BSpline = BR_BSpline(K, ControlPoints)  # 更新BSpline
            update_canvas()  # 更新画布


def onCanvasLeftButtonUp(event):
    global BSpline, draggingCP_flag
    state = cursor_state.get()
    if state == "Normal":  # 若在点上，离开拖动状态
        draggingCP_flag = False
    elif state == "AddCP":  # 按一定逻辑画点并加入CP队列，更新BSpline
        for cp in ControlPoints:  # 若在CPBox内已有点，退出，防止重复添加
            if event.x > cp[0] - CP_BoxSize / 2 and event.x < cp[0] + CP_BoxSize / 2 and \
                    event.y > cp[1] - CP_BoxSize / 2 and event.y < cp[1] + CP_BoxSize / 2:
                return
        if len(ControlPoints) <= 1:  # 前两个点，默认为首末点
            _draw_CP(event.x, event.y)
            ControlPoints.append([event.x, event.y])
        elif len(ControlPoints) == 2:  # 第三个点，默认为中间
            _draw_CP(event.x, event.y)
            ControlPoints.insert(1, [event.x, event.y])
        else:  # 后续点，依照前后向量点积判断插在哪个位置(权宜之计，可先插，确定下标后再拖走)
            for i in range(len(ControlPoints) - 1):
                vector1 = (ControlPoints[i][0] - event.x, ControlPoints[i][1] - event.y)
                vector2 = (ControlPoints[i + 1][0] - event.x, ControlPoints[i + 1][1] - event.y)
                if vector1[0] * vector2[0] + vector1[1] * vector2[1] <= 0:  # 钝角或直角
                    _draw_CP(event.x, event.y)
                    ControlPoints.insert(i + 1, [event.x, event.y])
                    break
        if len(ControlPoints) >= 2 and len(ControlPoints) >= K - 1:  # 控制点数目大于等于2且大于等于K-1，才可创建BSpline
            BSpline = BR_BSpline(K, ControlPoints)  # 取前两行，更新BSpline
            update_canvas()  # 重新渲染canvas
    elif state == "DelCP":  # 遍历CP队列并删除，更新BSpline
        for cp in ControlPoints:  # 若在cpBox范围内
            if event.x > cp[0] - CP_BoxSize / 2 and event.x < cp[0] + CP_BoxSize / 2 and \
                    event.y > cp[1] - CP_BoxSize / 2 and event.y < cp[1] + CP_BoxSize / 2:
                ControlPoints.remove(cp)
                if len(ControlPoints) >= 2 and len(ControlPoints) >= K - 1:  # 控制点数目大于等于2且大于等于K-1，才可创建BSpline
                    BSpline = BR_BSpline(K, ControlPoints)  # 更新BSpline
                    update_canvas()  # 更新画布
                else:  # 不更新BSpline的情况下更新画布
                    global field_canvas_id
                    canvas.delete("all")
                    field_canvas_id = canvas.create_image(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, image=field)
                    for cp in ControlPoints:
                        _draw_CP(cp[0], cp[1])


def onCanvasRightButtonUp(event):
    canvas_menu.post(event.x_root, event.y_root)


def onCanvasResize(event):
    """画布尺寸变化时，自适应缩放场地图片并重绘"""
    global CANVAS_WIDTH, CANVAS_HEIGHT, field, field_canvas_id, ControlPoints
    new_w, new_h = event.width, event.height
    if new_w < 100 or new_h < 100:
        return
    if new_w == CANVAS_WIDTH and new_h == CANVAS_HEIGHT:
        return
    # 计算缩放比例，重新映射控制点坐标
    scale_x = new_w / CANVAS_WIDTH if CANVAS_WIDTH > 0 else 1.0
    scale_y = new_h / CANVAS_HEIGHT if CANVAS_HEIGHT > 0 else 1.0
    for cp in ControlPoints:
        cp[0] *= scale_x
        cp[1] *= scale_y
    CANVAS_WIDTH = new_w
    CANVAS_HEIGHT = new_h
    # 重新缩放场地图片
    if field_path and os.path.isfile(field_path):
        try:
            field_org = Image.open(field_path)
            field_resized = field_org.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
            field = ImageTk.PhotoImage(field_resized)
        except Exception:
            pass
    # 重绘画布
    canvas.delete("all")
    field_canvas_id = canvas.create_image(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, image=field)
    # 重绘控制点和B样条
    if len(ControlPoints) >= 2 and len(ControlPoints) >= K - 1:
        BSpline_local = BR_BSpline(K, ControlPoints)
        t_list = np.linspace(0, 1, 200)
        x_list, y_list = BSpline_local(t_list)
        _draw_circles(canvas, x_list, y_list, 1)
    for cp in ControlPoints:
        _draw_CP(cp[0], cp[1])
    if chassis_size[0] != 0 and chassis_size[1] != 0 and field_size[0] != 0 and field_size[1] != 0:
        _draw_chassis_size()


def OnEsc(event):
    Back2NormalBtnCb()


# -------------------------------- 右键菜单回调 -------------------------------------------
def AddCpBtnCb():
    """进入增加控制点模式"""
    cursor_state.set("AddCP")
    canvas["cursor"] = "cross"
    cursor_state_lable.configure(text_color='blue')
    _show_status("添加控制点模式: 点击画布添加控制点, Esc退出", 'cyan')


def DelCpBtnCb():
    cursor_state.set("DelCP")
    canvas["cursor"] = "X_cursor"
    cursor_state_lable.configure(text_color='red')
    _show_status("删除控制点模式: 点击控制点删除, Esc退出", 'red')


def Back2NormalBtnCb():
    cursor_state.set("Normal")
    canvas["cursor"] = ""
    cursor_state_lable.configure(text_color='green')
    _show_status("恢复正常模式")


def ClearAllBtnCb():
    global field_canvas_id, ControlPoints
    Back2NormalBtnCb()
    ControlPoints = []
    canvas.delete("all")
    field_canvas_id = canvas.create_image(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, image=field)
    _show_status("已清空所有控制点", 'yellow')


# ---------------------------------- 控制面板相关回调 ----------------------------------------
def _show_status(msg, color='green'):
    """在状态栏显示操作反馈"""
    pos_state_lable.configure(text_color=color)
    pos_state.set(msg)


def fieldBtnCb():
    """导入场地图，更新至canvas设定尺寸"""
    global field, field_path, field_canvas_id
    input_path = tk.filedialog.askopenfilename(title='导入场地图片', filetypes=[('场地图片', '*.jpg *.png')])
    if not input_path:
        return
    field_path = input_path
    field_org = Image.open(field_path)
    field_resized = field_org.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
    field = ImageTk.PhotoImage(field_resized)
    canvas.delete(field_canvas_id)
    field_canvas_id = canvas.create_image(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, image=field)
    _show_status(f"场地图片已导入: {os.path.basename(field_path)}")


def fieldSizeBtnCb():
    """设定场地尺寸"""
    global field_size
    if field_path == resource_path("default.jpg"): tk.messagebox.showinfo("提示", "请先选择场地图片");return
    if field_size_x_entry.get() == "" or field_size_y_entry.get() == "": tk.messagebox.showinfo("提示",
                                                                                                "请输入场地尺寸");return
    try:
        field_size = [float(field_size_x_entry.get()), float(field_size_y_entry.get())]
    except ValueError:
        tk.messagebox.showinfo("提示", "请输入有效的数字");return
    _show_status(f"场地尺寸已更新: {field_size[0]}mm x {field_size[1]}mm  |  按住左键可查看坐标")
    update_canvas()


def chassisSizeBtnCb():
    """设定底盘尺寸"""
    global chassis_size
    if chassis_size_x_entry.get() == "" or chassis_size_y_entry.get() == "": tk.messagebox.showinfo("提示",
                                                                                                    "请输入底盘尺寸");return
    try:
        chassis_size = [float(chassis_size_x_entry.get()), float(chassis_size_y_entry.get())]
    except ValueError:
        tk.messagebox.showinfo("提示", "请输入有效的数字");return
    _show_status(f"底盘尺寸已更新: {chassis_size[0]}mm x {chassis_size[1]}mm")
    update_canvas()


def motionParamBtnCb():
    """运动参数回车确认"""
    global max_acc, max_vel
    try:
        max_acc = float(max_acc_entry.get())
        max_vel = float(max_vel_entry.get())
    except ValueError:
        tk.messagebox.showinfo("提示", "请输入有效的数值")
        return
    _show_status(f"运动参数已更新: a={max_acc}m/s², v={max_vel}m/s, 起角={start_theta_entry.get()}°, 止角={end_theta_entry.get()}°, 间距={points_gap_entry.get()}m")


def kBtnCb():
    """更新阶数"""
    global K, BSpline
    try:
        K = int(k_entry.get())
    except ValueError:
        tk.messagebox.showinfo("提示", "请输入有效的整数");return
    if len(ControlPoints) >= K - 1:
        BSpline = BR_BSpline(K, ControlPoints)
        update_canvas()
        _show_status(f"B样条阶数已更新: K={K}")
    else:
        tk.messagebox.showinfo("提示", "控制点数目太少，应大于等于K-1");return


def calBtnCb():
    """
    对BR_BSpline计算生成的稠密路径表进行处理，并整理成需要的各种格式
    """
    global BSpline, path_tbl_sparse, path_tbl_fin, path_tbl_config
    # 错误情况判断
    if field_size == [0, 0]: tk.messagebox.showinfo("提示", "请先确定场地尺寸");return
    if chassis_size == [0, 0]: tk.messagebox.showinfo("提示", "请先确定底盘尺寸");return
    if max_acc_entry.get() == "" or max_vel_entry.get() == "": tk.messagebox.showinfo("提示",
                                                                                      "清设置最大加速度/速度");return
    if start_theta_entry.get() == "" or end_theta_entry.get() == "": tk.messagebox.showinfo("提示",
                                                                                            "请设置起始角度");return
    if points_gap_entry.get() == "": tk.messagebox.showinfo("提示", "请设置点间距");return
    if len(ControlPoints) < K - 1: tk.messagebox.showinfo("提示", "控制点数目太少，应大于等于K-1");return
    if len(ControlPoints) < 3: tk.messagebox.showinfo("提示",
                                                      "这是B样条曲线路径生成器，直线部分还没写，至少来三个控制点吧XD");return
    if K < 2: tk.messagebox.showinfo("提示", "这是B样条曲线路径生成器，直线部分还没写，至少阶数大于1吧XD");return
    # 整理得到实际场地尺寸作为控制点的BSpline
    CP = np.array(ControlPoints) * 1.0
    CP[:, 0] *= (field_size[0] / CANVAS_WIDTH)
    CP[:, 1] *= (field_size[1] / CANVAS_HEIGHT)
    BSpline = BR_BSpline(K, CP)  # 更新BSpline
    path_tbl_org = BSpline.path_generate_dense(float(max_acc_entry.get()), float(max_vel_entry.get()))
    # 依照给定的点间距，对稠密的path_tbl_org进行稀疏化
    gap = float(points_gap_entry.get()) * 1000.0
    path_tbl_sparse = []  # 清空
    path_tbl_sparse.append(path_tbl_org[0])  # 加入第一个点
    for point in path_tbl_org:
        if point[6] - path_tbl_sparse[-1][6] >= gap:
            path_tbl_sparse.append(point)
    if len(path_tbl_sparse) > 1:
        path_tbl_sparse.pop()  # 这里推出一个，为保证最后一个点和倒第二个点的gap在[gap,2gap]间，而非[0,gap]间
    path_tbl_sparse.append(path_tbl_org[-1])  # 加入最后一个点
    # 角度线性插值
    theta_tbl = np.linspace(float(start_theta_entry.get()), float(end_theta_entry.get()), len(path_tbl_sparse))
    # 转换回canvas尺寸，将稀疏路径点画在图上，并每隔一段距离画出底盘矩形
    BSpline = BR_BSpline(K, ControlPoints)  # 将BSpline转回canvas尺寸，后面用不到原尺寸的了
    update_canvas()
    R = 2
    x_list = np.array(path_tbl_sparse)[:, 1] * CANVAS_WIDTH / field_size[0]
    y_list = np.array(path_tbl_sparse)[:, 2] * CANVAS_HEIGHT / field_size[1]
    rect_size_pix = [chassis_size[0] * CANVAS_WIDTH / field_size[0],
                     chassis_size[1] * CANVAS_HEIGHT / field_size[1]]  # 底盘矩形
    rect_r = int(sqrt(rect_size_pix[0] ** 2 + rect_size_pix[1] ** 2) / 2)  # 矩形半径
    theta0 = atan2(chassis_size[1], chassis_size[0])
    _gap = 1000.0  # 画底盘矩形的间隔[mm]
    _sum = 0.0
    for i in range(len(path_tbl_sparse)):  # 画稀疏路径点和底盘矩形
        canvas.create_oval(x_list[i] - R, y_list[i] - R, x_list[i] + R, y_list[i] + R, fill='#FF4444', outline="#FF6666")
        if path_tbl_sparse[i][-3] >= _sum or i == len(path_tbl_sparse) - 1:  # 到达间隔或最后一点，画旋转后的矩形
            _sum += _gap
            theta = -theta_tbl[i] / 180.0 * pi
            center = [x_list[i], y_list[i]]
            polygon_points = [
                center[0] + rect_r * cos(theta0 + theta), center[1] + rect_r * sin(theta0 + theta),
                center[0] + rect_r * cos(pi - theta0 + theta), center[1] + rect_r * sin(pi - theta0 + theta),
                center[0] + rect_r * cos(pi + theta0 + theta), center[1] + rect_r * sin(pi + theta0 + theta),
                center[0] + rect_r * cos(-theta0 + theta), center[1] + rect_r * sin(-theta0 + theta),
            ]
            canvas.create_polygon(polygon_points, outline='#4fc3f7', fill='')

    # 对稀疏路径表进行整理，加上输入的起始角度线性插值，得到最终用于输出的path_tbl_fin
    path_tbl_fin = []
    for index, p in enumerate(path_tbl_sparse):
        # 计算该点到下一点的速度xy分量
        if index != 0 and index != len(path_tbl_sparse) - 1:  # 正常情况计算
            p1 = p
            p2 = path_tbl_sparse[index + 1]
            delta_x = p2[1] - p1[1]
            delta_y = p2[2] - p1[2]
            distance = sqrt(delta_x ** 2 + delta_y ** 2)
            vel_x = p[5] * delta_x / distance
            vel_y = p[5] * delta_y / distance
        else:  # 第一点和最后一点速度直接给0
            vel_x = 0
            vel_y = 0
        # [vx, vy, x, y, theta]
        path_tbl_fin.append([vel_x, vel_y, p[1], p[2], theta_tbl[index] / 180.0 * pi])
    # 更新一次path_tbl_config
    path_tbl_config = {"field_path": field_path,
                       "field_size": (float(field_size_x_entry.get()), float(field_size_y_entry.get())),
                       "chassis_size": (float(chassis_size_x_entry.get()), float(chassis_size_y_entry.get())),
                       "K": int(k_entry.get()),
                       "max_acc": float(max_acc_entry.get()),
                       "max_vel": float(max_vel_entry.get()),
                       "start_theta": float(start_theta_entry.get()),
                       "end_theta": float(end_theta_entry.get()),
                       "points_gap": float(points_gap_entry.get()),
                       }
    path_tbl_config["ControlPoints"] = [[cp[0] / CANVAS_WIDTH, cp[1] / CANVAS_HEIGHT] for cp in ControlPoints]
    path_tbl_config["cp_format"] = "ratio"
    total_s = path_tbl_sparse[-1][6] / 1000.0
    total_t = path_tbl_sparse[-1][7]
    _show_status(f"路径计算完成: {len(path_tbl_sparse)}个路径点, 路程{total_s:.2f}m, 时间{total_t:.2f}s")


def drawVelBtn():
    """画V-T V-S图"""
    if path_tbl_sparse == []: tk.messagebox.showinfo("提示", "请先计算路径，才能画图");return
    _show_status("速度图像已打开")
    # 使用暗色主题适配深色界面
    plt.style.use('dark_background')
    plt.figure("速度图像", figsize=(12, 6), facecolor=BG_COLOR)
    plt.subplot(121)
    plt.gca().set_facecolor(INPUT_BG)
    plt.title("V-T图", fontsize="25")
    plt.xlabel("Time(s)", fontsize="15")
    plt.xticks(fontsize="15")
    plt.ylabel("Vel(m/s)", fontsize="15")
    plt.yticks(fontsize="15")
    plt.ylim(0, max_vel * 1.2)
    plt.plot(np.array(path_tbl_sparse)[:, 7], np.array(path_tbl_sparse)[:, 5] / 1000.0, 'b')
    plt.subplot(122)
    plt.gca().set_facecolor(INPUT_BG)
    plt.title("V-S图", fontsize="25")
    plt.xlabel("路程S(m)", fontsize="15")
    plt.xticks(fontsize="15")
    plt.ylabel("Vel(m/s)", fontsize="15")
    plt.yticks(fontsize="15")
    plt.ylim(0, max_vel * 1.2)
    plt.plot(np.array(path_tbl_sparse)[:, 6] / 1000.0, np.array(path_tbl_sparse)[:, 5] / 1000.0, 'r')
    plt.show()


def drawAccBtn():
    """画A-T A-S图"""
    if path_tbl_sparse == []: tk.messagebox.showinfo("提示", "请先计算路径，才能画图");return
    _show_status("加速度图像已打开")
    data = np.array(path_tbl_sparse)
    # 使用暗色主题适配深色界面
    plt.style.use('dark_background')
    plt.figure("加速度图像", figsize=(12, 6), facecolor=BG_COLOR)
    plt.subplot(121)
    plt.gca().set_facecolor(INPUT_BG)
    plt.title("A-T图", fontsize="25")
    plt.xlabel("Time(s)", fontsize="15")
    plt.xticks(fontsize="15")
    plt.ylabel("Acc(m/s^2)", fontsize="15")
    plt.yticks(fontsize="15")
    plt.ylim(0, max_acc * 1.2)
    plt.plot(data[:, 7], data[:, 4] / 1000.0, 'b')
    plt.subplot(122)
    plt.gca().set_facecolor(INPUT_BG)
    plt.title("A-S图", fontsize="25")
    plt.xlabel("路程S(m)", fontsize="15")
    plt.xticks(fontsize="15")
    plt.ylabel("Acc(m/s^2)", fontsize="15")
    plt.yticks(fontsize="15")
    plt.ylim(0, max_acc * 1.2)
    plt.plot(data[:, 6] / 1000.0, data[:, 4] / 1000.0, 'r')
    plt.show()


def savePathBtn():
    """保存路径对应场地图、路径参数、路径实体至同名文件夹下"""
    # 错误情况判断
    if not path_tbl_config or not path_tbl_fin:
        tk.messagebox.showinfo("提示", "请先计算路径，才能保存")
        return

    paths_dir = os.path.join(exe_dir(), 'paths')
    if not os.path.isdir(paths_dir):
        os.makedirs(paths_dir, exist_ok=True)  # 若没有paths文件夹，创建之

    path_name = path_name_entry.get()
    if not path_name:
        tk.messagebox.showinfo("提示", "请输入路径名")
        return

    file_path = os.path.join(exe_dir(), 'paths', path_name)
    rewrite = False

    if os.path.isdir(file_path):
        if tk.messagebox.askquestion("提示", "该路径文件夹已存在，是否要覆盖？") == 'yes':
            rewrite = True
        else:
            return

    if not rewrite:
        os.mkdir(file_path)

    root_dir = file_path + '/'
    extern_name = os.path.splitext(path_tbl_config['field_path'])[1]
    target_img_path = root_dir + path_name + '_field' + extern_name

    # 复制场地图片
    if rewrite and path_tbl_config['field_path'] != target_img_path:
        if os.path.exists(target_img_path):
            os.remove(target_img_path)
        copyfile(path_tbl_config['field_path'], target_img_path)
    elif not rewrite:
        copyfile(path_tbl_config['field_path'], target_img_path)

    # 更新配置中的图片路径
    path_tbl_config['field_path'] = target_img_path

    # 保存配置
    with open(root_dir + path_name + "_config.json", 'w') as f:
        json.dump(path_tbl_config, f)  # 修复了这里的错误

    # 保存路径数据
    with open(root_dir + path_name + ".txt", 'w') as f:
        # 清洗变量名：去除中文字符，确保不以数字开头
        c_var_name = ''.join(c for c in path_name if c.isascii() and (c.isalnum() or c == '_'))
        if not c_var_name or c_var_name[0].isdigit():
            c_var_name = 'path_' + c_var_name
        f.write("const float " + c_var_name + "[][5] = {\n")
        for point in path_tbl_fin:
            output_format = "{{{:>11.3f}f,{:>11.3f}f,{:>11.3f}f,{:>11.3f}f,{:>8.3f}f}},\n"
            sign = XNegativeCheckVar.get()
            line_text = output_format.format(
                sign * point[0],
                point[1],
                sign * point[2],
                point[3],
                point[4]
            )
            f.write(line_text)
        f.write("};")

    tk.messagebox.showinfo("提示", "保存成功！")
    _show_status(f"路径已保存: paths/{path_name}/")


def loadPathBtn():
    global ControlPoints, BSpline
    input_path = tk.filedialog.askopenfilename(title='导入路径', filetypes=[('配置文件', '*.json')])
    if not input_path:
        return

    load_config(input_path)

    with open(input_path, 'r') as f:
        config = json.load(f)
        if config.get("cp_format") == "ratio":
            ControlPoints = [[cp[0] * CANVAS_WIDTH, cp[1] * CANVAS_HEIGHT] for cp in config["ControlPoints"]]
        else:
            ControlPoints = config["ControlPoints"]

    BSpline = BR_BSpline(K, ControlPoints)  # 更新BSpline
    update_canvas()
    calBtnCb()  # 执行一次路径计算
    _show_status(f"路径已导入: {os.path.basename(input_path)}, {len(ControlPoints)}个控制点")


def OnClose():
    if tk.messagebox.askokcancel("退出", "确定要退出?"):
        # 保存配置
        try:
            # 保存控制点为画布比例（0~1），避免画布尺寸变化导致路径偏移
            cp_ratio = [[cp[0] / CANVAS_WIDTH, cp[1] / CANVAS_HEIGHT] for cp in ControlPoints]
            config = {
                "field_path": field_path,
                "field_size": (float(field_size_x_entry.get()), float(field_size_y_entry.get())),
                "chassis_size": (float(chassis_size_x_entry.get()), float(chassis_size_y_entry.get())),
                "K": int(k_entry.get()),
                "max_acc": float(max_acc_entry.get()),
                "max_vel": float(max_vel_entry.get()),
                "start_theta": float(start_theta_entry.get()),
                "end_theta": float(end_theta_entry.get()),
                "points_gap": float(points_gap_entry.get()),
                "ControlPoints": cp_ratio,
                "cp_format": "ratio",
                "canvas_size": [CANVAS_WIDTH, CANVAS_HEIGHT],
            }
            with open(os.path.join(exe_dir(), 'config.json'), 'w') as f:
                json.dump(config, f)
        except Exception as e:
            print(f"保存配置时出错: {e}")
            tk.messagebox.showinfo("提示", "保存配置时出错")
        root.destroy()


def load_config(config_file):
    global field, field_path, field_size, chassis_size, field_canvas_id, K, max_acc, max_vel, ControlPoints, BSpline

    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        config = None
        return

    if not config:
        return

    # 场地图
    if "field_path" in config and os.path.isfile(config["field_path"]):
        field_path = config["field_path"]
        try:
            field_org = Image.open(field_path)
            field_resized = field_org.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
            field = ImageTk.PhotoImage(field_resized)
            canvas.delete(field_canvas_id)
            field_canvas_id = canvas.create_image(CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2, image=field)
        except Exception as e:
            print(f"加载场地图片时出错: {e}")

    # 场地尺寸
    if "field_size" in config:
        field_size = list(config["field_size"])
        pos_state_lable.configure(text_color='green')
        pos_state.set("X:0 Y:0")
        field_size_x_entry.delete(0, "end")
        field_size_y_entry.delete(0, "end")
        field_size_x_entry.insert(0, field_size[0])
        field_size_y_entry.insert(0, field_size[1])

    # 底盘尺寸
    if "chassis_size" in config:
        chassis_size = list(config["chassis_size"])
        chassis_size_x_entry.delete(0, "end")
        chassis_size_y_entry.delete(0, "end")
        chassis_size_x_entry.insert(0, chassis_size[0])
        chassis_size_y_entry.insert(0, chassis_size[1])

    # B样条阶数
    if "K" in config:
        K = config["K"]
        k_entry.delete(0, "end")
        k_entry.insert(0, K)

    # 最大加速度
    if "max_acc" in config:
        max_acc = config["max_acc"]
        max_acc_entry.delete(0, "end")
        max_acc_entry.insert(0, max_acc)

    # 最大速度
    if "max_vel" in config:
        max_vel = config["max_vel"]
        max_vel_entry.delete(0, "end")
        max_vel_entry.insert(0, max_vel)

    # 起始角度
    if "start_theta" in config:
        start_theta_entry.delete(0, "end")
        start_theta_entry.insert(0, config["start_theta"])

    # 结束角度
    if "end_theta" in config:
        end_theta_entry.delete(0, "end")
        end_theta_entry.insert(0, config["end_theta"])

    # 点间距
    if "points_gap" in config:
        points_gap_entry.delete(0, "end")
        points_gap_entry.insert(0, config["points_gap"])

    # 恢复控制点和B样条
    if "ControlPoints" in config and len(config["ControlPoints"]) >= 2:
        if config.get("cp_format") == "ratio":
            # 新格式：控制点为画布比例，还原为当前画布像素坐标
            ControlPoints = [[cp[0] * CANVAS_WIDTH, cp[1] * CANVAS_HEIGHT] for cp in config["ControlPoints"]]
        else:
            # 旧格式：控制点为绝对像素坐标（兼容）
            ControlPoints = config["ControlPoints"]
        if len(ControlPoints) >= K - 1:
            BSpline = BR_BSpline(K, ControlPoints)
            update_canvas()


if __name__ == "__main__":
    GUI_Init()