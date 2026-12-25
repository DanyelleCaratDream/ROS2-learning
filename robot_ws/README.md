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
  ros-humble-navigation2 \
  ros-humble-nav2-bringup \
  ros-humble-slam-toolbox \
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

工作区包含 8 个包：`fishbot_description`、`chapt4_interfaces`、`demo_cpp_service`、`demo_python_service`、`status_interfaces`、`status_publisher`、`status_display`、`fishbot_navigation`（Nav2 升级，已并入 `master`，`nav2-patrol` 已同步）。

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

## Nav2 自主导航与地图巡逻（2026-12-23 新增，已并入 `master`，`nav2-patrol` 已同步）

在保留原 odom 直控版本不动的前提下，新增基于 **slam_toolbox + AMCL + Nav2 + 自定义 Patrol Action 调度**的地图导航链路。旧 `robot_demo.launch.py`、旧 `patrol_action_server`、旧 `run_batch.sh` 继续可用且回归 10/10。

### 架构与约定

- 新世界 `fishbot_description/world/nav2_room.world`：带外墙的房间 + x=1.6 隔断 + 0.8 m 门洞 + face_board `(1.25, 0)`；机器人出生/AMCL 初始位姿 `(0, 0, yaw=0)`。
- 传感器按 xacro 参数 `enable_nav_sensors` 隔离，默认 `false`；旧 launch 不传参，模型/话题与之前一致（无 `/scan`、`/bumper_states`）。新导航 launch 传 `true`，加载 `/scan`（`laser_link`，10 Hz）与接触传感器 `/bumper_states`。
- TF：AMCL `map→odom`、diff_drive `odom→base_footprint`、robot_state_publisher `base_footprint→base_link`。
- `fishbot_navigation/patrol_nav2_server`：对外仍是 `/patrol`（Action 字段不变）；内部调用 Nav2 `/navigate_to_pose`，到点朝向 face_board（yaw 容差 0.3 rad），再调用 `/FaceDetector`；不发布 `/cmd_vel`。`demo_cpp_service` 旧服务保留为 odom 后端。
- 任务并发与视觉新鲜度：调度节点用固定单工作线程串行执行目标，`handle_goal` 用原子交换占用；取消/超时后等待 Nav2 旧目标进入终态再释放占用。到达后只接受 ≤1 s 内收到的新相机帧，否则 `detect_number=-1`；不向视觉服务发送空图像，视觉服务端也拒绝空图像、不再回退内置测试图。
- 容差语义：Nav2 goal checker 固定 `xy=0.2 m / yaw=0.3 rad`；`goal.tolerance` 为空/0 时用默认 `goal_tolerance=0.2`，请求容差 <0.2 m 返回 `INVALID_TARGET`（不做虚假成功），≥0.2 m 时按 0.2 m 到点（满足请求）。
- 导航栈使用 Nav2 Humble 官方 `nav2_bringup` 与官方 `nav2_params.yaml` 基线（AMCL / NavFn / DWB / behavior_server），仅调整小房间适配项（`robot_radius 0.16`、`inflation_radius 0.25`、速度上限 0.4 m/s、goal checker 0.2m/0.3rad）。

### 复现

```bash
cd robot_ws
source /opt/ros/humble/setup.bash && colcon build --symlink-install && source install/setup.bash

# GUI 演示（Gazebo + Nav2 + 视觉 + 状态监控 + 巡逻调度）
ros2 launch fishbot_navigation nav2_patrol.launch.py
# 另开终端打开 RViz（地图 / AMCL 粒子 / 代价地图 / 全局路径）
rviz2 -d $(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/rviz/nav2_default_view.rviz
# 另开终端下发单点（与旧接口一致）
ros2 action send_goal /patrol chapt4_interfaces/action/Patrol "{target_x: 0.3, target_y: 0.3, tolerance: 0.2, timeout_sec: 30.0}" --feedback

# 无界面 10 点批量（lifecycle active 后逐项检查话题/TF/服务/Action，保存日志/CSV/summary）
bash scripts/run_batch_nav2.sh
# 障碍重规划 + 阻塞恢复实验（场景 A 1 次 + 场景 B 3 次）
bash scripts/run_obstacle_tests.sh
# 旧版本回归
bash scripts/run_batch.sh
```

