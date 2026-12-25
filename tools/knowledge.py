# -*- coding: utf-8 -*-
"""知识容器 · 引擎。

把“今天新学到的概念”放进容器，自动展开成一张可复习的知识网：

- data/knowledge.json   容器数据（概念卡片 + 关系）
- 知识容器/我的知识容器.md  自动导出，方便用 Obsidian / Typora 阅读
- 知识容器/媒体/         图片知识点
- 数据目录/ai_config.json 可选的 OpenAI 兼容接口配置

设计原则：
1. 不联网也能用：内置概念图谱（knowledge_seeds.py）+ 关键词自动分类。
2. 配置 AI 后可以自动扩展任意概念（链接正文提炼 / 图片识图 / 词条深化）。
3. 用户写下的“我的理解”永远保留；内置内容只作为起点。
"""

import base64
import datetime as dt
import hashlib
import json
import os
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

try:
    from knowledge_seeds import (
        SEED_CONCEPTS,
        SEED_EDGES,
        CATEGORIES,
        REL_LABELS,
        REL_LABELS_IN,
        CATEGORY_KEYWORDS,
        MENTION_EXCLUDE,
    )
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from knowledge_seeds import (
        SEED_CONCEPTS,
        SEED_EDGES,
        CATEGORIES,
        REL_LABELS,
        REL_LABELS_IN,
        CATEGORY_KEYWORDS,
        MENTION_EXCLUDE,
    )


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
STORE_PATH = DATA_DIR / "knowledge.json"
AI_CONFIG_PATH = DATA_DIR / "ai_config.json"
VAULT_DIR = ROOT / "知识容器"
MEDIA_DIR = VAULT_DIR / "媒体"
VAULT_CLASS_DIR = VAULT_DIR / "分类"
ARCHIVE_DIR = VAULT_DIR / "归档"
EXPORT_PATH = VAULT_DIR / "我的知识容器.md"
VAULT_README = VAULT_DIR / "README.md"

DEFAULT_AI = {
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    "api_key": "",
    "timeout": 60,
}

MASTERY_LABELS = ["新学", "理解了", "会用了", "能讲清楚"]

SOURCE_LABELS = {
    "seed": "内置词条",
    "ai": "AI 扩展",
    "manual": "手动添加",
    "link": "链接收藏",
    "image": "图片笔记",
}


class KnowledgeError(Exception):
    """面向用户的错误（信息会直接展示在界面 / 终端）。"""


# --------------------------------------------------------------------------- 时间 / 读写
def _now():
    return dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except Exception:
        return default


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _clean_name(value):
    text = str(value or "").strip()
    text = re.sub(r"\s+", " ", text)
    text = text.strip(" \t\r\n\"'“”‘’《》")
    return text[:80]


def _norm_key(value):
    return re.sub(r"\s+", " ", str(value or "").strip()).lower()


def _truncate(text, limit):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "…"


# --------------------------------------------------------------------------- 内置图谱
_SEED_ADJ = {}
for _a, _t, _b in SEED_EDGES:
    _SEED_ADJ.setdefault(_a, []).append((_b, _t, "out"))
    _SEED_ADJ.setdefault(_b, []).append((_a, _t, "in"))

_SEED_KEYS = {}
for _sid, _s in SEED_CONCEPTS.items():
    _SEED_KEYS.setdefault(_norm_key(_s["name"]), _sid)
    for _alias in _s.get("aliases", []):
        _SEED_KEYS.setdefault(_norm_key(_alias), _sid)


def find_seed(name):
    return _SEED_KEYS.get(_norm_key(name))


def _pending_counts(store, cid):
    """(直接关联里还没加入容器的数量, 两层内还没加入容器的数量)。"""
    if cid not in SEED_CONCEPTS:
        return 0, 0
    present = store["concepts"]
    direct = set()
    for other, _typ, _direction in _SEED_ADJ.get(cid, []):
        if other not in present:
            direct.add(other)
    seen = {cid}
    queue = [(cid, 0)]
    missing = set()
    while queue:
        cur, depth = queue.pop(0)
        if depth >= 2:
            continue
        for other, _typ, _direction in _SEED_ADJ.get(cur, []):
            if other not in present:
                missing.add(other)
            if other not in seen:
                seen.add(other)
                queue.append((other, depth + 1))
    return len(direct), len(missing)


# --------------------------------------------------------------------------- 分类
def classify(text):
    """不联网的关键词自动分类，返回 CATEGORIES 中的一个分类。"""
    t = str(text or "").lower()
    if not t.strip():
        return "未分类"
    best_cat = "未分类"
    best_score = 0
    for cat in CATEGORIES:
        score = 0
        for kw in CATEGORY_KEYWORDS.get(cat, []):
            kwl = kw.lower().strip()
            if not kwl:
                continue
            if re.fullmatch(r"[a-z0-9+#./_-]+", kwl):
                cnt = len(re.findall(r"(?<![a-z0-9])" + re.escape(kwl) + r"(?![a-z0-9])", t))
            else:
                cnt = t.count(kwl)
            if cnt:
                weight = max(1, min(len(kwl), 4))
                score += min(cnt, 3) * weight
        if score > best_score:
            best_score = score
            best_cat = cat
    return best_cat


# --------------------------------------------------------------------------- 存储
def load_store():
    raw = _read_json(STORE_PATH, None)
    if not isinstance(raw, dict):
        raw = {}
    raw.setdefault("version", 1)
    raw.setdefault("created_at", _now())
    raw.setdefault("updated_at", raw["created_at"])
    concepts = raw.get("concepts")
    if isinstance(concepts, list):
        fixed = {}
        for c in concepts:
            if isinstance(c, dict) and c.get("id"):
                fixed[c["id"]] = c
        concepts = fixed
    if not isinstance(concepts, dict):
        concepts = {}
    raw["concepts"] = concepts
    rels = raw.get("relations")
    if not isinstance(rels, list):
        rels = []
    raw["relations"] = rels
    return raw


def save_store(store):
    store["updated_at"] = _now()
    _write_json(STORE_PATH, store)


def _touch(store):
    store["updated_at"] = _now()


def _new_concept(cid, name, source, category):
    ts = _now()
    return {
        "id": cid,
        "name": name,
        "aliases": [],
        "category": category if category in CATEGORIES else "未分类",
        "category_auto": True,
        "source": source,
        "auto": False,
        "mastery": 0,
        "summary": "",
        "points": [],
        "analogy": "",
        "example": "",
        "pitfall": "",
        "quiz": [],
        "note": "",
        "links": [],
        "images": [],
        "cover": "",
        "source_text": "",
        "kb": "",
        "expanded": False,
        "ai_filled": False,
        "created_at": ts,
        "updated_at": ts,
    }


def _seed_concept(seed_id, source="seed", auto=False):
    seed = SEED_CONCEPTS[seed_id]
    c = _new_concept(seed_id, seed["name"], source, seed["category"])
    c["aliases"] = list(seed.get("aliases", []))
    c["category_auto"] = False
    c["auto"] = auto
    c["summary"] = seed.get("summary", "")
    c["points"] = list(seed.get("points", []))
    c["analogy"] = seed.get("analogy", "")
    c["example"] = seed.get("example", "")
    c["pitfall"] = seed.get("pitfall", "")
    c["quiz"] = [dict(x) for x in seed.get("quiz", [])]
    c["kb"] = seed.get("kb", "")
    return c


def _uid(name, store):
    base = "c-" + hashlib.sha1(_norm_key(name).encode("utf-8")).hexdigest()[:8]
    cid = base
    n = 2
    while cid in store["concepts"]:
        cid = "%s-%d" % (base, n)
        n += 1
    return cid


def find_concept(store, key):
    """按 id / 名称 / 别名查找，返回 id 或 None。"""
    if key is None:
        return None
    raw = str(key).strip()
    if not raw:
        return None
    if raw in store["concepts"]:
        return raw
    k = _norm_key(raw)
    for cid, c in store["concepts"].items():
        if _norm_key(c.get("name")) == k:
            return cid
        for alias in c.get("aliases", []):
            if _norm_key(alias) == k:
                return cid
    return None


def _get_concept(store, key):
    cid = find_concept(store, key)
    if not cid:
        raise KnowledgeError("找不到这个概念：%s" % key)
    return cid, store["concepts"][cid]


def _resolve_target(store, payload):
    cid = find_concept(store, payload.get("id"))
    if not cid:
        cid = find_concept(store, payload.get("name"))
    if not cid:
        raise KnowledgeError("找不到这个概念，可能已经被移除了。")
    return cid


def _ensure_relation(store, a, b, typ):
    if a == b or a not in store["concepts"] or b not in store["concepts"]:
        return False
    if typ == "related":
        for r in store["relations"]:
            if r.get("type") == "related" and {r.get("from"), r.get("to")} == {a, b}:
                return False
    else:
        for r in store["relations"]:
            if r.get("type") == typ and r.get("from") == a and r.get("to") == b:
                return False
    store["relations"].append({"from": a, "to": b, "type": typ})
    return True


