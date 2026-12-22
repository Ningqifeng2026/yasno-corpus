# -*- coding: utf-8 -*-
"""读取 TSV 表，并提供查词 API。

TSV 约定：
    * UTF-8（允许 BOM），换行 LF
    * 第一行是表头，列顺序与 schema.py 一致
    * 字段里不允许出现制表符和换行
    * 空行和以 # 开头的行会被跳过
    * 不做 CSV 引号转义（引号就是普通字符）
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Dict, Iterator, List, Optional, Tuple

from . import schema

#: yasno_corpus/data 目录
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def fold(text: str) -> str:
    """查词用的归一化：去首尾空白 + 小写 + ё -> е。

    俄语里 ё 经常被写成 е（«ещё» / «еще»），查词时两者应当等价。
    """
    return (text or "").strip().casefold().replace("ё", "е")

def apply_stress(ru: str, stress) -> str:
    """把 lexicon 里的重音位置（1 起的字符序号）渲染成带尖音符的形式。

    ``stress`` 为 0 或空（无元音的前置词 в/с/к）时原样返回。
    位置不合法时也原样返回，方便容错显示。
    """
    try:
        idx = int(stress)
    except (TypeError, ValueError):
        return ru
    if idx < 1 or idx > len(ru):
        return ru
    if ru[idx - 1] not in schema.VOWELS:
        return ru
    return ru[:idx] + "\u0301" + ru[idx:]


def read_tsv(path: str, columns: Tuple[str, ...]) -> List[Dict[str, str]]:
    """按 schema 读取一张 TSV，返回 list[dict]。列数不对直接报错。"""
    rows: List[Dict[str, str]] = []
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        lines = fh.read().splitlines()
    if not lines:
        return rows
    header = lines[0].split("\t")
    if tuple(header) != tuple(columns):
        raise ValueError(
            "%s: 表头应为 %r，实际是 %r" % (os.path.basename(path), list(columns), header)
        )
    for lineno, line in enumerate(lines[1:], start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != len(columns):
            raise ValueError(
                "%s:%d: 应为 %d 列，实际 %d 列: %r"
                % (os.path.basename(path), lineno, len(columns), len(parts), line[:80])
            )
        rows.append({col: part.strip() for col, part in zip(columns, parts)})
    return rows


class Corpus:
    """一组只读的语料表 + 查词索引。

    >>> c = Corpus()
    >>> c.lookup_name("пушкин")["zh"]
    '普希金'
    """

    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = data_dir or DATA_DIR
        self._tables: Dict[str, List[Dict[str, str]]] = {}
        self._index: Dict[str, Dict[str, Dict[str, str]]] = {}

    # ------------------------------------------------------------ 表
    def table(self, kind: str) -> List[Dict[str, str]]:
        if kind not in self._tables:
            spec = schema.TABLES[kind]
            self._tables[kind] = read_tsv(
                os.path.join(self.data_dir, spec["file"]), spec["columns"]
            )
        return self._tables[kind]

    def names(self) -> List[Dict[str, str]]:
        return self.table("names")

    def terms(self) -> List[Dict[str, str]]:
        return self.table("terms")

    def loanwords(self) -> List[Dict[str, str]]:
        return self.table("loanwords")

    def sentences(self) -> List[Dict[str, str]]:
        return self.table("sentences")

    def eval_set(self) -> List[Dict[str, str]]:
        return self.table("eval")

    def lexicon(self) -> List[Dict[str, str]]:
        return self.table("lexicon")

    def stats(self) -> Dict[str, int]:
        return {kind: len(self.table(kind)) for kind in schema.TABLES}

    def distributions(self) -> Dict[str, object]:
        """各表的分布统计（难度 / 领域 / 标签 / 类型 / 变格 …）。

        返回一个可直接 `json.dumps` 的 dict；命令行 `python -m yasno_corpus.stats`
        就是把它渲染成表格。``totals`` 与 :meth:`stats` 一致。
        """
        def count(rows: List[Dict[str, str]], key: str) -> Dict[str, int]:
            out: Dict[str, int] = {}
            for r in rows:
                v = (r.get(key) or "").strip() or "—"
                out[v] = out.get(v, 0) + 1
            return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))

        sents = self.sentences()
        levels = ("A1", "A2", "B1", "B2", "C1", "C2")
        domains = (
            "daily", "travel", "business", "tech", "literature", "news",
            "general", "language", "science", "education", "health",
        )
        matrix: Dict[str, Dict[str, int]] = {lv: {dm: 0 for dm in domains} for lv in levels}
        for r in sents:
            lv, dm = r.get("level", ""), r.get("domain", "")
            if lv in matrix and dm in matrix[lv]:
                matrix[lv][dm] += 1

        tag_counter: Dict[str, int] = {}
        for r in self.eval_set():
            for t in (r.get("tags") or "").split("|"):
                t = t.strip()
                if t:
                    tag_counter[t] = tag_counter.get(t, 0) + 1

        lex = self.lexicon()
        return {
            "version": schema.VERSION,
            "totals": self.stats(),
            "sentences": {
                "levels": dict(sorted(count(sents, "level").items())),
                "domains": count(sents, "domain"),
                "matrix": matrix,
            },
            "eval": {
                "tags": dict(sorted(tag_counter.items(), key=lambda kv: (-kv[1], kv[0]))),
            },
            "names": {
                "types": count(self.names(), "type"),
                "statuses": count(self.names(), "status"),
            },
            "terms": {"domains": count(self.terms(), "domain")},
            "loanwords": {
                "declensions": count(self.loanwords(), "declension"),
                "genders": count(self.loanwords(), "gender"),
            },
            "lexicon": {
                "pos": count(lex, "pos"),
                "levels": dict(sorted(count(lex, "level").items())),
                "domains": count(lex, "domain"),
                "genders": count(lex, "gender"),
                "aspects": count([r for r in lex if r["pos"] == "verb"], "aspect"),
                "with_examples": sum(1 for r in lex if (r.get("example_ru") or "").strip()),
                "with_notes": sum(1 for r in lex if (r.get("note") or "").strip()),
                "pairs": sum(1 for r in lex if (r.get("pair") or "").strip()),
            },
        }

    # ------------------------------------------------------------ 查词
    def _by_ru(self, kind: str) -> Dict[str, Dict[str, str]]:
        if kind not in self._index:
            idx: Dict[str, Dict[str, str]] = {}
            for row in self.table(kind):
                idx.setdefault(fold(row["ru"]), row)
            self._index[kind] = idx
        return self._index[kind]

    def lookup_name(self, ru: str) -> Optional[Dict[str, str]]:
        """按俄语原名查人名/地名/机构名。大小写、ё/е 不敏感。"""
        return self._by_ru("names").get(fold(ru))

    def lookup_term(self, ru: str) -> Optional[Dict[str, str]]:
        return self._by_ru("terms").get(fold(ru))

    def lookup_loanword(self, ru: str) -> Optional[Dict[str, str]]:
        return self._by_ru("loanwords").get(fold(ru))

    def lookup_lexicon(self, ru: str) -> Optional[Dict[str, str]]:
        """查词库词条：原形、重音、词性、变格/体等信息。"""
        return self._by_ru("lexicon").get(fold(ru))

    def lookup(self, ru: str) -> Tuple[Optional[str], Optional[Dict[str, str]]]:
        """依次在 专名 -> 术语 -> 外来词 -> 词库 里查，返回 (kind, row)。"""
        for kind, fn in (
            ("name", self.lookup_name),
            ("term", self.lookup_term),
            ("loanword", self.lookup_loanword),
            ("lexicon", self.lookup_lexicon),
        ):
            row = fn(ru)
            if row is not None:
                return kind, row
        return None, None

    def search(self, query: str, limit: int = 20) -> List[Tuple[str, Dict[str, str]]]:
        """在 ru / zh / alt 里做子串搜索，返回 [(kind, row), ...]。"""
        q = fold(query)
        if not q:
            return []
        out: List[Tuple[str, Dict[str, str]]] = []
        for kind, fn in (
            ("name", self.names),
            ("term", self.terms),
            ("loanword", self.loanwords),
            ("lexicon", self.lexicon),
        ):
            for row in fn():
                hay = " | ".join((row["ru"], row.get("zh", ""), row.get("alt", "")))
                if q in fold(hay):
                    out.append((kind, row))
                    if len(out) >= limit:
                        return out
        return out

    def lookup_zh(self, zh: str) -> List[Tuple[str, Dict[str, str]]]:
        """按中文名反查（等价于 search，但要求 zh 字段精确匹配）。"""
        target = (zh or "").strip()
        if not target:
            return []
        out: List[Tuple[str, Dict[str, str]]] = []
        for kind, fn in (
            ("name", self.names),
            ("term", self.terms),
            ("loanword", self.loanwords),
            ("lexicon", self.lexicon),
        ):
            for row in fn():
                if row.get("zh", "") == target:
                    out.append((kind, row))
        return out


@lru_cache(maxsize=1)
def get_corpus() -> Corpus:
    """进程级单例（数据是只读的）。"""
    return Corpus()


def iter_pairs(corpus: Optional[Corpus] = None) -> Iterator[Dict[str, str]]:
    """遍历所有俄汉句子对（种子句 + 评测集）。"""
    c = corpus or get_corpus()
    for row in c.sentences():
        yield {"id": row["id"], "ru": row["ru"], "zh": row["zh"], "split": "seed"}
    for row in c.eval_set():
        yield {"id": row["id"], "ru": row["ru"], "zh": row["zh"], "split": "eval"}
