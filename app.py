import os
import threading
import time
from datetime import time as dt_time
from dotenv import load_dotenv

import yaml
import schedule
import streamlit as st

from file_monitor import get_changed_files, update_last_run_time
from summarizer import summarize_changes
from notion_uploader import upload_to_notion

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.yaml")

CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")
NOTION_API_KEY = os.getenv("NOTION_API_KEY", "")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "")


def load_config() -> dict:
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


def save_config(config: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)


def run_job(config: dict) -> dict:
    """파이프라인 실행 후 결과 반환."""
    changed_files = get_changed_files(
        config["watch_path"],
        config["file_extensions"],
    )

    if not changed_files:
        return {"status": "no_changes", "changed_files": [], "summary": ""}

    summary = summarize_changes(changed_files, CLAUDE_API_KEY)

    upload_to_notion(
        summary,
        changed_files,
        NOTION_API_KEY,
        NOTION_DATABASE_ID,
    )

    script_dir = os.path.dirname(os.path.abspath(__file__))
    update_last_run_time(script_dir)

    return {"status": "success", "changed_files": changed_files, "summary": summary}


def scheduler_loop(config: dict):
    """백그라운드 스레드에서 실행되는 스케줄러."""
    schedule.clear()
    schedule_time = config.get("schedule_time", "23:00")
    schedule.every().day.at(schedule_time).do(run_job, config)
    while st.session_state.get("scheduler_running", False):
        schedule.run_pending()
        time.sleep(30)
    schedule.clear()


# ── 페이지 설정 ──
st.set_page_config(page_title="공부 정리 노션 자동화", page_icon="📚", layout="wide")
st.title("📚 공부 정리 노션 자동 업로드")

# ── 세션 상태 초기화 ──
if "scheduler_running" not in st.session_state:
    st.session_state.scheduler_running = False
if "last_result" not in st.session_state:
    st.session_state.last_result = None

config = load_config()

# ── 사이드바: 설정 ──
with st.sidebar:
    st.header("⚙️ 설정")

    watch_path = st.text_input(
        "감시 폴더 경로",
        value=config.get("watch_path", ""),
        placeholder="/path/to/study/folder",
    )

    file_extensions = st.multiselect(
        "파일 확장자",
        options=[".md", ".txt", ".rst", ".org"],
        default=config.get("file_extensions", [".md", ".txt"]),
    )

    default_time = dt_time(23, 0)
    time_str = config.get("schedule_time", "23:00")
    try:
        h, m = map(int, time_str.split(":"))
        default_time = dt_time(h, m)
    except (ValueError, AttributeError):
        pass
    schedule_time = st.time_input("매일 실행 시각", value=default_time)

    if st.button("💾 설정 저장", use_container_width=True):
        new_config = {
            "watch_path": watch_path,
            "file_extensions": file_extensions,
            "schedule_time": schedule_time.strftime("%H:%M"),
        }
        save_config(new_config)
        st.success("설정이 저장되었습니다!")

    st.divider()
    # API 연결 상태 표시
    st.subheader("🔗 API 연결 상태")
    if CLAUDE_API_KEY:
        st.success("Claude API: 연결됨")
    else:
        st.error("Claude API: .env에 CLAUDE_API_KEY를 설정하세요")
    if NOTION_API_KEY:
        st.success("Notion API: 연결됨")
    else:
        st.error("Notion API: .env에 NOTION_API_KEY를 설정하세요")
    if NOTION_DATABASE_ID:
        st.success("Notion DB: 연결됨")
    else:
        st.error("Notion DB: .env에 NOTION_DATABASE_ID를 설정하세요")

# ── 메인 영역 ──
current_config = {
    "watch_path": watch_path,
    "file_extensions": file_extensions,
    "schedule_time": schedule_time.strftime("%H:%M"),
}

col1, col2 = st.columns(2)

with col1:
    st.subheader("▶️ 즉시 실행")
    if st.button("지금 실행", use_container_width=True, type="primary"):
        if not watch_path:
            st.error("감시 폴더 경로를 설정해주세요.")
        elif not CLAUDE_API_KEY or not NOTION_API_KEY or not NOTION_DATABASE_ID:
            st.error(".env 파일에 API 키를 설정해주세요.")
        else:
            with st.spinner("실행 중... 파일 감지 → AI 요약 → Notion 업로드"):
                try:
                    result = run_job(current_config)
                    st.session_state.last_result = result
                except Exception as e:
                    st.session_state.last_result = {"status": "error", "error": str(e)}

with col2:
    st.subheader("⏰ 스케줄러")
    if st.session_state.scheduler_running:
        st.info(f"매일 {schedule_time.strftime('%H:%M')}에 자동 실행 중")
        if st.button("스케줄러 중지", use_container_width=True):
            st.session_state.scheduler_running = False
            st.rerun()
    else:
        st.warning("스케줄러가 꺼져 있습니다")
        if st.button("스케줄러 시작", use_container_width=True):
            if not watch_path or not CLAUDE_API_KEY or not NOTION_API_KEY:
                st.error(".env 파일에 API 키를 설정해주세요.")
            else:
                st.session_state.scheduler_running = True
                thread = threading.Thread(
                    target=scheduler_loop, args=(current_config,), daemon=True
                )
                thread.start()
                st.rerun()

# ── 실행 결과 표시 ──
st.divider()
st.subheader("📋 실행 결과")

result = st.session_state.last_result

if result is None:
    st.info("아직 실행 기록이 없습니다. '지금 실행' 버튼을 눌러주세요.")
elif result["status"] == "no_changes":
    st.warning("변경된 파일이 없습니다.")
elif result["status"] == "error":
    st.error(f"오류가 발생했습니다: {result['error']}")
elif result["status"] == "success":
    st.success(f"✅ {len(result['changed_files'])}개 파일이 처리되어 Notion에 업로드되었습니다!")

    with st.expander("📁 변경된 파일 목록", expanded=True):
        for f in result["changed_files"]:
            st.write(f"- `{f['name']}`")

    with st.expander("📝 AI 요약 내용", expanded=True):
        st.markdown(result["summary"])