def _mention_keys(concept):
    keys = [concept.get("name", "")] + list(concept.get("aliases", []))
    out = []
    seen = set()
    for k in keys:
        k = str(k or "").strip()
        if len(k) < 2 or k in MENTION_EXCLUDE:
            continue
        low = k.lower()
        if low in seen:
            continue
        seen.add(low)
        out.append(k)
    return out


def _key_in_text(text_lower, key):
    key = str(key or "").strip()
    if len(key) < 2 or key in MENTION_EXCLUDE:
        return False
    kl = key.lower()
    if re.fullmatch(r"[a-z0-9+#./_-]+", kl):
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(kl) + r"(?![a-z0-9])", text_lower))
    return kl in text_lower


def _find_mentions(text, concepts, exclude_id, limit=8):
    t = str(text or "").lower()
    if not t.strip():
        return []
    hits = []
    for cid, c in concepts.items():
        if cid == exclude_id:
            continue
        for key in _mention_keys(c):
            if _key_in_text(t, key):
                hits.append(cid)
                break
        if len(hits) >= limit:
            break
    return hits


def _auto_relate(store, cid, text, limit=5):
    """正文里提到已有的概念名，就自动连一条“相关”关系。"""
    added = []
    for other in _find_mentions(text, store["concepts"], cid, limit=limit):
        if _ensure_relation(store, cid, other, "related"):
            added.append(other)
    return added


def _match_existing_or_seed(store, text):
    """在标题里找最长命中的已有概念 / 内置概念。返回 (kind, id) 或 None。"""
    t = str(text or "").lower()
    if not t.strip():
        return None
    best = None  # (length, kind, id)
    for cid, c in store["concepts"].items():
        for key in _mention_keys(c):
            if _key_in_text(t, key):
                cand = (len(key), "existing", cid)
                if best is None or cand[0] > best[0]:
                    best = cand
    for sid, seed in SEED_CONCEPTS.items():
        keys = [seed["name"]] + list(seed.get("aliases", []))
        for key in keys:
            if _key_in_text(t, key):
                cand = (len(key), "seed", sid)
                if best is None or cand[0] > best[0]:
                    best = cand
    if not best:
        return None
    return best[1], best[2]


# --------------------------------------------------------------------------- 自动扩展
def _expand_seed(store, cid, depth=1):
    """按内置图谱展开一层或两层，返回新增的 id 列表。"""
    if cid not in store["concepts"] or cid not in SEED_CONCEPTS:
        return []
    depth = 2 if int(depth or 1) >= 2 else 1
    cap = 40 if depth == 2 else 18
    added = []
    visited = {cid}
    frontier = [cid]
    for _level in range(depth):
        nxt = []
        for cur in frontier:
            if cur not in SEED_CONCEPTS:
                continue
            for other, _typ, _direction in _SEED_ADJ.get(cur, []):
                if other not in SEED_CONCEPTS:
                    continue
                if other not in store["concepts"]:
                    if len(added) >= cap:
                        continue
                    store["concepts"][other] = _seed_concept(other, "seed", auto=True)
                    added.append(other)
                if other not in visited:
                    visited.add(other)
                    nxt.append(other)
        frontier = nxt
    # 把 visited 集合里、内置图谱中存在的边补全（让新节点之间也有连线）
    for a, typ, b in SEED_EDGES:
        if a in store["concepts"] and b in store["concepts"] and (a in visited or b in visited):
            _ensure_relation(store, a, b, typ)
    store["concepts"][cid]["expanded"] = True
    store["concepts"][cid]["updated_at"] = _now()
    return added


# --------------------------------------------------------------------------- AI 配置 / 调用
def load_ai_config():
    raw = _read_json(AI_CONFIG_PATH, {}) or {}
    cfg = dict(DEFAULT_AI)
    if isinstance(raw, dict):
        for k in ("base_url", "model", "api_key"):
            if raw.get(k):
                cfg[k] = str(raw[k]).strip()
        try:
            if raw.get("timeout"):
                cfg["timeout"] = int(raw["timeout"])
        except (TypeError, ValueError):
            pass
    if os.environ.get("STUDY_AI_API_KEY"):
        cfg["api_key"] = os.environ["STUDY_AI_API_KEY"].strip()
    if os.environ.get("STUDY_AI_BASE_URL"):
        cfg["base_url"] = os.environ["STUDY_AI_BASE_URL"].strip()
    if os.environ.get("STUDY_AI_MODEL"):
        cfg["model"] = os.environ["STUDY_AI_MODEL"].strip()
    return cfg


def ai_status():
    cfg = load_ai_config()
    return {
        "configured": bool(cfg.get("api_key")),
        "base_url": cfg.get("base_url", ""),
        "model": cfg.get("model", ""),
        "config_path": "data/ai_config.json",
    }


def save_ai_config(base_url=None, model=None, api_key=None, clear=False):
    raw = _read_json(AI_CONFIG_PATH, {}) or {}
    if not isinstance(raw, dict):
        raw = {}
    if clear:
        raw = {"base_url": DEFAULT_AI["base_url"], "model": DEFAULT_AI["model"], "api_key": ""}
    else:
        if base_url is not None:
            raw["base_url"] = str(base_url).strip() or DEFAULT_AI["base_url"]
        if model is not None:
            raw["model"] = str(model).strip() or DEFAULT_AI["model"]
        if api_key is not None and str(api_key).strip():
            raw["api_key"] = str(api_key).strip()
    raw.setdefault("base_url", DEFAULT_AI["base_url"])
    raw.setdefault("model", DEFAULT_AI["model"])
    raw.setdefault("api_key", "")
    _write_json(AI_CONFIG_PATH, raw)
    return ai_status()


