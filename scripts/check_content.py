#!/usr/bin/env python3
"""Check the four-part travel pack's structure, front-back separation, and anti-degradation guards."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PIXEL_SIZE_RE = re.compile(
    r"(?:(?:约|留|各留|至少|不小于|左右)\s*(?<![×xX*\d])\d+(?:[—\-~～]\d+)?\s*(?:像素|px)"
    r"|(?:主?标题|副标题|小标题|正文|字号|字体|文字|动作|日期|时间|地点|四边|四周|边距|留白|安全区|字距|行距)[^\n，。；]{0,8}?(?<![×xX*\d])\d+(?:[—\-~～]\d+)?\s*(?:像素|px))",
    re.IGNORECASE,
)
BUREAUCRATIC_RE = re.compile(
    r"酒店允许上车点|允许上车点|有寄存先回原点取包|先回原点取包|轻装成人|临时闭馆或道路受阻"
)
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\([^\n)]+\)")
URL_RE = re.compile(r"https?://[^\s)\]>\"']+", re.IGNORECASE)


def plain(text: str) -> str:
    text = MARKDOWN_LINK_RE.sub(lambda m: m.group(0).split("]", 1)[0][1:], text)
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
        page_num = numbers[i]
        part = prompts_text[head.end(): heads[i + 1].start() if i + 1 < len(heads) else len(prompts_text)]
        blocks = re.findall(r"(?ms)^```text[^\S\n]*\n(.*?)^```[^\S\n]*$", part)
        if len(blocks) != 1 or not blocks[0].strip():
            errors.append(f"图片{page_num}须有一个非空完整text代码块")
            continue

        block_text = blocks[0].lstrip()
        expected_prefix = f"生成第{page_num}页。"
        if not block_text.startswith(expected_prefix):
            errors.append(f"图片{page_num}提示词代码块首句须以‘{expected_prefix}’开头")
        if re.search(r"沿用上一张|其余同上|同前图|参考上一张|风格同前图", block_text):
            warnings.append(f"图片{page_num}含可能的前图依赖措辞，须确保完全独立自包含")
        if PIXEL_SIZE_RE.search(block_text):
            warnings.append(f"图片{page_num}含字号或留白机械像素指令，建议改用视觉层级与留白描述")
        if BUREAUCRATIC_RE.search(block_text):
            warnings.append(f"图片{page_num}含政务防杠废话，建议删改以提升可读性与点击率")

    publication = (folder / required[3]).read_text(encoding="utf-8-sig")
    parts = sections(publication)
    if [key for key, _ in parts] != ["2", "3", "4"]:
        errors.append("发布内容须依次有且仅有‘## 2. 标题’、‘## 3. 发布描述’、‘## 4. 拍摄地点’三个区块")
        return {"ok": False, "prompt_count": len(heads), "errors": errors, "warnings": warnings}

    data = dict(parts)
    title_lines = [line.strip() for line in data["2"].splitlines() if line.strip()]
    place_lines = [line.strip() for line in data["4"].splitlines() if line.strip()]
    if len(title_lines) != 1:
        errors.append("只允许一个标题，且须是一行正文")
    elif re.match(r"^(?:标题\s*\d|主标题推荐|\d+[.、])", title_lines[0]):
        errors.append("标题区应直接放唯一标题，不是备选标题列表")
    title_chars = len(plain(data["2"]))
    if title_chars > 24:
        warnings.append(f"标题约{title_chars}个非空白字符，建议精简至14—22字以内")

    if len(place_lines) != 1:
        errors.append("拍摄地点须为一行中的一个地点标签")
    elif re.search(r"[/／、;；\n]", place_lines[0]):
        warnings.append("地点可能包含多个候选，请核对是否为单个标签")

    body = data["3"]
    md_links = MARKDOWN_LINK_RE.findall(body)
    urls = URL_RE.findall(MARKDOWN_LINK_RE.sub("", body))
    if md_links or urls:
        errors.append("发布描述严禁包含URL或Markdown外链，请将来源链接全部移至后台核验记录")

    if BUREAUCRATIC_RE.search(body):
        warnings.append("发布描述含政务防杠废话，建议改写为自然分享口吻")

    tags_text = MARKDOWN_LINK_RE.sub("", body)
    tags = re.findall(r"(?<!\w)#([^\s#]+)", tags_text)
    if len(tags) != 5 or len(set(tags)) != 5:
        errors.append(f"须有恰好五个不同话题，实际{len(tags)}个、{len(set(tags))}个不同值")

    body_chars = len(plain(body))
    if not body.strip():
        errors.append("发布描述不能为空")
    elif body_chars < 180 or body_chars > 700:
        warnings.append(f"描述约{body_chars}个非空白字符，建议控制在250—550字短平快清单体区间")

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
        "scope": "仅结构与前后台隔离检查；真实事实、路线动线、汉字密度与平台字段仍须人工复核",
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
