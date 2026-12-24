#!/usr/bin/env python3
"""生成 docs/media/architecture.png（1600x1000，双链路架构图）。"""
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1000
BG = "#f6f8fb"
INK = "#1e293b"
MUTED = "#475569"
LANE_OLD = "#eef2f7"
LANE_OLD_EDGE = "#cbd5e1"
LANE_NEW = "#eef6ff"
LANE_NEW_EDGE = "#93c5fd"
BOX = "#ffffff"
EDGE = "#64748b"
ACCENT = "#1d4ed8"
GREEN = "#047857"

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=0)


def text_block(draw, cx, cy, title, lines, title_size=20, line_size=16,
               title_color=INK, line_color=MUTED):
    title_font = font(title_size, bold=True)
    line_font = font(line_size)
    parts = [(title, title_font, title_color)]
    for line in lines:
        parts.append((line, line_font, line_color))
    gap = 6
    heights = []
    for text, f, _ in parts:
        bbox = draw.multiline_textbbox((0, 0), text, font=f, spacing=2, align="center")
        heights.append(bbox[3] - bbox[1])
    total = sum(heights) + gap * (len(parts) - 1)
    y = cy - total / 2
    for (text, f, color), h in zip(parts, heights):
        draw.multiline_text(
            (cx, y), text, font=f, fill=color, anchor="ma", align="center", spacing=2)
        y += h + gap


def box(draw, rect, title, lines=(), fill=BOX, outline=EDGE, title_size=20,
        line_size=15, title_color=INK, width=2, radius=16):
    x1, y1, x2, y2 = rect
    draw.rounded_rectangle(rect, radius=radius, fill=fill, outline=outline, width=width)
    text_block(draw, (x1 + x2) / 2, (y1 + y2) / 2, title, lines,
               title_size=title_size, line_size=line_size, title_color=title_color)


