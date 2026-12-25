# -*- coding: utf-8 -*-
"""AI 学习台 —— 个人知识库 + 84 天每日学习计划 + 本地看板.

Usage:
    python tools/study.py today
    python tools/study.py done [read|practice|review|all]
    python tools/study.py note "今天的笔记"
    python tools/study.py feynman "费曼题的回答"
    python tools/study.py quiz B
    python tools/study.py minutes 120
    python tools/study.py status
    python tools/study.py review
    python tools/study.py search 上下文
    python tools/study.py serve
    python tools/study.py build
    python tools/study.py export
    python tools/study.py reset --yes
"""

import argparse
import datetime as dt
import json
import mimetypes
import os
import re
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

try:
    from mdrender import MarkdownRenderer, esc, esc_attr, first_heading, first_paragraph, strip_markdown
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from mdrender import MarkdownRenderer, esc, esc_attr, first_heading, first_paragraph, strip_markdown

try:
    import knowledge as kn
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import knowledge as kn

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


# --------------------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "ai-guide-main"
KB = ROOT / "knowledge-base"
PLAN_DIR = ROOT / "plan"
DASH = ROOT / "dashboard"
DATA = ROOT / "data"
DAILY = ROOT / "每日计划"
RECORDS = ROOT / "学习记录"
PROFILE_PATH = ROOT / "profile.json"
PROGRESS_PATH = DATA / "progress.json"
PLAN_PATH = PLAN_DIR / "plan.json"
TODAY_MD = ROOT / "今日计划.md"
SNAPSHOT_PATH = DASH / "data.js"

ROOT_MAP = {"repo": REPO, "kb": KB, "plan": DAILY, "root": ROOT, "vault": kn.VAULT_DIR}
READER_LABELS = {"repo": "原文精读", "kb": "知识库笔记", "plan": "每日计划", "root": "学习台文档", "vault": "知识容器归档"}

TASKS = ("read", "practice", "review")
TASK_LABELS = {"read": "精读", "practice": "动手", "review": "复盘"}
DEFAULT_REVIEW = "用 3 句话写下：今天学到的一个新概念、一个卡点、明天要做的第一件事。"

PHASE_GOALS = {
    "第一阶段 · 会用 AI 做出东西": "建立 AI 与 Vibe Coding 认知，选好工具，掌握心法、对话、上下文与排错，独立做出并上线 2 个作品。",
    "第二阶段 · 懂原理、能开发 AI 应用": "补上编程基础与 AI 原理，掌握 Agent、Harness、Loop 工作流，完成并上线 1 个 AI 应用。",
    "第三阶段 · 工程化、产品化、拿得出手": "全栈与工程化、安全与成本、产品与变现，完成毕设和作品集，形成长期学习节奏。",
}
PHASE_RANGES = {
    "第一阶段 · 会用 AI 做出东西": "第 1-4 周",
    "第二阶段 · 懂原理、能开发 AI 应用": "第 5-8 周",
    "第三阶段 · 工程化、产品化、拿得出手": "第 9-12 周",
}

VIDEO_COURSE = "https://bilibili.com/cheese/play/ss475098271"
VIDEO_COURSE_ALT = "https://ai.codefather.cn/course/2087008226460565505"
SOURCE_REPO = "https://github.com/liyupi/ai-guide"

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


# --------------------------------------------------------------------------- helpers
def now_iso():
    return dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def today_str():
    return dt.date.today().strftime("%Y-%m-%d")


def today_cn():
    d = dt.date.today()
    return "%d 年 %d 月 %d 日 · %s" % (d.year, d.month, d.day, WEEKDAYS[d.weekday()])


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except Exception:
        return default


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def load_profile():
    profile = read_json(PROFILE_PATH, {}) or {}
    defaults = {
        "name": "学习者",
        "background": "完全零基础",
        "daily_minutes": 120,
        "goal": "系统掌握 AI 知识与编程",
        "format": "本地网页看板 + 每日计划",
        "source_repo": SOURCE_REPO,
        "source_license": "CC BY-NC-SA 4.0",
        "video_course": VIDEO_COURSE,
        "video_course_alt": VIDEO_COURSE_ALT,
    }
    for k, v in defaults.items():
        profile.setdefault(k, v)
    return profile


# --------------------------------------------------------------------------- plan
def _normalize_quiz(day_no, quiz):
    q = dict(quiz)
    opts = list(q.get("options", []))
    ans = int(q.get("answer", 0))
    if len(opts) == 4 and 0 <= ans < 4:
        target = (day_no * 7 + 3) % 4
        shift = (target - ans) % 4
        if shift:
            opts = opts[-shift:] + opts[:-shift]
        ans = target
    q["options"] = opts
    q["answer"] = ans
    return q


def build_plan():
    """Read plan/week-*.json, validate, normalize and return the plan structure."""
    week_files = sorted(PLAN_DIR.glob("week-*.json"))
    if not week_files:
        raise RuntimeError("找不到计划文件：%s/week-*.json" % PLAN_DIR)
    weeks = []
    expected_day = 1
    phases = []
    for f in week_files:
        raw = json.loads(f.read_text(encoding="utf-8"))
        phase = raw.get("phase", "")
        if phase and phase not in phases:
            phases.append(phase)
        week = {
            "week": int(raw["week"]),
            "phase": phase,
            "phase_goal": PHASE_GOALS.get(phase, ""),
            "phase_range": PHASE_RANGES.get(phase, ""),
            "title": raw.get("title", ""),
            "theme": raw.get("theme", ""),
            "summary": raw.get("summary", ""),
            "days": [],
        }
        days = raw.get("days", [])
        if len(days) != 7:
            raise ValueError("week-%02d.json 应有 7 天，实际 %d 天" % (week["week"], len(days)))
        for d in days:
            day_no = int(d["day"])
            if day_no != expected_day:
                raise ValueError(
                    "日期序号不连续：期望第 %d 天，%s 里是第 %d 天" % (expected_day, f.name, day_no)
                )
            expected_day += 1
            day = dict(d)
            day["day"] = day_no
            day["phase"] = phase
            day["week"] = week["week"]
            day["week_title"] = week["title"]
            day["week_theme"] = week["theme"]
            day["phase_goal"] = week["phase_goal"]
            day["quiz"] = _normalize_quiz(day_no, d["quiz"])
            day["review_prompt"] = d.get("review") or DEFAULT_REVIEW
            day["read"] = list(d.get("read", []))
            day.setdefault("focus", "")
            day.setdefault("practice", "")
            day.setdefault("output", "")
            day.setdefault("feynman", "")
            week["days"].append(day)
        weeks.append(week)
    if expected_day - 1 != 84:
        raise ValueError("计划应为 84 天，实际 %d 天" % (expected_day - 1))

    phase_list = []
    for phase in phases:
        p_days = [d for w in weeks if w["phase"] == phase for d in w["days"]]
        phase_list.append(
            {
                "name": phase,
                "range": PHASE_RANGES.get(phase, ""),
                "goal": PHASE_GOALS.get(phase, ""),
                "total": len(p_days),
            }
        )
    meta = {
        "title": "AI 学习成长计划",
        "subtitle": "零基础 · 84 天 · 每天 2 小时 · 系统掌握 AI 与编程",
        "total_days": 84,
        "total_weeks": len(weeks),
        "daily_minutes": int(load_profile().get("daily_minutes", 120)),
        "phases": phase_list,
        "source_repo": SOURCE_REPO,
        "source_license": "CC BY-NC-SA 4.0",
        "video_course": VIDEO_COURSE,
        "video_course_alt": VIDEO_COURSE_ALT,
    }
    plan = {"meta": meta, "weeks": weeks}
    warnings = validate_plan(plan)
    if warnings:
        plan["meta"]["warnings"] = warnings
    return plan


