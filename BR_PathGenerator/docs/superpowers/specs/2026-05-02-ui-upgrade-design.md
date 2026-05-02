# BR_PathGenerator UI 升级设计文档 (v2)

## 目标

将现有的 tkinter 原生 UI 升级为 CustomTkinter 现代 UI，解决**小窗口显示不全**的核心问题，同时保持所有业务逻辑不变。

## 核心问题

当前布局把所有控制面板堆在底部（两行），窗口非全屏时控件被裁剪或挤出屏幕。根本原因：底部面板高度不固定，窗口高度不够时溢出。

## 解决方案：左侧边栏 + 右侧画布

```
┌──────────────────────────────────────────────────┐
│ 状态栏: 坐标(X:Y) │ 场地/轨迹图 │ CursorState   │
├────────────┬─────────────────────────────────────┤
│            │                                     │
│  场地设置   │                                     │
│  [导入图片] │                                     │
│  X: Y: 更新│             画布区域                  │
│  长: 宽: 更新│        (场地图片 + B样条曲线)         │
│────────────│                                     │
│  B样条      │                                     │
│  阶数K: 更新│                                     │
│────────────│                                     │
│  运动参数   │                                     │
│  a: v:     │                                     │
│  起角: 止角:│                                     │
│  间距:      │                                     │
│────────────│                                     │
│  操作       │                                     │
│  [计算路径] │                                     │
│  [速度图]   │                                     │
│  [加速度图] │                                     │
│────────────│                                     │
│  路径管理   │                                     │
│  路径名:    │                                     │
│  [保存][导入]│                                    │
│  [X取负]    │                                     │
└────────────┴─────────────────────────────────────┘
```

## 技术选型

- **UI 框架**: CustomTkinter（替换 tkinter）
- **主题**: 暗色模式 + 蓝色强调色
- **布局**: 左侧 `pack(side="left")` 固定宽度 + 右侧 `pack(fill="both", expand=True)`

## 布局结构

### 根窗体
- `ctk.CTk()`，初始尺寸 1000x700
- 暗色背景 `#1a1a2e`

### 顶部状态栏（全宽）
- `pack(fill="x", side="top")`
- 左侧：坐标状态（红色文字）
- 中间：标题「场地/轨迹图」（蓝色）
- 右侧：光标状态（绿色）

### 主体区域（状态栏下方，占满剩余空间）
- 使用 `pack(fill="both", expand=True)` 包裹一个 `CTkFrame`
- 内部用 `pack(side="left")` 分左右两区

#### 左侧边栏（240px 固定宽度）
- `CTkFrame(width=240)` + `pack(side="left", fill="y")`
- 内部使用 `pack(fill="x")` 垂直排列各分组
- 内容超出时自动垂直滚动（使用 `CTkScrollableFrame`）
- 分组之间用分隔线（`CTkFrame(height=1, fg_color="#333")`）

**分组内容：**

1. **场地设置**
   - 导入场地图片按钮（全宽）
   - 场地 X/Y 输入框 + 更新按钮
   - 底盘长/宽输入框 + 更新底盘按钮

2. **B样条**
   - 阶数 K 输入框 + 更新按钮

3. **运动参数**
   - 最大加速度 + 最大速度（一行）
   - 起始角 + 终止角（一行）
   - 点间距

4. **操作**
   - 计算路径按钮（蓝色高亮）
   - 速度图像按钮
   - 加速度图像按钮

5. **路径管理**
   - 路径名输入框
   - 保存 + 导入按钮
   - X取负复选框

#### 右侧画布区域
- `CTkFrame` + `pack(side="left", fill="both", expand=True)`
- 内含 `tk.Canvas`（CustomTkinter 无 Canvas，使用 tk.Canvas）
- Canvas 使用 `pack(fill="both", expand=True)` 填满父 Frame
- 绑定 `<Configure>` 事件实现自适应缩放

## 视觉风格

- 背景色: `#1a1a2e`（深蓝黑）
- 面板背景: `#16213e`
- 输入框/按钮背景: `#0f3460`
- 强调色: `#4fc3f7`（亮蓝）
- 文字色: `#e0e0e0`（主文字）、`#90caf9`（标签）
- 分隔线: `#333333`
- 字体: SimHei，标签 11px，输入框 11px，按钮 11px

## 不变的部分

- `BR_Bspline.py` — 完全不动
- 所有业务逻辑（控制点操作、路径计算、保存/导入、matplotlib 图表）
- config.json 格式（向后兼容）
- 右键菜单功能（AddCP/DelCP/BackToNormal/ClearAll）

## 改动范围

仅修改 `BR_PathGenerator.py`：

1. `import customtkinter as ctk` 替换 `import tkinter as tk`
2. `GUI_Init()` 完全重写：左侧边栏 + 右侧画布布局
3. 所有 `tk.Entry` → `ctk.CTkEntry`
4. 所有 `tk.Button` → `ctk.CTkButton`
5. 所有 `tk.Label` → `ctk.CTkLabel`
6. 所有 `tk.Checkbutton` → `ctk.CTkCheckBox`
7. Canvas 和 Menu 保持 `tk.Canvas` / `tk.Menu`
8. filedialog / messagebox 保持 tkinter
9. 全局变量声明适配
10. 回调函数中 label 颜色设置方式适配
11. 画布绘制颜色适配深色背景

## 依赖

- 新增: `customtkinter` (pip install customtkinter)
- 保持: numpy, Pillow, matplotlib
