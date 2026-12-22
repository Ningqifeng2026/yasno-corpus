# -*- coding: utf-8 -*-
"""语料质量体检：同译名、近重复句子、跨表同名、分布空缺。

`validate` 管的是「格式对不对」（列数、枚举、主键、空字段），
`audit` 管的是「内容像不像样」：同一个中文译名是否对应了多个俄语词、
两句话是不是几乎一样、同一个俄语词是否同时出现在多张表里、
难度 × 领域矩阵里还有哪些空格。

用法::

    python -m yasno_corpus.audit
    python -m yasno_corpus.audit --json
    python -m yasno_corpus.audit --threshold 0.9 --data-dir path/to/data

退出码：0 = 没有需要处理的告警；1 = 句子/评测集存在近重复或同译文重复；
2 = 参数错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from typing import Dict, List, Optional

from . import schema
from .loaders import Corpus, fold, get_corpus

DEFAULT_THRESHOLD = 0.85

_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_WS_RE = re.compile(r"\s+")


def norm_ru(text: str) -> str:
    """近重复比较用的俄语归一化：fold + 标点变空格 + 压缩空白。"""
    s = _PUNCT_RE.sub(" ", fold(text or ""))
    return _WS_RE.sub(" ", s).strip()


def norm_zh(text: str) -> str:
    """同译名比较用的中文归一化：去空白与标点。"""
    return _PUNCT_RE.sub("", _WS_RE.sub("", fold(text or "")))


def _zh_groups(rows: List[Dict[str, str]], id_key: str) -> List[Dict[str, object]]:
    """按中文译名分组，返回出现 >1 次的组（按组大小、名称排序）。"""
    groups: Dict[str, List[Dict[str, str]]] = {}
    for r in rows:
        key = norm_zh(r.get("zh", ""))
        if not key:
            continue
        groups.setdefault(key, []).append(r)
    out: List[Dict[str, object]] = []
    for key, items in groups.items():
        if len(items) < 2:
            continue
        out.append(
            {
                "zh": items[0].get("zh", ""),
                "ru": [it.get("ru", "") for it in items],
                "ids": [it.get(id_key, "") for it in items],
                "count": len(items),
            }
        )
    out.sort(key=lambda g: (-g["count"], str(g["zh"])))
    return out


def _drop_aspect_partners(
    groups: List[Dict[str, object]], rows: List[Dict[str, str]]
) -> List[Dict[str, object]]:
    """词库专用：完成体/未完成体对应词共享译名属正常情况，不计入同译名。"""
    pair_map: Dict[str, set] = {}
    by_key: Dict[str, Dict[str, str]] = {}
    for r in rows:
        k = fold(r.get("ru", ""))
        if not k:
            continue
        by_key[k] = r
        if r.get("pair"):
            pair_map.setdefault(k, set()).add(fold(r["pair"]))
    out: List[Dict[str, object]] = []
    for g in groups:
        keys = [fold(k) for k in g["ru"]]
        kept = []
        for k in keys:
            partners = pair_map.get(k, set())
            if any(
                o != k and (o in partners or k in pair_map.get(o, set()))
                for o in keys
            ):
                continue
            kept.append(k)
        if len(kept) >= 2 and all(k in by_key for k in kept):
            g2 = dict(g)
            g2["ru"] = [by_key[k]["ru"] for k in kept]
            g2["count"] = len(kept)
            out.append(g2)
    return out

def near_duplicates(
    rows: List[Dict[str, str]], threshold: float = DEFAULT_THRESHOLD
) -> List[Dict[str, object]]:
    """句子两两比较规范化俄语文本，返回相似度 ≥ threshold 的对（从高到低）。"""
    items = sorted(
        ((r, norm_ru(r.get("ru", ""))) for r in rows if r.get("ru")),
        key=lambda x: len(x[1]),
    )
    pairs: List[Dict[str, object]] = []
    for i in range(len(items)):
        ra, na = items[i]
        for j in range(i + 1, len(items)):
            rb, nb = items[j]
            la, lb = len(na), len(nb)
            if lb - la > max(la, lb) * 0.35:
                break  # 已按长度排序，后面的只会更长
            if na == nb:
                ratio = 1.0
            else:
                sm = SequenceMatcher(None, na, nb)
                if sm.quick_ratio() < threshold:
                    continue
                ratio = sm.ratio()
            if ratio >= threshold:
                pairs.append(
                    {
                        "a": ra.get("id", ""),
                        "b": rb.get("id", ""),
                        "ratio": round(ratio, 3),
                        "ru_a": ra.get("ru", ""),
                        "ru_b": rb.get("ru", ""),
                    }
                )
    pairs.sort(key=lambda p: (-p["ratio"], str(p["a"]), str(p["b"])))
    return pairs


def cross_table(corpus: Corpus) -> List[Dict[str, object]]:
    """同一个俄语词（fold 后）出现在多张表里的情况。"""
    tables = {
        "names": corpus.names(),
        "terms": corpus.terms(),
        "loanwords": corpus.loanwords(),
    }
    seen: Dict[str, Dict[str, str]] = {}
    for name, rows in tables.items():
        for r in rows:
            key = fold(r.get("ru", ""))
            if key:
                seen.setdefault(key, {})[name] = r.get("ru", "")
    out = [
        {"ru": sorted(by_table.values())[0], "tables": sorted(by_table), "total": len(by_table)}
        for by_table in seen.values()
        if len(by_table) > 1
    ]
    out.sort(key=lambda x: str(x["ru"]))
    return out


def gaps(corpus: Corpus) -> Dict[str, object]:
    """平行句「难度 × 领域」矩阵里计数为 0 的格子。"""
    levels = ("A1", "A2", "B1", "B2", "C1", "C2")
    domains = (
        "daily", "travel", "business", "tech", "literature", "news",
        "general", "language", "science", "education", "health",
    )
    counts = {(lv, dm): 0 for lv in levels for dm in domains}
    for r in corpus.sentences():
        key = (r.get("level", ""), r.get("domain", ""))
        if key in counts:
            counts[key] += 1
    empty = [[lv, dm] for (lv, dm), n in counts.items() if n == 0]
    return {"levels": list(levels), "domains": list(domains), "cells": empty}


def audit(
    corpus: Optional[Corpus] = None,
    threshold: float = DEFAULT_THRESHOLD,
    data_dir: Optional[str] = None,
) -> Dict[str, object]:
    """对整套语料做体检，返回可直接 json.dumps 的 dict。"""
    c = corpus if corpus is not None else (Corpus(data_dir) if data_dir else get_corpus())
    sents = c.sentences()
    ev = c.eval_set()
    zh = {
        "sentences": _zh_groups(sents, "id"),
        "eval": _zh_groups(ev, "id"),
        "names": _zh_groups(c.names(), "ru"),
        "terms": _zh_groups(c.terms(), "ru"),
        "loanwords": _zh_groups(c.loanwords(), "ru"),
        "lexicon": _drop_aspect_partners(_zh_groups(c.lexicon(), "ru"), c.lexicon()),
    }
    near = near_duplicates(sents + ev, threshold)
    ct = cross_table(c)
    gp = gaps(c)
    problems = (
        len(near)
        + len(zh["sentences"])
        + len(zh["eval"])
    )
    return {
        "version": schema.VERSION,
        "threshold": threshold,
        "totals": c.stats(),
        "zh_duplicates": zh,
        "near_duplicates": near,
        "cross_table": ct,
        "gaps": gp,
        "problems": problems,
    }


def _fmt_groups(groups: List[Dict[str, object]], limit: int = 8) -> str:
    names = ["%s（%d）" % (g["zh"], g["count"]) for g in groups[:limit]]
    more = "" if len(groups) <= limit else " …"
    return " · ".join(names) + more


def format_audit(rep: Dict[str, object]) -> str:
    """把 audit() 的结果渲染成中文报表。"""
    t = rep["totals"]
    lines: List[str] = []
    lines.append("%s v%s · 质量体检" % (schema.CORPUS_NAME, rep["version"]))
    lines.append(
        "总计    平行句 %d · 评测集 %d · 专名 %d · 术语 %d · 外来词 %d · 词库 %d"
        % (
            t["sentences"], t["eval"], t["names"], t["terms"], t["loanwords"],
            t.get("lexicon", 0),
        )
    )
    lines.append("")
    zh = rep["zh_duplicates"]
    lines.append("同译名（中文相同、俄语不同；多为异名/近义，供人工复核）")
    for label, kind in (
        ("平行句", "sentences"),
        ("评测集", "eval"),
        ("专名", "names"),
        ("术语", "terms"),
        ("外来词", "loanwords"),
        ("词库", "lexicon"),
    ):
        g = zh[kind]
        if g:
            lines.append("  %-4s %2d 组：%s" % (label, len(g), _fmt_groups(g)))
        else:
            lines.append("  %-4s  0 组" % label)
    lines.append("")
    near = rep["near_duplicates"]
    lines.append("近重复句子（规范化俄语相似度 ≥ %.2f）：%d 对" % (rep["threshold"], len(near)))
    for p in near[:20]:
        lines.append("  %.3f  %s ↔ %s" % (p["ratio"], p["ru_a"], p["ru_b"]))
    if len(near) > 20:
        lines.append("  … 另有 %d 对（用 --json 查看全部）" % (len(near) - 20))
    lines.append("")
    ct = rep["cross_table"]
    lines.append("跨表同名（同一俄语词出现在多张表）：%d 个" % len(ct))
    if ct:
        shown = " · ".join("%s〔%s〕" % (x["ru"], "+".join(x["tables"])) for x in ct[:20])
        lines.append("  " + shown + ("" if len(ct) <= 20 else " …"))
    lines.append("")
    gp = rep["gaps"]
    cells = gp["cells"]
    lines.append("分布空缺（难度 × 领域 = 0）：%d 格" % len(cells))
    if cells:
        lines.append("  " + " · ".join("%s × %s" % (lv, dm) for lv, dm in cells))
    lines.append("")
    if rep["problems"]:
        lines.append("结论：发现 %d 处需要处理（近重复 / 句表同译文重复）" % rep["problems"])
    else:
        lines.append("结论：通过（无近重复、无句子同译文重复）")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m yasno_corpus.audit",
        description="语料质量体检：同译名、近重复句子、跨表同名、分布空缺。",
    )
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--data-dir", help="数据目录（默认使用包内 data/）")
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="近重复相似度阈值，0–1（默认 %.2f）" % DEFAULT_THRESHOLD,
    )
    args = parser.parse_args(argv)
    if not (0.0 < args.threshold <= 1.0):
        parser.error("--threshold 必须在 (0, 1] 内")
    c = Corpus(args.data_dir) if args.data_dir else get_corpus()
    rep = audit(c, threshold=args.threshold)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(format_audit(rep))
    return 1 if rep["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
