import csv
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SCHEDULE_PATH = Path("schedule.csv")
STATE_PATH = Path("ran_schedule.json")
JST = ZoneInfo("Asia/Tokyo")


def load_ran_keys() -> set[str]:
    if not STATE_PATH.exists():
        return set()
    try:
        return set(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    except Exception:
        return set()


def save_ran_keys(keys: set[str]) -> None:
    STATE_PATH.write_text(json.dumps(sorted(keys), ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    if not SCHEDULE_PATH.exists():
        print("schedule.csv が見つかりません。")
        return

    now = datetime.now(JST).replace(tzinfo=None)
    ran_keys = load_ran_keys()
    updated = False

    with SCHEDULE_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            run_at_str = (row.get("run_at") or "").strip()
            mode = (row.get("mode") or "").strip()
            race_id = (row.get("race_id") or "").strip()
            extra_flag = (row.get("extra_flag") or "").strip()
            if not run_at_str or not mode:
                continue

            key = f"{idx}:{run_at_str}:{mode}:{race_id}:{extra_flag}"
            if key in ran_keys:
                continue

            try:
                target_dt = datetime.strptime(run_at_str, "%Y-%m-%d %H:%M")
            except ValueError:
                print(f"日時フォーマット不正をスキップ: {run_at_str}")
                continue

            if now >= target_dt:
                cmd = [sys.executable, "fetch_race.py", mode]
                if race_id:
                    cmd.append(race_id)
                if extra_flag:
                    cmd.append(extra_flag)

                print(f"実行開始: {' '.join(cmd)}")
                res = subprocess.run(cmd, check=False)
                if res.returncode == 0:
                    ran_keys.add(key)
                    updated = True
                else:
                    print(f"未完了またはエラー（次回再試行）: {key} (code={res.returncode})")

    if updated:
        save_ran_keys(ran_keys)


if __name__ == "__main__":
    main()