def _chat_url(base_url):
    base = (base_url or "").strip().rstrip("/")
    if not base:
        raise KnowledgeError("AI 接口地址为空，请先在「AI 设置」里填写。")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1") or re.search(r"/v\d+$", base):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def _chat(messages, cfg):
    url = _chat_url(cfg.get("base_url"))
    payload = {
        "model": cfg.get("model") or DEFAULT_AI["model"],
        "messages": messages,
        "temperature": 0.4,
        "stream": False,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + cfg.get("api_key", ""),
            "User-Agent": "StudyDesk-Knowledge/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=int(cfg.get("timeout") or 60)) as resp:
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8", "replace")[:400]
        except Exception:
            detail = ""
        if exc.code in (401, 403):
            raise KnowledgeError("AI 接口鉴权失败（%s），请检查 API Key。" % exc.code)
        if exc.code == 404:
            raise KnowledgeError("AI 接口地址不对（404），请检查接口地址与模型名。")
        if exc.code == 429:
            raise KnowledgeError("AI 接口限流或额度不足（429），请稍后再试或检查账户余额。")
        raise KnowledgeError("AI 接口返回错误 %s：%s" % (exc.code, detail or exc.reason))
    except Exception as exc:
        raise KnowledgeError("AI 请求失败：%s" % exc)
    try:
        data = json.loads(raw)
        msg = data["choices"][0]["message"]
        content = msg.get("content")
    except Exception:
        raise KnowledgeError("AI 返回格式无法识别：%s" % _truncate(raw, 160))
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text", ""))
            elif isinstance(part, str):
                parts.append(part)
        content = "\n".join(parts)
    return str(content or "").strip()


def _parse_ai_json(text):
    text = str(text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise KnowledgeError("AI 返回的内容不是 JSON，请重试或换一个模型。")
    chunk = text[start : end + 1]
    try:
        data = json.loads(chunk)
    except Exception:
        raise KnowledgeError("AI 返回的 JSON 解析失败，请重试或换一个模型。")
    if not isinstance(data, dict):
        raise KnowledgeError("AI 返回的 JSON 结构不对，请重试或换一个模型。")
    return data


def _mime_for_file(filename):
    ext = Path(filename).suffix.lower()
    return {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(ext, "application/octet-stream")


def _image_data_url(filename):
    path = MEDIA_DIR / filename
    if not path.exists():
        return ""
    try:
        raw = path.read_bytes()
    except Exception:
        return ""
    return "data:%s;base64,%s" % (_mime_for_file(filename), base64.b64encode(raw).decode("ascii"))


def _build_ai_messages(concept, mode):
    name = concept.get("name", "")
    lines = []
    if mode == "image":
        lines.append("请先识别这张图片的内容（可能是截图、图表、思维导图、代码或手写笔记），再把它整理成一个面向零基础学习者的知识点卡片。")
    elif mode == "link":
        lines.append("下面是抓取到的网页内容。请依据网页内容提炼成一个面向零基础学习者的知识点卡片（不要照抄大段原文）。")
    elif mode == "auto":
        lines.append("这是学习者今天新接触的概念。请用通俗、准确的中文把它整理成一个知识点卡片。")
    else:
        lines.append("请把下面这个概念卡片的讲解深化、补全，让零基础学习者更容易理解和检验自己是否掌握。")

    lines.append("")
    lines.append("概念：%s" % name)
    if concept.get("category") and concept.get("category") != "未分类":
        lines.append("当前分类：%s" % concept["category"])
    if concept.get("summary"):
        lines.append("已有的一句话理解：%s" % concept["summary"])
    if concept.get("points"):
        lines.append("已有的关键要点：")
        for p in concept["points"][:6]:
            lines.append("- %s" % p)
    if concept.get("note"):
        lines.append("学习者自己的理解（请保留其正确的部分）：%s" % _truncate(concept["note"], 800))
    if concept.get("links"):
        lines.append("来源链接：")
        for link in concept["links"][:3]:
            lines.append("- %s %s" % (link.get("title", ""), link.get("url", "")))
    if concept.get("source_text"):
        lines.append("")
        lines.append("网页正文摘录（最多 3500 字）：")
        lines.append(_truncate(concept["source_text"], 3500))

    lines.append("")
    lines.append("要求：")
    lines.append("1. 只输出一个 JSON 对象，不要 markdown 代码块，不要任何多余解释。")
    lines.append("2. JSON 结构如下：")
    lines.append('{"summary":"一句话理解（不超过80字）","points":["要点1","要点2","要点3"],"analogy":"一个生活类比（不超过50字）","example":"一个具体例子（不超过120字）","pitfall":"一个常见误区（不超过50字）","category":"分类","quiz":[{"q":"自测题","a":"答案"}],"children":[{"name":"子概念","summary":"一句话解释"}],"related":[{"name":"相关概念","summary":"一句话解释"}]}')
    lines.append("3. 内容必须准确、说人话、面向零基础；不确定的内容不要写，不要编造 API、数据或引用。")
    lines.append("4. points 写 3-5 条，每条不超过 60 字；quiz 写 1-2 题，答案要能一句话说清。")
    lines.append("5. children 写 3-5 个这个概念向下拆分出的子概念；related 写 2-4 个真正相关的概念。name 用简洁中文（可带英文缩写），summary 各写一句话。")
    lines.append("6. category 只能从这些里选一个：%s。" % " / ".join(CATEGORIES))
    lines.append("7. 如果图片内容模糊或无法识别，请在 summary 里说明，并尽量依据学习者给的标题与笔记整理。")
    prompt_text = "\n".join(lines)

    if mode == "image":
        images = concept.get("images") or []
        data_url = _image_data_url(images[0].get("file", "")) if images else ""
        if data_url:
            return [
                {"role": "system", "content": "你是一个严谨的中文知识整理助手。你只输出 JSON。"},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_text},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ]
    return [
        {"role": "system", "content": "你是一个严谨的中文知识整理助手。你只输出 JSON。"},
        {"role": "user", "content": prompt_text},
    ]


def _apply_ai_result(store, cid, data):
    """把 AI 返回的 JSON 合并进容器，返回 (是否补充了内容, 新增 id 列表)。"""
    c = store["concepts"][cid]
    filled = False
    is_seed = c.get("source") == "seed"

    def _txt(key, limit):
        return _truncate(data.get(key, ""), limit)

    for field, limit in (
        ("summary", 300),
        ("analogy", 200),
        ("example", 500),
        ("pitfall", 200),
    ):
        val = _txt(field, limit)
        if not val:
            continue
        if (not is_seed) or not c.get(field):
            c[field] = val
            filled = True

    points = data.get("points")
    if isinstance(points, list) and (not is_seed or not c.get("points")):
        clean = [_truncate(p, 200) for p in points if str(p or "").strip()][:6]
        if clean:
            c["points"] = clean
            filled = True

    quiz = data.get("quiz")
    if isinstance(quiz, list) and (not is_seed or not c.get("quiz")):
        clean = []
        for item in quiz[:3]:
            if isinstance(item, dict):
                q = _truncate(item.get("q", ""), 200)
                a = _truncate(item.get("a", ""), 300)
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                q = _truncate(item[0], 200)
                a = _truncate(item[1], 300)
            else:
                continue
            if q and a:
                clean.append({"q": q, "a": a})
        if clean:
            c["quiz"] = clean
            filled = True

    cat = str(data.get("category", "")).strip()
    if cat in CATEGORIES and cat != "未分类" and c.get("category") in ("未分类", "", None):
        c["category"] = cat
        c["category_auto"] = True
        filled = True

    added = []
    for field, rel_type, max_items in (("children", "part", 6), ("related", "related", 5)):
        items = data.get(field)
        if not isinstance(items, list):
            continue
        for item in items[:max_items]:
            if isinstance(item, str):
                item_name, item_summary = item, ""
            elif isinstance(item, dict):
                item_name = item.get("name", "")
                item_summary = item.get("summary", "")
            else:
                continue
            item_name = _clean_name(item_name)
            if not item_name or _norm_key(item_name) == _norm_key(c.get("name")):
                continue
            other = find_concept(store, item_name)
            newly = False
            if not other:
                seed_id = find_seed(item_name)
                if seed_id:
                    other = seed_id
                    if seed_id not in store["concepts"]:
                        store["concepts"][seed_id] = _seed_concept(seed_id, "seed", auto=True)
                        newly = True
                else:
                    other = _uid(item_name, store)
                    cat2 = classify(item_name + " " + str(item_summary))
                    if cat2 == "未分类" and c.get("category") not in ("未分类", "", None):
                        cat2 = c["category"]
                    nc = _new_concept(other, item_name, "ai", cat2)
                    nc["summary"] = _truncate(item_summary, 260)
                    nc["auto"] = True
                    store["concepts"][other] = nc
                    _auto_relate(store, other, item_name + " " + str(item_summary), limit=2)
                    newly = True
            if other and other != cid:
                _ensure_relation(store, cid, other, rel_type)
                if newly:
                    added.append(other)

    if filled or added:
        c["ai_filled"] = True
    c["updated_at"] = _now()
    return filled, added


def _ai_expand_store(store, cid, mode=None):
    caveat = None
    cfg = load_ai_config()
    if not cfg.get("api_key"):
        raise KnowledgeError("还没有配置 AI 扩展。点「AI 设置」填一个 OpenAI 兼容接口的 API Key，或设置环境变量 STUDY_AI_API_KEY。")
    c = store["concepts"][cid]
    if not mode:
        if c.get("images"):
            mode = "image"
        elif c.get("source") == "link":
            mode = "link"
        elif not c.get("summary") and not c.get("points"):
            mode = "auto"
        else:
            mode = "deepen"
    messages = _build_ai_messages(c, mode)
    text = _chat(messages, cfg)
    data = _parse_ai_json(text)
    filled, added = _apply_ai_result(store, cid, data)
    return {
        "id": cid,
        "name": c["name"],
        "filled": filled,
        "added": [store["concepts"][x]["name"] for x in added],
        "added_ids": added,
        "mode": mode,
    }


def ai_expand(store, cid, mode=None):
    return _ai_expand_store(store, cid, mode=mode)


# --------------------------------------------------------------------------- 链接抓取
class _MetaParser(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.title = ""
        self.meta = {}
        self.headings = []
        self.paragraphs = []
        self._skip = 0
        self._buf = []
        self._mode = None
        self._hlevel = ""

    def handle_starttag(self, tag, attrs):
        tag = (tag or "").lower()
        if tag in ("script", "style", "noscript", "svg", "template"):
            self._skip += 1
            return
        if self._skip:
            return
        a = {}
        for k, v in attrs:
            if k:
                a[k.lower()] = v or ""
        if tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").strip().lower()
            val = (a.get("content") or "").strip()
            if key and val and key not in self.meta:
                self.meta[key] = val
        elif tag == "title":
            if self._mode is None:
                self._mode = "title"
                self._buf = []
        elif tag in ("h1", "h2", "h3"):
            if self._mode is None:
                self._mode = "heading"
                self._hlevel = tag
                self._buf = []
        elif tag == "p":
            if self._mode is None:
                self._mode = "p"
                self._buf = []

    def handle_endtag(self, tag):
        tag = (tag or "").lower()
        if tag in ("script", "style", "noscript", "svg", "template"):
            self._skip = max(0, self._skip - 1)
            return
        if self._skip:
            return
        if self._mode == "title" and tag == "title":
            self.title = _truncate("".join(self._buf), 200)
            self._mode = None
            self._buf = []
        elif self._mode == "heading" and tag == self._hlevel:
            text = _truncate("".join(self._buf), 80)
            if text:
                self.headings.append(text)
            self._mode = None
            self._buf = []
        elif self._mode == "p" and tag == "p":
            text = _truncate("".join(self._buf), 400)
            if text:
                self.paragraphs.append(text)
            self._mode = None
            self._buf = []

    def handle_data(self, data):
        if self._skip:
            return
        if self._mode:
            self._buf.append(data)


def _validate_url(url):
    url = str(url or "").strip()
    if not re.match(r"^https?://", url, re.I):
        raise KnowledgeError("链接需要以 http:// 或 https:// 开头")
    try:
        parsed = urllib.parse.urlparse(url)
    except Exception:
        raise KnowledgeError("链接格式不正确")
    host = parsed.hostname
    if not host:
        raise KnowledgeError("链接缺少域名")
    if host == "localhost" or host.endswith(".local") or host.endswith(".internal"):
        raise KnowledgeError("不支持抓取本机或内网地址")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                raise KnowledgeError("不支持抓取本机或内网地址")
    except KnowledgeError:
        raise
    except Exception:
        pass
    return url


def _decode_bytes(raw, charset):
    for enc in [charset, "utf-8", "gb18030", "latin-1"]:
        if not enc:
            continue
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "replace")


def _fetch_url(url, timeout=8, max_bytes=700_000):
    """抓取链接，返回 dict；image 类型会带回原始字节。"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,image/avif,image/webp,image/*,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
    }
    req = urllib.request.Request(url, headers=headers)

    def _open(request):
        try:
            return urllib.request.urlopen(request, timeout=timeout)
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            text = str(reason).lower()
            if "certificate_verify_failed" in text or "certificate verify failed" in text:
                # 本机没有配置证书链时退回到不校验证书（只用于读取用户主动粘贴的网页摘要）
                ctx = ssl._create_unverified_context()
                return urllib.request.urlopen(request, timeout=timeout, context=ctx)
            raise

    try:
        with _open(req) as resp:
            final_url = resp.geturl() or url
            ctype = (resp.headers.get("Content-Type") or "").lower()
            charset = None
            try:
                charset = resp.headers.get_content_charset()
            except Exception:
                charset = None
            limit = 6_000_000 if ctype.startswith("image/") else max_bytes
            raw = resp.read(limit + 1)
            if len(raw) > limit:
                if ctype.startswith("image/"):
                    raise KnowledgeError("图片太大（超过 6MB），请先压缩后再放入。")
                raw = raw[:limit]
    except KnowledgeError:
        raise
    except urllib.error.HTTPError as exc:
        raise KnowledgeError("抓取链接失败：HTTP %s（可能需要登录或被站点拦截）" % exc.code)
    except Exception as exc:
        raise KnowledgeError("抓取链接失败：%s" % exc)

    filename = ""
    try:
        filename = Path(urllib.parse.urlparse(final_url).path).name
    except Exception:
        filename = ""

    if ctype.startswith("image/"):
        return {
            "kind": "image",
            "url": final_url,
            "content_type": ctype,
            "bytes": raw,
            "filename": filename or "image",
        }

    text = _decode_bytes(raw, charset)
    if ctype.startswith("application/json") or ctype.endswith("+json"):
        try:
            data = json.loads(text)
        except Exception:
            data = None
        desc = ""
        if isinstance(data, dict):
            for k in ("description", "summary", "title", "name"):
                if isinstance(data.get(k), str) and data[k].strip():
                    desc = _truncate(data[k], 180)
                    break
        return {
            "kind": "json",
            "url": final_url,
            "content_type": ctype,
            "title": (desc or filename or final_url)[:80],
            "description": desc,
            "headings": [],
            "paragraphs": [],
            "text": _truncate(text, 4000),
            "site": "",
            "cover": "",
        }

    if "html" not in ctype and "xml" not in ctype and "<html" not in text[:2000].lower():
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        return {
            "kind": "text",
            "url": final_url,
            "content_type": ctype,
            "title": (lines[0][:80] if lines else filename or final_url[:80]),
            "description": _truncate(" ".join(lines[:4]), 180),
            "headings": [],
            "paragraphs": lines[:12],
            "text": _truncate(text, 4000),
            "site": "",
            "cover": "",
        }

    parser = _MetaParser()
    try:
        parser.feed(text)
        parser.close()
    except Exception:
        pass
    meta = parser.meta
    title = (meta.get("og:title") or meta.get("twitter:title") or parser.title or "").strip()
    description = (meta.get("og:description") or meta.get("description") or meta.get("twitter:description") or "").strip()
    if not description:
        for para in parser.paragraphs:
            if len(para) >= 24:
                description = para
                break
    site = (meta.get("og:site_name") or meta.get("application-name") or "").strip()
    cover = (meta.get("og:image") or meta.get("twitter:image") or "").strip()
    if cover:
        cover = urllib.parse.urljoin(final_url, cover)
    heads = []
    for h in parser.headings:
        if title and _norm_key(h) == _norm_key(title):
            continue
        if h not in heads:
            heads.append(h)
    if not title:
        title = heads[0] if heads else (filename or final_url)
    title = _truncate(title, 80)
    points = heads[:5]
    if len(points) < 2:
        for para in parser.paragraphs:
            if len(para) >= 24 and para not in description:
                points.append(_truncate(para, 80))
            if len(points) >= 4:
                break
    all_text = "\n".join([title, description] + parser.headings[:15] + parser.paragraphs[:25])
    return {
        "kind": "html",
        "url": final_url,
        "content_type": ctype,
        "title": title,
        "description": _truncate(description, 200),
        "headings": heads[:5],
        "points": points,
        "paragraphs": parser.paragraphs[:12],
        "text": _truncate(all_text, 4000),
        "site": site,
        "cover": cover,
    }


# --------------------------------------------------------------------------- 图片
_IMAGE_MIME = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "gif": "image/gif",
}


def _detect_image(data):
    raw = bytes(data or b"")
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if raw.startswith(b"GIF87a") or raw.startswith(b"GIF89a"):
        return "gif"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    return ""


def _save_image_bytes(data):
    ext = _detect_image(data)
    if not ext:
        raise KnowledgeError("只支持 PNG / JPG / WEBP / GIF 图片。")
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    token = hashlib.sha1(data).hexdigest()[:6]
    filename = "img-%s-%s.%s" % (stamp, token, ext)
    tmp = MEDIA_DIR / (filename + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(MEDIA_DIR / filename)
    return filename


def resolve_media(filename):
    name = Path(str(filename or "")).name
    if not name or name != str(filename or ""):
        raise KnowledgeError("图片路径不合法")
    path = (MEDIA_DIR / name).resolve()
    try:
        path.relative_to(MEDIA_DIR.resolve())
    except ValueError:
        raise KnowledgeError("图片路径不合法")
    if not path.exists() or not path.is_file():
        raise KnowledgeError("图片不存在")
    return path


def _attach_link(c, url, title):
    links = c.setdefault("links", [])
    for link in links:
        if link.get("url") == url:
            return False
    links.append({"url": url, "title": _truncate(title, 120), "added_at": _now()})
    return True


def _attach_image(c, filename, caption=""):
    images = c.setdefault("images", [])
    images.append({"file": filename, "caption": _truncate(caption, 80), "added_at": _now()})
    return True


# --------------------------------------------------------------------------- 操作：放入概念
def _result_message(store, cid, added_ids, prefix=""):
    c = store["concepts"][cid]
    names = [store["concepts"][x]["name"] for x in added_ids if x in store["concepts"]]
    msg = prefix or ("已放入「%s」" % c["name"])
    if c.get("category") and c.get("category_auto"):
        msg += "，自动归类为「%s」" % c["category"]
    if names:
        shown = "、".join(names[:6])
        if len(names) > 6:
            shown += " 等 %d 个" % len(names)
        msg += "；自动衍生出 %d 个概念：%s" % (len(names), shown)
    else:
        msg += "。"
    return msg


def _finalize_result(store, cid, added_ids, message):
    save_store(store)
    try:
        write_export(store)
    except Exception:
        pass
    c = store["concepts"].get(cid, {})
    return {
        "id": cid,
        "name": c.get("name", ""),
        "category": c.get("category", ""),
        "added": [store["concepts"][x]["name"] for x in added_ids if x in store["concepts"]],
        "added_ids": added_ids,
        "message": message,
    }


def add_concept(name, note="", auto_expand=True, depth=1):
    name = _clean_name(name)
    if not name:
        raise KnowledgeError("请先输入一个概念名，或粘贴一条链接。")
    note = str(note or "").strip()[:4000]
    store = load_store()
    existing = find_concept(store, name)
    if existing:
        c = store["concepts"][existing]
        if note and note not in c.get("note", ""):
            c["note"] = (c.get("note", "") + ("\n" if c.get("note") else "") + note)[:8000]
            c["updated_at"] = _now()
            _auto_relate(store, existing, note, limit=4)
        added = []
        if auto_expand and existing in SEED_CONCEPTS:
            added = _expand_seed(store, existing, depth)
        _touch(store)
        msg = "「%s」已经在容器里了" % c["name"]
        if added:
            names = "、".join(store["concepts"][x]["name"] for x in added[:6])
            if len(added) > 6:
                names += " 等 %d 个" % len(added)
            msg += "；又衍生出 %d 个概念：%s" % (len(added), names)
        else:
            msg += "。"
        return _finalize_result(store, existing, added, msg)

    seed_id = find_seed(name)
    added = []
    ai_used = False
    warning = ""
    if seed_id:
        c = _seed_concept(seed_id, "seed", auto=False)
        c["note"] = note
        store["concepts"][seed_id] = c
        cid = seed_id
        _auto_relate(store, cid, " ".join([c["name"], c["summary"], " ".join(c["points"]), note]), limit=5)
        if auto_expand:
            added = _expand_seed(store, cid, depth)
        prefix = "已放入「%s」" % c["name"]
    else:
        cid = _uid(name, store)
        c = _new_concept(cid, name, "manual", classify(name + " " + note))
        c["note"] = note
        store["concepts"][cid] = c
        _auto_relate(store, cid, " ".join([name, note]), limit=4)
        if auto_expand:
            if ai_status()["configured"]:
                try:
                    res = _ai_expand_store(store, cid, mode="auto")
                    added = res.get("added_ids", [])
                    ai_used = True
                except Exception as exc:
                    warning = "AI 自动扩展失败：%s" % exc
            if not added and not ai_used:
                # 没有内置词条：保持空白卡片，等用户写理解 / 配 AI / 或同步到知识库
                pass
        prefix = "已放入「%s」" % c["name"]
    _touch(store)
    msg = _result_message(store, cid, added, prefix)
    if not seed_id and not ai_used:
        msg += "（这个词还不在内置图谱里：先写写你的理解，或到「AI 设置」配置后点「AI 深化」）"
    if warning:
        msg += "；" + warning
    return _finalize_result(store, cid, added, msg)


# --------------------------------------------------------------------------- 操作：链接
def add_link(url, note="", auto_expand=True, depth=1):
    url = _validate_url(url)
    note = str(note or "").strip()[:4000]
    store = load_store()

    # 同一个链接已经收藏过
    for cid, c in store["concepts"].items():
        for link in c.get("links", []):
            if link.get("url") == url:
                if note and note not in c.get("note", ""):
                    c["note"] = (c.get("note", "") + ("\n" if c.get("note") else "") + note)[:8000]
                    c["updated_at"] = _now()
                added = _expand_seed(store, cid, depth) if auto_expand and cid in SEED_CONCEPTS else []
                _touch(store)
                return _finalize_result(store, cid, added, "这个链接已经在「%s」里了。" % c["name"])

    try:
        meta = _fetch_url(url)
    except KnowledgeError as exc:
        # 抓取失败也先把链接收进来，别丢
        parsed = urllib.parse.urlparse(url)
        fallback = (parsed.netloc.replace("www.", "") + parsed.path.rstrip("/")).strip("/")
        title = _truncate(fallback or url, 80)
        meta = {
            "kind": "html",
            "url": url,
            "title": title,
            "description": "",
            "headings": [],
            "points": [],
            "paragraphs": [],
            "text": "",
            "site": "",
            "cover": "",
            "fetch_error": str(exc),
        }

    if meta.get("kind") == "image":
        result = _add_image_bytes(
            store,
            meta.get("bytes", b""),
            filename=meta.get("filename", ""),
            name="",
            note=note,
            source_url=url,
            auto_expand=auto_expand,
            depth=depth,
        )
        return result

    title = _clean_name(meta.get("title") or "")
    if not title:
        title = _truncate(url, 80)
    match = None if meta.get("fetch_error") else _match_existing_or_seed(store, title)
    added = []
    if match:
        kind, target = match
        existed = target in store["concepts"]
        if not existed:
            if target not in SEED_CONCEPTS:
                target = None
            else:
                c = _seed_concept(target, "seed", auto=False)
                store["concepts"][target] = c
                _auto_relate(store, target, " ".join([c["name"], c["summary"], note]), limit=3)
                existed = False
        if target:
            c = store["concepts"][target]
            _attach_link(c, meta.get("url") or url, title)
            if note and note not in c.get("note", ""):
                c["note"] = (c.get("note", "") + ("\n" if c.get("note") else "") + note)[:8000]
            if not c.get("summary") and meta.get("description"):
                c["summary"] = _truncate(meta["description"], 200)
            if not c.get("points") and meta.get("points"):
                c["points"] = [_truncate(p, 120) for p in meta["points"][:5]]
            if not c.get("source_text") and meta.get("text"):
                c["source_text"] = meta["text"]
            c["updated_at"] = _now()
            if auto_expand and target in SEED_CONCEPTS:
                added = _expand_seed(store, target, depth)
            _touch(store)
            msg = ("链接已挂到「%s」" % c["name"]) if existed else ("已放入「%s」并收藏链接" % c["name"])
            if added:
                msg += "；自动衍生出 %d 个概念" % len(added)
            return _finalize_result(store, target, added, msg)

    # 新建链接概念
    cid = _uid(title, store)
    c = _new_concept(cid, title, "link", classify(" ".join([title, meta.get("description", ""), " ".join(meta.get("points", [])), note])))
    c["summary"] = _truncate(meta.get("description", ""), 200)
    c["points"] = [_truncate(p, 120) for p in (meta.get("points") or [])[:5]]
    c["note"] = note
    c["links"] = [{"url": meta.get("url") or url, "title": _truncate(title, 120), "added_at": _now()}]
    c["cover"] = meta.get("cover", "")
    c["source_text"] = meta.get("text", "")
    store["concepts"][cid] = c
    _auto_relate(store, cid, " ".join([title, c["summary"], " ".join(c["points"]), note]), limit=6)
    if auto_expand and cid in SEED_CONCEPTS:
        added = _expand_seed(store, cid, depth)
    _touch(store)
    msg = "已从链接生成知识点「%s」" % title
    if meta.get("fetch_error"):
        msg += "（未能抓取正文：%s）" % meta["fetch_error"]
    elif c.get("category_auto") and c.get("category") != "未分类":
        msg += "，自动归类为「%s」" % c["category"]
    if added:
        msg += "；自动衍生出 %d 个概念" % len(added)
    if not c.get("summary") and not c.get("points") and not meta.get("fetch_error"):
        msg += "（页面没提供摘要，可以点「AI 精炼」或自己补充）"
    return _finalize_result(store, cid, added, msg + "。")


# --------------------------------------------------------------------------- 操作：图片
def _add_image_bytes(store, data, filename="", name="", note="", source_url="", auto_expand=True, depth=1):
    if len(data) > 6_000_000:
        raise KnowledgeError("图片太大（超过 6MB），请先压缩后再放入。")
    if not data:
        raise KnowledgeError("图片内容为空，请重新选择或粘贴。")
    stem = Path(filename or "").stem.strip()
    if not name:
        if stem and stem.lower() not in ("image", "img", "blob", "clipboard", "paste"):
            name = stem[:60]
        else:
            name = "图片笔记 " + dt.datetime.now().strftime("%m-%d %H:%M")
    name = _clean_name(name)
    if not name:
        name = "图片笔记 " + dt.datetime.now().strftime("%m-%d %H:%M")
    note = str(note or "").strip()[:4000]
    saved = _save_image_bytes(data)

    existing = find_concept(store, name)
    if existing:
        c = store["concepts"][existing]
        _attach_image(c, saved, caption=note[:80])
        if note and note not in c.get("note", ""):
            c["note"] = (c.get("note", "") + ("\n" if c.get("note") else "") + note)[:8000]
        if source_url:
            _attach_link(c, source_url, "图片原链接")
        c["updated_at"] = _now()
        _auto_relate(store, existing, name + " " + note, limit=3)
        added = _expand_seed(store, existing, depth) if auto_expand and existing in SEED_CONCEPTS else []
        _touch(store)
        msg = "图片已挂到「%s」" % c["name"]
        if added:
            msg += "；自动衍生出 %d 个概念" % len(added)
        return _finalize_result(store, existing, added, msg + "。")

    seed_id = find_seed(name)
    if seed_id:
        cid = seed_id
        c = _seed_concept(seed_id, "seed", auto=False)
        c["note"] = note
        store["concepts"][cid] = c
    else:
        cid = _uid(name, store)
        c = _new_concept(cid, name, "image", classify(" ".join([name, note, stem])))
        c["note"] = note
        store["concepts"][cid] = c
    _attach_image(c, saved, caption=note[:80])
    if source_url:
        _attach_link(c, source_url, "图片原链接")
    c["updated_at"] = _now()
    _auto_relate(store, cid, " ".join([name, note, stem]), limit=4)
    added = []
    if auto_expand and seed_id:
        added = _expand_seed(store, cid, depth)
    _touch(store)
    msg = "已生成图片知识点「%s」" % name
    if c.get("category_auto") and c.get("category") != "未分类":
        msg += "，自动归类为「%s」" % c["category"]
    if added:
        msg += "；自动衍生出 %d 个概念" % len(added)
    if not seed_id:
        msg += "（可点「AI 识图」自动写卡片，或自己补充要点）"
    return _finalize_result(store, cid, added, msg + "。")


def add_image(data_b64, filename="", mime="", name="", note="", auto_expand=True, depth=1):
    raw = str(data_b64 or "").strip()
    if raw.startswith("data:"):
        raw = raw.split(",", 1)[1] if "," in raw else ""
    if not raw:
        raise KnowledgeError("图片内容为空，请重新选择或粘贴。")
    try:
        data = base64.b64decode(raw, validate=False)
    except Exception:
        raise KnowledgeError("图片数据解码失败，请重新选择图片。")
    store = load_store()
    return _add_image_bytes(store, data, filename=filename, name=name, note=note, auto_expand=auto_expand, depth=depth)


# --------------------------------------------------------------------------- 操作：编辑 / 掌握度 / 删除 / 扩展
def set_note(cid, note):
    store = load_store()
    cid, c = _get_concept(store, cid)
    c["note"] = str(note or "").strip()[:8000]
    c["updated_at"] = _now()
    _auto_relate(store, cid, c["note"], limit=4)
    _touch(store)
    save_store(store)
    try:
        write_export(store)
    except Exception:
        pass
    return {"id": cid, "message": "已保存我的理解。", "added": []}


def set_mastery(cid, level):
    store = load_store()
    cid, c = _get_concept(store, cid)
    try:
        level = int(level)
    except (TypeError, ValueError):
        level = 0
    level = max(0, min(3, level))
    c["mastery"] = level
    c["updated_at"] = _now()
    _touch(store)
    save_store(store)
    try:
        write_export(store)
    except Exception:
        pass
    return {"id": cid, "message": "掌握度已设为「%s」。" % MASTERY_LABELS[level], "added": []}


def edit_concept(cid, patch):
    store = load_store()
    cid, c = _get_concept(store, cid)
    patch = patch if isinstance(patch, dict) else {}
    limits = {"summary": 300, "analogy": 200, "example": 500, "pitfall": 200, "note": 8000}
    for field, limit in limits.items():
        if field in patch:
            c[field] = str(patch.get(field) or "").strip()[:limit]
    if "points" in patch:
        pts = patch.get("points")
        if isinstance(pts, str):
            pts = [ln.strip() for ln in pts.splitlines()]
        if isinstance(pts, list):
            c["points"] = [_truncate(x, 200) for x in pts if str(x or "").strip()][:8]
    if "category" in patch and patch["category"] in CATEGORIES:
        c["category"] = patch["category"]
        c["category_auto"] = False
    c["updated_at"] = _now()
    _touch(store)
    save_store(store)
    try:
        write_export(store)
    except Exception:
        pass
    return {"id": cid, "message": "已保存修改。", "added": []}


def remove_concept(cid):
    store = load_store()
    cid, c = _get_concept(store, cid)
    name = c.get("name", "")
    archived = _archive_concept_file(store, c)
    del store["concepts"][cid]
    store["relations"] = [
        r for r in store["relations"] if r.get("from") != cid and r.get("to") != cid
    ]
    _touch(store)
    save_store(store)
    try:
        write_export(store)
    except Exception:
        pass
    msg = "已从容器中移除「%s」。" % name
    if archived:
        try:
            rel = archived.relative_to(ROOT).as_posix()
            msg = "已移除「%s」，原卡片归档到 %s。" % (name, rel)
        except Exception:
            pass
    return {"id": None, "removed": cid, "message": msg, "added": []}


def expand_concept(cid, depth=1):
    store = load_store()
    cid, c = _get_concept(store, cid)
    if cid not in SEED_CONCEPTS:
        return {"id": cid, "message": "「%s」不在内置图谱里，暂时没有可展开的词条。可以试试「AI 深化」，或先写下自己的理解。" % c["name"], "added": [], "added_ids": []}
    depth = 2 if int(depth or 1) >= 2 else 1
    added = _expand_seed(store, cid, depth)
    _touch(store)
    if added:
        names = "、".join(store["concepts"][x]["name"] for x in added[:8])
        if len(added) > 8:
            names += " 等 %d 个" % len(added)
        msg = "从「%s」衍生出 %d 个新概念：%s。" % (c["name"], len(added), names)
    else:
        msg = "「%s」的%s关联概念已经都在容器里了。" % (c["name"], "深度" if depth == 2 else "直接")
    return _finalize_result(store, cid, added, msg)


def ai_expand_concept(cid, mode=None):
    store = load_store()
    cid, c = _get_concept(store, cid)
    if not ai_status()["configured"]:
        raise KnowledgeError("还没有配置 AI 扩展。点「AI 设置」填一个 OpenAI 兼容接口的 API Key，或设置环境变量 STUDY_AI_API_KEY。")
    res = _ai_expand_store(store, cid, mode=mode)
    _touch(store)
    save_store(store)
    try:
        write_export(store)
    except Exception:
        pass
    names = res.get("added", [])
    msg = "AI 已%s「%s」" % ({"image": "识图", "link": "精炼", "auto": "整理", "deepen": "深化"}.get(res.get("mode"), "深化"), c["name"])
    if res.get("filled"):
        msg += "，并补充了知识卡片"
    if names:
        shown = "、".join(names[:6])
        if len(names) > 6:
            shown += " 等 %d 个" % len(names)
        msg += "；新增 %d 个概念：%s" % (len(names), shown)
    msg += "。"
    r = _finalize_result(store, cid, res.get("added_ids", []), msg)
    r["filled"] = bool(res.get("filled"))
    r["mode"] = res.get("mode")
    return r


def ai_config_action(payload):
    action = payload.get("action")
    if action == "kn_ai_clear":
        ai_status_after = save_ai_config(clear=True)
        return {"message": "已清除 AI 配置，自动扩展将只使用内置概念图谱。", "ai": ai_status_after, "added": [], "id": None}
    base_url = payload.get("base_url")
    model = payload.get("model")
    api_key = payload.get("api_key")
    status = save_ai_config(base_url=base_url, model=model, api_key=api_key)
    if status.get("configured"):
        msg = "AI 扩展已配置（模型：%s）。" % status.get("model", "")
    else:
        msg = "已保存地址与模型；还没有 API Key，AI 扩展暂未启用。"
    return {"message": msg, "ai": status, "added": [], "id": None}


# --------------------------------------------------------------------------- 动作分发
def handle_action(payload):
    action = str(payload.get("action", ""))
    if action == "kn_add":
        name = payload.get("name") or payload.get("url") or ""
        auto = bool(payload.get("auto_expand", True))
        try:
            depth = int(payload.get("depth") or 1)
        except (TypeError, ValueError):
            depth = 1
        if re.match(r"^https?://", str(name).strip(), re.I):
            return add_link(str(name).strip(), note=payload.get("note", ""), auto_expand=auto, depth=depth)
        return add_concept(str(name), note=payload.get("note", ""), auto_expand=auto, depth=depth)
    if action == "kn_add_link":
        return add_link(payload.get("url") or payload.get("name") or "", note=payload.get("note", ""), auto_expand=bool(payload.get("auto_expand", True)), depth=int(payload.get("depth") or 1))
    if action == "kn_add_image":
        return add_image(
            payload.get("data", ""),
            filename=payload.get("filename", ""),
            mime=payload.get("mime", ""),
            name=payload.get("name", ""),
            note=payload.get("note", ""),
            auto_expand=bool(payload.get("auto_expand", True)),
            depth=int(payload.get("depth") or 1),
        )
    if action == "kn_expand":
        store = load_store()
        cid = _resolve_target(store, payload)
        return expand_concept(cid, depth=int(payload.get("depth") or 1))
    if action == "kn_ai_expand":
        store = load_store()
        cid = _resolve_target(store, payload)
        return ai_expand_concept(cid, mode=payload.get("mode") or None)
    if action in ("kn_ai_config", "kn_ai_clear"):
        return ai_config_action(payload)
    if action == "kn_set_note":
        store = load_store()
        cid = _resolve_target(store, payload)
        return set_note(cid, payload.get("note", ""))
    if action == "kn_set_mastery":
        store = load_store()
        cid = _resolve_target(store, payload)
        return set_mastery(cid, payload.get("level", 0))
    if action == "kn_edit":
        store = load_store()
        cid = _resolve_target(store, payload)
        return edit_concept(cid, payload.get("patch") or {})
    if action == "kn_remove":
        store = load_store()
        cid = _resolve_target(store, payload)
        return remove_concept(cid)
    raise KnowledgeError("未知操作：%s" % action)


# --------------------------------------------------------------------------- 前端状态
def public_state():
    store = load_store()
    _assign_concept_files(store)
    order = {name: i for i, name in enumerate(CATEGORIES)}
    concepts = list(store["concepts"].values())
    # 同一分类内较新的排在前面；分类按固定顺序
    concepts.sort(key=lambda c: c.get("name", ""))
    concepts.sort(key=lambda c: c.get("created_at", ""), reverse=True)
    concepts.sort(key=lambda c: order.get(c.get("category") if c.get("category") in order else "未分类", 99))
    out = []
    counts = {}
    mastered = 0
    expert = 0
    for c in concepts:
        item = dict(c)
        item["pending"], item["pending_deep"] = _pending_counts(store, c.get("id", ""))
        item["source_label"] = SOURCE_LABELS.get(c.get("source", "manual"), "手动添加")
        out.append(item)
        cat = c.get("category") or "未分类"
        counts[cat] = counts.get(cat, 0) + 1
        if int(c.get("mastery") or 0) >= 2:
            mastered += 1
        if int(c.get("mastery") or 0) >= 3:
            expert += 1
    return {
        "concepts": out,
        "relations": store["relations"],
        "categories": CATEGORIES,
        "rel_labels": REL_LABELS,
        "rel_labels_in": REL_LABELS_IN,
        "mastery_labels": MASTERY_LABELS,
        "ai": ai_status(),
        "archive": {
            "root": "知识容器/分类",
            "history": "知识容器/归档",
            "index": "知识容器/我的知识容器.md",
            "files": len(out),
        },
        "stats": {
            "concepts": len(out),
            "relations": len(store["relations"]),
            "mastered": mastered,
            "expert": expert,
            "by_category": counts,
        },
        "updated_at": store.get("updated_at"),
    }


# --------------------------------------------------------------------------- Markdown 导出
def _safe_filename(value):
    text = str(value or "").strip()
    text = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    text = text[:60].strip(" .")
    return text or "未命名"


def _atomic_write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _assign_concept_files(store):
    """为每个概念分配 知识容器/分类/<分类>/<概念>.md 的归档路径（写入 c["file"]）。"""
    used = {}
    for c in sorted(store["concepts"].values(), key=lambda x: str(x.get("id", ""))):
        folder = _safe_filename(c.get("category") or "未分类")
        base = _safe_filename(c.get("name") or c.get("id") or "未命名")
        if not base.lower().endswith(".md"):
            base += ".md"
        rel = "分类/%s/%s" % (folder, base)
        if rel.lower() in used:
            stem = base[:-3]
            rel = "分类/%s/%s-%s.md" % (folder, stem, c.get("id", "x"))
        used[rel.lower()] = c.get("id")
        c["file"] = rel
    return store


def _rel_text(store, cid):
    names = {k: v.get("name", k) for k, v in store["concepts"].items()}
    parts = []
    for r in store["relations"]:
        if r.get("from") == cid and r.get("to") in names:
            parts.append("%s → %s" % (REL_LABELS.get(r.get("type"), r.get("type")), names[r["to"]]))
        elif r.get("to") == cid and r.get("from") in names:
            label = REL_LABELS_IN.get(r.get("type"), REL_LABELS.get(r.get("type"), r.get("type")))
            parts.append("%s ← %s" % (label, names[r["from"]]))
    return "；".join(parts)


def _concept_links_for_wiki(store, cid):
    rows = []
    names = {k: v.get("name", k) for k, v in store["concepts"].items()}
    for r in store["relations"]:
        if r.get("from") == cid and r.get("to") in names:
            rows.append((REL_LABELS.get(r.get("type"), r.get("type")), names[r["to"]]))
        elif r.get("to") == cid and r.get("from") in names:
            rows.append((REL_LABELS_IN.get(r.get("type"), REL_LABELS.get(r.get("type"), r.get("type"))), names[r["from"]]))
    return rows


def concept_markdown(store, c):
    """单个概念的 Markdown 归档文件内容（含 YAML front matter，可直接放 Obsidian）。"""
    name = c.get("name") or "未命名"
    lines = ["---"]
    lines.append("title: %s" % json.dumps(name, ensure_ascii=False))
    lines.append("category: %s" % json.dumps(c.get("category") or "未分类", ensure_ascii=False))
    lines.append("mastery: %d" % max(0, min(3, int(c.get("mastery") or 0))))
    lines.append("mastery_label: %s" % json.dumps(MASTERY_LABELS[max(0, min(3, int(c.get("mastery") or 0)))], ensure_ascii=False))
    lines.append("source: %s" % json.dumps(SOURCE_LABELS.get(c.get("source", "manual"), "手动添加"), ensure_ascii=False))
    lines.append("auto: %s" % ("true" if c.get("auto") else "false"))
    lines.append("ai_filled: %s" % ("true" if c.get("ai_filled") else "false"))
    lines.append("created: %s" % json.dumps(c.get("created_at", ""), ensure_ascii=False))
    lines.append("updated: %s" % json.dumps(c.get("updated_at", ""), ensure_ascii=False))
    lines.append("aliases: %s" % json.dumps(c.get("aliases", []), ensure_ascii=False))
    lines.append("links: %s" % json.dumps([l.get("url", "") for l in c.get("links", [])], ensure_ascii=False))
    lines.append("---")
    lines.append("")
    lines.append("# %s" % name)
    lines.append("")
    meta = ["分类：%s" % (c.get("category") or "未分类"), "掌握度：%s" % MASTERY_LABELS[max(0, min(3, int(c.get("mastery") or 0)))], "来源：%s" % SOURCE_LABELS.get(c.get("source", "manual"), "手动添加")]
    if c.get("auto"):
        meta.append("自动衍生")
    if c.get("ai_filled"):
        meta.append("AI 提炼")
    lines.append("> " + " ｜ ".join(meta))
    lines.append("")
    if c.get("summary"):
        lines.append("## 一句话理解")
        lines.append("")
        lines.append(c["summary"])
        lines.append("")
    if c.get("points"):
        lines.append("## 关键要点")
        lines.append("")
        for p in c["points"]:
            lines.append("- %s" % p)
        lines.append("")
    if c.get("analogy"):
        lines.append("## 生活类比")
        lines.append("")
        lines.append(c["analogy"])
        lines.append("")
    if c.get("example"):
        lines.append("## 例子")
        lines.append("")
        lines.append(c["example"])
        lines.append("")
    if c.get("pitfall"):
        lines.append("## 常见误区")
        lines.append("")
        lines.append(c["pitfall"])
        lines.append("")
    if c.get("quiz"):
        lines.append("## 自测")
        lines.append("")
        for i, q in enumerate(c["quiz"], 1):
            lines.append("%d. **Q：** %s" % (i, q.get("q", "")))
            lines.append("")
            lines.append("   **A：** %s" % q.get("a", ""))
            lines.append("")
    if c.get("note"):
        lines.append("## 我的理解")
        lines.append("")
        for ln in str(c["note"]).splitlines():
            lines.append("> %s" % ln)
        lines.append("")
    rel_rows = _concept_links_for_wiki(store, c.get("id"))
    if rel_rows:
        lines.append("## 关联概念")
        lines.append("")
        for label, other in rel_rows:
            lines.append("- **%s**：[[%s]]" % (label, other))
        lines.append("")
    if c.get("links"):
        lines.append("## 来源链接")
        lines.append("")
        for link in c["links"]:
            lines.append("- [%s](<%s>)" % (link.get("title") or link.get("url"), link.get("url")))
        lines.append("")
    if c.get("images"):
        lines.append("## 图片")
        lines.append("")
        for img in c["images"]:
            if img.get("file"):
                lines.append("![%s](../../媒体/%s)" % (img.get("caption") or name, img.get("file")))
        lines.append("")
    if c.get("kb"):
        lines.append("## 配套章节")
        lines.append("")
        lines.append("- [%s](<../../../knowledge-base/%s>)" % (re.sub(r"\.md$", "", str(c["kb"]), flags=re.I), c["kb"]))
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("> 此文件由「AI 学习台 · 知识容器」自动归档，每次在看板里更新都会同步写入；直接改本文件会在下次同步时被覆盖。")
    lines.append("")
    return "\n".join(lines)


def sync_archive(store):
    """把每个概念同步成 知识容器/分类/<分类>/<概念>.md；分类变化会自动移动，删除的概念文件会被清理。"""
    _assign_concept_files(store)
    VAULT_CLASS_DIR.mkdir(parents=True, exist_ok=True)
    expected = set()
    for c in store["concepts"].values():
        rel = c.get("file")
        if not rel:
            continue
        expected.add(rel.lower())
        path = VAULT_DIR / rel
        text = concept_markdown(store, c)
        try:
            current = path.read_text(encoding="utf-8") if path.exists() else None
        except Exception:
            current = None
        if current != text:
            _atomic_write_text(path, text)
    try:
        if VAULT_CLASS_DIR.exists():
            for path in VAULT_CLASS_DIR.rglob("*.md"):
                rel = path.relative_to(VAULT_DIR).as_posix()
                if rel.lower() not in expected:
                    try:
                        path.unlink()
                    except OSError:
                        pass
            dirs = sorted([p for p in VAULT_CLASS_DIR.rglob("*") if p.is_dir()], key=lambda p: len(p.parts), reverse=True)
            for d in dirs:
                try:
                    d.rmdir()
                except OSError:
                    pass
    except Exception:
        pass
    return len(expected)


def _archive_concept_file(store, c):
    """概念被移除时，把它当前的归档文件复制到 知识容器/归档/<分类>/，返回归档路径或 None。"""
    try:
        _assign_concept_files(store)
        src = VAULT_DIR / c.get("file", "") if c.get("file") else None
        text = ""
        if src and src.exists():
            text = src.read_text(encoding="utf-8")
        if not text:
            text = concept_markdown(store, c)
        folder = ARCHIVE_DIR / _safe_filename(c.get("category") or "未分类")
        folder.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        base = _safe_filename(c.get("name") or c.get("id") or "未命名")
        if base.lower().endswith(".md"):
            base = base[:-3]
        dest = folder / ("%s-%s.md" % (base, stamp))
        n = 2
        while dest.exists():
            dest = folder / ("%s-%s-%d.md" % (base, stamp, n))
            n += 1
        dest.write_text(
            text
            + "\n\n---\n\n> 已从知识容器移除并归档（原分类：%s；归档时间：%s）。\n"
            % (c.get("category") or "未分类", _now()),
            encoding="utf-8",
        )
        return dest
    except Exception:
        return None


def _write_vault_readme(store=None):
    store = store or load_store()
    count = len(store["concepts"])
    lines = [
        "# 知识容器 · 归档文件夹",
        "",
        "> 这个文件夹由看板「知识容器」自动维护：每次放入 / 编辑 / 衍生 / 调整分类 / AI 提炼后都会同步更新。",
        "> **请以 `data/knowledge.json` 为准**；直接编辑这里的 `.md` 会在下次同步时被覆盖。",
        "",
        "## 目录",
        "",
        "| 路径 | 内容 |",
        "| --- | --- |",
        "| [我的知识容器.md](<./我的知识容器.md>) | 全部概念的总览（按分类排列，适合快速浏览 / 打印） |",
        "| `分类/<分类>/<概念>.md` | 每个概念一张卡片，按分类自动归档，可放进 Obsidian 等 Markdown 工具 |",
        "| `媒体/` | 图片知识点（PNG / JPG / WEBP / GIF） |",
        "| `归档/` | 从容器移除的概念存档（保留原卡片，不丢内容） |",
        "",
        "## 当前状态",
        "",
    ]
    lines.append("- 概念：%d 个" % count)
    lines.append("- 关联：%d 条" % len(store["relations"]))
    counts = {}
    for c in store["concepts"].values():
        cat = c.get("category") or "未分类"
        counts[cat] = counts.get(cat, 0) + 1
    if counts:
        lines.append("- 分类：" + " · ".join("%s %d" % (cat, counts.get(cat, 0)) for cat in CATEGORIES if counts.get(cat)))
    lines.append("- 更新：%s" % (store.get("updated_at") or "—"))
    lines.extend(
        [
            "",
            "## 自动分类与归档规则",
            "",
            "- **自动分类**：新概念按关键词打分自动归到 AI 基础 / 编程基础 / 工程与上线 / 产品与增长 / 学习方法；无法判断时进「未分类」。",
            "- **手动改分类**：在看板卡片详情里改「分类」，对应的 `.md` 文件会自动移动到新分类文件夹，链接不变（`[[概念名]]`）。",
            "- **自动更新**：每次放入、编辑「我的理解」、改掌握度、继续衍生、AI 提炼后，所有相关文件都会随之重写；不需要手动导出。",
            "- **归档**：移除概念时，原卡片会复制到 `归档/<分类>/<概念>-<时间>.md`；需要恢复时把文件内容贴回看板即可。",
            "- **图片**：图片保存在 `媒体/`，卡片用相对路径引用；移除概念不会自动删除图片文件。",
            "",
            "## 怎么用",
            "",
            "1. **看板**：双击工作区里的「启动学习看板.bat」，打开「知识容器」页，放入概念 / 链接 / 图片；支持思维导图和卡片详情。",
            "2. **批量操作**：`python tools/study.py kb list`、`kb show \"技术栈\"`、`kb expand \"技术栈\" --depth 2`、`kb add \"新的概念\"`。",
            "3. **Obsidian**：把本文件夹作为仓库或子文件夹打开；概念之间用 `[[概念名]]` 互链，front matter 里有分类、掌握度、来源链接。",
            "4. **迁移**：备份 `data/knowledge.json` 和本文件夹即可；换机器后运行 `python tools/study.py kb export` 重新同步归档。",
            "",
            "---",
            "",
            "> 自动生成于 %s；本文件会随容器变化自动更新。" % _now(),
            "",
        ]
    )
    _atomic_write_text(VAULT_README, "\n".join(lines))


def export_markdown_text(store=None):
    store = store or load_store()
    concepts = list(store["concepts"].values())
    order = {name: i for i, name in enumerate(CATEGORIES)}
    concepts.sort(key=lambda c: (order.get(c.get("category"), 99), c.get("created_at", ""), c.get("name", "")))
    counts = {}
    for c in concepts:
        cat = c.get("category") or "未分类"
        counts[cat] = counts.get(cat, 0) + 1
    lines = ["# 我的知识容器", ""]
    lines.append("> 导出时间：%s ｜ 共 %d 个概念、%d 条关联" % (_now(), len(concepts), len(store["relations"])))
    lines.append("> 数据源：`data/knowledge.json`（看板里的「知识容器」页面可编辑）")
    lines.append("> 归档：每个概念同时保存为 `知识容器/分类/<分类>/<概念>.md`（随看板自动更新）；移除的概念存到 `知识容器/归档/`")
    lines.append("")
    if not concepts:
        lines.append("还没有内容。打开看板，在「知识容器」里放入今天新学的概念，比如：技术栈、项目结构。")
        lines.append("")
        return "\n".join(lines)
    lines.append("分类统计：" + " · ".join("%s %d" % (cat, counts.get(cat, 0)) for cat in CATEGORIES if counts.get(cat)))
    lines.append("")
    for cat in CATEGORIES:
        group = [c for c in concepts if (c.get("category") or "未分类") == cat]
        if not group:
            continue
        lines.append("## %s" % cat)
        lines.append("")
        for c in group:
            lines.append("### %s" % c.get("name", "未命名"))
            lines.append("")
            meta_bits = [SOURCE_LABELS.get(c.get("source", "manual"), "手动添加")]
            if c.get("auto"):
                meta_bits.append("自动衍生")
            if c.get("ai_filled"):
                meta_bits.append("AI 提炼")
            meta_bits.append("掌握度：%s" % MASTERY_LABELS[int(c.get("mastery") or 0)])
            if c.get("links"):
                meta_bits.append("来源：链接")
            if c.get("images"):
                meta_bits.append("图片 %d 张" % len(c["images"]))
            lines.append("- " + " ｜ ".join(meta_bits))
            if c.get("summary"):
                lines.append("- **一句话**：%s" % c["summary"])
            if c.get("points"):
                lines.append("- **关键要点**：")
                for p in c["points"]:
                    lines.append("  - %s" % p)
            if c.get("analogy"):
                lines.append("- **类比**：%s" % c["analogy"])
            if c.get("example"):
                lines.append("- **例子**：%s" % c["example"])
            if c.get("pitfall"):
                lines.append("- **常见误区**：%s" % c["pitfall"])
            if c.get("quiz"):
                lines.append("- **自测**：")
                for q in c["quiz"]:
                    lines.append("  - Q：%s ｜ A：%s" % (q.get("q", ""), q.get("a", "")))
            if c.get("note"):
                lines.append("- **我的理解**：")
                for ln in str(c["note"]).splitlines():
                    lines.append("  > %s" % ln)
            rel = _rel_text(store, c.get("id"))
            if rel:
                lines.append("- **关联**：%s" % rel)
            for link in c.get("links", []):
                lines.append("- **链接**：[%s](<%s>)" % (link.get("title") or link.get("url"), link.get("url")))
            for img in c.get("images", []):
                lines.append("- **图片**：![%s](媒体/%s)" % (img.get("caption") or c.get("name") or "图片", img.get("file")))
            lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("> 由 AI 学习台 · 知识容器自动生成，可直接用 Obsidian / Typora 打开。")
    lines.append("")
    return "\n".join(lines)


def write_export(store=None):
    store = store or load_store()
    VAULT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        sync_archive(store)
    except Exception:
        pass
    text = export_markdown_text(store)
    _atomic_write_text(EXPORT_PATH, text)
    try:
        _write_vault_readme(store)
    except Exception:
        pass
    return EXPORT_PATH


# --------------------------------------------------------------------------- 终端展示
def concept_line(store, cid, width=86):
    c = store["concepts"][cid]
    lines = []
    lines.append("【%s】  %s%s" % (c.get("name", ""), c.get("category", "未分类"), "" if c.get("source") == "seed" else " · " + SOURCE_LABELS.get(c.get("source", ""), "")))
    meta = "掌握度：%s" % MASTERY_LABELS[int(c.get("mastery") or 0)]
    if c.get("auto"):
        meta += " ｜ 自动衍生"
    if c.get("ai_filled"):
        meta += " ｜ AI 提炼"
    lines.append("  " + meta)
    if c.get("summary"):
        lines.append("  一句话：%s" % c["summary"])
    if c.get("points"):
        lines.append("  要点：")
        for p in c["points"]:
            lines.append("    - %s" % p)
    if c.get("analogy"):
        lines.append("  类比：%s" % c["analogy"])
    if c.get("example"):
        lines.append("  例子：%s" % c["example"])
    if c.get("pitfall"):
        lines.append("  误区：%s" % c["pitfall"])
    if c.get("quiz"):
        lines.append("  自测：")
        for q in c["quiz"]:
            lines.append("    Q：%s" % q.get("q", ""))
            lines.append("    A：%s" % q.get("a", ""))
    if c.get("note"):
        lines.append("  我的理解：%s" % c["note"].replace("\n", "\n            "))
    rel = _rel_text(store, cid)
    if rel:
        lines.append("  关联：%s" % rel)
    for link in c.get("links", []):
        lines.append("  链接：%s %s" % (link.get("title", ""), link.get("url", "")))
    for img in c.get("images", []):
        lines.append("  图片：知识容器/媒体/%s" % img.get("file", ""))
    if c.get("file"):
        lines.append("  归档文件：知识容器/%s" % c["file"])
    return "\n".join(lines)
