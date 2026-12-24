#!/usr/bin/env bash
# 启动无界面 Nav2 导航仿真并运行巡逻批量测试，保存日志与 CSV。
# 用法：bash scripts/run_batch_nav2.sh [输出目录]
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

RUN_DIR="${1:-$WS_DIR/results/nav2/runs/$(date +%Y%m%d_%H%M%S)}"
mkdir -p "$RUN_DIR"
LAUNCH_LOG="$RUN_DIR/launch.log"
CLIENT_LOG="$RUN_DIR/batch_client.log"

LAUNCH_PID=""
cleanup() {
  if [[ -z "$LAUNCH_PID" ]]; then
    return
  fi
  # setsid 启动后 LAUNCH_PID 即本脚本独占的进程组号，只清理该进程组，
  # 不影响同机其他 ROS/Gazebo 进程。
  local pgid="$LAUNCH_PID"
  if kill -0 -- "-$pgid" 2>/dev/null; then
    kill -INT -- "-$pgid" 2>/dev/null || true
    for _ in $(seq 1 40); do
      kill -0 -- "-$pgid" 2>/dev/null || break
      sleep 0.25
    done
    if kill -0 -- "-$pgid" 2>/dev/null; then
      kill -TERM -- "-$pgid" 2>/dev/null || true
      for _ in $(seq 1 20); do
        kill -0 -- "-$pgid" 2>/dev/null || break
        sleep 0.25
      done
    fi
    if kill -0 -- "-$pgid" 2>/dev/null; then
      kill -KILL -- "-$pgid" 2>/dev/null || true
    fi
  fi
  wait "$LAUNCH_PID" 2>/dev/null || true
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
  echo "等待 Nav2/AMCL 就绪超时（${READY_TIMEOUT}s），查看日志：$LAUNCH_LOG" >&2
  grep -E "\[ERROR\]|\[FATAL\]" "$LAUNCH_LOG" | tail -5 >&2 || true
  exit 1
fi

# 逐项确认话题、TF、服务与 Action 均已就绪（含相机图像）
if ! ros2 run fishbot_navigation wait_nav2_ready.py --ros-args -p use_sim_time:=true -- --timeout 90; then
  echo "Nav2 接口就绪检查失败，查看日志：$LAUNCH_LOG" >&2
  exit 1
fi

set +e
ros2 run fishbot_navigation batch_patrol_nav2.py --output-dir "$RUN_DIR" 2>&1 | tee "$CLIENT_LOG"
client_status=${PIPESTATUS[0]}
set -e
if (( client_status != 0 )); then
  echo "批量客户端退出码：$client_status" >&2
  exit "$client_status"
fi

if [[ ! -f "$RUN_DIR/batch_results.csv" ]]; then
  echo "未生成 $RUN_DIR/batch_results.csv" >&2
  exit 1
fi

python3 - "$RUN_DIR/batch_results.csv" <<'PY'
import csv
import sys

path = sys.argv[1]
with open(path, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
ok = sum(1 for row in rows if row.get("success") == "1")
print(f"批量结果：{ok}/{len(rows)} 成功，CSV：{path}")
sys.exit(0 if len(rows) == 10 and ok == 10 else 1)
PY

echo "运行产物已保存到：$RUN_DIR"
