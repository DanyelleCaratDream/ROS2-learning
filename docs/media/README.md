# 演示素材录制说明

素材放在本目录，供根 [README.md](../../README.md) 和 [robot_ws/README.md](../../robot_ws/README.md) 引用。

## 已有文件

| 文件 | 说明 | 状态 |
|---|---|---|
| `architecture.png` | 模块与数据流架构图（1600×1000） | 已完成 |
| `demo_overview.mp4` | 20–30 秒屏幕录制 | 待录制 |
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

## 截图

- `screenshot_monitor.png`：任务运行中或成功后的 Qt 状态窗口，能看到 CPU、内存、网络和机器人状态行。
- `screenshot_node_graph.png`：另开终端运行 `ros2 run rqt_graph rqt_graph`，显示 `/patrol_action_server`、`/fishbot_diff_drive`、`/FaceDetector`、`/self_define_node` 等节点关系；若 `rqt_graph` 无法启动，用 `ros2 node list` 终端截图替代。
- `screenshot_camera_face.png`（可选）：`ros2 run rqt_image_view rqt_image_view /camera/image_raw`，截取正对人脸展板的画面。

## 体积要求

- 截图使用 PNG，单张尽量 < 500 KB。
- 视频 MP4 尽量 < 10 MB；GIF 预览尽量 < 5 MB、宽 640–800 px、8–10 fps。
- 全部素材合计控制在 20 MB 以内。
