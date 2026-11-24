"""Novel Architect 独立整本 JSON 校验、拼装与导入 CLI（纯 Python 标准库，零外部依赖）。"""

from __future__ import annotations

import argparse
import copy
import json
import re
import statistics
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PROJECTS_ROOT = REPO_ROOT / "projects"
DEFAULT_API_BASE = "http://127.0.0.1:8000/api"

ALLOWED_STORY_FORMATS = {"short", "long"}
SOFT_ENDING_RE = re.compile(
    r"(?:决定留下观察|收进书包|塞进兜里回屋|决定明(?:天|早)再说|回家休息|躺回床上睡|长出一口气准备休息)[。！…」”]*$"
)
SLOP_CLICHE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("打卡续命诅咒", re.compile(r"每\s*(?:24|48|60|72)\s*小时.{0,12}(?:必须|不.{1,8}(?:就死|即死|必死|反噬))")),
    ("极品退婚/透析套路", re.compile(r"(?:退婚|岳母|妹妹.{0,8}手术费|父亲.{0,6}透析)")),
    ("坏老板降智自爆", re.compile(r"(?:对着监控|对讲机.{0,6}(?:冷笑|漏出|承认)|伪造.{0,6}(?:猝死|潜逃|意外))")),
)

_BIBLE_TEMPLATE = """# 《{title}》全书圣经与逐章总表

## 1. 终极真相与核心奇观
- （先定死幕后真相、核心世界观铁律与主角根本执念，后文不得推翻）

## 2. 「后面才揭开或用上的东西」按卷锁闸表
| 要素 | 内容 | 最早解锁卷/章 | 禁忌说明 |
| :--- | :--- | :---: | :--- |
| 终极真相 | | | 前卷禁止蠢反派嘴漏 |
| 核心底牌上限 | | | |

## 3. 主角与核心搭档成长弧线
- 主角（缺陷与弧光）：
- 核心搭档（化学反应与私心）：

## 4. 全书副本与逐章 1 行总表
> 人工先扫这页把水章删并；通过后再按 5 章一批扩写 JSON。

| 章号 | 卷/副本 | 档位 | A/B/C | 一句话核心冲突与反转 | 结尾硬断章点 |
| :---: | :--- | :---: | :---: | :--- | :--- |
| Ch 01 | V1·副本1 | 爆发 | A | | |
| Ch 02 | V1·副本1 | 推进 | — | | |
| Ch 03 | V1·副本1 | 推进 | B | | |
"""

_LEDGER_TEMPLATE = """# 《{title}》滚动状态账本

> 每写完 5 章必须同步更新，严禁吃书、遗忘道具或复活旧伤。

## 当前时间线与地点
- 已完成章纲：第 0 章（起点）
- 当前时间 / 地点：

## 主角状态
- 财务 / 资源：
- 身体伤势 / 代价进度：
- 已掌握核心物件 / 线索：

## 核心搭档与已知对手状态
- 

## 未回收长线伏笔
- 
"""


def _clean_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} JSON 语法错误（第 {exc.lineno} 行列 {exc.colno}）：{exc.msg}") from exc


def _starter_meta(title: str) -> dict[str, Any]:
    return {
        "story_format": "long",
        "title": title,
        "genre": "民俗悬疑·探险寻秘",
        "story_archetype": "",
        "core_appeal": "",
        "context": "",
        "teaser": "",
        "whole_story_overview": "",
        "hook_setup": "",
        "protagonist_drive": "",
        "writing_style": "long_web_horror",
        "style_guide": "",
        "volumes": [
            {
                "volume_number": 1,
                "title": "第一卷 卷名待填",
                "start_chapter": 1,
                "end_chapter": 20,
                "summary": "",
            }
        ],
        "characters": [
            {
                "name": "主角名待填",
                "role": "主角",
                "description": "身份、核心矛盾与致命缺陷待填",
                "voice_and_habits": "",
                "relationships": "",
                "first_chapter": 1,
                "status": "活跃",
                "reveal": "",
            }
        ],
        "ledger": {
            "long_term_threads": [],
            "ledger_notes": [],
            "resolved_truths": [],
        },
        "previous_chapters": [],
    }


