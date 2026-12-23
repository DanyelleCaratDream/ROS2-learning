#!/usr/bin/env bash
# 启动无界面 Nav2 巡逻仿真并运行障碍重规划/阻塞恢复实验。
# 用法：bash scripts/run_obstacle_tests.sh [输出目录]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
ROS_SETUP="${ROS_SETUP:-/opt/ros/humble/setup.bash}"
READY_TIMEOUT="${READY_TIMEOUT:-150}"

if [[ ! -f "$ROS_SETUP" ]]; then
  echo "找不到 ROS 2 环境：$ROS_SETUP" >&2
  exit 1
fi
if [[ ! -f "$WS_DIR/install/setup.bash" ]]; then
  echo "未找到 ${WS_DIR}/install/setup.bash，请先在 robot_ws 中构建。" >&2
  exit 1
fi

set +u
source "$ROS_SETUP"
source "$WS_DIR/install/setup.bash"
set -u

if ros2 action list 2>/dev/null | grep -qxF "/patrol"; then
  echo "检测到已有 /patrol Action 服务在运行，请先关闭旧的 launch 再执行本脚本。" >&2
  exit 1
fi

RUN_DIR="${1:-$WS_DIR/results/nav2/obstacle_tests/$(date +%Y%m%d_%H%M%S)}"
mkdir -p "$RUN_DIR"
LAUNCH_LOG="$RUN_DIR/launch.log"
RUNNER_LOG="$RUN_DIR/runner.log"

LAUNCH_PID=""
cleanup() {
  if [[ -n "$LAUNCH_PID" ]] && kill -0 "$LAUNCH_PID" 2>/dev/null; then
    kill -INT -- "-$LAUNCH_PID" 2>/dev/null || kill -INT "$LAUNCH_PID" 2>/dev/null || true
    for _ in $(seq 1 20); do
      kill -0 "$LAUNCH_PID" 2>/dev/null || break
      sleep 0.25
    done
    if kill -0 "$LAUNCH_PID" 2>/dev/null; then
      kill -TERM -- "-$LAUNCH_PID" 2>/dev/null || kill -TERM "$LAUNCH_PID" 2>/dev/null || true
      sleep 1
      kill -KILL -- "-$LAUNCH_PID" 2>/dev/null || kill -KILL "$LAUNCH_PID" 2>/dev/null || true
    fi
  fi
  if [[ -n "$LAUNCH_PID" ]]; then
    wait "$LAUNCH_PID" 2>/dev/null || true
  fi
  pkill -9 gzserver 2>/dev/null || true
  pkill -9 robot_state_publisher 2>/dev/null || true
  pkill -9 self_define_node 2>/dev/null || true
  for p in $(ps -eo pid,args | awk '/[f]ace_detect_node/ {print $1}'); do
    kill -9 "$p" 2>/dev/null || true
  done
  for p in $(ps -eo pid,args | awk '/[p]atrol_nav2_server/ {print $1}'); do
    kill -9 "$p" 2>/dev/null || true
  done
}
trap cleanup EXIT

cd "$WS_DIR"
setsid ros2 launch fishbot_navigation nav2_patrol.launch.py \
  gui:=false enable_monitor:=false >"$LAUNCH_LOG" 2>&1 &
LAUNCH_PID=$!

ready=0
deadline=$((SECONDS + READY_TIMEOUT))
while (( SECONDS < deadline )); do
  if ! kill -0 "$LAUNCH_PID" 2>/dev/null; then
    echo "启动进程提前退出，查看日志：$LAUNCH_LOG" >&2
    grep -E "\[ERROR\]|\[FATAL\]" "$LAUNCH_LOG" | tail -5 >&2 || true
    exit 1
  fi
  if grep -q "lifecycle_manager_navigation.*Managed nodes are active" "$LAUNCH_LOG" 2>/dev/null; then
    ready=1
    break
  fi
  sleep 2
done

if (( ! ready )); then
  echo "等待 Nav2/AMCL/Gazebo 就绪超时（${READY_TIMEOUT}s），查看日志：$LAUNCH_LOG" >&2
  grep -E "\[ERROR\]|\[FATAL\]" "$LAUNCH_LOG" | tail -5 >&2 || true
  exit 1
fi

sleep 5

set +e
ros2 run fishbot_navigation obstacle_test_runner.py \
  --output-dir "$RUN_DIR" \
  --model-path "$WS_DIR/src/fishbot_navigation/models/nav2_obstacle/model.sdf" \
  2>&1 | tee "$RUNNER_LOG"
runner_status=${PIPESTATUS[0]}
set -e
echo "障碍实验退出码：$runner_status"
echo "运行产物已保存到：$RUN_DIR"
exit "$runner_status"