def validate_plan(plan):
    warnings = []
    for w in plan["weeks"]:
        for d in w["days"]:
            for item in d["read"]:
                p = item.get("path", "")
                if p.startswith("@kb/"):
                    target = KB / p[4:]
                else:
                    target = REPO / p
                if not target.exists():
                    warnings.append("第 %d 天引用的文件不存在：%s" % (d["day"], p))
    return warnings


def load_plan(rebuild=False):
    week_files = sorted(PLAN_DIR.glob("week-*.json"))
    newest_week = max((f.stat().st_mtime for f in week_files), default=0)
    if not rebuild and PLAN_PATH.exists() and PLAN_PATH.stat().st_mtime >= newest_week:
        raw = read_json(PLAN_PATH)
        if raw and raw.get("weeks"):
            return raw
    plan = build_plan()
    write_json(PLAN_PATH, plan)
    return plan


def flat_days(plan):
    out = []
    for w in plan["weeks"]:
        for d in w["days"]:
            out.append(d)
    return out


def day_by_no(plan, n):
    for d in flat_days(plan):
        if d["day"] == n:
            return d
    raise KeyError("找不到第 %d 天" % n)


# --------------------------------------------------------------------------- progress
def load_progress():
    raw = read_json(PROGRESS_PATH, None)
    if not raw:
        raw = {"version": 1, "created_at": now_iso(), "days": {}}
    raw.setdefault("version", 1)
    raw.setdefault("created_at", now_iso())
    raw.setdefault("days", {})
    return raw


def save_progress(progress):
    write_json(PROGRESS_PATH, progress)


def ensure_day(progress, n):
    key = str(n)
    ds = progress["days"].setdefault(
        key,
        {
            "tasks": {t: False for t in TASKS},
            "quiz": {"choice": None, "correct": None},
            "note": "",
            "feynman": "",
            "minutes": None,
            "completed_at": None,
            "updated_at": None,
        },
    )
    ds.setdefault("tasks", {})
    for t in TASKS:
        ds["tasks"].setdefault(t, False)
    ds.setdefault("quiz", {"choice": None, "correct": None})
    ds["quiz"].setdefault("choice", None)
    ds["quiz"].setdefault("correct", None)
    ds.setdefault("note", "")
    ds.setdefault("feynman", "")
    ds.setdefault("minutes", None)
    ds.setdefault("completed_at", None)
    ds.setdefault("updated_at", None)
    return ds


def is_complete_ds(ds):
    tasks = ds.get("tasks", {})
    return all(bool(tasks.get(t, False)) for t in TASKS)


def _recompute(ds):
    done = is_complete_ds(ds)
    if done and not ds.get("completed_at"):
        ds["completed_at"] = today_str()
    elif not done:
        ds["completed_at"] = None
    ds["updated_at"] = now_iso()


def get_current_day(plan, progress):
    for n in range(1, 85):
        ds = progress["days"].get(str(n))
        if not ds or not is_complete_ds(ds):
            return n
    return 84


def compute_streak(progress):
    dates = set()
    for ds in progress["days"].values():
        if ds.get("completed_at") and is_complete_ds(ds):
            dates.add(ds["completed_at"])
    today = dt.date.today()
    cur = today if today.strftime("%Y-%m-%d") in dates else None
    if cur is None:
        yesterday = today - dt.timedelta(days=1)
        if yesterday.strftime("%Y-%m-%d") in dates:
            cur = yesterday
    streak = 0
    while cur is not None and cur.strftime("%Y-%m-%d") in dates:
        streak += 1
        cur -= dt.timedelta(days=1)
    return streak, len(dates)


def build_stats(plan, progress, profile):
    days = flat_days(plan)
    daily_minutes = int(profile.get("daily_minutes", 120))
    completed = 0
    tasks_done = 0
    quiz_answered = 0
    quiz_correct = 0
    minutes_total = 0
    notes_count = 0
    feynman_count = 0
    week_stats = []
    phase_stats = []
    for w in plan["weeks"]:
        wd = 0
        for d in w["days"]:
            ds = progress["days"].get(str(d["day"])) or {}
            if is_complete_ds(ds):
                wd += 1
                completed += 1
            tasks_done += sum(1 for t in TASKS if ds.get("tasks", {}).get(t))
            qz = ds.get("quiz") or {}
            if qz.get("choice") is not None:
                quiz_answered += 1
                if qz.get("correct"):
                    quiz_correct += 1
            if ds.get("note"):
                notes_count += 1
            if ds.get("feynman"):
                feynman_count += 1
            if ds.get("minutes"):
                minutes_total += int(ds["minutes"])
            elif is_complete_ds(ds):
                minutes_total += daily_minutes
        week_stats.append(
            {"week": w["week"], "title": w["title"], "theme": w["theme"], "done": wd, "total": 7}
        )
    for phase in plan["meta"].get("phases", []):
        pd = 0
        total = 0
        for w in plan["weeks"]:
            if w["phase"] == phase["name"]:
                total += 7
                for d in w["days"]:
                    ds = progress["days"].get(str(d["day"])) or {}
                    if is_complete_ds(ds):
                        pd += 1
        phase_stats.append(
            {"name": phase["name"], "range": phase.get("range", ""), "goal": phase.get("goal", ""), "done": pd, "total": total}
        )
    current = get_current_day(plan, progress)
    all_complete = completed >= 84
    streak, active_days = compute_streak(progress)
    return {
        "today": today_str(),
        "completed_days": completed,
        "total_days": 84,
        "current_day": current,
        "all_complete": all_complete,
        "streak": streak,
        "active_days": active_days,
        "tasks_done": tasks_done,
        "tasks_total": 84 * len(TASKS),
        "quiz_answered": quiz_answered,
        "quiz_correct": quiz_correct,
        "quiz_accuracy": int(round(quiz_correct * 100.0 / quiz_answered)) if quiz_answered else 0,
        "minutes_total": minutes_total,
        "notes_count": notes_count,
        "feynman_count": feynman_count,
        "weekly": week_stats,
        "phases": phase_stats,
    }


