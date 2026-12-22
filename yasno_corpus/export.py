# -*- coding: utf-8 -*-
"""导出器：把语料表导出成 Anki 可导入的 TSV，或通用 CSV（Excel / 表格软件可开）。

两种格式：

* ``anki``（只支持 ``lexicon`` 表）—— Anki「文本文件」导入格式：文件头带
  ``#separator:tab`` / ``#html:true`` / ``#notetype:Basic`` / ``#deck:...`` / ``#tags column:3``，
  每行是「正面 \\t 背面 \\t 标签」。正面 = 带重音的词 + 词性 / 性提示；背面 = 中文释义 + 体信息 +
  例句 + 备注；标签 = ``yasno-lexicon <难度> <领域> <词性>``。
* ``csv`` —— UTF-8 带 BOM 的 CSV（Excel 直接双击打开不乱码），表头固定用英文列名；
  ``lexicon`` 表另加一列 ``stressed``（带重音符的形式）。

用法::

    python -m yasno_corpus.export --format anki --levels A1,A2 --out yasno-a1a2.tsv
    python -m yasno_corpus.export --format csv --table lexicon --pos noun --out nouns.csv
    python -m yasno_corpus.export --format anki --domains daily,travel --deck "Yasno::日常旅游"

``pip install`` 之后也可以直接用控制台命令 ``yasno-export``。
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from html import escape as _escape
from typing import Dict, List, Optional, Sequence

from . import schema
from .loaders import Corpus, apply_stress, get_corpus
from .lookup import ASPECT_ZH, DOMAIN_ZH, GENDER_ZH, POS_ZH

TABLE_KINDS = ("lexicon", "names", "terms", "loanwords", "sentences", "eval")
_ANKI_DEFAULT_DECK = "Yasno::词库"
_CSV_COLUMNS = {
    "lexicon": (
        "ru", "stressed", "stress", "zh", "pos", "gender", "aspect", "pair",
        "level", "domain", "example_ru", "example_zh", "note", "source", "status",
    ),
}
_ANKI_ONLY = ("lexicon",)


# ---------------------------------------------------------------- 过滤

def _parse_csv_opt(value: Optional[str]) -> Optional[List[str]]:
    if value is None:
        return None
    items = [x.strip() for x in str(value).split(",") if x.strip()]
    return items or None


def check_filters(table: str, levels: Optional[Sequence[str]] = None,
                  domains: Optional[Sequence[str]] = None,
                  pos: Optional[Sequence[str]] = None) -> None:
    """检查过滤值是否合法；不合法抛 ``ValueError``（CLI 会转成退出码 2）。"""
    if table not in TABLE_KINDS:
        raise ValueError("未知的表 %r；可选：%s" % (table, ", ".join(TABLE_KINDS)))
    cols = schema.TABLES[table]["columns"]
    for opt_name, values, allowed in (
        ("--levels", levels, schema.LEVELS),
        ("--domains", domains, schema.DOMAINS | {"legal"}),
        ("--pos", pos, set(schema.PARTS_OF_SPEECH)),
    ):
        if not values:
            continue
        col = {"--levels": "level", "--domains": "domain", "--pos": "pos"}[opt_name]
        if col not in cols:
            raise ValueError("%s 不能用于表 %r（该表没有 %s 列）" % (opt_name, table, col))
        bad = [v for v in values if v not in allowed]
        if bad:
            raise ValueError("%s 有不认识的值：%s（可选：%s）"
                             % (opt_name, ", ".join(bad), ", ".join(sorted(allowed))))


def filter_rows(rows: Sequence[Dict[str, str]], levels: Optional[Sequence[str]] = None,
                domains: Optional[Sequence[str]] = None,
                pos: Optional[Sequence[str]] = None) -> List[Dict[str, str]]:
    """按等级 / 领域 / 词性过滤（值为 None 表示该维度不过滤）。"""
    lv = set(levels) if levels else None
    dm = set(domains) if domains else None
    ps = set(pos) if pos else None
    out: List[Dict[str, str]] = []
    for r in rows:
        if lv is not None and (r.get("level") or "") not in lv:
            continue
        if dm is not None and (r.get("domain") or "") not in dm:
            continue
        if ps is not None and (r.get("pos") or "") not in ps:
            continue
        out.append(r)
    return out


def lexicon_rows(corpus: Optional[Corpus] = None, levels: Optional[Sequence[str]] = None,
                 domains: Optional[Sequence[str]] = None,
                 pos: Optional[Sequence[str]] = None) -> List[Dict[str, str]]:
    """取（过滤后的）词库词条。"""
    c = corpus or get_corpus()
    return filter_rows(c.lexicon(), levels=levels, domains=domains, pos=pos)


# ---------------------------------------------------------------- Anki TSV

def _clean(text: str) -> str:
    """Anki 的 TSV 字段里不能有真正的制表符 / 换行。"""
    return (text or "").replace("\t", " ").replace("\r", " ").replace("\n", "<br>")


def _hint_for(row: Dict[str, str]) -> str:
    parts: List[str] = []
    pos = (row.get("pos") or "").strip()
    if pos:
        parts.append(POS_ZH.get(pos, pos))
    gender = (row.get("gender") or "").strip()
    if gender and gender in GENDER_ZH and GENDER_ZH[gender] != "—":
        parts.append(GENDER_ZH[gender])
    aspect = (row.get("aspect") or "").strip()
    if aspect in ("ipf", "pf"):
        parts.append(ASPECT_ZH[aspect])
    return " · ".join(parts)


def anki_front(row: Dict[str, str]) -> str:
    """正面：带重音的词 + 一行小字提示（词性 / 性 / 体）。"""
    word = _escape(apply_stress(row.get("ru", ""), row.get("stress", "")), quote=False)
    hint = _hint_for(row)
    if hint:
        return "%s<br><small>%s</small>" % (word, _escape(hint, quote=False))
    return word


def anki_back(row: Dict[str, str], include_examples: bool = True) -> str:
    """背面：中文释义 + 体 / 对应体 + 备注 + 例句（俄 / 中）+ 出处（性 / 词性在正面提示里）。"""
    parts: List[str] = ["<b>%s</b>" % _escape(row.get("zh", ""), quote=False)]
    meta: List[str] = []
    aspect = (row.get("aspect") or "").strip()
    pair = (row.get("pair") or "").strip()
    if aspect in ("ipf", "pf"):
        meta.append(ASPECT_ZH[aspect] + (" · 对应体 " + pair if pair else ""))
    elif pair:
        meta.append("对应体 " + pair)
    if row.get("note"):
        meta.append("备注：" + row["note"])
    if meta:
        parts.append("<br><small>%s</small>" % _escape("  ·  ".join(meta), quote=False))
    if include_examples and row.get("example_ru"):
        parts.append("<br>%s" % _escape(row["example_ru"], quote=False))
        if row.get("example_zh"):
            parts.append("<br><small>%s</small>" % _escape(row["example_zh"], quote=False))
    parts.append("<br><small>来源：Yasno ru-zh corpus · CC-BY-4.0</small>")
    return "".join(parts)


def anki_tags(row: Dict[str, str]) -> str:
    tags = ["yasno-lexicon"]
    level = (row.get("level") or "").strip().lower()
    if level:
        tags.append(level)
    domain = (row.get("domain") or "").strip().lower()
    if domain:
        tags.append(domain)
    pos = (row.get("pos") or "").strip().lower()
    if pos:
        tags.append(pos)
    return " ".join(t for t in tags if t and " " not in t)


def anki_lexicon(corpus: Optional[Corpus] = None, rows: Optional[Sequence[Dict[str, str]]] = None,
                 deck: str = _ANKI_DEFAULT_DECK, include_examples: bool = True) -> str:
    """生成 Anki 文本导入格式（带 5 行头）的字符串。"""
    deck = (deck or _ANKI_DEFAULT_DECK).strip() or _ANKI_DEFAULT_DECK
    if rows is None:
        rows = lexicon_rows(corpus)
    lines = [
        "#separator:tab",
        "#html:true",
        "#notetype:Basic",
        "#deck:" + deck.replace("\t", " ").replace("\n", " "),
        "#tags column:3",
    ]
    for row in rows:
        lines.append("\t".join((
            _clean(anki_front(row)),
            _clean(anki_back(row, include_examples=include_examples)),
            _clean(anki_tags(row)),
        )))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- CSV

def csv_header(table: str) -> List[str]:
    if table in _CSV_COLUMNS:
        return list(_CSV_COLUMNS[table])
    return list(schema.TABLES[table]["columns"])


def csv_rows(table: str, rows: Sequence[Dict[str, str]]) -> List[List[str]]:
    """把词条按 CSV 列顺序摊成二维数组；lexicon 额外算 ``stressed`` 列。"""
    cols = csv_header(table)
    out: List[List[str]] = []
    for row in rows:
        rec: List[str] = []
        for col in cols:
            if col == "stressed":
                rec.append(apply_stress(row.get("ru", ""), row.get("stress", "")))
            else:
                rec.append(row.get(col, "") or "")
        out.append(rec)
    return out


def to_csv(table: str, rows: Sequence[Dict[str, str]]) -> str:
    """生成 CSV 文本（标准引号转义，行尾向 ``\\r\\n`` 兼容 Excel）。"""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow(csv_header(table))
    writer.writerows(csv_rows(table, rows))
    return buf.getvalue()


# ---------------------------------------------------------------- CLI

def _reconfigure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="python -m yasno_corpus.export",
        description="导出 Yasno 语料表：Anki 可导入 TSV 或通用 CSV（词库可过滤难度 / 领域 / 词性）",
    )
    ap.add_argument("--format", choices=("anki", "csv"), default="csv", help="导出格式（默认 csv）")
    ap.add_argument("--table", choices=TABLE_KINDS, default="lexicon",
                    help="导出哪张表（默认 lexicon；anki 只支持 lexicon）")
    ap.add_argument("--out", default=None, help="输出文件路径（缺省 / - 写标准输出）")
    ap.add_argument("--levels", default=None, help="按难度过滤，逗号分隔：A1,A2,B1,B2,C1,C2")
    ap.add_argument("--domains", default=None,
                    help="按领域过滤，逗号分隔：daily,travel,business,tech,literature,news,general,language,science,education,health,legal")
    ap.add_argument("--pos", default=None,
                    help="按词性过滤，逗号分隔：noun,verb,adj,adv,pron,num,prep,conj,particle,interj,pred,phrase")
    ap.add_argument("--deck", default=_ANKI_DEFAULT_DECK, help="Anki 牌组名（默认 %s）" % _ANKI_DEFAULT_DECK)
    ap.add_argument("--no-examples", action="store_true", help="Anki 背面不带例句")
    ap.add_argument("--bom", action="store_true", help="CSV 写入带 BOM 的 UTF-8（Excel 直接打开；写文件时默认开启）")
    ap.add_argument("--json", action="store_true", help="只输出统计（条数 / 格式 / 表 / 文件）的 JSON，便于脚本取用")
    ap.add_argument("--data-dir", default=None, help="指定 data 目录（默认包内 data/）")
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    _reconfigure_stdout()

    try:
        check_filters(args.table,
                      levels=_parse_csv_opt(args.levels),
                      domains=_parse_csv_opt(args.domains),
                      pos=_parse_csv_opt(args.pos))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.format == "anki" and args.table not in _ANKI_ONLY:
        print("--format anki 只支持 --table lexicon（其它表请用 --format csv）", file=sys.stderr)
        return 2

    corpus = Corpus(args.data_dir) if args.data_dir else get_corpus()
    rows = filter_rows(corpus.table(args.table),
                       levels=_parse_csv_opt(args.levels),
                       domains=_parse_csv_opt(args.domains),
                       pos=_parse_csv_opt(args.pos))
    if not rows:
        print("没有符合条件的词条（检查一下 --levels / --domains / --pos）", file=sys.stderr)
        return 1

    if args.format == "anki":
        text = anki_lexicon(corpus, rows=rows, deck=args.deck, include_examples=not args.no_examples)
        encoding = "utf-8"
    else:
        text = to_csv(args.table, rows)
        encoding = "utf-8-sig" if (args.bom or args.out) else "utf-8"

    out = args.out
    if out in (None, "-"):
        sys.stdout.write(text)
    else:
        with open(out, "w", encoding=encoding, newline="") as fh:
            fh.write(text)

    if args.json:
        print(json.dumps({
            "format": args.format, "table": args.table, "rows": len(rows),
            "out": None if out in (None, "-") else out,
        }, ensure_ascii=False))
    elif out not in (None, "-"):
        print("已导出 %d 条（%s · %s）→ %s" % (len(rows), args.table, args.format, out), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