def cmd_init(args: argparse.Namespace) -> int:
    project_dir = Path(args.root) / args.title
    batches_dir = project_dir / "batches"
    if project_dir.exists() and any(project_dir.iterdir()) and not args.force:
        print(f"错误：目录已存在且非空：{project_dir}（覆盖模板请加 --force）", file=sys.stderr)
        return 1

    batches_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "00_meta.json").write_text(
        json.dumps(_starter_meta(args.title), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (project_dir / "01_bible_and_arcs.md").write_text(_BIBLE_TEMPLATE.format(title=args.title), encoding="utf-8")
    (project_dir / "state_ledger.md").write_text(_LEDGER_TEMPLATE.format(title=args.title), encoding="utf-8")
    print(f"已初始化项目：{project_dir}")
    print("下一步：阅读 references/02-concept-and-bible.md 完成立项、00_meta.json 与全书 1 行总表。")
    return 0


def _merge_unique_str(target: list[str], additions: list[Any]) -> None:
    seen = set(target)
    for raw in additions:
        item = str(raw).strip()
        if item and item not in seen:
            target.append(item)
            seen.add(item)


def _validate_book_contract(book: dict[str, Any], errors: list[str]) -> None:
    if book.get("story_format") not in ALLOWED_STORY_FORMATS:
        errors.append(f"Schema 错误：story_format 必须是 'short' 或 'long'（当前：{book.get('story_format')}）")
    if not str(book.get("title", "")).strip():
        errors.append("Schema 错误：书名 title 不能为空")

    volumes = book.get("volumes")
    if isinstance(volumes, list):
        for idx, vol in enumerate(volumes, 1):
            if not isinstance(vol, dict):
                errors.append(f"Schema 错误：volumes[{idx}] 必须是对象")
                continue
            vnum = vol.get("volume_number")
            if not isinstance(vnum, int) or isinstance(vnum, bool) or vnum < 1:
                errors.append(f"Schema 错误：volumes[{idx}] 缺少有效正整数 volume_number（注意不是 number）")
            if not str(vol.get("title", "")).strip():
                errors.append(f"Schema 错误：volumes[{idx}] title 不能为空")
            sc, ec = vol.get("start_chapter"), vol.get("end_chapter")
            if (
                not isinstance(sc, int)
                or not isinstance(ec, int)
                or isinstance(sc, bool)
                or isinstance(ec, bool)
                or sc < 1
                or ec < sc
            ):
                errors.append(f"Schema 错误：volumes[{idx}] 起止章号无效（start={sc}, end={ec}）")

    for idx, ch_card in enumerate(book.get("characters", []), 1):
        if not isinstance(ch_card, dict):
            errors.append(f"Schema 错误：characters[{idx}] 必须是对象")
            continue
        if not str(ch_card.get("name", "")).strip() or not str(ch_card.get("description", "")).strip():
            errors.append(f"Schema 错误：characters[{idx}] 的 name 与 description 均不能为空")

    for ch in book.get("chapters", []):
        num = ch.get("number")
        if not isinstance(num, int) or isinstance(num, bool) or num < 1:
            errors.append(f"Schema 错误：章节 number 必须是 >=1 的整数（当前：{num}）")
        if not str(ch.get("title", "")).strip():
            errors.append(f"Schema 错误：第 {num} 章 title 不能为空")
        tmin, tmax = ch.get("target_min"), ch.get("target_max")
        if (tmin is None) != (tmax is None):
            errors.append(f"Schema 错误：第 {num} 章 target_min 与 target_max 必须成对出现或同时省略")
        elif tmin is not None and tmax is not None:
            if not isinstance(tmin, int) or not isinstance(tmax, int) or tmin < 200 or tmax > 10000 or tmin > tmax:
                errors.append(f"Schema 错误：第 {num} 章篇幅范围无效（{tmin}..{tmax}）")


def _assemble_and_validate(
    project_dir: Path, *, min_material: int
) -> tuple[dict[str, Any] | None, list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    stats: dict[str, Any] = {}

    meta_path = project_dir / "00_meta.json"
    batches_dir = project_dir / "batches"
    if not meta_path.is_file():
        errors.append(f"缺少书级元信息文件：{meta_path}")
        return None, errors, warnings, stats

    try:
        meta = _load_json(meta_path)
    except ValueError as exc:
        errors.append(str(exc))
        return None, errors, warnings, stats
    if not isinstance(meta, dict):
        errors.append(f"{meta_path} 必须是 JSON 对象")
        return None, errors, warnings, stats

    book = copy.deepcopy(meta)
    book.setdefault("story_format", "long")
    book.setdefault("characters", [])
    book.setdefault("volumes", [])
    book.setdefault("previous_chapters", [])
    ledger = book.setdefault("ledger", {})
    ledger.setdefault("long_term_threads", [])
    ledger.setdefault("ledger_notes", [])
    ledger.setdefault("resolved_truths", [])

    batch_files = sorted(batches_dir.glob("*.json")) if batches_dir.is_dir() else []
    if not batch_files:
        errors.append(f"{batches_dir} 下没有找到批次章节 JSON（例如 ch_001_005.json）")
        return None, errors, warnings, stats

    char_by_name: dict[str, dict[str, Any]] = {}
    ordered_chars: list[dict[str, Any]] = []
    for card in book.get("characters", []):
        if isinstance(card, dict) and str(card.get("name", "")).strip():
            name = str(card["name"]).strip()
            char_by_name[name] = card
            ordered_chars.append(card)

    chapters: list[dict[str, Any]] = []
    for bf in batch_files:
        try:
            payload = _load_json(bf)
        except ValueError as exc:
            errors.append(str(exc))
            continue

        if isinstance(payload, list):
            batch_chapters = payload
            new_chars: list[Any] = []
            ledger_updates: dict[str, Any] = {}
        elif isinstance(payload, dict):
            batch_chapters = payload.get("chapters", [])
            new_chars = payload.get("new_characters", [])
            ledger_updates = payload.get("ledger_updates", {})
        else:
            errors.append(f"{bf.name} 顶层必须是数组或包含 chapters 的对象")
            continue

        if not isinstance(batch_chapters, list) or not batch_chapters:
            errors.append(f"{bf.name} 的 chapters 为空或格式无效")
            continue

        for item in batch_chapters:
            if isinstance(item, dict):
                chapters.append(item)
            else:
                errors.append(f"{bf.name} 包含非对象章节条目")

        if isinstance(new_chars, list):
            for nc in new_chars:
                if not isinstance(nc, dict):
                    continue
                name = str(nc.get("name", "")).strip()
                if not name:
                    continue
                if name in char_by_name:
                    char_by_name[name].update({k: v for k, v in nc.items() if v not in (None, "")})
                else:
                    char_by_name[name] = nc
                    ordered_chars.append(nc)

        if isinstance(ledger_updates, dict):
            for key in ("long_term_threads", "ledger_notes", "resolved_truths"):
                vals = ledger_updates.get(key)
                if isinstance(vals, list):
                    _merge_unique_str(ledger[key], vals)

    book["characters"] = ordered_chars
    book["chapters"] = chapters
    if not chapters:
        return None, errors, warnings, stats

    numbers = [ch.get("number") for ch in chapters]
    expected = list(range(1, len(chapters) + 1))
    if numbers != expected:
        errors.append(
            f"章号未按 1..{len(chapters)} 严格连续递增（当前：{numbers[:15]}{'…' if len(numbers) > 15 else ''}）"
        )

    seen_titles: dict[str, Any] = {}
    vol_ranges = {
        v.get("volume_number"): (v.get("start_chapter"), v.get("end_chapter"))
        for v in book.get("volumes", [])
        if isinstance(v, dict)
    }

    mat_lens: list[int] = []
    for ch in chapters:
        num = ch.get("number", "?")
        title = str(ch.get("title", "")).strip()
        if title:
            if title in seen_titles:
                errors.append(f"第 {num} 章标题《{title}》与第 {seen_titles[title]} 章重复")
            else:
                seen_titles[title] = num

        goal = str(ch.get("protagonist_goal", "")).strip()
        focus = str(ch.get("narrative_focus", "")).strip()
        mat = str(ch.get("material", "")).strip()
        mlen = _clean_len(mat)
        mat_lens.append(mlen)

        if not goal:
            errors.append(f"第 {num} 章《{title}》缺少 protagonist_goal（违背四件套门禁）")
        if not focus:
            errors.append(f"第 {num} 章《{title}》缺少 narrative_focus")
        if mlen < 220:
            errors.append(f"第 {num} 章《{title}》material 仅 {mlen} 字（低于硬底线 220 字）")
        elif mlen < min_material:
            warnings.append(f"第 {num} 章《{title}》material 偏短（{mlen} < {min_material} 字）")
        elif mlen > 750:
            warnings.append(f"第 {num} 章《{title}》material 偏长（{mlen} > 750 字）")

        if not ch.get("story_facts"):
            warnings.append(f"第 {num} 章《{title}》未填 story_facts")

        if SOFT_ENDING_RE.search(mat):
            warnings.append(f"第 {num} 章《{title}》结尾疑似软收尾，请改为硬断章")

        for slop_name, pat in SLOP_CLICHE_PATTERNS:
            if pat.search(mat):
                warnings.append(f"第 {num} 章《{title}》命中套壳短剧预警（{slop_name}），请确认非偷懒公式")

        vol_num = ch.get("volume_number")
        if vol_num is not None and vol_num in vol_ranges and isinstance(num, int):
            lo, hi = vol_ranges[vol_num]
            if isinstance(lo, int) and isinstance(hi, int) and not (lo <= num <= hi):
                warnings.append(f"第 {num} 章标为第 {vol_num} 卷，但超出声明范围 {lo}..{hi}")

        for char_name in ch.get("characters", []) or []:
            if char_name not in char_by_name:
                errors.append(f"第 {num} 章《{title}》绑定人物「{char_name}」不在角色名册中")

    for req_meta in ("core_appeal", "whole_story_overview", "protagonist_drive"):
        if not str(book.get(req_meta, "")).strip():
            warnings.append(f"00_meta.json 的 {req_meta} 为空，正式生成前建议补全")

    _validate_book_contract(book, errors)

    stats = {
        "batch_files": len(batch_files),
        "chapters": len(chapters),
        "volumes": len(book.get("volumes", [])),
        "characters": len(ordered_chars),
        "mat_min": min(mat_lens) if mat_lens else 0,
        "mat_median": round(statistics.median(mat_lens), 1) if mat_lens else 0,
        "mat_max": max(mat_lens) if mat_lens else 0,
    }
    return (book if not errors else None), errors, warnings, stats


def _print_report(project_dir: Path, errors: list[str], warnings: list[str], stats: dict[str, Any]) -> None:
    print(f"=== 项目体检报告：{project_dir.name} ===")
    if stats:
        print(
            f"批次数={stats['batch_files']} | 章节={stats['chapters']} | 分卷={stats['volumes']} | "
            f"人物={stats['characters']} | material 字数(最小/中位/最大)="
            f"{stats['mat_min']}/{stats['mat_median']}/{stats['mat_max']}"
        )
    if errors:
        print(f"\n[错误 {len(errors)} 项]（必须修复）：")
        for item in errors:
            print(f"  - {item}")
    if warnings:
        print(f"\n[警告 {len(warnings)} 项]（建议复核）：")
        for item in warnings:
            print(f"  - {item}")
    if not errors and not warnings:
        print("全部校验通过，无错误、无警告。")
    elif not errors:
        print("硬校验通过（0 错误）。")


def cmd_check(args: argparse.Namespace) -> int:
    project_dir = Path(args.project_dir)
    _, errors, warnings, stats = _assemble_and_validate(project_dir, min_material=args.min_material)
    _print_report(project_dir, errors, warnings, stats)
    return 1 if (errors or (args.strict and warnings)) else 0


def _import_to_novelcore(api_base: str, payload: dict[str, Any]) -> str:
    url = f"{api_base.rstrip('/')}/prose-trials/imports"
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-NovelCore": "local-client",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))["data"]
            return str(data["id"])
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"导入 NovelCore 失败 HTTP {exc.code}: {detail}") from exc


def cmd_build(args: argparse.Namespace) -> int:
    project_dir = Path(args.project_dir)
    book, errors, warnings, stats = _assemble_and_validate(project_dir, min_material=args.min_material)
    _print_report(project_dir, errors, warnings, stats)
    if errors or (args.strict and warnings) or book is None:
        print("\n拼装中止：请先修正以上问题。", file=sys.stderr)
        return 1

    out_path = project_dir / args.out
    out_path.write_text(json.dumps(book, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n已生成最终 TrialBook JSON：{out_path}")

    if args.do_import:
        import_id = _import_to_novelcore(args.api, book)
        print(f"已导入本地 NovelCore：import_id={import_id}")
        print(f"写作台直达：http://127.0.0.1:5173/writing?import={import_id}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Novel Architect 整本 JSON 校验、拼装与导入工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="初始化一本书的项目目录")
    p_init.add_argument("title", help="书名")
    p_init.add_argument("--root", default=str(DEFAULT_PROJECTS_ROOT), help="项目根目录")
    p_init.add_argument("--force", action="store_true", help="覆盖已存在初始模板")
    p_init.set_defaults(func=cmd_init)

    p_check = sub.add_parser("check", help="校验 00_meta.json 与所有 batches/*.json")
    p_check.add_argument("project_dir", help="项目目录路径")
    p_check.add_argument("--min-material", type=int, default=320, help="单章 material 预警字数下限")
    p_check.add_argument("--strict", action="store_true", help="把警告也视为失败")
    p_check.set_defaults(func=cmd_check)

    p_build = sub.add_parser("build", help="校验并输出 final_trial_book.json，可选直推 NovelCore")
    p_build.add_argument("project_dir", help="项目目录路径")
    p_build.add_argument("--out", default="final_trial_book.json", help="输出文件名")
    p_build.add_argument("--min-material", type=int, default=320, help="单章 material 预警字数下限")
    p_build.add_argument("--strict", action="store_true", help="把警告也视为失败")
    p_build.add_argument("--import", dest="do_import", action="store_true", help="拼装后导入本地 NovelCore")
    p_build.add_argument("--api", default=DEFAULT_API_BASE, help="NovelCore 后端 API 基址")
    p_build.set_defaults(func=cmd_build)

    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
