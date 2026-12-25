# Nav2 实测证据索引（2026-12-23，2026-12-25 用当前代码重跑）

| 内容 | 结果 | 证据文件 |
|---|---|---|
| 建图 | slam_toolbox 生成 101×81 @0.05m 地图，origin `[-1.51,-2,0]`，外墙/隔断/门洞/face_board 均在图中 | [maps/nav2_room.yaml](../../src/fishbot_navigation/maps/nav2_room.yaml)、`day1_mapping.log` |
| Day1 单目标 Nav2 | lifecycle `amcl/planner_server/controller_server/bt_navigator` 全 active；`map→base_footprint` TF 连续；`/navigate_to_pose` 单目标 SUCCEEDED（导航 4.1s） | `day1_nav2.log` |
| 巡逻批量（新调度节点） | 10/10 SUCCESS；平均总耗时 9.38s，平均任务耗时（扣除视觉推理）9.12s（5.93–12.10s），平均最终误差 0.180m（最大 0.194m）；碰撞 0（接触传感器已通过顶撞测试验证有效） | [runs/20261225_163755/batch_results.csv](runs/20261225_163755/batch_results.csv)、`runs/20261225_163755/summary.txt`、`runs/20261225_163755/launch.log`、`runs/20261225_163755/batch_client.log` |
| 异常分支 | `INVALID_TARGET`(0)、`CANCELED`(3)、等待 Nav2 阶段取消也返回 `CANCELED`、无 Nav2 时 4s 内 `TIMEOUT`(2)、视觉服务缺失仍 SUCCESS 且 `detect_number=-1`、请求容差 0.05m 明确返回 `INVALID_TARGET` | [day2_error_branches.txt](day2_error_branches.txt)、`day2_patrol_errors.log`、[fix_cancel_while_waiting.log](fix_cancel_while_waiting.log)、[fix_tolerance.log](fix_tolerance.log) |
| 障碍场景 A（部分阻塞） | 代价地图标记障碍；代价地图更新后出现与障碍前路径指纹不同的新路径（11 条不同路径，新路径到障碍最小距离 0.463m，相对标记延迟 0.262s）；SUCCESS，耗时 15.03s | [obstacle_tests/20261225_163006/results.csv](obstacle_tests/20261225_163006/results.csv)、`obstacle_tests/20261225_163006/runner.log` |
| 障碍场景 B（完全堵塞门洞） | 首次完全阻塞任务 0/3 完成（3/3 TIMEOUT(2)，符合预期）；恢复行为触发 3/3（NavigateRecovery/Spin/Wait/ClearingActions）；移障后重新发目标 3/3 SUCCESS；总碰撞 0 | [obstacle_tests/README.md](obstacle_tests/README.md) |
| 旧版本回归（分支上） | 旧 `robot_demo.launch.py`（不传 `enable_nav_sensors`）无 `/scan`/`/bumper_states`；旧 `run_batch.sh` 10/10 成功（平均 5.63s） | `day1_old_demo_check.log`、`old_regression_batch_results.csv` |
| 碰撞传感器 | `enable_nav_sensors=true` 顶撞 face_board：`/bumper_states` 共 425 条消息、30 条 states 非空（修复固定关节合并后碰撞名） | [fix_collision_sensor.log](fix_collision_sensor.log) |
| 地图与代码提交 | 地图 `nav2_room.pgm/.yaml` 在 `src/fishbot_navigation/maps/` | — |

> 说明：`runs/20261225_163755/` 与 `obstacle_tests/20261225_163006/` 为 2026-12-25 用当前代码直接输出到时间戳目录的运行结果（未重命名、未修改日志路径）；旧版原始运行记录保留在 git 历史中。批量 CSV 计时列为 `task_time_excl_detect`（仅扣除视觉模型推理时间，仍含到达后等待新帧和视觉服务通信）。脚本就绪判断 = launch 日志出现 lifecycle active + `wait_nav2_ready.py` 逐项检查话题、TF、服务与 Action；清理仅针对本次 `setsid` 进程组。
