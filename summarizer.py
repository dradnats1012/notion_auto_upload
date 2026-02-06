import anthropic
from typing import List, Dict


def summarize_changes(changed_files: List[Dict[str, str]], api_key: str) -> str:
    """변경된 파일들의 내용을 Claude API로 요약한다."""
    if not changed_files:
        return "오늘 변경된 파일이 없습니다."

    file_contents = []
    for f in changed_files:
        file_contents.append(f"### {f['name']}\n{f['content']}")

    combined = "\n\n---\n\n".join(file_contents)

    max_chars = 12000
    if len(combined) > max_chars:
        combined = combined[:max_chars] + "\n\n... (내용이 길어 일부 생략됨)"

    client = anthropic.Anthropic(api_key=api_key)

    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=2048,
        system=(
            "당신은 공부 내용을 정리해주는 도우미입니다. "
            "사용자가 오늘 공부한 내용을 전달하면, "
            "핵심 개념과 주요 내용을 한국어로 깔끔하게 요약해주세요. "
            "마크다운 형식으로 정리해주세요."
        ),
        messages=[
            {
                "role": "user",
                "content": f"다음은 오늘 공부하면서 작성/수정한 노트입니다. 핵심 내용을 정리해주세요.\n\n{combined}",
            },
        ],
    )

    return response.content[0].text
