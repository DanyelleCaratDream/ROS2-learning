# ROS 2 移动机器人任务执行与视觉检测

基于 ROS 2 Humble + Gazebo Classic 11 的差速移动机器人项目：在 Gazebo 中启动小车，通过自定义 Patrol Action 接收目标点并闭环移动到点，到点后抓取相机图像并调用人脸检测服务，运行过程可通过 Qt 状态界面观察。

- 详细原理与参数见下方；只想先跑起来，直接看 [10 分钟快速开始](#10-分钟快速开始)。
- 演示素材与录制说明：[docs/media](../docs/media/)（视频与截图待补录）。

![系统结构](../docs/media/architecture.png)

## 10 分钟快速开始

### 1. 环境

| 组件 | 已验证版本 |
|---|---|
| 系统 | WSL2 Ubuntu 22.04.5 LTS |
| ROS 2 | Humble |
| Gazebo | Classic 11.10.2 |
| Python | 3.10.12 |
| 构建工具 | colcon（`--symlink-install`） |

Ubuntu 22.04 / WSL2 下安装依赖（若已装 `ros-humble-desktop`，按需跳过）：

```bash
sudo apt update
sudo apt install -y \
  ros-humble-desktop \
  ros-humble-gazebo-ros-pkgs \
  ros-humble-xacro \
  ros-humble-robot-state-publisher \
  ros-humble-joint-state-publisher \
  ros-humble-cv-bridge \
  python3-colcon-common-extensions \
  python3-pip qtbase5-dev \
  build-essential cmake libboost-all-dev

pip install face_recognition opencv-python psutil
```

> `face_recognition` 会编译 `dlib`，首次安装较慢。GUI 演示需要 WSLg 或可用的 X11 显示；无界面模式不需要。

### 2. 获取并构建

```bash
# Gitee（主仓库）
git clone https://gitee.com/DanyelleCaratDream/ros2-learning-library.git
# 或 GitHub：git clone https://github.com/DanyelleCaratDream/ROS2-learning.git

cd ros2-learning-library/robot_ws   # GitHub 仓库目录名为 ROS2-learning
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
```

工作区包含 7 个包：`fishbot_description`、`chapt4_interfaces`、`demo_cpp_service`、`demo_python_service`、`status_interfaces`、`status_publisher`、`status_display`。

### 3. 启动仿真与节点

```bash
# 每个新终端先执行：
cd robot_ws
source /opt/ros/humble/setup.bash
source install/setup.bash

# 终端 A：Gazebo 界面 + 小车 + 视觉服务 + Action 服务端 + Qt 状态监控
ros2 launch fishbot_description robot_demo.launch.py

# 无界面（服务器 / 录日志 / 跑批量时用）
ros2 launch fishbot_description robot_demo.launch.py gui:=false enable_monitor:=false
```

### 4. 下发任务

```bash
# 终端 B：单点目标 (1.5, 0)，容差 0.2 m，超时 30 s；成功到点后检测人脸
ros2 run demo_cpp_service patrol_action_client 1.5 0.0 0.2 30
```

一键批量测试（自动启动无界面仿真、等待节点就绪、执行 `--batch`、保存日志和 CSV、退出时清理进程）：

```bash
# 在 WSL 中执行；需先完成 build
bash scripts/run_batch.sh
```

产物写入 `results/runs/<YYYYmmdd_HHMMSS>/`：

- `launch.log`：仿真与各节点日志
- `batch_client.log`：10 个目标的任务日志与汇总
- `batch_results.csv`：10 组结果，同时更新 `results/batch_results.csv`

脚本只有在 10/10 成功时返回 0；若已有 `/patrol` 在运行会直接报错退出。

## 失败场景验证

2026-12-21 在无界面模式下实测，完整终端记录见 [failure_cases.txt](results/evidence/failure_cases.txt)，服务端日志见 [failure_server.log](results/evidence/failure_server.log)。

| 场景 | 命令 | 期望 | 实测结果 |
|---|---|---|---|
| 非法目标 | `ros2 run demo_cpp_service patrol_action_client 99 0 0.2 5` | `INVALID_TARGET` | `INVALID_TARGET`，耗时 0.00 s，未移动 |
| 超时 | `ros2 run demo_cpp_service patrol_action_client 4.0 4.0 0.2 2.0` | `TIMEOUT` | `TIMEOUT`，耗时 2.00 s，最终距离 5.423 m，已停车 |
| 主动取消 | `ros2 action send_goal /patrol chapt4_interfaces/action/Patrol "{target_x: 4.0, target_y: -4.0, tolerance: 0.2, timeout_sec: 30.0}" --feedback`，约 2–3 秒后按 `Ctrl-C` | `CANCELED` | 客户端显示 `Canceling goal...`，`result: 3`，状态 `CANCELED`；服务端收到取消请求并停车 |

取消说明：Humble 的 `ros2 action send_goal` 在终端收到 `SIGINT`（`Ctrl-C`）时会调用 `cancel_goal_async()`，无需额外工具。服务端日志会打印“收到取消目标请求 / 目标已取消”。

## 实测结果（2026-12-21）

| 验收项 | 实测结果 | 证据 |
|---|---|---|
| 干净工作区构建 | 仅复制 `src/`、`scripts/` 到空目录（无 `build/install/log`），7 个包全部构建通过（约 1 分钟）；安装目录包含 `launch urdf world models config` 及 `resource/5d.jpg` | [clean_build.log](results/evidence/clean_build.log) |
| 干净构建冒烟 | 目标 (1.5, 0)：`SUCCESS`，最终距离 0.190 m，耗时 2.73 s，检测到 1 张人脸，检测耗时 0.158 s | [clean_clone_smoke.txt](results/evidence/clean_clone_smoke.txt) |
| 一键批量 | 10/10 成功；平均最终误差 0.1930 m，最大 0.1990 m；平均单任务耗时 5.32 s，总耗时 53.19 s | [batch_results.csv](results/batch_results.csv)、[运行日志](results/runs/20261221_205903/batch_client.log) |
| 三类异常分支 | `INVALID_TARGET` / `TIMEOUT` / `CANCELED` 均按预期返回并停车 | [failure_cases.txt](results/evidence/failure_cases.txt) |
| 节点与话题 | `/patrol`、`/FaceDetector`、`/odom`、`/camera/image_raw`、`/cmd_vel`、`/sys_status` 等正常出现 | [runtime_nodes.txt](results/evidence/runtime_nodes.txt) |
| 状态监控 | `status_publisher` 正常发布 CPU、内存、网络与机器人状态；Qt 界面截图待补录 | [failure_server.log](results/evidence/failure_server.log) 中的 `self_define_node` 日志 |

> 干净构建验证范围：同一台 WSL 环境中、预装好上述依赖后，在无 `build/install/log` 的新目录重新构建并启动；未在全新操作系统或容器镜像中验证。

## 接口与模块

### 接口

- **Action `/patrol`**（`chapt4_interfaces/action/Patrol`）
  - Goal：`target_x, target_y, tolerance, timeout_sec`
  - Feedback：`current_x, current_y, remaining_distance, heading_error`（航向误差归一化到 `(-pi, pi]`）
  - Result：`SUCCESS=1 / INVALID_TARGET=0 / TIMEOUT=2 / CANCELED=3`、`final_distance`、`elapsed_time`、`detect_number`、`detect_use_time`、`message`
- **Service `/FaceDetector`**（`chapt4_interfaces/srv/FaceDetector`）：输入 `sensor_msgs/Image`，输出 `number`、`use_time`、`classes`、人脸框；空图像时回退到包内 `resource/5d.jpg`。
- **话题**：`/cmd_vel`、`/odom`、`/camera/image_raw`、`/robot_state`、`/sys_status`。

### 包说明

| 包名 | 作用 |
|---|---|
| `fishbot_description` | URDF/Xacro、Gazebo 世界、人脸展板模型、统一启动文件；安装 `launch urdf world models config` |
| `chapt4_interfaces` | 服务与 Action 接口（新增 `Patrol.action`；`FaceDetector.srv` 增加 `classes`） |
| `demo_cpp_service` | C++ Action 服务端（闭环控制、超时/取消、到点检测）与客户端（单点/批量） |
| `demo_python_service` | 视觉检测服务 `FaceDetector`（`face_recognition`） |
| `status_interfaces` | 系统状态消息 `SystemStatus`（含 `robot_state`） |
| `status_publisher` | 发布 CPU、内存、网络与机器人状态 |
| `status_display` | Qt5/C++ 状态显示窗口 |

## 演示素材

- 演示视频 `docs/media/demo_overview.mp4`（20–30 秒：Gazebo 小车移动、终端结果、Qt 状态变化）：待录制
- 状态监控截图 `docs/media/screenshot_monitor.png`：待录制
- 节点关系截图 `docs/media/screenshot_node_graph.png`：待录制
- 相机画面截图 `docs/media/screenshot_camera_face.png`（可选）：待录制
- 录制方法见 [docs/media/README.md](../docs/media/README.md)

## 已知限制

- 未引入 Nav2/SLAM/ros2_control；运动控制为“原地转向 + 直线前进”的比例闭环，无避障和路径规划。
- 视觉是 `face_recognition` 人脸检测演示，不是通用 YOLO 多类别检测；`classes` 固定输出 `"face"`。
- `justaworld.world` 精简为地面、光源和人脸展板，未使用原建筑墙体场景。
- WSL 无界面下相机帧率约 4 Hz，满足到点抓拍，不适合高速视觉任务。
- 批量客户端固定写入当前目录的 `results/batch_results.csv`，请在 `robot_ws` 下运行或使用 `scripts/run_batch.sh`。
- 客户端没有自动取消参数；“主动取消”按上文用 `ros2 action send_goal` + `Ctrl-C` 复现。

## 目录

- `src/`：7 个 ROS 2 包源码
- `scripts/run_batch.sh`：一键无界面批量测试
- `results/batch_results.csv`：最近一次 10 组批量结果
- `results/runs/`：每次脚本运行的日志与 CSV
- `results/evidence/`：失败场景、干净构建冒烟、节点列表等文本证据
- `../docs/media/`：架构图与录制说明（演示视频、截图待补录）
