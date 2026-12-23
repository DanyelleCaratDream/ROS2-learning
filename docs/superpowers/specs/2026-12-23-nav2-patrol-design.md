# Nav2 自主导航巡逻升级 — 设计文档

- 日期：2026-12-23
- 状态：待用户批准
- 仓库：`e:\practice_ros2`，交付载体 `robot_ws/`

## 1. 背景与目标

把已稳定的 `robot_ws/` 从“基于里程计的目标点控制 + 到点视觉检测”升级为“SLAM 建图 + AMCL 定位 + Nav2 导航 + 自定义 Action 任务编排 + 视觉检测”的地图导航巡逻系统，用于简历项目与面试演示。

保留：URDF/传感器模型、`chapt4_interfaces/action/Patrol.action`、`face_detect_node`、状态监控（`/sys_status`、`/robot_state`）、旧批量脚本口径与旧练习目录。

非目标（本阶段不做）：
- 不引入 ros2_control、EKF、动态障碍、视觉伺服、强化学习、通用 YOLO。
- 不写自研全局/局部规划器，使用 Nav2 Humble 官方栈。
- 不改现有 `Patrol.action` 字段（避免破坏旧客户端/批量脚本口径）。
- 不动 master 当前稳定版本；不修改旧 `justaworld.world`、旧 `robot_demo.launch.py`、旧 `scripts/run_batch.sh`、旧 `patrol_action_server` 的默认行为。
- 旧巡逻服务保留为里程计直控后端，不删除、不改逻辑；Nav2 调度层是新增的可执行文件，旧批量回归在分支上仍须 10/10。

## 2. 现状与缺口（已核实）

| 项 | 现状 | 缺口 |
|---|---|---|
| TF | `odom→base_footprint`（gazebo diff_drive）、`base_footprint→base_link`（robot_state_publisher） | 缺 `map→odom`（AMCL 提供） |
| 传感器 | 有相机插件；`laser.urdf.xacro` 只有 laser_link，无 Gazebo 插件 | 无 `/scan`；需 `libgazebo_ros_ray_sensor.so` |
| 场景 | `justaworld.world` 为空地 + face_board | 无墙体/通道，SLAM 地图无意义 |
| Nav2 | WSL 未安装 `nav2_bringup`、`slam_toolbox` | 需 apt 安装 |
| 巡逻服务 | C++ `patrol_action_server` 用 odom 闭环直接发 `/cmd_vel`，到点调用 `FaceDetector` | 保留为旧后端；新增 Nav2 任务调度可执行文件（同 `/patrol` 接口） |
| 客户端 | 硬编码目标点，串行发送多个单点 Patrol Goal | 新场景需要独立目标点套件与批量脚本 |

## 3. 方案选择

**选定方案：新建导航包 + 新世界 + 新 launch + 新增 Nav2 巡逻调度可执行文件；旧巡逻服务与旧场景完全不动。**
- 新包 `fishbot_navigation`：Nav2 参数、SLAM/导航 launch、保存的地图、障碍模型、建图/测试脚本，以及新的 C++ 节点 `patrol_nav2_server`（对外仍提供 `/patrol` Action，内部用 `rclcpp_action::Client<nav2_msgs::action::NavigateToPose>` 编排）。
- 新世界 `fishbot_description/world/nav2_room.world`（带外墙与可选内部隔断），旧世界不动。
- 雷达/碰撞传感器通过 xacro 参数 `enable_nav_sensors`（默认 `false`）隔离；旧 launch 不传参，模型与话题完全不变；新导航 launch 传 `true`。
- 新脚本 `scripts/run_batch_nav2.sh` 和 `--suite nav2` 目标套件；旧 `run_batch.sh`、旧默认目标、旧 `robot_demo.launch.py` 与旧 `patrol_action_server` 不变。

放弃的方案：
- 直接改 `justaworld.world` + 旧 launch：会同时影响稳定版基线与旧证据，回退成本高。
- 在旧 `patrol_action_server` 内加 `navigation_mode` 参数切换双后端：旧回归可过，但要长期维护两套控制逻辑并修改旧稳定代码；用户选择独立可执行文件隔离。
- Python 调度层（`nav2_simple_commander`）：会绕开 C++ 任务编排，丢失“C++ 任务调度 + Action 嵌套”这一展示点，且要改接口。