# --------------------------------------------------------------------------- actions
def apply_action(payload):
    action = str(payload.get("action", ""))
    plan = load_plan()
    progress = load_progress()
    profile = load_profile()

    if action == "reset_progress":
        progress = {"version": 1, "created_at": now_iso(), "days": {}}
        save_progress(progress)
        return build_state(plan=plan, progress=progress, profile=profile)

    try:
        n = int(payload.get("day") or get_current_day(plan, progress))
    except (TypeError, ValueError):
        n = get_current_day(plan, progress)
    n = max(1, min(84, n))
    ds = ensure_day(progress, n)

    if action == "toggle_task":
        task = str(payload.get("task"))
        if task not in TASKS:
            raise ValueError("未知任务类型：%s" % task)
        value = payload.get("value")
        ds["tasks"][task] = (not bool(ds["tasks"].get(task))) if value is None else bool(value)
        _recompute(ds)
    elif action == "complete_day":
        for t in TASKS:
            ds["tasks"][t] = True
        _recompute(ds)
    elif action == "reset_day":
        for t in TASKS:
            ds["tasks"][t] = False
        _recompute(ds)
    elif action == "set_note":
        ds["note"] = str(payload.get("text", ""))[:20000]
        ds["updated_at"] = now_iso()
    elif action == "set_feynman":
        ds["feynman"] = str(payload.get("text", ""))[:20000]
        ds["updated_at"] = now_iso()
    elif action == "answer_quiz":
        try:
            choice = int(payload.get("choice"))
        except (TypeError, ValueError):
            raise ValueError("无效的选项")
        day = day_by_no(plan, n)
        if choice < 0 or choice >= len(day["quiz"]["options"]):
            raise ValueError("选项超出范围")
        correct = choice == int(day["quiz"]["answer"])
        ds["quiz"] = {"choice": choice, "correct": correct}
        ds["updated_at"] = now_iso()
    elif action == "reset_quiz":
        ds["quiz"] = {"choice": None, "correct": None}
        ds["updated_at"] = now_iso()
    elif action == "set_minutes":
        try:
            minutes = int(payload.get("minutes"))
        except (TypeError, ValueError):
            minutes = 0
        ds["minutes"] = max(0, min(720, minutes)) if minutes else None
        ds["updated_at"] = now_iso()
    else:
        raise ValueError("未知操作：%s" % action)

    save_progress(progress)
    return build_state(plan=plan, progress=progress, profile=profile)


# --------------------------------------------------------------------------- knowledge base / search
def kb_index():
    items = []
    if not KB.exists():
        return items
    for p in sorted(KB.glob("*.md")):
        if p.name.lower() == "readme.md":
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        m = re.match(r"^(\d+)", p.name)
        items.append(
            {
                "file": p.name,
                "num": m.group(1) if m else "",
                "title": first_heading(text, p.stem),
                "summary": first_paragraph(text),
            }
        )
    return items


_SEARCH_CACHE = {"index": None, "lock": threading.Lock()}
_EXCLUDE_TOP = {"translations", ".vuepress", ".github", "node_modules", "产品服务", "image"}


def iter_docs():
    for p in sorted(KB.rglob("*.md")) if KB.exists() else []:
        if p.name.lower() == "readme.md":
            continue
        yield "kb", p, p.relative_to(KB).as_posix()
    for p in sorted(DAILY.glob("*.md")) if DAILY.exists() else []:
        yield "plan", p, p.name
    for p in sorted(ROOT.glob("*.md")):
        yield "root", p, p.name
    vault_dir = ROOT / "知识容器"
    if vault_dir.exists():
        for p in sorted(vault_dir.glob("*.md")):
            if p.name.lower() == "readme.md":
                continue
            yield "root", p, "知识容器/" + p.name
    if REPO.exists():
        for p in sorted(REPO.rglob("*.md")):
            rel = p.relative_to(REPO).as_posix()
            top = rel.split("/")[0]
            if top in _EXCLUDE_TOP:
                continue
            yield "repo", p, rel


def search_index():
    with _SEARCH_CACHE["lock"]:
        if _SEARCH_CACHE["index"] is not None:
            return _SEARCH_CACHE["index"]
        index = []
        for src, p, rel in iter_docs():
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            title = first_heading(text, p.stem)
            index.append(
                {
                    "src": src,
                    "path": rel,
                    "title": title,
                    "text": text,
                    "lower": text.lower(),
                    "title_lower": title.lower(),
                }
            )
        _SEARCH_CACHE["index"] = index
        return index


def search_docs(query, limit=20):
    raw = (query or "").strip()
    q = raw.lower()
    if not q:
        return []
    # For ASCII terms such as RAG / MCP / Agent, require a word start so that
    # "RAG" does not match "Dragon" or "storage". Chinese queries stay substring.
    ascii_query = bool(re.fullmatch(r"[a-z0-9][a-z0-9 _./+#-]*", q))

    def run(use_boundary):
        if use_boundary:
            pattern = re.compile(r"(?<![a-z0-9])" + re.escape(q))
        else:
            pattern = re.compile(re.escape(q))
        found = []
        for item in search_index():
            score = 0
            title_match = bool(pattern.search(item["title_lower"]))
            if title_match:
                score += 30
            if q in item["path"].lower():
                score += 10
            count = len(pattern.findall(item["lower"]))
            if count:
                score += min(count, 20) * 2
            if not score:
                continue
            m = pattern.search(item["lower"])
            snippet = ""
            if m:
                start = max(0, m.start() - 48)
                end = min(len(item["text"]), m.end() + 110)
                snippet = item["text"][start:end].replace("\n", " ")
                snippet = re.sub(r"\s+", " ", strip_markdown(snippet))
            score += max(0, 100 - len(item["path"])) // 100
            # Prefer curated notes and the original tutorial over generated daily plans.
            score += {"kb": 45, "repo": 10, "plan": -10, "root": 5}.get(item["src"], 0)
            found.append(
                {
                    "src": item["src"],
                    "path": item["path"],
                    "title": item["title"],
                    "snippet": snippet,
                    "score": score,
                }
            )
        found.sort(key=lambda r: (-r["score"], len(r["path"])))
        return found[:limit]

    results = run(ascii_query)
    if ascii_query and not results:
        results = run(False)
    return results


# --------------------------------------------------------------------------- state
def build_state(plan=None, progress=None, profile=None):
    plan = plan or load_plan()
    profile = profile or load_profile()
    progress = progress or load_progress()
    stats = build_stats(plan, progress, profile)
    return {
        "generated_at": now_iso(),
        "today": today_str(),
        "today_cn": today_cn(),
        "profile": profile,
        "meta": plan["meta"],
        "weeks": plan["weeks"],
        "days": flat_days(plan),
        "progress": progress,
        "stats": stats,
        "kb": kb_index(),
        "knowledge": kn.public_state(),
    }


