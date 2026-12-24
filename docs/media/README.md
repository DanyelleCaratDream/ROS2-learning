# 演示素材录制说明

素材放在本目录，供根 [README.md](../../README.md) 和 [robot_ws/README.md](../../robot_ws/README.md) 引用。

## 已有文件

| 文件 | 说明 | 状态 |
|---|---|---|
| `architecture.png` | 双链路架构图：旧版 odom 直控 + Nav2 自主导航主链路（1600×1000，由 `generate_architecture.py` 生成） | 已完成（2026-12-24 更新） |
| `demo_nav2.mp4` | 30–60 秒 Nav2 演示：Gazebo + RViz（地图/AMCL 粒子/代价地图/全局路径）+ 动态障碍/恢复行为 + 终端结果 | 待录制（建议优先） |
| `demo_overview.mp4` | 旧版 odom 直控 20–30 秒屏幕录制 | 待录制 |
| `demo_preview.gif` | 从视频截取的 5–8 秒预览，用于 README 内嵌 | 待生成 |
| `screenshot_monitor.png` | Qt 状态监控窗口 | 待录制 |
| `screenshot_node_graph.png` | `rqt_graph` 节点关系图（或 `ros2 node list` 终端） | 待录制 |
| `screenshot_camera_face.png` | `/camera/image_raw` 中的人脸展板画面（可选） | 可选 |

## 录制步骤（WSL 图形桌面）

打开两个 WSL 终端，都先进入工作区并加载环境：

```bash
cd robot_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
```

终端 A 启动完整演示（Gazebo 界面 + Qt 监控）：

```bash
ros2 launch fishbot_description robot_demo.launch.py
```

等 Gazebo 中出现 `fishbot` 小车、Qt 状态窗口出现后，开始录屏（20–30 秒），再在终端 B 执行：

```bash
ros2 run demo_cpp_service patrol_action_client 1.5 0.0 0.2 30
```

录制内容按顺序覆盖：

1. Gazebo 中小车转向并移动到人脸展板前；
2. 终端 B 打印反馈与 `结果：SUCCESS ... 检测数量1`；
3. Qt 窗口的机器人状态从 `MOVING` 变为任务结果。

保存为 `demo_overview.mp4`。建议 720p、H.264，控制在 30 秒内；不要包含通知、用户名等个人信息。

## Nav2 演示录制（建议优先，30–60 秒）

终端 A 启动完整 Nav2 链路（Gazebo 界面 + AMCL/Nav2 + 视觉 + 调度节点）：

```bash
ros2 launch fishbot_navigation nav2_patrol.launch.py
```

终端 B 打开 RViz（显示地图、AMCL 粒子、代价地图、全局路径）：

```bash
rviz2 -d $(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/rviz/nav2_default_view.rviz
```

终端 C 下发目标或运行障碍实验（场景 A 会在行进中动态生成障碍，RViz 中可见代价地图标记与全局路径变化）：

```bash
ros2 action send_goal /patrol chapt4_interfaces/action/Patrol "{target_x: 3.0, target_y: 0.8, tolerance: 0.2, timeout_sec: 60.0}" --feedback
# 或自动生成/删除障碍并打印恢复行为：
ros2 run fishbot_navigation obstacle_test_runner.py --output-dir /tmp/nav2_demo --block-trials 1
```

录制内容建议：

1. Gazebo 中的机器人与红色障碍方块；
2. RViz 中地图、AMCL 粒子、代价地图、全局路径；
3. 动态生成障碍后路径变化，或完全堵塞时 Spin/Wait/ClearingActions 恢复行为触发；
4. 终端最终结果（SUCCESS / TIMEOUT 与统计数字）。

保存为 `demo_nav2.mp4`。只看 Gazebo 小车移动难以体现 Nav2 价值，画面中务必包含 RViz。

## 截图

- `screenshot_monitor.png`：任务运行中或成功后的 Qt 状态窗口，能看到 CPU、内存、网络和机器人状态行。
- `screenshot_node_graph.png`：另开终端运行 `ros2 run rqt_graph rqt_graph`，显示 `/patrol_action_server`、`/fishbot_diff_drive`、`/FaceDetector`、`/self_define_node` 等节点关系；若 `rqt_graph` 无法启动，用 `ros2 node list` 终端截图替代。
- `screenshot_camera_face.png`（可选）：`ros2 run rqt_image_view rqt_image_view /camera/image_raw`，截取正对人脸展板的画面。

## 体积要求

- 截图使用 PNG，单张尽量 < 500 KB。
- 视频 MP4 尽量 < 10 MB；GIF 预览尽量 < 5 MB、宽 640–800 px、8–10 fps。
- 全部素材合计控制在 20 MB 以内。
