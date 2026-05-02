# BR_PathGenerator UI 升级实现计划 (v2 — 左侧边栏布局)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 BR_PathGenerator.py 的 UI 从底部双行面板改为左侧边栏布局，解决小窗口显示不全的问题。

**Architecture:** 单文件修改 BR_PathGenerator.py。左侧 240px 可滚动边栏放置所有控件，右侧画布填满剩余空间。BR_Bspline.py 不动。

**Tech Stack:** Python 3, customtkinter, numpy, Pillow, matplotlib

---

### Task 1: 安装依赖并验证

- [ ] **Step 1: 安装 customtkinter**

```bash
pip install customtkinter
```

- [ ] **Step 2: 验证安装**

```bash
python -c "import customtkinter; print(customtkinter.__version__)"
```

Expected: 输出版本号，无报错

---

### Task 2: 重写 GUI_Init() — 根窗体 + 状态栏 + 主容器

**Files:**
- Modify: `BR_PathGenerator.py:68-100` (GUI_Init 函数开头到状态栏)

- [ ] **Step 1: 替换 GUI_Init 函数开头和状态栏**

将 `GUI_Init()` 函数从第 68 行开始，到第 100 行（`panel_frame = ...` 之前），替换为：

```python
def GUI_Init():
    """GUI布局初始化"""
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
    cursor_state_lable = ctk.CTkLabel(status_bar, textvariable=cursor_state, font=("SimHei", 13), text_color="#55ff55")
    cursor_state_lable.pack(side="right", padx=10)
    cursor_state_pre_lable = ctk.CTkLabel(status_bar, text="CursorState:", font=("SimHei", 13), text_color=LABEL_COLOR)
    cursor_state_pre_lable.pack(side="right")
```

- [ ] **Step 2: 验证语法**

```bash
python -c "import ast; ast.parse(open('BR_PathGenerator.py', encoding='utf-8').read()); print('Syntax OK')"
```

Expected: Syntax OK

---

### Task 3: 重写 GUI_Init() — 左侧边栏（场地设置 + B样条 + 运动参数）

**Files:**
- Modify: `BR_PathGenerator.py` (GUI_Init 函数中控制面板部分，替换原有 ~101-200 行)

- [ ] **Step 1: 添加主容器和左侧边栏框架**

在状态栏代码之后，画布代码之前，插入：

```python
    # ---------------------------------- 主体区域 ----------------------------------------
    main_frame = ctk.CTkFrame(root, fg_color=BG_COLOR)
    main_frame.pack(fill="both", expand=True, padx=10, pady=5)

    # --- 左侧边栏（可滚动） ---
    sidebar = ctk.CTkScrollableFrame(main_frame, width=240, fg_color=PANEL_BG, corner_radius=6)
    sidebar.pack(side="left", fill="y", padx=(0, 5))
```

- [ ] **Step 2: 添加场地设置分组**

在 sidebar 创建之后，添加：

```python
    # --- 场地设置 ---
    ctk.CTkLabel(sidebar, text="场地设置", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR).pack(anchor="w", pady=(0, 4))
    btn_import_field = ctk.CTkButton(sidebar, text="导入场地图片", command=fieldBtnCb, height=26,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_import_field.pack(fill="x", pady=2)

    field_row1 = ctk.CTkFrame(sidebar, fg_color="transparent")
    field_row1.pack(fill="x", pady=2)
    ctk.CTkLabel(field_row1, text="X:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    field_size_x_entry = ctk.CTkEntry(field_row1, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    field_size_x_entry.pack(side="left", padx=2)
    ctk.CTkLabel(field_row1, text="Y:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    field_size_y_entry = ctk.CTkEntry(field_row1, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    field_size_y_entry.pack(side="left", padx=2)
    btn_update_field = ctk.CTkButton(field_row1, text="更新", command=fieldSizeBtnCb, width=45, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_update_field.pack(side="left", padx=2)

    field_row2 = ctk.CTkFrame(sidebar, fg_color="transparent")
    field_row2.pack(fill="x", pady=2)
    ctk.CTkLabel(field_row2, text="长:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    chassis_size_x_entry = ctk.CTkEntry(field_row2, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    chassis_size_x_entry.pack(side="left", padx=2)
    ctk.CTkLabel(field_row2, text="宽:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    chassis_size_y_entry = ctk.CTkEntry(field_row2, width=70, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    chassis_size_y_entry.pack(side="left", padx=2)
    btn_update_chassis = ctk.CTkButton(field_row2, text="更新", command=chassisSizeBtnCb, width=45, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_update_chassis.pack(side="left", padx=2)

    # 分隔线
    ctk.CTkFrame(sidebar, height=1, fg_color="#333333").pack(fill="x", pady=8)
```

- [ ] **Step 3: 添加 B样条分组**

