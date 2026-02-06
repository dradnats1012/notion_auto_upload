import argparse
import time
import os

import yaml
import schedule
from dotenv import load_dotenv

from file_monitor import get_changed_files, update_last_run_time
from summarizer import summarize_changes
from notion_uploader import upload_to_notion

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")
NOTION_API_KEY = os.getenv("NOTION_API_KEY", "")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "")


def load_config() -> dict:
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.yaml")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_job(config: dict) -> dict:
    """파일 감지 → 요약 → Notion 업로드 파이프라인 실행. 결과를 dict로 반환."""
    print("[시작] 변경된 파일을 확인합니다...")

    changed_files = get_changed_files(
        config["watch_path"],
        config["file_extensions"],
    )

    if not changed_files:
        print("[알림] 변경된 파일이 없습니다. 건너뜁니다.")
        return {"status": "no_changes", "changed_files": [], "summary": ""}

    print(f"[감지] {len(changed_files)}개 파일이 변경되었습니다.")
    for f in changed_files:
        print(f"  - {f['name']}")

    print("[요약] Claude API로 내용을 요약합니다...")
    summary = summarize_changes(changed_files, CLAUDE_API_KEY)

    print("[업로드] Notion에 업로드합니다...")
    upload_to_notion(
        summary,
        changed_files,
        NOTION_API_KEY,
        NOTION_DATABASE_ID,
    )

    script_dir = os.path.dirname(os.path.abspath(__file__))
    update_last_run_time(script_dir)
    print("[완료] 모든 작업이 끝났습니다.\n")

    return {"status": "success", "changed_files": changed_files, "summary": summary}


def main():
    parser = argparse.ArgumentParser(description="공부 정리 노션 자동 업로드")
    parser.add_argument("--now", action="store_true", help="즉시 실행")
    args = parser.parse_args()

    config = load_config()

    if args.now:
        run_job(config)
        return

    schedule_time = config.get("schedule_time", "23:00")
    schedule.every().day.at(schedule_time).do(run_job, config)
    print(f"[스케줄러] 매일 {schedule_time}에 실행됩니다. (Ctrl+C로 종료)")

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