## 4. 详细设计

### 4.1 分支与目录
- 开独立分支 `nav2-patrol`，每个阶段一个 commit；master 保持可复现。
- 新增：
  - `robot_ws/src/fishbot_navigation/`（ament_cmake 包：`config/nav2_params.yaml`、`launch/mapping.launch.py`、`launch/nav2_patrol.launch.py`、`maps/nav2_room.{pgm,yaml}`、`models/nav2_obstacle/model.sdf`、`src/patrol_nav2_server.cpp`、`scripts/`、`README.md`）
  - `robot_ws/src/fishbot_description/world/nav2_room.world`
  - `robot_ws/scripts/run_batch_nav2.sh`、`robot_ws/scripts/run_obstacle_tests.sh`
  - `robot_ws/results/nav2/` 证据目录
- 修改：
  - `fishbot_description/urdf/fishbot/sensor/laser.urdf.xacro`、`gazebo.urdf.xacro`（加受 `enable_nav_sensors` 控制的雷达/碰撞插件；默认关闭）
  - `fishbot_description/urdf/fishbot/fishbot.urdf.xacro`（声明 xacro 参数并透传，默认 `false`）
  - `fishbot_description/launch/gazebo.launch.py`（可选 launch 参数 `enable_nav_sensors`，默认 `"false"`，仅透传给 xacro；旧 launch 不传参行为不变）
  - `fishbot_description/CMakeLists.txt`（安装新 world/model）
  - `robot_ws/README.md`（新增 Nav2 章节与实测表；旧内容保留）
- 不修改：`demo_cpp_service` 旧两个源码文件与 CMake/package 依赖；`patrol_action_client` 的新套件需求由新包/新脚本内提供，或仅以不影响旧默认行为的方式扩展（实施时若需改旧客户端，先说明）。

### 4.2 传感器与场景
- 插件隔离：`fishbot.urdf.xacro` 声明 `enable_nav_sensors`（默认 `false`），雷达与碰撞插件仅在 `true` 时展开；旧 `robot_demo.launch.py` 不传参，模型/话题与 master 一致。新导航 launch 传 `enable_nav_sensors:=true`。
- 雷达：在 `laser.urdf.xacro` 给 `laser_link` 加 `<gazebo reference="laser_link">` + `ray` sensor（非 gpu_ray，保证无头可用），10 Hz、360 样本、量程 0.12–12 m，`libgazebo_ros_ray_sensor.so` 发布 `/scan`，`frame_name=laser_link`，安装位置沿用现有 `laser_xacro`。
- 碰撞计数：在底盘加接触传感器（`libgazebo_ros_bumper.so` 或等效 contact 插件）发布接触话题；按 ≥1 s 去抖记 1 次碰撞。若插件在 Humble + 现有 URDF 上不可用，回退方案为用 Gazebo 接触反馈脚本计数，需在 Day1 验证并记录。
- 世界：`nav2_room.world` 含地面、四面围墙（留出足够回旋空间）、2–3 个内部隔断/静态障碍，以及 face_board（保持视觉检测场景可用）。房间尺寸与目标点由世界文件确定，机器人初始位姿固定并写入 launch。**布局约束**：每个巡逻目标点对 face_board 有清晰视线，保证到点的视觉检测有效。

### 4.3 建图（Day1）
- `mapping.launch.py`：启动新世界 + robot_state_publisher + diff_drive + `slam_toolbox`（`online_async_launch.py`，Humble）+ 雷达/相机；不启动旧巡检节点。
- 建图行驶：优先用 `teleop_twist_keyboard` 手动绕场；无头自动化用新增小脚本发布预设 `/cmd_vel` 路线（仅建图期直接发 `/cmd_vel`，不进入导航运行态）。
- 保存：`ros2 run nav2_map_server map_saver_cli -f <pkg>/maps/nav2_room`，产物 `nav2_room.pgm/.yaml` 提交入库；地图坐标系为 `map`。

