import re
from datetime import date
from typing import List, Dict
from notion_client import Client


def upload_to_notion(
    summary: str,
    changed_files: List[Dict[str, str]],
    notion_api_key: str,
    database_id: str,
):
    """요약 내용을 Notion 데이터베이스에 새 페이지로 업로드한다."""
    notion = Client(auth=notion_api_key)
    today = date.today().strftime("%Y-%m-%d")
    title = f"{today} 공부 정리"

    blocks = []

    # 변경된 파일 목록 섹션
    blocks.append(_heading_block(2, "변경된 파일"))
    for f in changed_files:
        blocks.append(_bulleted_list_block(f["name"]))

    # AI 요약 섹션
    blocks.append(_heading_block(2, "오늘의 공부 요약"))
    blocks.extend(_markdown_to_blocks(summary))

    # Notion API는 children 최대 100개
    blocks = blocks[:100]

    notion.pages.create(
        parent={"database_id": database_id},
        properties={
            "이름": {"title": [{"text": {"content": title}}]},
            "날짜": {"date": {"start": today}},
        },
        children=blocks,
    )

    print(f"[완료] Notion에 '{title}' 페이지가 생성되었습니다.")


def _markdown_to_blocks(md_text: str) -> list:
    """마크다운 텍스트를 Notion 블록 리스트로 변환한다."""
    blocks = []
    lines = md_text.split("\n")
    code_block_lines = []
    in_code_block = False
    code_lang = ""
    i = 0

    while i < len(lines):
        line = lines[i]

        # 코드 블록 시작/끝
        if line.strip().startswith("```"):
            if in_code_block:
                code_text = "\n".join(code_block_lines)
                for chunk in _split_text(code_text, 1900):
                    blocks.append(_code_block(chunk, code_lang))
                code_block_lines = []
                in_code_block = False
            else:
                in_code_block = True
                code_lang = line.strip().lstrip("`").strip() or "plain text"
            i += 1
            continue

        if in_code_block:
            code_block_lines.append(line)
            i += 1
            continue

        stripped = line.strip()

        # 빈 줄
        if not stripped:
            i += 1
            continue

        # 구분선
        if re.match(r"^[-*_]{3,}\s*$", stripped):
            blocks.append(_divider_block())
            i += 1
            continue

        # 테이블 감지 (| 로 시작하는 줄)
        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            table_block = _table_block(table_lines)
            if table_block:
                blocks.append(table_block)
            continue

        # 헤딩
        heading_match = re.match(r"^(#{1,3})\s+(.*)", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2)
            blocks.append(_heading_block(level, text))
            i += 1
            continue

        # 불릿 리스트
        if re.match(r"^[-*]\s+", stripped):
            text = re.sub(r"^[-*]\s+", "", stripped)
            blocks.append(_bulleted_list_block(text))
            i += 1
            continue

        # 번호 리스트
        if re.match(r"^\d+\.\s+", stripped):
            text = re.sub(r"^\d+\.\s+", "", stripped)
            blocks.append(_numbered_list_block(text))
            i += 1
            continue

        # 일반 텍스트
        for chunk in _split_text(stripped, 1900):
            blocks.append(_paragraph_block(chunk))
        i += 1

    # 닫히지 않은 코드 블록 처리
    if in_code_block and code_block_lines:
        code_text = "\n".join(code_block_lines)
        for chunk in _split_text(code_text, 1900):
            blocks.append(_code_block(chunk, code_lang))

    return blocks


def _parse_rich_text(text: str) -> list:
    """마크다운 인라인 서식(볼드, 이탤릭, 코드)을 Notion rich_text로 변환한다."""
    parts = []
    pattern = re.compile(r"(\*\*(.+?)\*\*|__(.+?)__|`(.+?)`|\*(.+?)\*|_(.+?)_)")

    last_end = 0
    for match in pattern.finditer(text):
        # 매치 전 일반 텍스트
        if match.start() > last_end:
            parts.append(_text_element(text[last_end:match.start()]))

        if match.group(2) or match.group(3):  # 볼드
            content = match.group(2) or match.group(3)
            parts.append(_text_element(content, bold=True))
        elif match.group(4):  # 인라인 코드
            parts.append(_text_element(match.group(4), code=True))
        elif match.group(5) or match.group(6):  # 이탤릭
            content = match.group(5) or match.group(6)
            parts.append(_text_element(content, italic=True))

        last_end = match.end()

    # 나머지 텍스트
    if last_end < len(text):
        parts.append(_text_element(text[last_end:]))

    return parts if parts else [_text_element(text)]


def _text_element(content: str, bold=False, italic=False, code=False) -> dict:
    return {
        "type": "text",
        "text": {"content": content},
        "annotations": {
            "bold": bold,
            "italic": italic,
            "code": code,
            "strikethrough": False,
            "underline": False,
            "color": "default",
        },
    }


def _heading_block(level: int, text: str) -> dict:
    level = max(1, min(3, level))
    key = f"heading_{level}"
    return {
        "object": "block",
        "type": key,
        key: {"rich_text": _parse_rich_text(text)},
    }


def _paragraph_block(text: str) -> dict:
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": _parse_rich_text(text)},
    }


def _bulleted_list_block(text: str) -> dict:
    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": _parse_rich_text(text)},
    }


def _numbered_list_block(text: str) -> dict:
    return {
        "object": "block",
        "type": "numbered_list_item",
        "numbered_list_item": {"rich_text": _parse_rich_text(text)},
    }


def _code_block(text: str, language: str = "plain text") -> dict:
    return {
        "object": "block",
        "type": "code",
        "code": {
            "rich_text": [{"type": "text", "text": {"content": text}}],
            "language": language,
        },
    }


def _divider_block() -> dict:
    return {
        "object": "block",
        "type": "divider",
        "divider": {},
    }


def _table_block(table_lines: list) -> dict:
    """마크다운 테이블을 Notion 테이블 블록으로 변환한다."""
    rows = []
    for line in table_lines:
        cells = [c.strip() for c in line.strip("|").split("|")]
        # 구분선 행(|---|---|) 스킵
        if all(re.match(r"^[-:]+$", c) for c in cells):
            continue
        rows.append(cells)

    if not rows:
        return None

    col_count = max(len(row) for row in rows)

    table_rows = []
    for row in rows:
        # 열 수 맞추기
        while len(row) < col_count:
            row.append("")
        table_rows.append({
            "type": "table_row",
            "table_row": {
                "cells": [[{"type": "text", "text": {"content": cell}}] for cell in row[:col_count]],
            },
        })

    return {
        "object": "block",
        "type": "table",
        "table": {
            "table_width": col_count,
            "has_column_header": True,
            "has_row_header": False,
            "children": table_rows,
        },
    }


def _split_text(text: str, max_len: int) -> list:
    """텍스트를 max_len 단위로 분할한다."""
    if len(text) <= max_len:
        return [text]
    chunks = []
    while text:
        chunks.append(text[:max_len])
        text = text[max_len:]
    return chunks