脚本用 `setsid` 启动独立进程组，退出时只清理该进程组，不会 `pkill` 同机其他 ROS/Gazebo 进程；客户端启动前由 `wait_nav2_ready.py` 检查 `/scan`、`/odom`、`/map`、`/bumper_states`、`/camera/image_raw`、TF `map→odom→base_footprint`、`/FaceDetector`、`/navigate_to_pose`、`/patrol`。

建图/参数/节点接口详见 [fishbot_navigation/README.md](src/fishbot_navigation/README.md)；证据索引见 [results/nav2/README.md](results/nav2/README.md)。

### Nav2 实测结果（2026-12-23，2026-12-25 用当前代码重跑）

| 验收项 | 实测结果 | 证据 |
|---|---|---|
| 建图 | slam_toolbox 生成并保存地图：101×81 @0.05 m，origin `[-1.51, -2, 0]`，外墙/隔断/门洞/face_board 完整 | [nav2_room.yaml](src/fishbot_navigation/maps/nav2_room.yaml)、[day1_mapping.log](results/nav2/day1_mapping.log) |
| 最小导航链路 | `amcl/planner_server/controller_server/bt_navigator` 全 active；`map→base_footprint` TF 连续；单目标 `NavigateToPose` SUCCEEDED（4.1 s） | [day1_nav2.log](results/nav2/day1_nav2.log) |
| 批量完成率 | 10/10 SUCCESS；平均任务耗时（扣除视觉推理）9.12 s（5.93–12.10 s），平均最终误差 0.180 m（最大 0.194 m）；碰撞次数 0（接触传感器已实测可触发） | [batch_results.csv](results/nav2/runs/20261225_163755/batch_results.csv)、[summary.txt](results/nav2/runs/20261225_163755/summary.txt) |
| 异常分支 | 非法目标 `INVALID_TARGET`(0)；取消 `CANCELED`(3) 且内部 NavigateToPose 取消（含等待 Nav2 阶段）；无 Nav2 时 4 s 内 `TIMEOUT`(2)；视觉服务缺失仍 SUCCESS 且 `detect_number=-1`；请求容差 <0.2 m 明确拒绝 | [day2_error_branches.txt](results/nav2/day2_error_branches.txt)、[fix_cancel_while_waiting.log](results/nav2/fix_cancel_while_waiting.log)、[fix_tolerance.log](results/nav2/fix_tolerance.log) |
| 障碍部分阻塞（A） | 代价地图标记障碍；代价地图更新后出现与障碍前路径指纹不同的新路径（11 条不同路径，新路径到障碍最小距离 0.463 m，相对标记延迟 0.262 s）；SUCCESS，15.03 s | [obstacle_tests/20261225_163006/results.csv](results/nav2/obstacle_tests/20261225_163006/results.csv)、[runner.log](results/nav2/obstacle_tests/20261225_163006/runner.log) |
| 障碍完全堵塞（B） | 首次完全阻塞任务 0/3 完成（3/3 TIMEOUT，符合预期）；恢复行为触发 3/3（NavigateRecovery/Spin/Wait/ClearingActions）；移障后重新发同一目标 3/3 SUCCESS；总碰撞 0 | [obstacle_tests/README.md](results/nav2/obstacle_tests/README.md)、[results.csv](results/nav2/obstacle_tests/20261225_163006/results.csv) |
| 旧版本回归 | 旧 launch 不加载导航传感器；旧 `run_batch.sh` 10/10 成功（平均耗时 5.63 s） | [old_regression_batch_results.csv](results/nav2/old_regression_batch_results.csv)、[day1_old_demo_check.log](results/nav2/day1_old_demo_check.log) |

