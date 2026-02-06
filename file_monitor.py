import os
import time
from pathlib import Path
from typing import List, Dict


LAST_RUN_FILE = ".last_run"


def get_last_run_time(base_dir: str) -> float:
    """마지막 실행 시점의 타임스탬프를 반환한다."""
    last_run_path = os.path.join(base_dir, LAST_RUN_FILE)
    if os.path.exists(last_run_path):
        with open(last_run_path, "r") as f:
            return float(f.read().strip())
    return 0.0


def update_last_run_time(base_dir: str):
    """현재 시간을 .last_run 파일에 기록한다."""
    last_run_path = os.path.join(base_dir, LAST_RUN_FILE)
    with open(last_run_path, "w") as f:
        f.write(str(time.time()))


def get_changed_files(watch_path: str, extensions: List[str]) -> List[Dict[str, str]]:
    """마지막 실행 이후 변경된 파일들의 경로와 내용을 반환한다."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    last_run = get_last_run_time(script_dir)

    changed_files = []
    watch = Path(watch_path)

    if not watch.exists():
        print(f"[오류] 감시 경로가 존재하지 않습니다: {watch_path}")
        return []

    for ext in extensions:
        for file_path in watch.rglob(f"*{ext}"):
            if file_path.stat().st_mtime > last_run:
                try:
                    content = file_path.read_text(encoding="utf-8")
                    changed_files.append({
                        "path": str(file_path),
                        "name": file_path.name,
                        "content": content,
                    })
                except Exception as e:
                    print(f"[경고] 파일 읽기 실패: {file_path} - {e}")

    return changed_files