def write_snapshot(state=None):
    state = state or build_state()
    DASH.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(
        "window.__STUDY_DATA__ = " + json.dumps(state, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )


# --------------------------------------------------------------------------- markdown output
def md_link(path, base=""):
    """Link for plan markdown -> repo file or KB note. base: '' for root files, '../' for 每日计划/."""
    if path.startswith("@kb/"):
        rel = path[4:]
        href = ("../knowledge-base/" + rel) if base else ("knowledge-base/" + rel)
        label = "知识库 · " + Path(rel).stem
    else:
        href = ("../ai-guide-main/" + path) if base else ("ai-guide-main/" + path)
        label = Path(path).stem
    return "[%s](<%s>)" % (label, href)


def _prev_days_for_review(n):
    out = []
    for step in (1, 3, 7):
        p = n - step
        if p >= 1:
            out.append(p)
    return out


def day_markdown(day, base="", plan=None):
    plan = plan or load_plan()
    lines = []
    lines.append("# 第 %d 天 · %s" % (day["day"], day["title"]))
    lines.append("")
    lines.append("> %s ｜ 第 %d 周 · %s" % (day["phase"], day["week"], day["week_title"]))
    lines.append("> 预计 %d 分钟 ｜ 主题：%s" % (int(load_profile().get("daily_minutes", 120)), day["week_theme"]))
    lines.append("")
    lines.append("## 今日目标")
    lines.append("")
    lines.append(day["focus"])
    lines.append("")
    lines.append("## 今日三件事")
    lines.append("")
    lines.append("- [ ] **精读**（约 50 分钟）")
    for item in day["read"]:
        focus = (" —— " + item["focus"]) if item.get("focus") else ""
        lines.append("  - %s%s" % (md_link(item["path"], base), focus))
    lines.append("- [ ] **动手**（约 50 分钟）")
    lines.append("  - %s" % day["practice"])
    lines.append("  - 交付物：%s" % day["output"])
    lines.append("- [ ] **复盘**（约 20 分钟）")
    lines.append("  - %s" % day["review_prompt"])
    lines.append("  - 费曼题：%s" % day["feynman"])
    lines.append("")
    lines.append("## 自测")
    lines.append("")
    lines.append("**%s**" % day["quiz"]["q"])
    lines.append("")
    for idx, opt in enumerate(day["quiz"]["options"]):
        lines.append("- %s. %s" % ("ABCD"[idx], opt))
    lines.append("")
    lines.append("## 自测答案（做完再看）")
    lines.append("")
    lines.append("> **答案：%s** %s" % ("ABCD"[day["quiz"]["answer"]], day["quiz"]["explain"]))
    lines.append("")
    lines.append("## 温故（间隔复习）")
    lines.append("")
    prevs = _prev_days_for_review(day["day"])
    if prevs:
        for p in prevs:
            pd = day_by_no(plan, p)
            lines.append("- 第 %d 天 · %s —— 重答费曼题：%s" % (p, pd["title"], pd["feynman"]))
    else:
        lines.append("- 这是第 1 天，暂无温故内容。")
    lines.append("")
    lines.append("## 今日打卡")
    lines.append("")
    lines.append("- 看板：双击 `启动学习看板.bat`，勾选今日三件事，做题并记录笔记。")
    lines.append("- 命令行：`python tools/study.py done`（全部完成）或 `done read`（只完成精读）。")
    lines.append("")
    return "\n".join(lines)


def write_daily_markdowns(plan=None):
    plan = plan or load_plan()
    DAILY.mkdir(parents=True, exist_ok=True)
    for day in flat_days(plan):
        (DAILY / ("第%02d天.md" % day["day"])).write_text(
            day_markdown(day, base="../", plan=plan), encoding="utf-8"
        )
    # index
    lines = ["# 每日计划索引", "", "> 84 天学习计划，每天约 2 小时。当前进度与打卡请打开看板。", ""]
    lines.append("| 周 | 主题 | 每日计划 |")
    lines.append("| --- | --- | --- |")
    for w in plan["weeks"]:
        links = " · ".join(
            "[第 %d 天](<./第%02d天.md>)" % (d["day"], d["day"]) for d in w["days"]
        )
        lines.append("| 第 %d 周 | %s | %s |" % (w["week"], w["title"], links))
    lines.append("")
    lines.append("返回：[学习台说明](<../README.md>) ｜ [学习地图](<../knowledge-base/00-学习地图.md>)")
    lines.append("")
    (DAILY / "README.md").write_text("\n".join(lines), encoding="utf-8")


def write_today_md(plan=None, progress=None):
    plan = plan or load_plan()
    progress = progress or load_progress()
    n = get_current_day(plan, progress)
    day = day_by_no(plan, n)
    text = day_markdown(day, base="", plan=plan)
    text = "> 今天：%s ｜ 第 %d 天 / 84 ｜ 打开看板开始学习：`启动学习看板.bat`\n\n" % (today_cn(), n) + text
    TODAY_MD.write_text(text, encoding="utf-8")
    return n, day


def export_notes_markdown(plan=None, progress=None, profile=None):
    plan = plan or load_plan()
    progress = progress or load_progress()
    profile = profile or load_profile()
    stats = build_stats(plan, progress, profile)
    lines = ["# 我的学习笔记", ""]
    lines.append("> 导出时间：%s" % now_iso())
    lines.append("> 计划：%s（%s）" % (plan["meta"]["title"], plan["meta"]["subtitle"]))
    lines.append("")
    lines.append("## 进度概览")
    lines.append("")
    lines.append("- 已完成：%d / 84 天" % stats["completed_days"])
    lines.append("- 连续打卡：%d 天（累计学习 %d 天）" % (stats["streak"], stats["active_days"]))
    lines.append("- 自测：答对 %d / %d 题（正确率 %d%%）" % (stats["quiz_correct"], stats["quiz_answered"], stats["quiz_accuracy"]))
    lines.append("- 累计投入：约 %.1f 小时" % (stats["minutes_total"] / 60.0))
    lines.append("")
    any_data = False
    for w in plan["weeks"]:
        week_lines = []
        for d in w["days"]:
            ds = progress["days"].get(str(d["day"]))
            if not ds:
                continue
            has = (
                any(ds.get("tasks", {}).values())
                or ds.get("note")
                or ds.get("feynman")
                or (ds.get("quiz") or {}).get("choice") is not None
                or ds.get("minutes")
            )
            if not has:
                continue
            any_data = True
            week_lines.append("### 第 %d 天 · %s" % (d["day"], d["title"]))
            week_lines.append("")
            lines_meta = []
            if ds.get("completed_at"):
                lines_meta.append("完成于 %s" % ds["completed_at"])
            if ds.get("minutes"):
                lines_meta.append("用时 %d 分钟" % int(ds["minutes"]))
            if lines_meta:
                week_lines.append("- " + " ｜ ".join(lines_meta))
            marks = " ｜ ".join(
                "%s %s" % (TASK_LABELS[t], "已完成" if ds.get("tasks", {}).get(t) else "未完成") for t in TASKS
            )
            week_lines.append("- 三件事：%s" % marks)
            qz = ds.get("quiz") or {}
            if qz.get("choice") is not None:
                q = d["quiz"]
                week_lines.append(
                    "- 自测：选择 %s，%s"
                    % ("ABCD"[qz["choice"]] if qz["choice"] < 4 else qz["choice"], "正确" if qz.get("correct") else "错误（正确答案 %s）" % "ABCD"[q["answer"]])
                )
            week_lines.append("- 费曼题：%s" % d["feynman"])
            if ds.get("feynman"):
                week_lines.append("")
                week_lines.append("  > 我的回答：" + ds["feynman"].replace("\n", "\n  > "))
            if ds.get("note"):
                week_lines.append("")
                week_lines.append("  > 笔记：" + ds["note"].replace("\n", "\n  > "))
            week_lines.append("")
        if week_lines:
            lines.append("## 第 %d 周 · %s" % (w["week"], w["title"]))
            lines.append("")
            lines.extend(week_lines)
    if not any_data:
        lines.append("还没有学习记录。打开看板完成第 1 天，或运行 `python tools/study.py done` 开始打卡。")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("> 来源：程序员鱼皮《Vibe Coding 零基础入门教程》（<https://github.com/liyupi/ai-guide>），CC BY-NC-SA 4.0；本文件为个人学习记录，非商业用途。")
    lines.append("")
    return "\n".join(lines)


def write_export(plan=None, progress=None, profile=None):
    RECORDS.mkdir(parents=True, exist_ok=True)
    text = export_notes_markdown(plan, progress, profile)
    path = RECORDS / "我的学习笔记.md"
    path.write_text(text, encoding="utf-8")
    return path


# --------------------------------------------------------------------------- reader
def map_abs_path(path):
    p = Path(path).resolve()
    for src in ("kb", "repo", "plan", "root", "vault"):
        root = ROOT_MAP[src].resolve()
        try:
            rel = p.relative_to(root)
            return src, rel.as_posix()
        except ValueError:
            continue
    return None


def resolve_view_path(src, rel):
    root = ROOT_MAP.get(src)
    if root is None:
        raise FileNotFoundError("未知来源")
    p = (root / rel).resolve()
    try:
        p.relative_to(root.resolve())
    except ValueError:
        raise PermissionError("路径越界")
    if not p.exists() or not p.is_file():
        raise FileNotFoundError("文件不存在：%s" % rel)
    return p


def make_resolvers(src, rel):
    root = ROOT_MAP[src]
    cur_dir = (root / rel).resolve().parent

    def resolve_link(url):
        url = (url or "").strip()
        if not url:
            return None
        if url.startswith("#"):
            return url
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url):
            if re.match(r"^(https?://|mailto:)", url, re.I):
                return url
            return None
        clean = url.split("#")[0]
        if not clean:
            return url
        path_part = unquote(clean)
        target = Path(path_part) if path_part.startswith("/") else (cur_dir / path_part)
        target = target.resolve()
        mapped = map_abs_path(target)
        if not mapped or not target.exists() or not target.is_file():
            return None
        msrc, mrel = mapped
        suffix = target.suffix.lower()
        if suffix in (".md", ".markdown"):
            return "/view?src=%s&path=%s" % (msrc, quote(mrel))
        return "/raw?src=%s&path=%s" % (msrc, quote(mrel))

    def resolve_image(url):
        url = (url or "").strip()
        if not url:
            return None
        if re.match(r"^(https?:)?//", url, re.I):
            return url
        if url.startswith("data:"):
            return url
        clean = unquote(url.split("#")[0].split("?")[0])
        target = (cur_dir / clean).resolve()
        mapped = map_abs_path(target)
        if mapped and target.exists() and target.is_file():
            return "/raw?src=%s&path=%s" % (mapped[0], quote(mapped[1]))
        return None

    return resolve_link, resolve_image


