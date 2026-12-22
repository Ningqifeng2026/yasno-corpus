# -*- coding: utf-8 -*-
"""双向查词命令行：俄语 -> 中文，中文 -> 俄语。

覆盖 专名（names）、术语（terms）、外来词（loanwords）、词库（lexicon），
并附带包含该词的平行句。

用法::

    python -m yasno_corpus.lookup Пушкин            # 俄语精确查词
    python -m yasno_corpus.lookup пушкина            # 大小写 / ё-е 不敏感
    python -m yasno_corpus.lookup 通货膨胀            # 中文反查
    python -m yasno_corpus.lookup 海参崴              # 中文子串匹配
    python -m yasno_corpus.lookup судебный пристав   # 多词短语
    python -m yasno_corpus.lookup какао --json        # 机器可读输出
    python -m yasno_corpus.lookup Москва --only names,sentences --examples 5
    python -m yasno_corpus.lookup инфляция --examples 0   # 不显示例句

输出为人类可读文本；`--json` 时输出::

    {"query": ..., "lang": "ru|zh|auto",
     "exact": [{"kind": "name", ...}],       # 精确命中（zh 模式下为 zh 全等）
     "related": [{"kind": "term", ...}],     # 子串 / 备选译名命中
     "sentences": [{"id": ..., "ru": ..., "zh": ...}]}

退出码：0 = 有命中，1 = 没有任何命中，2 = 参数错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Dict, List, Optional, Sequence

from .loaders import Corpus, apply_stress, fold, get_corpus
from .schema import ASPECTS, NAME_TYPES, PARTS_OF_SPEECH

Cyrillic_RE = re.compile(r"[\u0400-\u04FF]")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

#: kind -> 中文标签
KIND_ZH = {"name": "专名", "term": "术语", "loanword": "外来词", "lexicon": "词库"}

#: 允许的 --only 取值（含别名）-> 规范化后的 kind
ONLY_ALIASES = {
    "name": "name", "names": "name", "专名": "name",
    "term": "term", "terms": "term", "术语": "term",
    "loanword": "loanword", "loanwords": "loanword", "外来词": "loanword",
    "lexicon": "lexicon", "lex": "lexicon", "lexicons": "lexicon", "词库": "lexicon",
    "sentence": "sentences", "sentences": "sentences", "sent": "sentences", "例句": "sentences",
    "eval": "eval", "评测集": "eval",
}
ALL_KINDS = ("name", "term", "loanword", "lexicon")
ALL_ONLY = ALL_KINDS + ("sentences", "eval")

DOMAIN_ZH = {
    "daily": "日常", "tech": "科技", "travel": "旅游", "business": "商务",
    "news": "新闻", "literature": "文学", "education": "教育", "health": "医疗",
    "science": "科学", "language": "语言", "general": "综合", "legal": "法律",
}
GENDER_ZH = {"m": "阳性", "f": "阴性", "n": "中性", "mf": "通性", "pl": "只有复数", "": "—"}
DECLENSION_ZH = {"indecl": "不变格", "decl": "可变格"}
POS_ZH = dict(PARTS_OF_SPEECH)
ASPECT_ZH = {"ipf": "未完成体", "pf": "完成体", "": "—"}
_ASPECTS = set(ASPECTS)

_LOOKUP_FN = {
    "name": "lookup_name",
    "term": "lookup_term",
    "loanword": "lookup_loanword",
    "lexicon": "lookup_lexicon",
}


def detect_lang(query: str) -> str:
    """'zh' = 含汉字；'ru' = 含西里尔字母；否则 'auto'（按拉丁/其他字符处理）。"""
    if CJK_RE.search(query or ""):
        return "zh"
    if Cyrillic_RE.search(query or ""):
        return "ru"
    return "auto"


def _parse_only(only: Optional[str]) -> List[str]:
    if not only:
        return list(ALL_KINDS) + ["sentences"]
    out: List[str] = []
    for part in only.replace("，", ",").split(","):
        key = part.strip().casefold()
        if not key:
            continue
        if key not in ONLY_ALIASES:
            raise ValueError("未知的表名: %r（可选：%s）" % (part.strip(), ", ".join(ALL_ONLY)))
        kind = ONLY_ALIASES[key]
        if kind not in out:
            out.append(kind)
    return out or list(ALL_KINDS) + ["sentences"]


def _haystack(row: Dict[str, str]) -> str:
    return fold(" | ".join((row.get("ru", ""), row.get("zh", ""), row.get("alt", ""))))


def _search_rows(corpus: Corpus, kinds: Sequence[str], query: str, limit: int) -> List[Dict[str, str]]:
    """在指定表的 ru / zh / alt 里做子串匹配，返回带 kind 的行（去重）。"""
    q = fold(query)
    if not q:
        return []
    fn = {"name": corpus.names, "term": corpus.terms, "loanword": corpus.loanwords,
          "lexicon": corpus.lexicon}
    out: List[Dict[str, str]] = []
    seen = set()
    for kind in kinds:
        if kind not in fn:
            continue
        for row in fn[kind]():
            key = (kind, row["ru"])
            if key in seen:
                continue
            if q in _haystack(row):
                seen.add(key)
                item = {"kind": kind}
                item.update(row)
                out.append(item)
                if len(out) >= limit:
                    return out
    return out


def _related_zh(corpus: Corpus, kinds: Sequence[str], query: str, limit: int) -> List[Dict[str, str]]:
    """中文模式下的子串匹配：中文没有大小写，直接按原串在 zh / alt 里找。"""
    target = (query or "").strip()
    if not target:
        return []
    fn = {"name": corpus.names, "term": corpus.terms, "loanword": corpus.loanwords,
          "lexicon": corpus.lexicon}
    out: List[Dict[str, str]] = []
    for kind in kinds:
        if kind not in fn:
            continue
        for row in fn[kind]():
            hay = row.get("zh", "") + " | " + row.get("alt", "")
            if target in hay:
                item = {"kind": kind}
                item.update(row)
                out.append(item)
                if len(out) >= limit:
                    return out
    return out


def _find_sentences(
    corpus: Corpus, query: str, lang: str, limit: int, include_eval: bool = False
) -> List[Dict[str, str]]:
    """找包含查询词的平行句（俄语按 ru 子串，中文按 zh 子串）。"""
    if limit <= 0:
        return []
    q = fold(query)
    target = (query or "").strip()
    out: List[Dict[str, str]] = []
    pools = [("seed", corpus.sentences())]
    if include_eval:
        pools.append(("eval", corpus.eval_set()))
    for split, rows in pools:
        for row in rows:
            if lang == "zh":
                hit = target in row.get("zh", "")
            else:
                hit = q in fold(row.get("ru", ""))
            if hit:
                item = {"kind": "sentence", "split": split, "id": row["id"],
                        "ru": row["ru"], "zh": row["zh"]}
                if "level" in row:
                    item["level"] = row["level"]
                if "domain" in row:
                    item["domain"] = row["domain"]
                if "tags" in row:
                    item["tags"] = row["tags"]
                out.append(item)
                if len(out) >= limit:
                    return out
    return out


def lookup(
    query: str,
    corpus: Optional[Corpus] = None,
    only: Optional[Sequence[str]] = None,
    limit: int = 10,
    examples: int = 3,
) -> Dict[str, object]:
    """程序化查词入口。返回 {"query","lang","exact","related","sentences"}。"""
    c = corpus or get_corpus()
    query = (query or "").strip()
    if not query:
        raise ValueError("查询词不能为空")
    kinds = [k for k in (only or (list(ALL_KINDS) + ["sentences"])) if k in ALL_ONLY]
    table_kinds = [k for k in kinds if k in ALL_KINDS]
    want_sent = "sentences" in kinds
    lang = detect_lang(query)
    exact: List[Dict[str, str]] = []
    related: List[Dict[str, str]] = []

    if lang == "zh":
        target = query
        seen = set()
        for kind in table_kinds:
            for row in {"name": c.names, "term": c.terms, "loanword": c.loanwords,
                        "lexicon": c.lexicon}[kind]():
                if row.get("zh", "") == target:
                    item = {"kind": kind}
                    item.update(row)
                    exact.append(item)
                    seen.add((kind, row["ru"]))
        for item in _related_zh(c, table_kinds, target, limit + len(exact)):
            if (item["kind"], item["ru"]) not in seen:
                related.append(item)
                seen.add((item["kind"], item["ru"]))
    else:
        seen = set()
        for kind in table_kinds:
            row = getattr(c, _LOOKUP_FN[kind])(query)
            if row is not None:
                item = {"kind": kind}
                item.update(row)
                exact.append(item)
                seen.add((kind, row["ru"]))
        # 精确查不到时，再看 ru / alt / zh 的子串匹配
        for item in _search_rows(c, table_kinds, query, limit + len(exact)):
            if (item["kind"], item["ru"]) not in seen:
                related.append(item)
                seen.add((item["kind"], item["ru"]))

    sentences = (
        _find_sentences(c, query, lang, examples, include_eval="eval" in kinds)
        if want_sent and examples > 0
        else []
    )
    return {
        "query": query,
        "lang": lang,
        "exact": exact[:limit],
        "related": related[:limit],
        "sentences": sentences,
    }


# ---------------------------------------------------------------- 文本渲染

def _line_for_item(item: Dict[str, str]) -> str:
    kind = item.get("kind", "")
    if kind == "name":
        g = item.get("gender", "")
        parts = ["类型：" + NAME_TYPES.get(item.get("type", ""), item.get("type", "") or "—")]
        if g:
            parts.append("性别：" + GENDER_ZH.get(g, g))
        if item.get("alt"):
            parts.append("备选：" + item["alt"])
        head = "%s → %s" % (item["ru"], item["zh"])
        tail = "\n    " + "  ".join(parts)
        if item.get("note"):
            tail += "\n    备注：" + item["note"]
        return head + tail
    if kind == "term":
        dom = item.get("domain", "")
        head = "%s → %s  [%s]" % (item["ru"], item["zh"], DOMAIN_ZH.get(dom, dom or "—"))
        tail = ""
        if item.get("alt"):
            tail += "\n    备选：" + item["alt"]
        if item.get("note"):
            tail += "\n    备注：" + item["note"]
        return head + tail
    if kind == "loanword":
        g = item.get("gender", "")
        d = item.get("declension", "")
        head = "%s → %s" % (item["ru"], item["zh"])
        tail = "\n    性别：%s  %s" % (GENDER_ZH.get(g, g or "—"), DECLENSION_ZH.get(d, d or "—"))
        if item.get("example"):
            tail += "\n    例句：" + item["example"]
        if item.get("note"):
            tail += "\n    备注：" + item["note"]
        return head + tail
    if kind == "lexicon":
        pos = item.get("pos", "")
        head_word = apply_stress(item.get("ru", ""), item.get("stress", "0"))
        head = "%s → %s  [%s · %s]" % (
            head_word, item.get("zh", ""), POS_ZH.get(pos, pos or "—"), item.get("level", "") or "—"
        )
        meta: List[str] = []
        if item.get("gender"):
            meta.append("性：" + GENDER_ZH.get(item["gender"], item["gender"]))
        aspect = item.get("aspect", "")
        if aspect in _ASPECTS and aspect:
            meta.append("体：" + ASPECT_ZH.get(aspect, aspect))
        if item.get("pair"):
            meta.append("对应体：" + item["pair"])
        if item.get("domain"):
            meta.append("领域：" + DOMAIN_ZH.get(item["domain"], item["domain"]))
        tail = ("\n    " + "  ".join(meta)) if meta else ""
        if item.get("example_ru"):
            tail += "\n    例句：" + item["example_ru"]
            if item.get("example_zh"):
                tail += "\n          " + item["example_zh"]
        if item.get("note"):
            tail += "\n    备注：" + item["note"]
        return head + tail
    return "%s → %s" % (item.get("ru", ""), item.get("zh", ""))


def _line_for_sentence(item: Dict[str, str]) -> str:
    tag = item.get("split", "seed")
    meta = []
    if tag != "seed":
        meta.append(tag)
    if item.get("level"):
        meta.append(str(item["level"]))
    if item.get("domain"):
        meta.append(DOMAIN_ZH.get(item["domain"], item["domain"]))
    if item.get("tags"):
        meta.append(item["tags"])
    suffix = ("  [" + " · ".join(meta) + "]") if meta else ""
    return "%s  %s%s\n    %s" % (item.get("id", ""), item["ru"], suffix, item["zh"])


def format_result(res: Dict[str, object]) -> str:
    """把 lookup() 的结果渲染成终端文本。"""
    lines: List[str] = []
    query = res.get("query", "")
    lines.append("查询：%s" % query)
    exact = res.get("exact") or []
    related = res.get("related") or []
    sentences = res.get("sentences") or []
    for item in exact:
        lines.append("")
        lines.append("[%s] %s" % (KIND_ZH.get(item.get("kind", ""), item.get("kind", "")),
                                 _line_for_item(item)))
    if related:
        lines.append("")
        lines.append("相关（子串 / 备选译名）：")
        for item in related:
            lines.append("  [%s] %s" % (KIND_ZH.get(item.get("kind", ""), item.get("kind", "")),
                                       _line_for_item(item).replace("\n", "\n  ")))
    if sentences:
        lines.append("")
        lines.append("例句（%d）：" % len(sentences))
        for item in sentences:
            lines.append("  " + _line_for_sentence(item).replace("\n", "\n  "))
    if not exact and not related and not sentences:
        lines.append("（没有找到；可以换个词形 / 用更短的子串再试）")
    return "\n".join(lines)


def _reconfigure_stdout() -> None:
    """Windows 控制台默认不是 UTF-8，输出西里尔字母时应避免 UnicodeEncodeError。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m yasno_corpus.lookup",
        description="俄汉双向查词：专名 / 术语 / 外来词 / 词库 + 平行句例句（Yasno ru-zh corpus）",
    )
    ap.add_argument("query", nargs="+", help="要查的词或短语（俄语或中文）")
    ap.add_argument("--only", default=None,
                    help="只看某些表，逗号分隔：name,term,loanword,lexicon,sentences,eval（默认前四者 + sentences）")
    ap.add_argument("--limit", type=int, default=10, help="每类最多显示多少条（默认 10）")
    ap.add_argument("--examples", type=int, default=3, help="附带多少条例句（默认 3，0 为不显示）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--data-dir", default=None, help="指定 data 目录（默认包内 data/）")
    args = ap.parse_args(argv)
    _reconfigure_stdout()

    query = " ".join(args.query).strip()
    if not query:
        print("查询词不能为空", file=sys.stderr)
        return 2
    try:
        only = _parse_only(args.only)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    corpus = Corpus(args.data_dir) if args.data_dir else get_corpus()
    res = lookup(query, corpus=corpus, only=only, limit=max(1, args.limit), examples=max(0, args.examples))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_result(res))
    hit = bool(res["exact"] or res["related"] or res["sentences"])
    return 0 if hit else 1


if __name__ == "__main__":
    sys.exit(main())
