"""参考小说分章索引、编码归一、正文片段抽取与黄金三章量化体检工具（纯标准库，0 Token）。"""

from __future__ import annotations

import argparse
import csv
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

CHAPTER_HEADING_RE = re.compile(
    r"^\s*(?:正文\s*)?"
    r"(?:(?:第\s*[零一二三四五六七八九十百千万两0-9]+\s*[季部卷篇集](?:\s+[^\s]+)?)\s+)*"
    r"(第\s*[零一二三四五六七八九十百千万两0-9]+\s*章(?:\s*[：:.\-—]?\s*.*)?)"
    r"\s*$"
)
FIRST_DIALOGUE_RE = re.compile(r"[“「][^”」\n]{1,120}[”」]")
DIALOGUE_SPAN_RE = re.compile(r"“[^”\n]*”|「[^」\n]*」")
CN_NUM_MAP = {
    "零": 0,
    "〇": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}
CN_UNIT_MAP = {"十": 10, "百": 100, "千": 1000, "万": 10000}


@dataclass
class ChapterSlice:
    index: int
    parsed_num: int | None
    heading: str
    start_line: int
    end_line: int
    clean_chars: int
    text: str


def decode_novel_text(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk", "utf-16"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8(replace)"


def _parse_cn_number(token: str) -> int | None:
    token = token.strip()
    if not token:
        return None
    if token.isdigit():
        return int(token)
    total = 0
    section = 0
    num = 0
    for ch in token:
        if ch in CN_NUM_MAP:
            num = CN_NUM_MAP[ch]
        elif ch in CN_UNIT_MAP:
            unit = CN_UNIT_MAP[ch]
            if unit == 10000:
                section = (section + num) * unit
                total += section
                section = 0
            else:
                if num == 0 and unit == 10:
                    num = 1
                section += num * unit
            num = 0
        else:
            return None
    return total + section + num


def _clean_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def split_chapters(raw_text: str) -> list[ChapterSlice]:
    lines = raw_text.splitlines()
    candidates: list[tuple[int, int | None, str]] = []
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or len(stripped) > 65:
            continue
        m = CHAPTER_HEADING_RE.match(stripped)
        if not m:
            continue
        heading = re.sub(r"\s+", " ", m.group(1)).strip()
        num_match = re.search(r"第\s*([零一二三四五六七八九十百千万两0-9]+)\s*章", heading)
        parsed = _parse_cn_number(num_match.group(1)) if num_match else None
        candidates.append((idx, parsed, heading))

    # 过滤极短目录行（相邻标题间隔不足 5 行且正文接近空白）
    filtered: list[tuple[int, int | None, str]] = []
    for pos, (line_no, parsed, heading) in enumerate(candidates):
        next_line = candidates[pos + 1][0] if pos + 1 < len(candidates) else len(lines) + 1
        body_chars = _clean_len("\n".join(lines[line_no : next_line - 1]))
        if body_chars < 60 and next_line - line_no <= 6:
            continue
        filtered.append((line_no, parsed, heading))

    chapters: list[ChapterSlice] = []
    for pos, (line_no, parsed, heading) in enumerate(filtered, 1):
        end_line = filtered[pos][0] - 1 if pos < len(filtered) else len(lines)
        body = "\n".join(lines[line_no:end_line]).strip()
        chapters.append(
            ChapterSlice(
                index=pos,
                parsed_num=parsed,
                heading=heading,
                start_line=line_no,
                end_line=end_line,
                clean_chars=_clean_len(body),
                text=body,
            )
        )
    return chapters


def chapter_metrics(ch: ChapterSlice) -> dict[str, float | int]:
    paras = [p.strip() for p in re.split(r"\r?\n+", ch.text) if p.strip()]
    p_lens = [_clean_len(p) for p in paras]
    total_chars = sum(p_lens)
    le30 = sum(1 for n in p_lens if n <= 30)
    le50 = sum(1 for n in p_lens if n <= 50)
    ge80 = sum(1 for n in p_lens if n >= 80)

    dlg_chars = sum(_clean_len(m.group(0)) for m in DIALOGUE_SPAN_RE.finditer(ch.text))
    exclam = ch.text.count("！") + ch.text.count("!")
    quest = ch.text.count("？") + ch.text.count("?")

    first_para_len = p_lens[0] if p_lens else 0
    dlg_m = FIRST_DIALOGUE_RE.search(ch.text)
    first_dlg_offset = _clean_len(ch.text[: dlg_m.start()]) if dlg_m else -1

    return {
        "chars": total_chars,
        "paras": len(paras),
        "median_para": round(statistics.median(p_lens), 1) if p_lens else 0,
        "pct_le30": round(100 * le30 / len(paras), 1) if paras else 0,
        "pct_le50": round(100 * le50 / len(paras), 1) if paras else 0,
        "pct_ge80": round(100 * ge80 / len(paras), 1) if paras else 0,
        "dlg_ratio": round(100 * dlg_chars / total_chars, 1) if total_chars else 0,
        "punct_per_1k": round(1000 * (exclam + quest) / total_chars, 1) if total_chars else 0,
        "first_para_len": first_para_len,
        "first_dlg_offset": first_dlg_offset,
    }


def _parse_range(spec: str, max_idx: int) -> tuple[int, int]:
    m = re.match(r"^\s*(\d+)\s*(?:-\s*(\d+)\s*)?$", spec)
    if not m:
        raise ValueError(f"无效章节范围格式：{spec}（示例：1-5 或 1-10）")
    lo = int(m.group(1))
    hi = int(m.group(2)) if m.group(2) else lo
    if lo < 1 or hi < lo:
        raise ValueError(f"无效章节起止：{lo}-{hi}")
    return lo, min(hi, max_idx)


def main() -> int:
    parser = argparse.ArgumentParser(description="参考小说分章索引、片段抽取与黄金三章体检")
    parser.add_argument("source", help="小说 txt 文件路径")
    parser.add_argument("--out", required=True, help="分析产物输出目录")
    parser.add_argument("--extract", default="1-3", help="要抽取成 UTF-8 切片的章节范围，如 1-5 或 6-15")
    args = parser.parse_args()

    src_path = Path(args.source)
    if not src_path.is_file():
        print(f"错误：找不到小说文件 {src_path}", file=sys.stderr)
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_text, enc = decode_novel_text(src_path)
    chapters = split_chapters(raw_text)
    if not chapters:
        print(f"错误：未在 {src_path.name} 中识别到标准“第X章”标题", file=sys.stderr)
        return 1

    csv_path = out_dir / "chapter_index.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["seq_index", "parsed_num", "heading", "start_line", "end_line", "clean_chars"])
        for ch in chapters:
            writer.writerow([ch.index, ch.parsed_num or "", ch.heading, ch.start_line, ch.end_line, ch.clean_chars])

    golden = chapters[:3]
    metrics = [chapter_metrics(ch) for ch in golden]

    md_lines = [
        f"# 黄金三章量化体检：{src_path.stem}",
        "",
        f"- 源文件：`{src_path}`（原始编码 `{enc}`）",
        f"- 识别总章数：{len(chapters)} 章 | 全书约 {sum(c.clean_chars for c in chapters):,} 字",
        "",
        "| 指标 | " + " | ".join(f"第{c.index}章 ({c.heading[:16]})" for c in golden) + " |",
        "| :--- | " + " | ".join([":---:" for _ in golden]) + " |",
        "| 单章净字数 | " + " | ".join(f"{m['chars']}" for m in metrics) + " |",
        "| 段落数 / 中位段长 | " + " | ".join(f"{m['paras']} 段 / {m['median_para']} 字" for m in metrics) + " |",
        "| ≤30 字 / ≤50 字段占比 | " + " | ".join(f"{m['pct_le30']}% / {m['pct_le50']}%" for m in metrics) + " |",
        "| ≥80 字较长段占比 | " + " | ".join(f"{m['pct_ge80']}%" for m in metrics) + " |",
        "| 对话字符占比 | " + " | ".join(f"{m['dlg_ratio']}%" for m in metrics) + " |",
        "| `！+？` 情绪密度（/千字） | " + " | ".join(f"{m['punct_per_1k']}" for m in metrics) + " |",
        "| 首段字数 / 首句对白字位 | "
        + " | ".join(
            f"{m['first_para_len']} 字 / "
            + (f"第 {m['first_dlg_offset']} 字" if m["first_dlg_offset"] >= 0 else "无对白")
            for m in metrics
        )
        + " |",
    ]
    metrics_path = out_dir / "golden_metrics.md"
    metrics_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    lo, hi = _parse_range(args.extract, len(chapters))
    excerpt_blocks = [
        f"=== [{ch.index}] {ch.heading} (lines {ch.start_line}-{ch.end_line}, {ch.clean_chars}字) ===\n\n{ch.text}"
        for ch in chapters[lo - 1 : hi]
    ]
    excerpt_path = out_dir / f"excerpt_{lo}_{hi}.txt"
    excerpt_path.write_text("\n\n\n".join(excerpt_blocks) + "\n", encoding="utf-8")

    print(f"索引完成：{src_path.name}（编码 {enc}，共识别 {len(chapters)} 章）")
    print(f"- 目录索引：{csv_path}")
    print(f"- 量化体检：{metrics_path}")
    print(f"- 抽取切片：{excerpt_path}（第 {lo}-{hi} 章）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