### 4.4 定位与导航（Day1 最小链路）
- `nav2_patrol.launch.py`：启动新世界 + 机器人节点（`enable_nav_sensors:=true`）+ `nav2_bringup/bringup_launch.py`（`map:=<nav2_room.yaml>`、`params_file:=nav2_params.yaml`、`use_sim_time:=true`、`autostart:=true`）+ 视觉节点 + 状态节点 + `patrol_nav2_server`。
- `nav2_params.yaml` 以 Humble 官方 `nav2_params.yaml` 为基线，仅改必要项：
  - `amcl`：`set_initial_pose: true`，`initial_pose` 与世界固定初始位姿一致；`robot_base_frame: base_footprint`；`scan_topic: /scan`。
  - `bt_navigator`：`robot_base_frame: base_footprint`，`global_frame: map`；全局规划 `navfn`，局部控制 `DWB`（官方默认）。
  - `goal_checker`：固定位置容差 0.2 m 与 yaw 容差 0.3 rad 同时生效，配合 4.5 的朝向设计。
  - 代价地图：`voxel_layer`/`obstacle_layer` 订阅 `/scan`，`global_frame: map`/`odom`，`robot_radius` 按底盘尺寸设置；`inflation_layer` 参数适配小房间。
  - `controller_server`/`local_costmap` 的 `base_footprint` 与速度上限（差速 0.5–1.0 m/s、角速度 1.0 rad/s 量级）对齐底盘限制。
  - `behavior_server`：保留官方 recoveries（spin、backup、wait、clear costmap）。
- Day1 验收：`amcl`/`planner_server`/`controller_server`/`bt_navigator` 生命周期 active；RViz 或 CLI 发单个 `NavigateToPose` 到达目标，`map→odom→base_footprint→base_link` TF 连续。
- TF 链：`map→odom`（AMCL）、`odom→base_footprint`（diff_drive）、`base_footprint→base_link`（robot_state_publisher）——不改动现有两条。

### 4.5 Nav2 巡逻任务调度层（Day2，新可执行文件 `patrol_nav2_server`）
旧 `patrol_action_server` 保持不动（旧场景/旧回归使用）。新节点放在 `fishbot_navigation` 包内，Action 名仍为 `/patrol`、消息类型仍为 `chapt4_interfaces/action/Patrol`，输入输出字段不变，内部编排：

```
收到 Patrol Goal
  → 参数/范围校验（非法返回 INVALID_TARGET）
  → 组装 NavigateToPose Goal（frame_id=map；位置=目标 xy；
     朝向 yaw = atan2(face_board_y - target_y, face_board_x - target_x)，由参数 face_board_x/y 提供）
  → 取消 Patrol Goal 时 cancel 内部 NavigateToPose
  → 等待 Nav2 结果（SUCCEEDED / ABORTED / CANCELED）
       SUCCEEDED → 调 FaceDetector（沿用旧逻辑与 detect_number/detect_use_time）
       ABORTED/超时 → ABORTED/TIMEOUT 结果
       CANCELED → CANCELED 结果
  → 汇总 Patrol::Result（result、final_distance、elapsed_time、detect_*、message）
```

- 到点朝向：`NavigateToPose` 的 pose 带朝向 face_board 的 yaw；Nav2 goal checker 启用 yaw 容差（约 0.3 rad，实施时微调），使得到点时相机朝向人脸板。`Patrol.action` 不加字段。
- 成功口径：沿用旧逻辑——Nav2 `SUCCEEDED` 且检测流程结束即 `SUCCESS`；检测服务未上线/超时记 `detect_number=-1`，不改变 `SUCCESS` 判定。
- 到达判定以 Nav2 `SUCCEEDED` 为准；Nav2 goal checker 固定 `xy=0.2 m / yaw=0.3 rad`，服务端参数 `nav_xy_tolerance=0.2` 保持一致：请求容差 `<0.2 m` 明确返回 `INVALID_TARGET`，`>=0.2 m` 按 0.2 m 到点（满足请求）；`final_distance` 用 TF（`map` 下机器人位姿）计算。
- 反馈：`current_x/current_y/remaining_distance/heading_error` 从 TF（`map` 下机器人位姿）取，保持字段语义；`/robot_state` 日志状态更新为 `NAVIGATING`/`DETECTING`/`IDLE` 等。
- 新节点不发布 `/cmd_vel`；导航运行态下 `/cmd_vel` 唯一发布者为 Nav2 controller/velocity_smoother。
- 多点巡逻不改 Action 定义：客户端串行发送多个单点 Patrol Goal，每个 Goal 内部完成“导航 → 检测”；新批量客户端/目标套件（含 face_board 参数与导航套件配置）放在新包或新脚本中，旧客户端默认行为不变。