```python
    # --- B样条 ---
    ctk.CTkLabel(sidebar, text="B样条", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR).pack(anchor="w", pady=(0, 4))
    bspline_row = ctk.CTkFrame(sidebar, fg_color="transparent")
    bspline_row.pack(fill="x", pady=2)
    ctk.CTkLabel(bspline_row, text="阶数K:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    k_entry = ctk.CTkEntry(bspline_row, width=45, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    k_entry.pack(side="left", padx=2)
    k_entry.insert(0, "3")
    btn_update_k = ctk.CTkButton(bspline_row, text="更新", command=kBtnCb, width=45, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_update_k.pack(side="left", padx=2)

    # 分隔线
    ctk.CTkFrame(sidebar, height=1, fg_color="#333333").pack(fill="x", pady=8)
```

- [ ] **Step 4: 添加运动参数分组**

```python
    # --- 运动参数 ---
    ctk.CTkLabel(sidebar, text="运动参数", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR).pack(anchor="w", pady=(0, 4))
    motion_row1 = ctk.CTkFrame(sidebar, fg_color="transparent")
    motion_row1.pack(fill="x", pady=2)
    ctk.CTkLabel(motion_row1, text="a(m/s²):", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    max_acc_entry = ctk.CTkEntry(motion_row1, width=55, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    max_acc_entry.pack(side="left", padx=2)
    ctk.CTkLabel(motion_row1, text="v(m/s):", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    max_vel_entry = ctk.CTkEntry(motion_row1, width=55, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    max_vel_entry.pack(side="left", padx=2)

    motion_row2 = ctk.CTkFrame(sidebar, fg_color="transparent")
    motion_row2.pack(fill="x", pady=2)
    ctk.CTkLabel(motion_row2, text="起角:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    start_theta_entry = ctk.CTkEntry(motion_row2, width=50, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    start_theta_entry.pack(side="left", padx=2)
    start_theta_entry.insert(0, "0.0")
    ctk.CTkLabel(motion_row2, text="止角:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    end_theta_entry = ctk.CTkEntry(motion_row2, width=50, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    end_theta_entry.pack(side="left", padx=2)
    end_theta_entry.insert(0, "0.0")

    motion_row3 = ctk.CTkFrame(sidebar, fg_color="transparent")
    motion_row3.pack(fill="x", pady=2)
    ctk.CTkLabel(motion_row3, text="间距(m):", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    points_gap_entry = ctk.CTkEntry(motion_row3, width=50, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    points_gap_entry.pack(side="left", padx=2)
    points_gap_entry.insert(0, "0.1")

    # 分隔线
    ctk.CTkFrame(sidebar, height=1, fg_color="#333333").pack(fill="x", pady=8)
```

- [ ] **Step 5: 验证语法**

```bash
python -c "import ast; ast.parse(open('BR_PathGenerator.py', encoding='utf-8').read()); print('Syntax OK')"
```

Expected: Syntax OK

---

### Task 4: 重写 GUI_Init() — 左侧边栏（操作 + 路径管理）+ 右侧画布

**Files:**
- Modify: `BR_PathGenerator.py` (GUI_Init 函数剩余部分)

- [ ] **Step 1: 添加操作分组**

```python
    # --- 操作 ---
    ctk.CTkLabel(sidebar, text="操作", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR).pack(anchor="w", pady=(0, 4))
    btn_calc = ctk.CTkButton(sidebar, text="计算路径", command=calBtnCb, height=28,
                  fg_color=ACCENT_COLOR, text_color="#000000", hover_color="#81d4fa", font=("SimHei", 12, "bold"))
    btn_calc.pack(fill="x", pady=2)
    btn_vel = ctk.CTkButton(sidebar, text="速度图像", command=drawVelBtn, height=26,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_vel.pack(fill="x", pady=2)
    btn_acc = ctk.CTkButton(sidebar, text="加速度图像", command=drawAccBtn, height=26,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_acc.pack(fill="x", pady=2)

    # 分隔线
    ctk.CTkFrame(sidebar, height=1, fg_color="#333333").pack(fill="x", pady=8)
```

- [ ] **Step 2: 添加路径管理分组**

```python
    # --- 路径管理 ---
    ctk.CTkLabel(sidebar, text="路径管理", font=("SimHei", 12, "bold"), text_color=ACCENT_COLOR).pack(anchor="w", pady=(0, 4))
    path_row1 = ctk.CTkFrame(sidebar, fg_color="transparent")
    path_row1.pack(fill="x", pady=2)
    ctk.CTkLabel(path_row1, text="路径名:", font=("SimHei", 11), text_color=LABEL_COLOR).pack(side="left")
    path_name_entry = ctk.CTkEntry(path_row1, width=120, height=24, fg_color=INPUT_BG, text_color=TEXT_COLOR, font=("SimHei", 11))
    path_name_entry.pack(side="left", padx=2)

    path_row2 = ctk.CTkFrame(sidebar, fg_color="transparent")
    path_row2.pack(fill="x", pady=2)
    btn_save = ctk.CTkButton(path_row2, text="保存", command=savePathBtn, width=55, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_save.pack(side="left", padx=2)
    btn_load = ctk.CTkButton(path_row2, text="导入", command=loadPathBtn, width=55, height=24,
                  fg_color=INPUT_BG, text_color=TEXT_COLOR, hover_color=ACCENT_COLOR, font=("SimHei", 11))
    btn_load.pack(side="left", padx=2)
    XNegativeCheckVar = tk.IntVar(value=1)
    ctk.CTkCheckBox(path_row2, text="X取负", variable=XNegativeCheckVar, onvalue=-1, offvalue=1,
                    font=("SimHei", 11), text_color=LABEL_COLOR, fg_color=ACCENT_COLOR,
                    hover_color=ACCENT_COLOR, width=20).pack(side="left", padx=4)
```

