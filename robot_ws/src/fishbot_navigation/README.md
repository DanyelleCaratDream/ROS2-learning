# fishbot_navigation

Nav2 自主导航巡逻包：承接 `fishbot_description` 的新世界与可开关传感器，提供建图、地图、Nav2 参数、C++ 巡逻调度节点和验证脚本。旧 `robot_demo.launch.py` / 旧 `patrol_action_server` 不依赖本包。

## 安装依赖

```bash
sudo apt install -y ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-slam-toolbox
```

## 目录

| 路径 | 作用 |
|---|---|
| `launch/mapping.launch.py` | 启动 `nav2_room.world` + `enable_nav_sensors=true` + slam_toolbox（online async） |
| `launch/nav2_sim.launch.py` | 启动新世界 + `nav2_bringup`（AMCL/Nav2 官方栈），Day1 单目标最小链路 |
| `launch/nav2_patrol.launch.py` | 在 `nav2_sim` 基础上加 `face_detect_node`、`patrol_nav2_server`、状态发布/显示 |
| `config/nav2_params.yaml` | 以 Humble 官方 `nav2_params.yaml` 为基线，改 AMCL 初始位姿 (0,0,0)、`base_footprint`、`robot_radius=0.16`、`inflation_radius=0.25`、goal checker `xy=0.2/yaw=0.3` |
| `config/slam_toolbox_mapping.yaml` | slam_toolbox 建图参数（`use_sim_time: true`、`/scan`） |
| `maps/nav2_room.pgm/.yaml` | 建图保存结果（101×81，分辨率 0.05 m，origin `[-1.51, -2, 0]`） |
| `models/nav2_obstacle/model.sdf` | 0.5×0.5×0.4 m 动态障碍方块 |
| `src/patrol_nav2_server.cpp` | C++ 任务调度节点：对外 `/patrol`，内部 `NavigateToPose` → 到点朝 face_board → `FaceDetector` |
| `scripts/mapping_drive.py` | 无头建图 `/odom` 闭环航点行驶脚本（仅建图用） |
| `scripts/batch_patrol_nav2.py` | 10 点批量客户端（输出 CSV / summary，订阅 `/bumper_states` 去抖计数碰撞） |
| `scripts/obstacle_test_runner.py` | 场景 A 重规划（路径指纹比对）+ 场景 B 阻塞恢复实验编排 |
| `scripts/wait_nav2_ready.py` | 客户端启动前逐项检查话题、TF、服务与 Action 就绪（含相机新帧） |

## 节点接口

- `patrol_nav2_server`：提供 `/patrol`（`chapt4_interfaces/action/Patrol`，字段不变），发布 `/robot_state`；不发布 `/cmd_vel`。
- 内部调用 `/navigate_to_pose`（`nav2_msgs/action/NavigateToPose`）；目标朝向 `yaw=atan2(face_board_y-y, face_board_x-x)`，默认 face_board `(1.25, 0.0)`，通过 launch 参数 `face_board_x/y` 可改。
- 参数：`goal_tolerance=0.2`、`nav_xy_tolerance=0.2`、`timeout=30.0`、`world_limit=5.0`、`face_board_x=1.25`、`face_board_y=0.0`、`nav_ready_timeout=10.0`、`image_fresh_timeout=1.0`。
- 容差语义：Nav2 goal checker 固定 `xy=0.2 m / yaw=0.3 rad`（与 `nav2_params.yaml` 的 `general_goal_checker` 一致）；`goal.tolerance` 为 0/缺省时用 `goal_tolerance=0.2`；请求容差 `< nav_xy_tolerance`（0.2 m）返回 `INVALID_TARGET` 并提示不支持；请求容差 `>= 0.2 m` 按 0.2 m 到点（满足请求）。
- 结果映射：非法目标 → `INVALID_TARGET`/ABORTED；取消 → `CANCELED`；Nav2 超时或 ABORTED（含阻塞恢复耗尽）→ `TIMEOUT`/ABORTED；Nav2 SUCCEEDED → 调视觉服务，沿用旧成功口径（检测服务异常记 `detect_number=-1`，仍 SUCCESS）。
- 视觉新鲜度：到达后最多等待 `image_fresh_timeout`（默认 1.0 s）内收到的新相机帧；无新帧或超时跳过检测并返回 `detect_number=-1`、`message="成功到达目标点，但未获取到新鲜相机图像"`，不发送空图像。`FaceDetector` 服务端对空图像请求返回 `number=-1`，不再回退内置测试图。
- 并发边界：`handle_goal` 用原子交换占用，一个目标由固定单工作线程串行执行；取消/超时后先取消内部 `NavigateToPose` 并等待其进入终态，再释放占用，避免新旧目标重叠。参数 `image_fresh_timeout` 见上。

## 仿真布局

- 房间外墙 x∈[-1.5, 3.52]、y∈[-2.0, 2.02]，高 0.5 m，厚 0.1 m；隔断在 x=1.6，门洞 y∈[0.4, 1.2]（宽 0.8 m）。
- 机器人出生点/AMCL 初始位姿：`(0, 0, yaw=0)`（沿用 `gazebo.launch.py` 默认 spawn）。
- 人脸板在 `(1.25, 0, 0.18)`；巡逻区在隔断左侧，所有巡逻点对展板有视线；隔断右侧用于穿门洞与障碍实验。

## 复现命令

```bash
cd /mnt/e/practice_ros2/robot_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash

# 建图（无界面行驶 + 保存地图）
ros2 launch fishbot_navigation mapping.launch.py gui:=false
# 等 /scan /map 就绪后另开终端：
ros2 run fishbot_navigation mapping_drive.py
ros2 run nav2_map_server map_saver_cli -f src/fishbot_navigation/maps/nav2_room

# Nav2 巡逻（GUI 演示）
ros2 launch fishbot_navigation nav2_patrol.launch.py
# 无界面批量 10 点
bash scripts/run_batch_nav2.sh
# 障碍重规划 + 阻塞恢复（3 次阻塞重试）
bash scripts/run_obstacle_tests.sh
```

脚本会等待日志出现 `lifecycle_manager_navigation: Managed nodes are active`，再用 `wait_nav2_ready.py` 逐项确认 `/scan`、`/odom`、`/map`、`/bumper_states`、`/camera/image_raw`、TF `map→odom→base_footprint`、`/FaceDetector`、`/navigate_to_pose`、`/patrol` 就绪后才启动客户端/实验编排；退出时只清理本次 `setsid` 启动的进程组，不终止同机其他 ROS/Gazebo 进程。