### 4.6 阻塞与代价地图验证（Day2）
新世界预留主通道；障碍物用 `models/nav2_obstacle/model.sdf`，通过 `ros2 run gazebo_ros spawn_entity.py -file ...` 动态生成，`ros2 service call /delete_entity gazebo_msgs/srv/DeleteEntity` 移除。两种场景：
1. **部分阻塞 / 重规划**：机器人按当前全局路径行驶时，在路径前方放障碍，确认 `local_costmap`/`global_costmap` 标记障碍、全局路径重规划绕行，最终到达目标。
2. **完全阻塞 / 恢复行为**：在必经通道放障碍并保持，确认机器人触发 Nav2 recovery（spin/backup/clear costmap 等），超时/ABORTED 后由调度层返回 TIMEOUT/ABORTED；移除障碍后重发目标可恢复完成。恢复成功率 = 移障/重试后完成次数 / 试验次数。
- 碰撞次数：接触传感器话题去抖计数，随测试脚本记录到结果 JSON/CSV。

### 4.7 指标与证据
沿用并新增（统一写入 `results/nav2/` CSV/JSON 与 README 实测表）：
- 批量完成率：`--suite nav2` 多点目标成功数 / 总数。
- 导航耗时：`elapsed_time`（导航+检测总耗时）与 `elapsed_time - detect_use_time`（纯导航耗时）分开报告。
- 碰撞次数：接触传感器去抖计数。
- 阻塞恢复成功率：两种障碍场景的成功/总数。
- 证据：`scripts/run_batch_nav2.sh` 输出日志、CSV；障碍测试脚本输出日志/CSV；Day1 单目标 `NavigateToPose` 成功日志；TF 树与 `/scan` 话题证据；地图文件。
- 演示媒体沿用 `docs/media/` 规划，后续补录录屏（本阶段可先不录）。

## 5. 分阶段实施

- **Day 1 — 最小链路**：apt 安装 Nav2/slam_toolbox；加受 `enable_nav_sensors` 控制的雷达（+碰撞传感器验证）；建新世界；建图保存；AMCL + 官方 Nav2 参数跑通单目标；验证 TF/生命周期/`/scan`；不使用自研规划器，不改旧 Patrol 服务，不接新调度层。
- **Day 2 — 接回业务**：新增 C++ `patrol_nav2_server` 接入 `NavigateToPose`；多点目标套件与 `run_batch_nav2.sh`；障碍重规划/恢复测试脚本与指标；README 与证据入库；旧基线回归（旧 launch/旧 `run_batch.sh`/旧服务在分支上仍得 10/10）。

## 6. 风险与待确认

- apt 安装需要 WSL 联网；若源不可用，需先解决网络/镜像（阻塞 Day1 安装）。
- Humble 中 `ray` sensor 的 CPU 负载与无头 Gazebo 稳定性需实测；必要时降低雷达频率/样本数。
- 小房间内 AMCL 初始位姿与 DWB 参数可能需要调参；官方默认参数下若频繁恢复，记录调参依据，不换规划器。
- 接触传感器插件在现有 URDF 上的可用性需 Day1 验证；不可用则采用回退计数方案。
- 导航场景尺寸/目标点需在写世界文件时确定，并同步 `nav2_params.yaml`、launch、批量套件常量（避免三处不一致）。

## 7. 验收标准

1. `nav2-patrol` 分支上 `colcon build` 通过，旧 `run_batch.sh` + 旧 launch（未启用 `enable_nav_sensors`）仍按原口径得到 10/10。
2. 新世界可用 slam_toolbox 生成并保存地图；AMCL + Nav2 单目标 `NavigateToPose` 成功，TF 链 `map→odom→base_footprint→base_link` 完整。
3. `/patrol` 接口不变，新 `patrol_nav2_server` 批量 `--suite nav2` 全部成功，到点朝向满足 yaw 容差且视觉检测可执行；`patrol_nav2_server` 不发布 `/cmd_vel`。
4. 障碍场景：重规划成功与恢复行为至少各完成 1 次可复现实验，输出混淆点/数据与证据日志。
5. README 新增 Nav2 章节、实测表与复现命令，证据文件入库。