- [ ] **Step 3: 添加右侧画布区域**

```python
    # --- 右侧画布区域 ---
    canvas_frame = ctk.CTkFrame(main_frame, fg_color=BG_COLOR)
    canvas_frame.pack(side="left", fill="both", expand=True)
    # 读入场地图片
    field_org = Image.open(field_path)
    field_resized = field_org.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
    field = ImageTk.PhotoImage(field_resized)
    # 创建画布（CTk无Canvas，使用tk.Canvas）
    canvas = tk.Canvas(canvas_frame, bg=INPUT_BG, highlightthickness=0)
    field_canvas_id = canvas.create_image(0, 0, image=field, anchor="center")
    canvas.pack(fill="both", expand=True)
    # 绑定画布尺寸变化事件
    canvas.bind('<Configure>', onCanvasResize)
    # 绑定鼠标事件
    canvas.bind('<Button-1>', onCanvasLeftButtonDown)
    canvas.bind('<B1-Motion>', onCanvasLeftButtonMove)
    canvas.bind('<ButtonRelease-1>', onCanvasLeftButtonUp)
    canvas.bind('<ButtonRelease-3>', onCanvasRightButtonUp)
    # 右键菜单（CTk无Menu，使用tk.Menu）
    canvas_menu = tk.Menu(canvas, tearoff=0)
    canvas_menu.add_command(label='AddControlPoint', command=AddCpBtnCb)
    canvas_menu.add_command(label='DelControlPoint', command=DelCpBtnCb)
    canvas_menu.add_command(label='BackToNormal', command=Back2NormalBtnCb)
    canvas_menu.add_separator()
    canvas_menu.add_command(label='ClearAll', command=ClearAllBtnCb)
```

- [ ] **Step 4: 保留启动代码**

确保 GUI_Init 末尾的启动代码不变：

```python
    # ---------------------------------- 启动 ----------------------------------------
    root.protocol("WM_DELETE_WINDOW", OnClose)
    load_config('config.json')
    root.mainloop()
```

- [ ] **Step 5: 验证语法**

```bash
python -c "import ast; ast.parse(open('BR_PathGenerator.py', encoding='utf-8').read()); print('Syntax OK')"
```

Expected: Syntax OK

---

### Task 5: 清理遗留代码并验证启动

**Files:**
- Modify: `BR_PathGenerator.py`

- [ ] **Step 1: 删除旧的 panel_frame 相关代码**

确认文件中不再有旧的 `panel_frame`、`row1`、`row2`、`group_field`、`group_bspline`、`group_motion`、`group_action`、`group_path` 等旧布局代码。如果有残留，删除它们。

- [ ] **Step 2: 验证完整语法**

```bash
python -c "import ast; ast.parse(open('BR_PathGenerator.py', encoding='utf-8').read()); print('Syntax OK')"
```

Expected: Syntax OK

- [ ] **Step 3: 测试窗口启动**

```bash
timeout 5 python BR_PathGenerator.py 2>&1 || true
```

Expected: 窗口短暂出现后超时退出，无 Python 报错

- [ ] **Step 4: 验证无遗留 tkinter 控件引用**

```bash
python -c "
import re
with open('BR_PathGenerator.py', encoding='utf-8') as f:
    content = f.read()
# 查找 tk. 开头的控件创建（排除 filedialog, messagebox, Canvas, Menu, StringVar, IntVar）
matches = re.findall(r'tk\.(Tk|Entry|Button|Label|Checkbutton|LabelFrame|Frame)\b', content)
if matches:
    print('Found legacy tk widgets:', matches)
else:
    print('No legacy tk widgets found')
"
```

Expected: No legacy tk widgets found

---

### Task 6: 最终功能验证

- [ ] **Step 1: 完整功能测试**

启动程序，按以下顺序验证：
1. 窗口正常显示，左侧边栏 + 右侧画布布局
2. 左侧边栏可滚动（如果窗口较小）
3. 导入场地图片，图片正常显示
4. 输入场地尺寸，点击更新，状态栏显示坐标
5. 输入底盘尺寸，点击更新
6. 右键 → AddControlPoint，点击画布添加 3+ 个控制点
7. B 样条曲线正确绘制
8. 设置运动参数，点击计算路径
9. 点击速度图像 / 加速度图像，弹出 matplotlib 窗口
10. 保存 / 导入路径
11. 缩放窗口，画布自适应，侧边栏固定宽度

```bash
python BR_PathGenerator.py
```

- [ ] **Step 2: 验证 config.json 兼容性**

```bash
python -c "
import json
with open('config.json') as f:
    config = json.load(f)
print('Config OK:', list(config.keys()))
"
```

Expected: 输出 config 的 keys，无报错