def arrow(draw, points, color=EDGE, width=3, label=None, label_pos=None,
          label_font_size=14, dashed=False, both=False):
    (x1, y1), (x2, y2) = points[0], points[1]
    if dashed:
        dist = math.hypot(x2 - x1, y2 - y1)
        dashes = max(1, int(dist // 12))
        for i in range(dashes):
            t0 = i / dashes
            t1 = min(1.0, (i + 0.55) / dashes)
            draw.line(
                [(x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0),
                 (x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1)],
                fill=color, width=width)
    else:
        draw.line([points[0], points[1]], fill=color, width=width)
    if len(points) > 2:
        draw.line(points[1:-1], fill=color, width=width)

    def head(px, py, qx, qy):
        ang = math.atan2(py - qy, px - qx)
        size = 12
        p1 = (px - size * math.cos(ang - 0.42), py - size * math.sin(ang - 0.42))
        p2 = (px - size * math.cos(ang + 0.42), py - size * math.sin(ang + 0.42))
        draw.polygon([(px, py), p1, p2], fill=color)

    head(points[-1][0], points[-1][1], points[-2][0], points[-2][1])
    if both:
        head(points[0][0], points[0][1], points[1][0], points[1][1])
    if label:
        lx, ly = label_pos if label_pos else ((points[0][0] + points[-1][0]) / 2,
                                              (points[0][1] + points[-1][1]) / 2)
        f = font(label_font_size)
        bbox = draw.multiline_textbbox((lx, ly), label, font=f, anchor="mm",
                                       align="center")
        pad = 4
        draw.rounded_rectangle(
            (bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad),
            radius=5, fill=BG)
        draw.multiline_text((lx, ly), label, font=f, fill=ACCENT,
                            anchor="mm", align="center")


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    d.text((60, 26), "ROS 2 移动机器人巡逻与视觉检测 — 系统架构",
           font=font(33, bold=True), fill=INK)
    d.text((60, 76),
           "旧版 odom 直控链路保留；主交付为 Nav2 地图导航链路（slam_toolbox → AMCL → Nav2 → 自定义 Action 调度）",
           font=font(18), fill=MUTED)

    # ---------- 旧版链路 ----------
    d.rounded_rectangle((40, 112, 1560, 304), radius=22, fill=LANE_OLD,
                        outline=LANE_OLD_EDGE, width=2)
    d.text((66, 126), "旧版链路（保留）odom 直控 · 回归批量 10/10",
           font=font(21, bold=True), fill=MUTED)
    box(d, (80, 176, 340, 268), "客户端",
        ["patrol_action_client", "ros2 action send_goal"])
    box(d, (450, 166, 790, 278), "patrol_action_server",
        ["C++ 旧 odom 后端", "闭环控制 / 超时 / 取消", "到点调用 /FaceDetector"])
    box(d, (910, 176, 1210, 268), "Gazebo 差速驱动",
        ["订阅 /cmd_vel", "发布 /odom 与 odom→base_footprint TF"])
    box(d, (1310, 176, 1520, 268), "Qt 状态监控",
        ["status_publisher", "/sys_status → 状态行"])
    arrow(d, [(340, 222), (450, 222)], label="/patrol",
          label_pos=(395, 200))
    arrow(d, [(790, 222), (910, 222)], label="/cmd_vel",
          label_pos=(850, 200))
    arrow(d, [(1060, 268), (1060, 290), (620, 290), (620, 278)],
          label="/odom 位置反馈", label_pos=(840, 290), dashed=True)

    # ---------- Nav2 链路 ----------
    d.rounded_rectangle((40, 330, 1560, 830), radius=22, fill=LANE_NEW,
                        outline=LANE_NEW_EDGE, width=2)
    d.text((66, 344), "Nav2 自主导航链路（主交付）地图导航 · 任务调度 · 代价地图 / 恢复行为",
           font=font(21, bold=True), fill=ACCENT)

    box(d, (70, 410, 290, 545), "用户 / 批量客户端",
        ["ros2 action send_goal", "batch_patrol_nav2.py", "obstacle_test_runner.py"],
        outline=ACCENT)
    box(d, (380, 400, 700, 555), "patrol_nav2_server",
        ["C++ 任务调度层（不直接发 /cmd_vel）",
         "• 单工作线程 + 原子占用",
         "• 取消 / 超时 / 非法目标 / 容差语义",
         "• 到点等待 ≤1s 新鲜相机图像"],
        outline=ACCENT, title_color=ACCENT)
    box(d, (810, 400, 1150, 555), "Nav2 栈（nav2_bringup）",
        ["bt_navigator / planner_server",
         "controller_server / behavior_server",
         "全局 + 局部代价地图",
         "恢复行为：Spin / Wait / ClearingActions"],
        outline=ACCENT, title_color=ACCENT)
    box(d, (1250, 410, 1530, 545), "Gazebo Classic 11",
        ["fishbot + nav2_room.world", "AMCL 初始位姿 (0, 0, 0)",
         "传感器按 enable_nav_sensors 开关"],
        outline=ACCENT)

    arrow(d, [(290, 478), (380, 478)], label="/patrol",
          label_pos=(335, 448), label_font_size=12)
    arrow(d, [(700, 478), (810, 478)], label="/navigate_to_pose",
          label_pos=(755, 448), label_font_size=11)
    arrow(d, [(1150, 478), (1250, 478)], label="/cmd_vel",
          label_pos=(1200, 448), label_font_size=12)

    # 支撑层
    box(d, (70, 610, 290, 735), "一键脚本",
        ["run_batch_nav2.sh", "run_obstacle_tests.sh",
         "仅清理本次 setsid 进程组", "wait_nav2_ready.py 接口检查"],
        fill="#ffffff", outline="#94a3b8", title_size=18, line_size=14)
    arrow(d, [(180, 610), (180, 545)], dashed=True, color="#94a3b8",
          label="启动 / 清理", label_pos=(180, 583), label_font_size=12)

    box(d, (380, 610, 700, 735), "FaceDetector + 相机",
        ["/camera/image_raw 新帧（≤1s）", "到点后调用 /FaceDetector",
         "空图像 / 旧帧 → detect_number=-1",
         "服务端拒绝空图像，不回退测试图"],
        fill="#ffffff", outline="#94a3b8", title_size=18, line_size=14)
    arrow(d, [(540, 610), (540, 555)], both=True, color="#94a3b8",
          label="/FaceDetector + 图像", label_pos=(540, 583), label_font_size=12)

    box(d, (810, 610, 1150, 735), "AMCL + 地图",
        ["map_server: 101×81 @0.05 m", "AMCL: map → odom TF + /scan",
         "odom → base_footprint（diff_drive）", "slam_toolbox 离线建图 → pgm/yaml"],
        fill="#ffffff", outline="#94a3b8", title_size=18, line_size=14)
    arrow(d, [(980, 610), (980, 555)], both=True, color="#94a3b8",
          label="TF map→base_footprint\n/scan 激光", label_pos=(980, 583),
          label_font_size=12)

    box(d, (1250, 610, 1530, 735), "障碍 / 证据观测",
        ["obstacle_test_runner.py", "/spawn_entity /delete_entity",
         "观测 /plan 指纹、代价地图、", "BehaviorTreeLog 恢复事件"],
        fill="#ffffff", outline="#94a3b8", title_size=18, line_size=14)
    arrow(d, [(1390, 610), (1390, 545)], both=True, color="#94a3b8",
          label="生成/删除障碍", label_pos=(1390, 583), label_font_size=12)

    d.text((80, 772),
           "定位链：/scan → AMCL → map→odom；diff_drive → odom→base_footprint；导航链：/navigate_to_pose → Nav2 → /cmd_vel → Gazebo；观测：/plan、代价地图、/behavior_tree_log。",
           font=font(15), fill=MUTED)

    # 底部说明
    d.rounded_rectangle((60, 850, 1540, 956), radius=16, fill="#ffffff",
                        outline="#cbd5e1", width=2)
    d.text((80, 862),
           "实测口径（2026-12-24 复核）：批量 10/10；场景 A 代价地图标记障碍后出现指纹不同的新路径（最小距离 0.488 m，延迟 0.073 s）；",
           font=font(16), fill=INK)
    d.text((80, 888),
           "场景 B 首次完全阻塞 0/3 完成（TIMEOUT，符合预期）、恢复行为触发 3/3、移障后重发目标成功 3/3；总碰撞 0。",
           font=font(16), fill=INK)
    d.text((80, 918),
           "演示建议：RViz 同时显示地图、AMCL 粒子、代价地图与全局路径；证据索引 robot_ws/results/nav2/README.md。",
           font=font(16), fill=GREEN)

    img.save("e:/practice_ros2/docs/media/architecture.png", optimize=True)
    print("saved docs/media/architecture.png", img.size)


if __name__ == "__main__":
    main()
