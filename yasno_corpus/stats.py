# -*- coding: utf-8 -*-
"""语料库分布统计 CLI。

用法::

    python -m yasno_corpus.stats          # 终端表格
    python -m yasno_corpus.stats --json   # 机器可读（结构见 Corpus.distributions()）
    yasno-stats --data-dir D:\\data        # 用别处的数据目录

退出码：0 成功。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List, Optional, Sequence

from . import schema
from .loaders import Corpus, get_corpus

LEVEL_ORDER = ("A1", "A2", "B1", "B2", "C1", "C2")
DOMAIN_ZH = {
    "daily": "日常", "travel": "旅游", "business": "商务", "tech": "科技",
    "literature": "文学", "news": "新闻", "general": "综合", "language": "语言",
    "science": "科学", "education": "教育", "health": "医疗", "legal": "法律",
}
NAME_TYPE_ZH = {
    "place": "地名", "person": "人物", "org": "机构",
    "given_m": "男名", "given_f": "女名", "other": "其他",
}
GENDER_ZH = {"m": "阳性", "f": "阴性", "n": "中性", "pl": "复数", "mf": "阳/阴性", "—": "未标", "": "未标"}
POS_ZH = dict(schema.PARTS_OF_SPEECH)
ASPECT_ZH = {"ipf": "未完成体", "pf": "完成体", "": "未标（兼体等）"}
DECLENSION_ZH = {"indecl": "不变格", "decl": "变格"}
TAG_ZH = {
    "name": "人名", "place": "地名", "term": "术语", "numeral": "数词",
    "negation": "否定", "case": "格", "aspect": "体", "word_order": "语序",
    "idiom": "成语", "colloquial": "口语", "long": "长句", "short": "短句",
    "punct": "标点", "polysemy": "多义", "preposition": "介词", "particle": "语气词",
}
STATUS_ZH = {"verified": "已核验", "review": "待复核"}


def _zh(mapping: Dict[str, str], key: str) -> str:
    return mapping.get(key, key)


def _inline(counts: Dict[str, int], mapping: Dict[str, str]) -> str:
    return " · ".join("%s %d" % (_zh(mapping, k), v) for k, v in counts.items())


def format_stats(d: Dict[str, object]) -> str:
    """把 distributions() 的 dict 渲染成终端文本。"""
    totals = d.get("totals", {})  # type: ignore[assignment]
    lines: List[str] = []
    lines.append("%s v%s" % (schema.CORPUS_NAME, d.get("version", schema.VERSION)))
    lines.append(
        "总计    平行句 %d · 评测集 %d · 专名 %d · 术语 %d · 外来词 %d · 词库 %d"
        % (
            totals.get("sentences", 0), totals.get("eval", 0), totals.get("names", 0),
            totals.get("terms", 0), totals.get("loanwords", 0), totals.get("lexicon", 0),
        )
    )

    sent = d.get("sentences", {})  # type: ignore[assignment]
    levels = sent.get("levels", {})  # type: ignore[assignment]
    lines.append("")
    lines.append("平行句 %d" % totals.get("sentences", 0))
    lines.append("  难度    " + " · ".join("%s %d" % (lv, levels.get(lv, 0)) for lv in LEVEL_ORDER))
    lines.append("  领域    " + _inline(sent.get("domains", {}), DOMAIN_ZH))

    matrix = sent.get("matrix", {})  # type: ignore[assignment]
    domains = list(next(iter(matrix.values())).keys()) if matrix else []
    if domains:
        name_w = max(len(_zh(DOMAIN_ZH, dm)) for dm in domains) + 1
        col_w = 5
        header = " " * 10 + "".join(_zh(DOMAIN_ZH, dm).ljust(col_w) for dm in domains)
        lines.append("  难度 × 领域")
        lines.append("  " + header)
        for lv in LEVEL_ORDER:
            row = matrix.get(lv, {})
            cells = "".join(str(row.get(dm, 0)).ljust(col_w) for dm in domains)
            lines.append("  %s%s%s" % (lv.ljust(8), cells, ""))

    ev = d.get("eval", {})  # type: ignore[assignment]
    tags = ev.get("tags", {})  # type: ignore[assignment]
    covered = sum(1 for t in schema.EVAL_TAGS if tags.get(t, 0) > 0)
    lines.append("")
    lines.append("评测集 %d（标签覆盖 %d/%d）" % (totals.get("eval", 0), covered, len(schema.EVAL_TAGS)))
    lines.append("  标签    " + _inline(tags, TAG_ZH))

    names = d.get("names", {})  # type: ignore[assignment]
    lines.append("")
    lines.append("专名 %d" % totals.get("names", 0))
    lines.append("  类型    " + _inline(names.get("types", {}), NAME_TYPE_ZH))
    lines.append("  状态    " + _inline(names.get("statuses", {}), STATUS_ZH))

    terms = d.get("terms", {})  # type: ignore[assignment]
    lines.append("")
    lines.append("术语 %d" % totals.get("terms", 0))
    lines.append("  领域    " + _inline(terms.get("domains", {}), DOMAIN_ZH))

    loans = d.get("loanwords", {})  # type: ignore[assignment]
    lines.append("")
    lines.append("外来词 %d" % totals.get("loanwords", 0))
    lines.append("  变格    " + _inline(loans.get("declensions", {}), DECLENSION_ZH))
    lines.append("  性别    " + _inline(loans.get("genders", {}), GENDER_ZH))

    lex = d.get("lexicon", {})  # type: ignore[assignment]
    lines.append("")
    lines.append(
        "词库 %d（例句 %d · 备注 %d · 体对应 %d）"
        % (
            totals.get("lexicon", 0), lex.get("with_examples", 0),
            lex.get("with_notes", 0), lex.get("pairs", 0),
        )
    )
    lines.append("  词性    " + _inline(lex.get("pos", {}), POS_ZH))
    lex_levels = lex.get("levels", {})  # type: ignore[assignment]
    lines.append("  难度    " + " · ".join("%s %d" % (lv, lex_levels.get(lv, 0)) for lv in LEVEL_ORDER))
    lines.append("  领域    " + _inline(lex.get("domains", {}), DOMAIN_ZH))
    lines.append("  体      " + _inline(lex.get("aspects", {}), ASPECT_ZH))
    lines.append("  性别    " + _inline(lex.get("genders", {}), GENDER_ZH))
    return "\n".join(lines)


def _reconfigure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m yasno_corpus.stats",
        description="语料库分布统计：难度 / 领域 / 评测标签 / 专名类型 / 术语领域 / 外来词变格 / 词库词性与体",
    )
    ap.add_argument("--json", action="store_true", help="输出 JSON（结构同 Corpus.distributions()）")
    ap.add_argument("--data-dir", default=None, help="指定 data 目录（默认包内 data/）")
    args = ap.parse_args(argv)
    _reconfigure_stdout()

    corpus = Corpus(args.data_dir) if args.data_dir else get_corpus()
    data = corpus.distributions()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_stats(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