def _rewrite_wikilinks(text, current_path):
    """Turn [[概念名]] wikilinks in vault archives into relative Markdown links."""
    try:
        store = kn.load_store()
    except Exception:
        return text
    name_map = {}
    for c in store.get("concepts", {}).values():
        file_rel = c.get("file")
        if not file_rel:
            continue
        for name in [c.get("name", "")] + list(c.get("aliases", []) or []):
            if name:
                name_map.setdefault(str(name), file_rel)

    def repl(m):
        name = m.group(1).strip()
        label = (m.group(2) or name).strip()
        file_rel = name_map.get(name)
        if not file_rel:
            return m.group(0)
        target = (kn.VAULT_DIR / file_rel).resolve()
        if not target.exists():
            return m.group(0)
        rel = os.path.relpath(str(target), str(current_path.parent)).replace("\\", "/")
        return "[%s](<%s>)" % (label, rel)

    return re.sub(r"\[\[([^\[\]|#]+)(?:\|([^\[\]]+))?\]\]", repl, text)


def render_reader_page(src, rel):
    p = resolve_view_path(src, rel)
    text = p.read_text(encoding="utf-8", errors="replace")
    if src == "vault":
        text = _rewrite_wikilinks(text, p)
    resolve_link, resolve_image = make_resolvers(src, rel)
    renderer = MarkdownRenderer(resolve_link, resolve_image)
    body = renderer.render(text)
    title = first_heading(text, p.stem)
    if "<h1" not in body:
        body = "<h1>%s</h1>\n%s" % (esc(title), body)
    plain = re.sub(r"\s+", "", strip_markdown(text))
    words = len(plain)
    mins = max(1, int(round(words / 420.0)))
    label = READER_LABELS.get(src, "文档")

    toc_parts = []
    for level, hid, label_text in renderer.toc:
        toc_parts.append(
            '<a class="toc-l%d" href="#%s">%s</a>' % (level, hid, esc(label_text))
        )
    toc_html = "\n".join(toc_parts)

    if src == "repo":
        gh = "https://github.com/liyupi/ai-guide/blob/main/" + quote(rel)
        footer = (
            '<div class="r-source">原文：<a href="%s" target="_blank" rel="noopener noreferrer">GitHub · liyupi/ai-guide</a>'
            " · 作者：程序员鱼皮 · 许可：CC BY-NC-SA 4.0（仅限个人学习使用）</div>" % gh
        )
    elif src == "kb":
        footer = '<div class="r-source">本页为个人学习提炼笔记，原文与完整配图请阅读文末「原文精读」链接。</div>'
    elif src == "vault":
        footer = '<div class="r-source">本页由「知识容器」自动归档生成；请在看板里编辑，直接改本文件会在下次同步时被覆盖。</div>'
    elif src == "plan":
        footer = '<div class="r-source">由本学习系统根据 84 天计划自动生成。打开看板可自动记录进度与笔记。</div>'
    else:
        footer = ""

    layout_cls = "r-layout" if toc_parts else "r-layout no-toc"
    toc_aside = ""
    if toc_parts:
        toc_aside = '<aside class="r-toc"><div class="r-toc-title">本页目录</div><nav>%s</nav></aside>' % toc_html
    elif src == "root":
        toc_aside = ""

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="referrer" content="no-referrer">
<title>{esc(title)} · AI 学习台</title>
<script>(function(){{try{{var t=localStorage.getItem('study.theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="/reader.css">
</head>
<body>
<div class="reading-progress"><span id="reading-progress-bar"></span></div>
<header class="r-topbar">
  <a class="r-back" href="/#/today"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M15 18l-6-6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>返回学习台</a>
  <div class="r-crumb"><span class="r-badge">{esc(label)}</span><span class="r-path">{esc(rel)}</span></div>
  <div class="r-actions"><span class="r-meta">{words} 字 · 约 {mins} 分钟</span><button class="r-btn" id="theme-toggle" type="button" aria-label="切换深浅色">切换主题</button></div>
</header>
<main class="{layout_cls}">
  <article class="r-doc">
    {body}
    {footer}
  </article>
  {toc_aside}
</main>
<div class="r-bottom"><a class="r-back" href="/#/today">返回学习台继续今天的学习</a></div>
<script src="/reader.js"></script>
</body>
</html>
"""
    return page


def reader_error_page(message):
    return f"""<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow, noarchive"><title>无法打开 · AI 学习台</title><link rel="stylesheet" href="/reader.css"></head>
<body><main class="r-layout"><article class="r-doc"><h1>无法打开这个文档</h1><p>{esc(message)}</p><p><a href="/#/today">返回学习台</a></p></article></main></body>
</html>"""


# --------------------------------------------------------------------------- HTTP server
STATIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/styles.css": "styles.css",
    "/reader.css": "reader.css",
    "/reader.js": "reader.js",
    "/data.js": "data.js",
}

LOCK = threading.Lock()


class StudyServer(ThreadingHTTPServer):
    """ThreadingHTTPServer that ignores noisy disconnect tracebacks from closed tabs."""

    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, BrokenPipeError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)


class StudyHandler(BaseHTTPRequestHandler):
    server_version = "StudyDesk/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("STUDY_VERBOSE"):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # ------------------------------ helpers
    def _send_bytes(self, data, ctype, status=200, download_name=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        # 本地看板与阅读页默认不参与搜索引擎索引；如部署到公网，请保持该头并配置 robots.txt
        self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
        if download_name:
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % download_name)
        self.end_headers()
        self.wfile.write(data)

    def _send_text(self, text, ctype="text/html; charset=utf-8", status=200, download_name=None):
        self._send_bytes(text.encode("utf-8"), ctype, status, download_name)

    def _send_json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send_bytes(data, "application/json; charset=utf-8", status)

    def _not_found(self, message="页面不存在"):
        self._send_text(reader_error_page(message), status=404)

    # ------------------------------ GET
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        try:
            if path in STATIC_FILES:
                self._serve_static(STATIC_FILES[path])
                return
            if path == "/favicon.ico":
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if path == "/robots.txt":
                self._send_text("User-agent: *\nDisallow: /\n", "text/plain; charset=utf-8")
                return
            if path == "/api/state":
                with LOCK:
                    state = build_state()
                self._send_json(state)
                return
            if path == "/api/search":
                q = qs.get("q", [""])[0]
                self._send_json({"query": q, "results": search_docs(q)})
                return
            if path == "/api/kn/export":
                try:
                    kn.write_export()
                except Exception:
                    pass
                self._send_text(
                    kn.export_markdown_text(),
                    "text/markdown; charset=utf-8",
                    download_name="knowledge-container.md",
                )
                return
            if path.startswith("/kn-media/"):
                name = unquote(path[len("/kn-media/"):])
                try:
                    file_path = kn.resolve_media(name)
                except kn.KnowledgeError:
                    self._not_found("图片不存在")
                    return
                ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
                self._send_bytes(file_path.read_bytes(), ctype)
                return
            if path == "/api/export":
                md = export_notes_markdown()
                write_export()
                self._send_text(md, "text/markdown; charset=utf-8", download_name="study-notes.md")
                return
            if path == "/view":
                src = qs.get("src", ["repo"])[0]
                rel = qs.get("path", [""])[0]
                try:
                    html_page = render_reader_page(src, rel)
                except FileNotFoundError as exc:
                    self._not_found(str(exc))
                    return
                except PermissionError:
                    self._not_found("无权访问该路径")
                    return
                self._send_text(html_page)
                return
            if path == "/raw":
                src = qs.get("src", ["repo"])[0]
                rel = qs.get("path", [""])[0]
                try:
                    file_path = resolve_view_path(src, rel)
                except (FileNotFoundError, PermissionError):
                    self._not_found("文件不存在")
                    return
                ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
                self._send_bytes(file_path.read_bytes(), ctype)
                return
            self._not_found()
        except BrokenPipeError:
            pass
        except Exception as exc:  # pragma: no cover
            self._send_text(reader_error_page("服务器出错：%s" % exc), status=500)

    def _serve_static(self, name):
        file_path = DASH / name
        if not file_path.exists():
            self._not_found("界面文件尚未生成：%s" % name)
            return
        ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        if name.endswith((".html", ".js", ".css")):
            ctype = ctype + "; charset=utf-8"
        self._send_bytes(file_path.read_bytes(), ctype)

    # ------------------------------ POST
    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/action":
            self._send_json({"ok": False, "error": "not found"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(length, 14_000_000)) if length else b"{}"
            payload = json.loads(body.decode("utf-8") or "{}")
            action = str(payload.get("action", ""))
            if action.startswith("kn_"):
                with LOCK:
                    result = kn.handle_action(payload)
                    state = build_state()
                self._send_json({"ok": True, "state": state, "result": result})
                return
            with LOCK:
                state = apply_action(payload)
            self._send_json({"ok": True, "state": state})
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, 400)


def open_browser_later(url, delay=0.9):
    def _open():
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=_open, daemon=True).start()


# --------------------------------------------------------------------------- CLI commands
def cmd_today(args):
    plan = load_plan()
    if args.day:
        n = max(1, min(84, int(args.day)))
        day = day_by_no(plan, n)
        print(day_markdown(day, base="", plan=plan))
        return 0
    write_today_md(plan)
    write_snapshot()
    write_daily_markdowns(plan)
    print(TODAY_MD.read_text(encoding="utf-8"))
    return 0


def _print_status(state=None):
    state = state or build_state()
    st = state["stats"]
    cur = next(d for d in state["days"] if d["day"] == st["current_day"])
    print("")
    print("AI 学习台 · %s" % state["today_cn"])
    print("当前：第 %d 天 / 84 · %s" % (cur["day"], cur["title"]))
    print("进度：已完成 %d 天 ｜ 连续打卡 %d 天 ｜ 累计约 %.1f 小时" % (st["completed_days"], st["streak"], st["minutes_total"] / 60.0))
    print("自测：答对 %d / %d（%d%%）" % (st["quiz_correct"], st["quiz_answered"], st["quiz_accuracy"]))
    print("")


def cmd_done(args):
    plan = load_plan()
    progress = load_progress()
    target = int(args.day) if args.day else get_current_day(plan, progress)
    target = max(1, min(84, target))
    payload = {"action": "complete_day" if args.task == "all" else "toggle_task", "value": True, "day": target}
    if args.task != "all":
        payload["task"] = args.task
    state = apply_action(payload)
    st = state["stats"]
    ds = state["progress"]["days"].get(str(target), {})
    marks = " ".join("%s:%s" % (TASK_LABELS[t], "是" if ds.get("tasks", {}).get(t) else "否") for t in TASKS)
    print("已更新第 %d 天：%s" % (target, marks))
    if ds.get("completed_at"):
        print("第 %d 天完成，打卡日期 %s。连续打卡 %d 天。" % (target, ds["completed_at"], st["streak"]))
        if not st["all_complete"]:
            nxt = next(d for d in state["days"] if d["day"] == st["current_day"])
            print("下一天：第 %d 天 · %s" % (nxt["day"], nxt["title"]))
    write_today_md()
    write_snapshot(state)
    return 0


def cmd_undo(args):
    payload = {"action": "toggle_task", "value": False, "task": args.task}
    if args.day:
        payload["day"] = args.day
    state = apply_action(payload)
    n = int(args.day or state["stats"]["current_day"])
    print("已取消第 %d 天的「%s」完成标记。" % (n, TASK_LABELS[args.task]))
    write_today_md()
    write_snapshot(state)
    return 0


def _current_or_day(args, plan=None, progress=None):
    plan = plan or load_plan()
    progress = progress or load_progress()
    return int(args.day) if getattr(args, "day", None) else get_current_day(plan, progress)


def cmd_note(args):
    plan = load_plan()
    n = _current_or_day(args, plan)
    ds = ensure_day(load_progress(), n)
    text = " ".join(args.text).strip()
    if not text:
        print("笔记为空，未保存。")
        return 1
    payload = {"action": "set_note", "day": n}
    if args.set:
        payload["text"] = text
    else:
        payload["text"] = (ds.get("note", "") + ("\n" if ds.get("note") else "") + text)
    state = apply_action(payload)
    print("已保存第 %d 天笔记（%d 字）。" % (n, len(payload["text"])))
    write_today_md()
    write_snapshot(state)
    return 0


def cmd_feynman(args):
    plan = load_plan()
    n = _current_or_day(args, plan)
    text = " ".join(args.text).strip()
    if not text:
        print("回答为空，未保存。")
        return 1
    state = apply_action({"action": "set_feynman", "day": n, "text": text})
    print("已保存第 %d 天费曼题回答（%d 字）。" % (n, len(text)))
    write_today_md()
    write_snapshot(state)
    return 0


def cmd_quiz(args):
    plan = load_plan()
    progress = load_progress()
    n = _current_or_day(args, plan, progress)
    day = day_by_no(plan, n)
    raw = str(args.choice).strip().upper()
    mapping = {"A": 0, "B": 1, "C": 2, "D": 3}
    if raw in mapping:
        choice = mapping[raw]
    elif raw.isdigit():
        choice = int(raw) - 1
    else:
        print("请输入 A / B / C / D 或 1-4。")
        return 1
    state = apply_action({"action": "answer_quiz", "day": n, "choice": choice})
    correct = choice == day["quiz"]["answer"]
    print("第 %d 天自测：你的选择 %s，%s" % (n, "ABCD"[choice], "正确" if correct else "错误"))
    if not correct:
        print("正确答案：%s" % "ABCD"[day["quiz"]["answer"]])
    print("解析：%s" % day["quiz"]["explain"])
    write_today_md()
    write_snapshot(state)
    return 0


def cmd_minutes(args):
    plan = load_plan()
    n = _current_or_day(args, plan)
    state = apply_action({"action": "set_minutes", "day": n, "minutes": args.minutes})
    print("第 %d 天实际用时已记录为 %d 分钟。" % (n, args.minutes))
    write_today_md()
    write_snapshot(state)
    return 0


def cmd_status(args):
    state = build_state()
    _print_status(state)
    print("各周进度：")
    for w in state["stats"]["weekly"]:
        bar = "#" * w["done"] + "." * (w["total"] - w["done"])
        mark = " ← 当前" if w["week"] == ((state["stats"]["current_day"] - 1) // 7 + 1) else ""
        print("  第 %2d 周 [%s] %d/7  %s%s" % (w["week"], bar, w["done"], w["title"], mark))
    return 0


def cmd_review(args):
    plan = load_plan()
    progress = load_progress()
    n = get_current_day(plan, progress)
    print("第 %d 天的温故清单（间隔复习）：" % n)
    found = False
    for p in _prev_days_for_review(n):
        pd = day_by_no(plan, p)
        ds = progress["days"].get(str(p)) or {}
        if ds.get("feynman"):
            found = True
            print("\n[第 %d 天 · %s]" % (p, pd["title"]))
            print("  费曼题：%s" % pd["feynman"])
            print("  当时的回答：%s" % ds["feynman"])
        elif is_complete_ds(ds):
            found = True
            print("\n[第 %d 天 · %s]" % (p, pd["title"]))
            print("  费曼题：%s" % pd["feynman"])
    if not found:
        print("暂无：前几天还没有完成记录。先完成今天的任务吧。")
    print("\n小提示：合上笔记，先自己回答，再对照当时的回答。")
    return 0


def cmd_search(args):
    query = " ".join(args.query)
    results = search_docs(query)
    if not results:
        print("没有找到与「%s」相关的内容。" % query)
        return 0
    print("找到 %d 条结果：" % len(results))
    for i, r in enumerate(results, 1):
        print("\n%d. %s  [%s]" % (i, r["title"], {"repo": "原文", "kb": "知识库", "plan": "每日计划", "root": "文档"}[r["src"]]))
        print("   %s/%s" % (r["src"], r["path"]))
        if r["snippet"]:
            print("   %s" % r["snippet"])
    print("\n在看板「知识库」页搜索可以直接点击打开。")
    return 0


def cmd_build(args):
    plan = load_plan(rebuild=True)
    write_daily_markdowns(plan)
    n, _ = write_today_md(plan)
    write_export(plan)
    state = build_state(plan=plan)
    write_snapshot(state)
    try:
        kn.write_export()
        knowledge_line = str(kn.EXPORT_PATH)
    except Exception:
        knowledge_line = "（知识容器导出失败，请检查 data/knowledge.json）"
    warnings = plan["meta"].get("warnings", [])
    print("构建完成：")
    print("  - 计划：84 天 / 12 周（%s）" % PLAN_PATH)
    print("  - 每日计划：%s（第 1-84 天）" % DAILY)
    print("  - 今日计划：%s（当前第 %d 天）" % (TODAY_MD, n))
    print("  - 看板数据：%s" % SNAPSHOT_PATH)
    print("  - 笔记导出：%s" % (RECORDS / "我的学习笔记.md"))
    print("  - 知识容器：%s" % knowledge_line)
    if warnings:
        print("  - 注意：有 %d 条阅读链接失效，请检查：" % len(warnings))
        for w in warnings[:10]:
            print("      " + w)
    else:
        print("  - 链接校验：全部通过")
    return 0


def cmd_export(args):
    path = write_export()
    print("已导出学习笔记：%s" % path)
    return 0


def cmd_reset(args):
    if not args.yes:
        try:
            answer = input("确定要清空全部学习进度、笔记和自测记录吗？输入 yes 确认：")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("yes", "y"):
            print("已取消。")
            return 0
    state = apply_action({"action": "reset_progress"})
    write_today_md()
    write_export()
    write_snapshot(state)
    print("已重置进度，回到第 1 天。")
    return 0


# --------------------------------------------------------------------------- CLI: 知识容器
def _kb_name(args):
    return " ".join(getattr(args, "name", []) or []).strip()


def _kb_sync():
    try:
        write_snapshot(build_state())
    except Exception:
        pass


def cmd_kb_add(args):
    payload = {
        "action": "kn_add",
        "name": _kb_name(args),
        "note": args.note or "",
        "auto_expand": not args.no_expand,
        "depth": args.depth,
    }
    result = kn.handle_action(payload)
    _kb_sync()
    print(result.get("message", "已放入容器。"))
    return 0


def cmd_kb_expand(args):
    result = kn.handle_action({"action": "kn_expand", "name": _kb_name(args), "depth": args.depth})
    _kb_sync()
    print(result.get("message", "已展开。"))
    return 0


def cmd_kb_ai(args):
    result = kn.handle_action({"action": "kn_ai_expand", "name": _kb_name(args)})
    _kb_sync()
    print(result.get("message", "AI 扩展完成。"))
    return 0


def cmd_kb_list(args):
    store = kn.load_store()
    if not store["concepts"]:
        print("知识容器还是空的。放入第一个概念：python tools/study.py kb add \"技术栈\"")
        return 0
    order = {name: i for i, name in enumerate(kn.CATEGORIES)}
    concepts = sorted(
        store["concepts"].values(),
        key=lambda c: (order.get(c.get("category") or "未分类", 99), c.get("name", "")),
    )
    current = None
    shown = 0
    for c in concepts:
        cat = c.get("category") or "未分类"
        if args.category and cat != args.category:
            continue
        if cat != current:
            print("\n【%s】" % cat)
            current = cat
        shown += 1
        level = max(0, min(3, int(c.get("mastery") or 0)))
        marks = "●" * level + "○" * (3 - level)
        bits = [c.get("summary", "")[:42]]
        if c.get("auto"):
            bits.append("自动衍生")
        if c.get("ai_filled"):
            bits.append("AI 提炼")
        if c.get("links"):
            bits.append("链接")
        if c.get("images"):
            bits.append("图片")
        print("  %s %s — %s" % (marks, c.get("name", ""), " ｜ ".join([b for b in bits if b])))
    print("\n共 %d 个概念（展示 %d 个）。看详情：kb show \"概念名\"；展开：kb expand \"概念名\"" % (len(store["concepts"]), shown))
    return 0


def cmd_kb_show(args):
    store = kn.load_store()
    name = _kb_name(args)
    cid = kn.find_concept(store, name)
    if not cid:
        print("找不到这个概念：%s" % name)
        return 1
    print(kn.concept_line(store, cid))
    pending, pending_deep = kn._pending_counts(store, cid)
    if pending or pending_deep:
        print("  可继续衍生：直接 %d 个 / 两层 %d 个（kb expand \"%s\" [--depth 2]）" % (pending, pending_deep, name))
    if store["concepts"][cid].get("kb"):
        print("  配套章节：knowledge-base/%s" % store["concepts"][cid]["kb"])
    return 0


def cmd_kb_export(args):
    path = kn.write_export()
    print("已导出知识容器：%s" % path)
    return 0


def cmd_kb_config(args):
    before = kn.ai_status()
    if args.clear:
        status = kn.save_ai_config(clear=True)
        print("已清除 AI 配置。自动扩展将只使用内置概念图谱。")
        return 0
    status = kn.save_ai_config(base_url=args.base_url, model=args.model, api_key=args.api_key)
    print("AI 接口地址：%s" % status.get("base_url"))
    print("模型：%s" % status.get("model"))
    print("API Key：%s" % ("已配置" if status.get("configured") else "未配置"))
    print("配置文件：%s" % kn.AI_CONFIG_PATH)
    if not before.get("configured") and status.get("configured"):
        print("提示：现在可以用 kb add / kb ai 让 AI 自动扩展任意概念；请妥善保管 data/ai_config.json。")
    return 0


def cmd_serve(args):
    plan = load_plan()
    write_daily_markdowns(plan)
    n, _ = write_today_md(plan)
    state = build_state(plan=plan)
    write_snapshot(state)
    try:
        kn.write_export()
    except Exception:
        pass
    port = int(args.port)
    httpd = None
    actual = port
    for p in range(port, port + 10):
        try:
            httpd = StudyServer(("127.0.0.1", p), StudyHandler)
            actual = p
            break
        except OSError:
            continue
    if httpd is None:
        print("端口 %d-%d 都被占用，请用 --port 换一个端口。" % (port, port + 9))
        return 1
    url = "http://127.0.0.1:%d/" % actual
    print("AI 学习台已启动：%s" % url)
    print("当前第 %d 天；按 Ctrl+C 停止服务。" % n)
    print("（仅监听本机 127.0.0.1，不会暴露到局域网）")
    if not args.no_open:
        open_browser_later(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        httpd.server_close()
    return 0


# --------------------------------------------------------------------------- argparse
def build_parser():
    parser = argparse.ArgumentParser(
        prog="study.py",
        description="AI 学习台：个人知识库 + 84 天每日学习计划 + 本地看板",
    )
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("today", help="显示今日学习计划（并刷新 今日计划.md）")
    p.add_argument("--day", type=int, default=None, help="查看指定天数")
    p.set_defaults(func=cmd_today)

    p = sub.add_parser("done", help="打卡：完成任务（默认全部）")
    p.add_argument("task", nargs="?", default="all", choices=["all", "read", "practice", "review"], help="要完成的任务")
    p.add_argument("--day", type=int, default=None)
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("undo", help="取消某个任务的完成状态")
    p.add_argument("task", choices=["read", "practice", "review"])
    p.add_argument("--day", type=int, default=None)
    p.set_defaults(func=cmd_undo)

    p = sub.add_parser("note", help="追加一条今日笔记（--set 则覆盖）")
    p.add_argument("text", nargs="+")
    p.add_argument("--day", type=int, default=None)
    p.add_argument("--set", action="store_true", help="覆盖原有笔记")
    p.set_defaults(func=cmd_note)

    p = sub.add_parser("feynman", help="保存今日费曼题回答")
    p.add_argument("text", nargs="+")
    p.add_argument("--day", type=int, default=None)
    p.set_defaults(func=cmd_feynman)

    p = sub.add_parser("quiz", help="回答今日自测题，例如：quiz B")
    p.add_argument("choice", help="A/B/C/D 或 1-4")
    p.add_argument("--day", type=int, default=None)
    p.set_defaults(func=cmd_quiz)

    p = sub.add_parser("minutes", help="记录今日实际用时")
    p.add_argument("minutes", type=int)
    p.add_argument("--day", type=int, default=None)
    p.set_defaults(func=cmd_minutes)

    p = sub.add_parser("status", help="查看学习进度与各周统计")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("review", help="查看今日间隔复习（温故）清单")
    p.set_defaults(func=cmd_review)

    p = sub.add_parser("search", help="在知识库和原文中搜索")
    p.add_argument("query", nargs="+")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("serve", help="启动本地学习看板")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("build", help="重建计划、每日 Markdown、笔记导出与看板快照")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("export", help="导出我的学习笔记 Markdown")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("reset", help="清空学习进度（需确认）")
    p.add_argument("--yes", action="store_true", help="跳过确认")
    p.set_defaults(func=cmd_reset)

    p = sub.add_parser("kb", help="知识容器：放入概念/链接/图片，自动扩展与导出")
    kb_sub = p.add_subparsers(dest="kb_cmd")

    q = kb_sub.add_parser("add", help="放入一个概念，或粘贴链接（自动分类并扩展）")
    q.add_argument("name", nargs="+", help="概念名，或 https:// 链接")
    q.add_argument("--note", default="", help="用你自己的话记一句")
    q.add_argument("--no-expand", action="store_true", help="只放入，不自动扩展")
    q.add_argument("--depth", type=int, default=1, choices=[1, 2], help="自动扩展层数（默认 1）")
    q.set_defaults(func=cmd_kb_add)

    q = kb_sub.add_parser("expand", help="继续衍生一个概念的关联概念")
    q.add_argument("name", nargs="+", help="概念名或 id")
    q.add_argument("--depth", type=int, default=1, choices=[1, 2], help="展开层数（默认 1；2 为深度衍生）")
    q.set_defaults(func=cmd_kb_expand)

    q = kb_sub.add_parser("ai", help="用 AI 深化/识图/精炼一个概念（需先配置 AI）")
    q.add_argument("name", nargs="+", help="概念名或 id")
    q.set_defaults(func=cmd_kb_ai)

    q = kb_sub.add_parser("list", help="查看容器里的概念")
    q.add_argument("--category", default="", help="只看某个分类，如：编程基础")
    q.set_defaults(func=cmd_kb_list)

    q = kb_sub.add_parser("show", help="查看一个概念卡片")
    q.add_argument("name", nargs="+", help="概念名或 id")
    q.set_defaults(func=cmd_kb_show)

    q = kb_sub.add_parser("export", help="导出 知识容器/我的知识容器.md")
    q.set_defaults(func=cmd_kb_export)

    q = kb_sub.add_parser("config", help="配置 AI 扩展（OpenAI 兼容接口）")
    q.add_argument("--base-url", default=None, help="例如 https://api.deepseek.com/v1")
    q.add_argument("--model", default=None, help="例如 deepseek-chat")
    q.add_argument("--api-key", default=None, help="API Key（只保存在本机 data/ai_config.json）")
    q.add_argument("--clear", action="store_true", help="清除 AI 配置")
    q.set_defaults(func=cmd_kb_config)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "cmd", None):
        parser.print_help()
        return 0
    try:
        return args.func(args) or 0
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130
    except Exception as exc:
        print("出错了：%s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
