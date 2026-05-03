"""
Brief  : B样条操作，用于Robocon比赛路径规划
Author : 傅帅
Date   : 2020.4.14
"""
import math
import numpy as np
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif']=['SimHei']  # 解决plt中文乱码

class BR_BSpline():
    """
    k             ： B样条阶次i，若要进行曲率半径计算，请保证k>=2
    controlPoints :  控制点[[x1,y1],[x2,y2],...]，其数目应大于等于k-1
    knots         :  节点，数目应严格等于‘控制点数目+阶次+1’，范围务必归一化在[0,1]，务必遵循Clamped规则
                     强烈建议不主动输入，使用程序自动生成的均布Clamped的节点
    example:
        k = 3
        cps = [[1,0],[1.5,1],[2,1.5],[3,2],[4,1],[3,0]]
        myBSp = BR_BSpline(k, cps)
        myBSp.draw()
    """

    def __init__(self, k, controlPoints, knots = None):
        """ 创建并初始化B样条操作实例 """
        self.k = k
        self.cps = np.array(controlPoints)
        if(len(self.cps) < k-1): raise ValueError("控制点数目太少，应大于等于k-1")
        auto_generate = knots is None or len(knots) == 0
        if auto_generate:  # 自动生成节点
            # 自动生成满足均布Clamped规则的节点
            knots_part1 = np.zeros(k)
            knots_part2 = np.linspace(0,1,len(self.cps)-k+1)
            knots_part3 = np.ones(k)
            self.knots = np.append(knots_part1, knots_part2)
            self.knots = np.append(self.knots, knots_part3)
        else:  # 输入节点
            if len(knots) != len(self.cps)+k+1: raise ValueError("knots数目应等于‘控制点数目+阶次+1’!")
            self.knots = knots
        self._basicFuncTbl = np.zeros([len(self.knots) - 1, self.k + 1])  # 基本函数表，节点个数-1行、阶数+1列
    
    def __call__(self, t):
        """
        根据曲线进程t计算曲线中某点坐标
        t: 曲线参数，取值范围务必为[0,1]。若为float型则返回对应坐标(x, y)，
           若为列表则返回坐标列表(x_list, y_list)
        """
        if isinstance(t, (float, np.floating)):
            return self._calculate(t)
        elif isinstance(t, (list, np.ndarray)):
            x = list()
            y = list()
            for item in t:
                x.append(self._calculate(item)[0])
                y.append(self._calculate(item)[1])
            return(x,y)

    def draw(self, draw_radius=True):
        """
        画出该B样条的图像和曲率半径分布情况
        draw(draw_radius = False)可只画B样条曲线图，不画半径随t变化图
        """
        if len(self.cps) <= 2: raise ValueError("控制点少于三个时，请使用draw(draw_radius = False)")
        if draw_radius and self.k < 2: raise ValueError("阶数k小于2时，请使用draw(draw_radius = False)")
        t_list = np.linspace(0, 1, 100)
        plt.figure(str(self.k) + "阶B样条", figsize=(18, 9) if draw_radius else (9, 9))

        # 曲线本体作图
        if draw_radius:
            plt.subplot(121)  # 修复：使用整数参数

        plt.title("B样条曲线图", fontsize="25")
        plt.xlabel("X坐标", fontsize="15")
        plt.xticks(fontsize="15")
        plt.ylabel("Y坐标", fontsize="15")
        plt.yticks(fontsize="15")
        x_list, y_list = self.__call__(t_list)
        plt.plot(x_list, y_list, 'b')
        cx_list = [p[0] for p in self.cps]
        cy_list = [p[1] for p in self.cps]
        plt.plot(cx_list, cy_list, 'or')
        plt.legend(["B-Spline", "ControlPoints"], fontsize="15")

        # 曲率半径作图
        if draw_radius:
            plt.subplot(122)  # 修复：使用整数参数
            plt.title("曲率半径随t变化图", fontsize="25")
            plt.xlabel("曲线参数t", fontsize="15")
            plt.xticks(fontsize="15")
            plt.ylabel("曲率半径R", fontsize="15")
            plt.yticks(fontsize="15")
            R_list = self.get_radius(t_list)
            plt.plot(t_list, R_list, 'm')
            plt.legend(["Radius"], fontsize="15")

        plt.show()

    def get_radius(self, t):
        """
        用法类似于__call__
        t: 曲线参数，取值范围务必为[0,1]。若为float型则返回对应半径R[m]，
           若为列表则返回半径列表R_list
        """
        if isinstance(t, (float, np.floating)):
            return self._get_radius(t)
        elif isinstance(t, (list, np.ndarray)):
            R_list = list()
            for item in t:
                R_list.append(self._get_radius(item))
            return R_list

    def _get_radius(self, t):
        """
        计算某点对应半径
        t：float 
        return：radius
        """
        if self.k<2: raise ValueError("阶数k小于2时，无法计算曲率半径")
        if len(self.cps) <= 2: raise ValueError("控制点数小于等于2时，无法计算曲率半径")
        k = self.k
        cps = self.cps
        knots = self.knots
        # 计算该点的一阶导，方法参考某论文
        k1 = k-1  # 一阶导等价B样条的阶数
        knots1 = knots[1:-1]  # 一阶导等价B样条的节点
        cps1 = [k*(cps[i+1]-cps[i])/(knots[i+k+1]-knots[i+1]) for i in range(len(cps)-1)]  # 一阶导等价B样条的控制点
        Bsp1 = BR_BSpline(k1, cps1, knots1)  # 一阶导等价B样条
        # 计算该点的二阶导，方法参考某论文
        k2 = k1-1  # 二阶导等价B样条的阶数
        knots2 = knots1[1:-1]  # 二阶导等价B样条的节点
        cps2 = [k1*(cps1[i+1]-cps1[i])/(knots1[i+k1+1]-knots1[i+1]) for i in range(len(cps1)-1)]  # 二阶导等价B样条的控制点
        Bsp2 = BR_BSpline(k2, cps2, knots2)  # 二阶导等价B样条
        # 计算曲率半径和半径
        (x1, y1) = Bsp1(t)
        (x2, y2) = Bsp2(t)
        # 计算分母，若为零说明一阶导为零（尖点/停顿点），曲率半径为无穷大
        denom = math.sqrt((x1**2 + y1**2)**3)
        if denom == 0:
            return float('inf')
        K = (x1*y2 - y1*x2) / denom
        if K == 0:
            return float('inf')
        radius = 1/K
        return abs(radius)

    def _calculate(self, t):
        """
        根据曲线参数t计算坐标
        t：float 
        return：(x, y)
        """
        # 若t为0/1，后面公式会算出k阶基函数全为0，此处直接处理此特殊情况
        if t == 0: return self.cps[0]
        if t == 1: return self.cps[-1]
        # 正常情况↓
        knots = self.knots
        tmpTbl = self._basicFuncTbl.copy().T  # 复制后转置，避免原地修改实例变量导致跨次调用残留旧值
        # 根据t更新基函数表
        for deg in range(len(tmpTbl)):
            if deg == 0:  # 基函数表第一列，计算0阶初始值
                for i in range(len(knots) - 1):  # 此处i表示节点下标
                    tmpTbl[deg][i] = 1 if knots[i] <= t <= knots[i+1] else 0
            else:  # 其他情况递归计算
                for i in range(len(knots) - 1):
                    try:
                        # 此处规定0/0 = 0，foo表示基函数表计算公式中的各块
                        foo1 = (t - knots[i]) * tmpTbl[deg-1][i]
                        foo2 = (knots[i+deg] - knots[i])
                        if foo1 == 0 and foo2 == 0: part1 = 0
                        else: part1 = foo1/foo2

                        foo3 = (knots[i+deg+1] - t) * tmpTbl[deg-1][i+1]
                        foo4 = (knots[i+deg+1] - knots[i+1])
                        if foo3 == 0 and foo4 == 0: part2 = 0
                        else: part2 = foo3/foo4

                        tmpTbl[deg][i] = part1 + part2
                    except IndexError:  # 和最终计算无关的部分基函数表项，在try中会有knots[i+deg+1]越界，直接置为0
                        tmpTbl[deg][i] = 0
        # 根据基函数表计算分配权重，计算最终结果
        p = [0.,0.]
        result_tbl = tmpTbl.T  # 转置回原始布局
        weight_sum = result_tbl[:len(self.cps)].sum(0)[-1]  # 所有k阶基函数的和，用于权重归一化
        for i in range(len(self.cps)):
            p += self.cps[i] * result_tbl[i][-1] / weight_sum  # 基函数表每行最后一列为该控制点的权重
        return p

    def path_generate_dense(self, max_a, max_vel, slice_num=1000):
        # 转换单位：m/s -> mm/s
        max_a_mm = max_a * 1000.0
        max_vel_mm = max_vel * 1000.0

        # 创建路径表
        path_tbl = np.zeros([slice_num, 9])
        t_tbl = np.linspace(0, 1, slice_num)

        # 1. 计算路径点基本数据
        for i in range(slice_num):
            t = t_tbl[i]
            path_tbl[i][0] = t
            path_tbl[i][1], path_tbl[i][2] = self._calculate(t)

            # 计算曲率半径（添加保护）
            try:
                R = self._get_radius(t)
                R = max(R, 50.0)  # 最小50mm半径
                path_tbl[i][3] = R
            except (ValueError, ZeroDivisionError, FloatingPointError):
                path_tbl[i][3] = 1e6  # 直线

            # 计算曲率速度限制: v = sqrt(a * R)
            vel_lim = math.sqrt(max_a_mm * abs(path_tbl[i][3]))
            vel_lim = min(vel_lim, max_vel_mm)
            path_tbl[i][8] = vel_lim

        # 2. 计算相邻点间距
        seg_len = np.zeros(slice_num)
        for i in range(1, slice_num):
            dx = path_tbl[i][1] - path_tbl[i - 1][1]
            dy = path_tbl[i][2] - path_tbl[i - 1][2]
            seg_len[i] = math.sqrt(dx ** 2 + dy ** 2)

        # 3. 前向扫描：从起点加速，受曲率限制和加速度限制
        # v^2 <= v_prev^2 + 2 * a * ds
        path_tbl[0][5] = 0.0  # 起始速度为0
        for i in range(1, slice_num):
            ds = seg_len[i]
            v_prev = path_tbl[i - 1][5]
            # 由加速度限制的最大速度
            v_accel = math.sqrt(v_prev ** 2 + 2 * max_a_mm * ds) if ds > 0 else v_prev
            # 取曲率限制和加速度限制的较小值
            path_tbl[i][5] = min(v_accel, path_tbl[i][8])

        # 4. 后向扫描：从终点减速，确保能停下来
        path_tbl[-1][5] = 0.0  # 终点速度为0
        for i in range(slice_num - 2, -1, -1):
            ds = seg_len[i + 1]
            v_next = path_tbl[i + 1][5]
            # 由减速度限制的最大速度（减速段用同样的加速度值）
            v_decel = math.sqrt(v_next ** 2 + 2 * max_a_mm * ds) if ds > 0 else v_next
            # 取当前值和减速限制的较小值
            path_tbl[i][5] = min(path_tbl[i][5], v_decel)

        # 5. 计算路程和时间
        path_tbl[0][6] = 0.0
        path_tbl[0][7] = 0.0
        for i in range(1, slice_num):
            path_tbl[i][6] = path_tbl[i - 1][6] + seg_len[i]
            avg_vel = (path_tbl[i - 1][5] + path_tbl[i][5]) / 2
            dt = seg_len[i] / avg_vel if avg_vel > 0 else 0
            path_tbl[i][7] = path_tbl[i - 1][7] + dt

        # 6. 计算加速度（dv/dt）
        path_tbl[0][4] = 0
        for i in range(1, slice_num):
            dt = path_tbl[i][7] - path_tbl[i - 1][7]
            if dt > 0:
                path_tbl[i][4] = (path_tbl[i][5] - path_tbl[i - 1][5]) / dt
            else:
                path_tbl[i][4] = 0

        return path_tbl


if __name__ == "__main__":
    # test
    k = 3
    cps = [[1,0],[1.5,1],[2,1.5],[3,2],[4,1],[3,0]]
    myBSp = BR_BSpline(k, cps)
    myBSp.draw()