> 指标口径：碰撞次数由 `/bumper_states` 接触消息按 1 s 去抖计数（`enable_nav_sensors=true` 时为底盘+相机接触传感器；已通过顶撞展板测试断言 states 非空，见 [fix_collision_sensor.log](results/nav2/fix_collision_sensor.log)）；任务耗时（扣除视觉推理）= `elapsed_time - detect_use_time`，只扣除视觉模型推理时间，仍包含到达后等待新相机帧与视觉服务通信时间，不等同于 Nav2 纯导航阶段耗时。场景 A 重规划判定 = 障碍进入代价地图后收到与障碍出现前路径指纹不同的新路径，并记录新路径到障碍最小距离与相对标记延迟；场景 B 区分“首次完全阻塞完成 0/3（TIMEOUT）”“恢复行为触发 3/3”“移障后重试成功 3/3”，不再使用含糊的“阻塞恢复成功率”。视觉检测在本轮批量中目标较远时 `detect_number` 多为 0（靠近展板的目标出现 1），成功判定沿用旧口径不依赖检测数量。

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
| 干净工作区构建 | 2026-12-25 重跑（仅复制 `src/`、`scripts/` 到空目录，无 `build/install/log`）：8 个包全部构建通过（含 `fishbot_navigation`，约 1 分 22 秒）；安装目录包含 `launch urdf world models config`、`resource/5d.jpg` 以及 `wait_nav2_ready.py` | [clean_build.log](results/evidence/clean_build.log) |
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
- **Service `/FaceDetector`**（`chapt4_interfaces/srv/FaceDetector`）：输入 `sensor_msgs/Image`，输出 `number`、`use_time`、`classes`、人脸框；空图像请求直接拒绝并返回 `number=-1`，不再回退到包内 `resource/5d.jpg`。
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
| `fishbot_navigation` | Nav2 升级：建图/导航 launch、地图、Nav2 参数、C++ `patrol_nav2_server`、批量与障碍实验脚本 |

## 演示素材

- 演示视频 `docs/media/demo_overview.mp4`（20–30 秒：Gazebo 小车移动、终端结果、Qt 状态变化）：待录制
- 状态监控截图 `docs/media/screenshot_monitor.png`：待录制
- 节点关系截图 `docs/media/screenshot_node_graph.png`：待录制
- 相机画面截图 `docs/media/screenshot_camera_face.png`（可选）：待录制
- 录制方法见 [docs/media/README.md](../docs/media/README.md)

## 已知限制

- Nav2 版本为独立分支链路：旧 odom 直控服务仍保留且仍是旧 `robot_demo.launch.py` 的默认后端；未引入 ros2_control、EKF、动态障碍（障碍测试为静态方块动态生成/删除）、视觉伺服与通用 YOLO。
- 旧 odom 直控链路本身无避障和路径规划；避障、重规划与恢复行为仅在 Nav2 链路提供。
- 视觉是 `face_recognition` 人脸检测演示，不是通用 YOLO 多类别检测；`classes` 固定输出 `"face"`。
- `justaworld.world` 精简为地面、光源和人脸展板，未使用原建筑墙体场景。
- WSL 无界面下相机帧率约 4 Hz，满足到点抓拍，不适合高速视觉任务。
- 批量客户端固定写入当前目录的 `results/batch_results.csv`，请在 `robot_ws` 下运行或使用 `scripts/run_batch.sh`。
- 客户端没有自动取消参数；“主动取消”按上文用 `ros2 action send_goal` + `Ctrl-C` 复现。

## 目录

- `src/`：8 个 ROS 2 包源码（旧 7 个 + `fishbot_navigation`）
- `scripts/run_batch.sh`：旧 odom 版本一键无界面批量测试
- `scripts/run_batch_nav2.sh`：Nav2 版本一键无界面 10 点批量测试
- `scripts/run_obstacle_tests.sh`：Nav2 障碍重规划与阻塞恢复实验
- `results/batch_results.csv`：旧版最近一次 10 组批量结果
- `results/runs/`：旧版每次脚本运行的日志与 CSV
- `results/nav2/`：Nav2 地图导航、障碍实验、旧回归证据与索引（见 `results/nav2/README.md`）
- `results/evidence/`：失败场景、干净构建冒烟、节点列表等文本证据
- `../docs/media/`：架构图与录制说明（演示视频、截图待补录）
