# Nav2 实测证据索引（2026-12-23，分支 nav2-patrol）

| 内容 | 结果 | 证据文件 |
|---|---|---|
| 建图 | slam_toolbox 生成 101×81 @0.05m 地图，origin `[-1.51,-2,0]`，外墙/隔断/门洞/face_board 均在图中 | [maps/nav2_room.yaml](../../src/fishbot_navigation/maps/nav2_room.yaml)、`day1_mapping.log` |
| Day1 单目标 Nav2 | lifecycle `amcl/planner_server/controller_server/bt_navigator` 全 active；`map→base_footprint` TF 连续；`/navigate_to_pose` 单目标 SUCCEEDED（导航 4.1s） | `day1_nav2.log` |
| 巡逻批量（新调度节点） | 10/10 SUCCESS；平均总耗时 9.54s，平均纯导航耗时 9.35s（5.28–11.61s），平均最终误差 0.175m（最大 0.197m）；碰撞 0（接触传感器已通过顶撞测试验证有效） | [runs/first/batch_results.csv](runs/first/batch_results.csv)、`runs/first/summary.txt`、`runs/first/launch.log`、`runs/first/batch_client.log` |
| 异常分支 | `INVALID_TARGET`(0)、`CANCELED`(3)、等待 Nav2 阶段取消也返回 `CANCELED`、无 Nav2 时 4s 内 `TIMEOUT`(2)、视觉服务缺失仍 SUCCESS 且 `detect_number=-1`、请求容差 0.05m 明确返回 `INVALID_TARGET` | [day2_error_branches.txt](day2_error_branches.txt)、`day2_patrol_errors.log`、[fix_cancel_while_waiting.log](fix_cancel_while_waiting.log)、[fix_tolerance.log](fix_tolerance.log) |
| 障碍场景 A（部分阻塞） | 代价地图标记障碍；全局路径重规划，重规划后路径到障碍最小距离 0.44–0.55m；SUCCESS，耗时 13.77s | [obstacle_tests/final/results.csv](obstacle_tests/final/results.csv)、`obstacle_tests/final/runner.log` |
| 障碍场景 B（完全堵塞门洞） | 首次 3/3 触发恢复行为（NavigateRecovery/Spin/Wait/ClearingActions）并返回 TIMEOUT(2)；移障重试 3/3 SUCCESS；总碰撞 0 | [obstacle_tests/README.md](obstacle_tests/README.md) |
| 旧版本回归（分支上） | 旧 `robot_demo.launch.py`（不传 `enable_nav_sensors`）无 `/scan`/`/bumper_states`；旧 `run_batch.sh` 10/10 成功（平均 5.63s） | `day1_old_demo_check.log`、`old_regression_batch_results.csv` |
| 碰撞传感器 | `enable_nav_sensors=true` 顶撞 face_board：`/bumper_states` 共 425 条消息、30 条 states 非空（修复固定关节合并后碰撞名） | [fix_collision_sensor.log](fix_collision_sensor.log) |
| 地图与代码提交 | 地图 `nav2_room.pgm/.yaml` 在 `src/fishbot_navigation/maps/` | — |

> 说明：`runs/first/` 为批量最终运行；障碍实验只保留最终通过的一轮 `obstacle_tests/final/`。Nav2 启动偶尔受 WSL 文件系统/CPU 影响较慢，脚本就绪判断改为检查 launch 日志中的 lifecycle active 行。
