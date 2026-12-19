"""文本搜索：在转写文字和总结中查找关键字并生成摘要片段。"""

import db


def build_snippet(text: str, keyword: str, radius: int = 36) -> str:
    text = (text or "").strip()
    keyword = (keyword or "").strip()
    if not text or not keyword:
        return ""
    position = text.lower().find(keyword.lower())
    if position < 0:
        return text[: radius * 2].replace("\n", " ") + (
            "…" if len(text) > radius * 2 else ""
        )
    start = max(0, position - radius)
    end = min(len(text), position + len(keyword) + radius)
    snippet = text[start:end].replace("\n", " ").replace("\r", " ")
    if start > 0:
        snippet = "…" + snippet
    if end < len(text):
        snippet += "…"
    return snippet


def search_entries(keyword: str) -> list[dict]:
    """返回匹配的日记，每一项带 matches 片段列表。"""
    keyword = (keyword or "").strip()
    if not keyword:
        return []
    results = db.search_entries(keyword)
    for entry in results:
        matches = []
        for field, label_key in (
            ("transcript", "search_field_transcript"),
            ("summary", "search_field_summary"),
        ):
            content = entry.get(field) or ""
            if keyword.lower() in content.lower():
                matches.append(
                    {
                        "field": field,
                        "label_key": label_key,
                        "snippet": build_snippet(content, keyword),
                    }
                )
        entry["matches"] = matches
    return results
