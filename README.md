# Route_Plan

基于B样条的路径规划工具，专为 **SZTU1034 RC战队** 的机器人跑点路径规划而创作。

## 项目简介

本项目包含两个核心部分：

### 1. BR_PathGenerator - 路径生成器

基于Python + customtkinter开发的GUI工具，用于交互式生成B样条路径曲线。

**主要功能：**
- 在场地图片上交互式添加、拖拽、删除控制点
- 支持B样条阶数可调（默认3阶）
- 支持设置起止朝向角、最大速度、最大加速度等参数
- 实时预览路径曲线及曲率半径
- 生成路径点数据表，可导出为C语言数组
- 支持路径保存与导入

**运行方式：**
```bash
# 直接运行Python脚本
python BR_PathGenerator.py

# 或使用打包好的exe（见Release）
BR_PathGenerator.exe
```

**依赖：**
- Python 3.x
- customtkinter
- numpy
- matplotlib
- Pillow

### 2. BR_ServoCarTemplate - 舵机车模板工程

基于STM32 + FreeRTOS的舵机车控制模板，包含路径跟随算法实现。

**主要模块：**
- `BR_PathFollowing` - 路径跟随控制
- `BR_ChassisMotion` - 底盘运动控制
- `BR_DrivingMotor` - 驱动电机控制
- `BR_Locator` - 定位模块
- `BR_CenterController` - 中心控制器

## 致谢

本项目在毕业设计论文《基于B样条的机器人路径规划与跟随》的基础上改良而来。

**原作者：傅帅（学号：16071091）**

感谢原作者的优秀工作，为本项目提供了坚实的理论基础和实现参考。

## 版本

- **v1.0** - 初始发布版本

## 许可证

本项目仅供学习交流使用。
