#!/usr/bin/env python3
"""Check the new four-part travel pack's structure, never its factual truth."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def plain(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^\n)]+\)", r"\1", text)
    return re.sub(r"\s+", "", text)


def sections(text: str) -> list[tuple[str, str]]:
    headings = list(re.finditer(r"(?m)^##\s+([234])\.\s*([^\n]+)\s*$", text))
    return [
        (match.group(1), text[match.end(): headings[i + 1].start() if i + 1 < len(headings) else len(text)].strip())
        for i, match in enumerate(headings)
    ]


def check_pack(folder: Path) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    required = ["README.md", "01_图片生成提示词.md", "02_动态信息核验记录.md", "03_发布内容.md"]
    for filename in required:
        if not (folder / filename).is_file():
            errors.append(f"缺少文件：{filename}")
    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings}

    prompts_text = (folder / required[1]).read_text(encoding="utf-8-sig")
    heads = list(re.finditer(r"(?m)^##\s+图片\s*(\d+)\s*[｜|：:].*$", prompts_text))
    numbers = [int(item.group(1)) for item in heads]
    if not 5 <= len(heads) <= 10:
        errors.append(f"应有5—10张图片提示词，实际{len(heads)}张")
    if numbers != list(range(1, len(heads) + 1)):
        errors.append("图片编号应从1开始连续且不重复")
    for i, head in enumerate(heads):
        part = prompts_text[head.end(): heads[i + 1].start() if i + 1 < len(heads) else len(prompts_text)]
        blocks = re.findall(r"(?ms)^```text[^\S\n]*\n(.*?)^```[^\S\n]*$", part)
        if len(blocks) != 1 or not blocks[0].strip():
            errors.append(f"图片{numbers[i]}须有一个非空完整text代码块")
        elif re.search(r"沿用上一张|其余同上|同前图|参考上一张", blocks[0]):
            warnings.append(f"图片{numbers[i]}含可能的前图依赖措辞，须判断是否真正独立")

    publication = (folder / required[3]).read_text(encoding="utf-8-sig")
    parts = sections(publication)
    if [key for key, _ in parts] != ["2", "3", "4"]:
        errors.append("发布内容须依次有且仅有‘## 2. 标题’、‘## 3. 发布描述’、‘## 4. 拍摄地点’三个区块；旧五标题格式需转换")
        return {"ok": False, "prompt_count": len(heads), "errors": errors, "warnings": warnings}
    data = dict(parts)
    title_lines = [line.strip() for line in data["2"].splitlines() if line.strip()]
    place_lines = [line.strip() for line in data["4"].splitlines() if line.strip()]
    if len(title_lines) != 1:
        errors.append("只允许一个标题，且须是一行正文")
    elif re.match(r"^(?:标题\s*\d|主标题推荐|\d+[.、])", title_lines[0]):
        errors.append("标题区应直接放唯一标题，不是备选标题列表")
    title_chars = len(plain(data["2"]))
    if title_chars > 20:
        warnings.append(f"标题约{title_chars}个非空白字符，可考虑精简；这不是平台精确计数")
    if len(place_lines) != 1:
        errors.append("拍摄地点须为一行中的一个地点标签")
    elif re.search(r"[/／、;；\n]", place_lines[0]):
        warnings.append("地点可能包含多个候选，请核对是否为单个标签")

    body = data["3"]
    tags_text = re.sub(r"\[[^\]]+\]\([^\n)]+\)", "", body)
    tags = re.findall(r"(?<!\w)#([^\s#]+)", tags_text)
    if len(tags) != 5 or len(set(tags)) != 5:
        errors.append(f"须有恰好五个不同话题，实际{len(tags)}个、{len(set(tags))}个不同值")
    body_chars = len(plain(body))
    if not body.strip():
        errors.append("发布描述不能为空")
    elif body_chars < 600 or body_chars > 1200:
        warnings.append(f"描述约{body_chars}个非空白字符，按信息量和实际平台限制判断，无须凑字")
    if len([p for p in re.split(r"\n\s*\n", body) if p.strip()]) < 2:
        warnings.append("描述为整块文字，可用短段落和少量功能图标提高可读性")
    return {
        "ok": not errors,
        "prompt_count": len(heads),
        "title_chars": title_chars,
        "description_chars": body_chars,
        "topics": tags,
        "place": data["4"],
        "errors": errors,
        "warnings": warnings,
        "scope": "仅结构检查；事实、路线、提示词自包含语义、实际图片及平台字段仍须核验",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="内容包目录")
    args = parser.parse_args()
    try:
        result = check_pack(args.folder.resolve())
    except (OSError, UnicodeError) as exc:
        result = {"ok": False, "errors": [f"读取失败：{exc}"]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
