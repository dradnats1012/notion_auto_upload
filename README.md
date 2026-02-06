# 📚 공부 정리 노션 자동 업로드

로컬 폴더의 마크다운/텍스트 파일 변경을 감지하여 AI로 요약하고, Notion 데이터베이스에 자동 업로드합니다.

## 주요 기능

- **파일 변경 감지** - 마지막 실행 이후 수정된 `.md`, `.txt` 파일을 자동 감지
- **AI 요약** - Claude API를 활용하여 공부 내용을 한국어로 요약 정리
- **Notion 업로드** - 요약 결과를 Notion 데이터베이스에 날짜별 페이지로 생성
- **스케줄러** - 매일 지정 시간에 자동 실행
- **웹 GUI** - Streamlit 기반 웹 인터페이스 제공

## 시작하기

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정

```bash
cp .env.example .env
```

`.env` 파일을 열고 본인의 API 키를 입력합니다.

| 변수 | 설명 | 발급처 |
|------|------|--------|
| `CLAUDE_API_KEY` | Claude API 키 | [Anthropic Console](https://console.anthropic.com/settings/keys) |
| `NOTION_API_KEY` | Notion Integration 토큰 | [Notion Integrations](https://www.notion.so/my-integrations) |
| `NOTION_DATABASE_ID` | Notion DB ID | DB URL에서 추출 |

### 3. Notion 설정

1. [Notion Integrations](https://www.notion.so/my-integrations)에서 새 Integration 생성
2. 업로드할 Notion 데이터베이스에 Integration 연결 (`···` → 연결)
3. 데이터베이스에 아래 속성이 필요합니다:
   - `이름` (제목 타입)
   - `날짜` (날짜 타입)

### 4. config.yaml 설정

```yaml
watch_path: "/path/to/study/folder"
file_extensions:
  - ".md"
  - ".txt"
schedule_time: "23:00"
```

## 실행

```bash
# 웹 GUI
streamlit run app.py

# CLI - 즉시 실행
python main.py --now

# CLI - 스케줄러 모드
python main.py
```

## 프로젝트 구조

```
notion_auto_update/
├── app.py               # Streamlit 웹 GUI
├── main.py              # CLI 엔트리포인트
├── file_monitor.py      # 파일 변경 감지
├── summarizer.py        # Claude AI 요약
├── notion_uploader.py   # Notion API 업로드
├── config.yaml          # 일반 설정
├── .env                 # API 키 (git 미포함)
├── .env.example         # 환경 변수 예시
├── requirements.txt     # 의존성
└── .gitignore
```


# 실행 화면

- 실행 전
<img width="1469" height="862" alt="image" src="https://github.com/user-attachments/assets/47115628-d939-4d1a-a28f-57282a7bd1ba" />

- 실행 성공
<img width="1467" height="870" alt="image" src="https://github.com/user-attachments/assets/545a09f8-7943-4272-bf91-ea73b0f33ddc" />
