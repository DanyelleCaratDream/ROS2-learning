# ROS 2 移动机器人巡逻与视觉检测

基于 **ROS 2 Humble + Gazebo Classic 11** 的差速移动机器人项目：自定义 `Patrol` Action 实现目标点闭环移动、超时与取消处理；到达目标后抓取相机图像并调用人脸检测服务；运行状态通过 Qt 界面实时显示。默认 `master` 已包含 **slam_toolbox 建图 + AMCL 定位 + Nav2 全局/局部规划 + 自定义 Action 任务编排**地图导航巡逻链路（`nav2-patrol` 分支已同步到最新，保留原分支名）。

`ROS 2 Humble` · `Gazebo 11` · `C++ / Python` · `WSL2 Ubuntu 22.04`

> 演示视频与 Qt/节点截图正在补录，录制说明见 [docs/media/README.md](docs/media/README.md)；当前可先查看下方架构图与实测证据。

## 项目亮点

- **自定义 Action 闭环控制**：`/patrol` 提供 Goal / Feedback / Result；服务端用 `/odom` 反馈完成“原地转向 + 直线前进”的比例控制，支持容差、减速、停车，以及 `INVALID_TARGET`、`TIMEOUT`、`CANCELED` 三类异常分支。
- **到点触发视觉检测**：到达目标后取 `/camera/image_raw` 图像，调用 `/FaceDetector`（`face_recognition`），返回检测数量、类别与耗时；Nav2 链路在到达后等待 ≤1 s 的新帧，无新鲜图像时返回 `detect_number=-1`，视觉服务端拒绝空图像、不回退测试图。
- **可观测**：`status_publisher` 发布 CPU、内存、网络与机器人状态到 `/sys_status`，Qt/C++ 界面实时显示。
- **可复现**：`scripts/run_batch.sh` 一条命令完成无界面启动、10 组批量任务、日志与 CSV 保存；干净工作区重新构建验证通过。
- **实测证据齐全**：批量 10/10 成功，三类失败场景均有终端记录，节点/话题列表与干净构建日志可查（演示视频与 Qt/节点截图待补录）。
- **Nav2 地图导航升级（`master` 默认交付，`nav2-patrol` 已同步）**：新世界 + 可开关雷达/碰撞传感器；`patrol_nav2_server` 把 `/patrol` 变成任务调度层（内部 `NavigateToPose` → 到点调 `FaceDetector`，不直接发 `/cmd_vel`）；Nav2 批量 10/10；场景 A 障碍进入代价地图后出现指纹不同的新路径（最小距离 0.463 m）；场景 B 首次完全阻塞 0/3 完成（TIMEOUT，符合预期）、恢复行为触发 3/3、移障后重新发目标 3/3；旧版回归仍 10/10。

## 系统架构

![系统结构](docs/media/architecture.png)

## 实测结果（2026-12-21）

| 验收项 | 结果 | 证据 |
|---|---|---|
| 干净工作区构建 | 2026-12-25 重跑：8/8 包构建通过（含 `fishbot_navigation`，约 1 分 22 秒），安装内容含 `launch urdf world models config` | [clean_build.log](robot_ws/results/evidence/clean_build.log) |
| 干净构建单点冒烟 | `SUCCESS`，误差 0.190 m，耗时 2.73 s，检测 1 张人脸 | [clean_clone_smoke.txt](robot_ws/results/evidence/clean_clone_smoke.txt) |
| 批量 10 组目标 | 10/10 成功；平均误差 0.1930 m，最大 0.1990 m；平均耗时 5.32 s | [batch_results.csv](robot_ws/results/batch_results.csv) · [运行日志](robot_ws/results/runs/20261221_205903/batch_client.log) |
| 异常分支 | `INVALID_TARGET`、`TIMEOUT`（2.00 s）、`CANCELED`（result=3）均符合预期 | [failure_cases.txt](robot_ws/results/evidence/failure_cases.txt) |
| 状态与节点 | `/patrol`、`/FaceDetector`、`/odom`、`/camera/image_raw`、`/sys_status` 等正常；状态发布日志正常，Qt 界面截图待补录 | [runtime_nodes.txt](robot_ws/results/evidence/runtime_nodes.txt) · [failure_server.log](robot_ws/results/evidence/failure_server.log) |

## Nav2 自主导航实测（2026-12-23，2026-12-25 用当前代码重跑）

| 验收项 | 结果 | 证据 |
|---|---|---|
| SLAM 建图 | slam_toolbox 保存地图 101×81 @0.05 m，外墙/隔断/门洞/face_board 完整 | [nav2_room.yaml](robot_ws/src/fishbot_navigation/maps/nav2_room.yaml) · [建图日志](robot_ws/results/nav2/day1_mapping.log) |
| Nav2 最小链路 | AMCL/planner/controller/bt_navigator active，`map→base_footprint` TF 连续，单目标 SUCCEEDED | [day1_nav2.log](robot_ws/results/nav2/day1_nav2.log) |
| 批量完成率 | 10/10 成功；平均任务耗时（扣除视觉推理）9.12 s（5.93–12.10 s）；平均最终误差 0.180 m（最大 0.194 m）；碰撞 0（接触传感器已实测可触发） | [batch_results.csv](robot_ws/results/nav2/runs/20261225_163755/batch_results.csv) |
| 障碍重规划 / 恢复 | 场景 A：代价地图标记障碍后出现指纹不同的新路径（11 条，最小距离 0.463 m，延迟 0.262 s），SUCCESS；场景 B：首次完全阻塞 0/3 完成（TIMEOUT，符合预期）、恢复行为触发 3/3、移障后重发目标成功 3/3 | [results/nav2/README.md](robot_ws/results/nav2/README.md) · [障碍实验说明](robot_ws/results/nav2/obstacle_tests/README.md) |
| 旧版回归 | 旧 launch/旧 `run_batch.sh` 仍 10/10，旧场景不加载导航传感器 | [old_regression_batch_results.csv](robot_ws/results/nav2/old_regression_batch_results.csv) |

详细架构、节点接口与复现命令见 [robot_ws/README.md](robot_ws/README.md) 的 Nav2 章节和 [fishbot_navigation/README.md](robot_ws/src/fishbot_navigation/README.md)。

## 快速开始

完整环境、依赖和故障排查见 **[robot_ws/README.md](robot_ws/README.md)**（10 分钟内可完成构建和首次运行）：

```bash
git clone https://gitee.com/DanyelleCaratDream/ros2-learning-library.git
cd ros2-learning-library/robot_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash

# 启动 Gazebo + 小车 + 视觉服务 + Action 服务端 + Qt 监控
ros2 launch fishbot_description robot_demo.launch.py

# 另开终端，下发单点目标 (1.5, 0)
ros2 run demo_cpp_service patrol_action_client 1.5 0.0 0.2 30

# 或一键跑完 10 组批量任务并保存日志与 CSV
bash scripts/run_batch.sh

# Nav2 地图导航版本（需先安装 navigation2/nav2-bringup/slam-toolbox）
ros2 launch fishbot_navigation nav2_patrol.launch.py
# 另开终端打开 RViz（地图 / AMCL 粒子 / 代价地图 / 全局路径）
rviz2 -d $(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/rviz/nav2_default_view.rviz
# 一键脚本只清理本次 setsid 进程组，并在客户端启动前逐项检查话题/TF/服务/Action
bash scripts/run_batch_nav2.sh
bash scripts/run_obstacle_tests.sh
```

> GitHub 镜像：<https://github.com/DanyelleCaratDream/ROS2-learning>（目录名为 `ROS2-learning`，命令相同）。

## 演示与证据

| 内容 | 位置 |
|---|---|
| 架构图 | [docs/media/architecture.png](docs/media/architecture.png) |
| 演示视频与截图 | 待补录（命名与录制步骤见 [docs/media/README.md](docs/media/README.md)） |
| 批量 CSV / 日志 | [robot_ws/results/batch_results.csv](robot_ws/results/batch_results.csv) · [runs/](robot_ws/results/runs/) |
| 失败场景与冒烟记录 | [robot_ws/results/evidence/](robot_ws/results/evidence/) |
| Nav2 导航与障碍实验证据 | [robot_ws/results/nav2/](robot_ws/results/nav2/) |
| 录制说明 | [docs/media/README.md](docs/media/README.md) |

## 仓库结构

| 路径 | 说明 |
|---|---|
| **`robot_ws/`** | **当前交付的 ROS 2 工作区**（8 个包、启动文件、一键脚本、测试结果） |
| **`docs/media/`** | 架构图与录制说明（演示视频、截图待补录） |
| `day1/` – `day6/`、`test1/`、`test2/`、`child_missing_ws/`、`模板/` | ROS 2 学习过程记录与旧练习，保留原样，不参与 `robot_ws` 构建 |

> 看项目只需关注 `robot_ws/` 和 `docs/media/`；其余目录是学习阶段的原始记录。
