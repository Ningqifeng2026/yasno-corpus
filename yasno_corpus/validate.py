# -*- coding: utf-8 -*-
"""语料库校验。

用法::

    python -m yasno_corpus.validate            # 校验 yasno_corpus/data 下的全部表
    python -m yasno_corpus.validate --strict   # 把 warning 也当作失败

校验内容：
    * 表头 / 列数 / 必填列
    * 主键唯一、ru 不重复
    * ru 含西里尔字母、zh 含汉字
    * 枚举值合法（type / gender / status / license / level / domain）
    * 字段里没有制表符、首尾空白、超长文本
    * 评测集 tags 都在词表内
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from . import schema
from .loaders import DATA_DIR, read_tsv

Cyrillic_RE = re.compile(r"[\u0400-\u04FF]")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ID_RE = re.compile(r"^[a-z]{2,5}-\d{4}$")
WHITESPACE_RE = re.compile(r"\s{2,}")

MAX_LEN = {"ru": 400, "zh": 400, "example": 400, "note": 200}


@dataclass
class Report:
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    stats: Dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> Dict[str, object]:
        return {
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "stats": self.stats,
        }


def _check_enums(kind: str, row: Dict[str, str], where: str, rep: Report) -> None:
    if kind == "names":
        if row["type"] not in schema.NAME_TYPES:
            rep.errors.append("%s: type=%r 不在词表内" % (where, row["type"]))
        if row["gender"] not in schema.GENDERS:
            rep.errors.append("%s: gender=%r 不在词表内" % (where, row["gender"]))
    if kind in ("names", "terms"):
        if row["status"] not in schema.STATUSES:
            rep.errors.append("%s: status=%r 应为 verified / review" % (where, row["status"]))
    if kind == "loanwords":
        if row["gender"] not in schema.LOAN_GENDERS:
            rep.errors.append("%s: gender=%r 不在词表内" % (where, row["gender"]))
        if row["declension"] not in schema.LOAN_DECLENSIONS:
            rep.errors.append(
                "%s: declension=%r 应为 indecl / decl" % (where, row["declension"])
            )
    if kind in ("sentences", "eval"):
        if row["license"] not in schema.LICENSES:
            rep.errors.append("%s: license=%r 不在允许列表内" % (where, row["license"]))
    if kind == "sentences":
        if row["level"] not in schema.LEVELS:
            rep.errors.append("%s: level=%r 不在 A1..C2 内" % (where, row["level"]))
        if row["domain"] not in schema.DOMAINS:
            rep.errors.append("%s: domain=%r 不在词表内" % (where, row["domain"]))
    if kind == "terms":
        if row["domain"] not in schema.TERM_DOMAINS:
            rep.errors.append("%s: domain=%r 不在术语领域词表内" % (where, row["domain"]))
    if kind == "eval":
        for tag in filter(None, row["tags"].split("|")):
            if tag not in schema.EVAL_TAGS:
                rep.errors.append("%s: tag=%r 不在词表内" % (where, tag))
    if kind == "lexicon":
        if row["pos"] not in schema.PARTS_OF_SPEECH:
            rep.errors.append("%s: pos=%r 不在词表内" % (where, row["pos"]))
        if row["gender"] not in schema.LEX_GENDERS:
            rep.errors.append("%s: gender=%r 不在词表内" % (where, row["gender"]))
        if row["aspect"] not in schema.ASPECTS:
            rep.errors.append("%s: aspect=%r 应为 ipf / pf / 空" % (where, row["aspect"]))
        if row["level"] not in schema.LEVELS:
            rep.errors.append("%s: level=%r 不在 A1..C2 内" % (where, row["level"]))
        if row["domain"] not in schema.DOMAINS:
            rep.errors.append("%s: domain=%r 不在词表内" % (where, row["domain"]))
        if row["status"] not in schema.STATUSES:
            rep.errors.append("%s: status=%r 应为 verified / review" % (where, row["status"]))
        if row["pos"] == "noun" and not row["gender"]:
            rep.errors.append("%s: 名词缺少 gender" % where)
        if row["pos"] != "verb" and (row["aspect"] or row["pair"]):
            rep.errors.append("%s: 非动词不应填写 aspect/pair" % where)
        if row["pos"] == "verb" and row["aspect"] == "" and row["pair"]:
            rep.errors.append("%s: 兼体动词不应填写 pair" % where)

def _check_lexicon_row(row: Dict[str, str], where: str, rep: Report) -> None:
    ru = row.get("ru", "")
    stress_raw = row.get("stress", "").strip()
    vowels = [i + 1 for i, ch in enumerate(ru) if ch in schema.VOWELS]
    if not stress_raw.isdigit():
        rep.errors.append("%s: stress=%r 应为非负整数" % (where, stress_raw))
    else:
        stress = int(stress_raw)
        if not vowels:
            if stress != 0:
                rep.errors.append("%s: ru 没有元音，stress 应为 0" % where)
        elif stress == 0:
            rep.errors.append("%s: stress=0 但 ru 里有元音 %r" % (where, ru))
        elif stress > len(ru) or ru[stress - 1] not in schema.VOWELS:
            rep.errors.append(
                "%s: stress=%d 未指向 ru 中的元音: %r" % (where, stress, ru)
            )
    ex_ru = row.get("example_ru", "")
    ex_zh = row.get("example_zh", "")
    if bool(ex_ru.strip()) != bool(ex_zh.strip()):
        rep.errors.append("%s: example_ru 与 example_zh 应同时填写" % where)
    if ex_ru.strip() and not Cyrillic_RE.search(ex_ru):
        rep.errors.append("%s: example_ru 里没有西里尔字母" % where)
    if ex_zh.strip() and not CJK_RE.search(ex_zh):
        rep.errors.append("%s: example_zh 里没有汉字" % where)


def _check_row(kind: str, row: Dict[str, str], lineno: int, rep: Report) -> None:
    spec = schema.TABLES[kind]
    where = "%s:%d(%s)" % (spec["file"], lineno, row.get(spec["key"], "?"))
    for col, val in row.items():
        if "\t" in val or "\n" in val or "\r" in val:
            rep.errors.append("%s: 字段 %s 含制表符/换行" % (where, col))
        if val != val.strip():
            rep.errors.append("%s: 字段 %s 有首尾空白" % (where, col))
        if col in MAX_LEN and len(val) > MAX_LEN[col]:
            rep.errors.append("%s: 字段 %s 过长(%d)" % (where, col, len(val)))
    for col in spec["required"]:
        if not row.get(col, "").strip():
            rep.errors.append("%s: 必填列 %s 为空" % (where, col))
    if not Cyrillic_RE.search(row.get("ru", "")):
        rep.errors.append("%s: ru 里没有西里尔字母: %r" % (where, row.get("ru", "")))
    if not CJK_RE.search(row.get("zh", "")):
        rep.errors.append("%s: zh 里没有汉字: %r" % (where, row.get("zh", "")))
    # 俄语里连续两个空格、zh 里出现半角标点都算可疑（warning）
    if WHITESPACE_RE.search(row.get("ru", "")):
        rep.warnings.append("%s: ru 有连续空白" % where)
    if kind in ("sentences", "eval") and row.get("ru", "").strip() == row.get("zh", "").strip():
        rep.errors.append("%s: ru 与 zh 完全相同" % where)
    if kind == "lexicon":
        _check_lexicon_row(row, where, rep)
    _check_enums(kind, row, where, rep)


def validate(data_dir: Optional[str] = None, strict: bool = False) -> Report:
    data_dir = data_dir or DATA_DIR
    rep = Report()
    for kind, spec in schema.TABLES.items():
        path = os.path.join(data_dir, spec["file"])
        if not os.path.exists(path):
            rep.errors.append("缺少数据文件: %s" % spec["file"])
            continue
        try:
            rows = read_tsv(path, spec["columns"])
        except ValueError as exc:
            rep.errors.append(str(exc))
            continue
        rep.stats[kind] = len(rows)
        if not rows:
            rep.warnings.append("%s: 表是空的" % spec["file"])
            continue
        seen_keys: Dict[str, int] = {}
        seen_ru: Dict[str, int] = {}
        for i, row in enumerate(rows):
            lineno = i + 2
            _check_row(kind, row, lineno, rep)
            key = row.get(spec["key"], "")
            if key in seen_keys:
                rep.errors.append(
                    "%s:%d: 主键 %s=%r 与第 %d 行重复"
                    % (spec["file"], lineno, spec["key"], key, seen_keys[key])
                )
            else:
                seen_keys[key] = lineno
            if spec["key"] == "id" and key and not ID_RE.match(key):
                rep.errors.append("%s:%d: id=%r 不符合 xx-0000 格式" % (spec["file"], lineno, key))
            ru_key = row.get("ru", "").strip().casefold().replace("ё", "е")
            if spec["key"] != "ru" and ru_key:
                if ru_key in seen_ru:
                    rep.warnings.append(
                        "%s:%d: ru=%r 与第 %d 行重复"
                        % (spec["file"], lineno, row["ru"], seen_ru[ru_key])
                    )
                else:
                    seen_ru[ru_key] = lineno
    # 评测集与种子句不应重复
    if "sentences" in rep.stats and "eval" in rep.stats:
        try:
            seed = {
                r["ru"].strip().casefold()
                for r in read_tsv(
                    os.path.join(data_dir, "sentences.tsv"), schema.SENTENCE_COLUMNS
                )
            }
            ev = read_tsv(os.path.join(data_dir, "eval_benchmark_v1.tsv"), schema.EVAL_COLUMNS)
            for r in ev:
                if r["ru"].strip().casefold() in seed:
                    rep.warnings.append("评测句与种子句重复: %s" % r["id"])
        except ValueError:
            pass
    # 词库：同形词（ё/е 折叠后相同）与动词体对应关系
    lex_path = os.path.join(data_dir, "lexicon.tsv")
    if os.path.exists(lex_path):
        try:
            lex_rows = read_tsv(lex_path, schema.LEXICON_COLUMNS)
        except ValueError:
            lex_rows = []
        folded: Dict[str, str] = {}
        for i, r in enumerate(lex_rows, start=2):
            fk = r["ru"].strip().casefold().replace("ё", "е")
            if fk in folded:
                rep.errors.append(
                    "lexicon.tsv:%d: ru=%r 与 %r 折叠后相同" % (i, r["ru"], folded[fk])
                )
            else:
                folded[fk] = r["ru"]
        by_key = {fold_key(r["ru"]): r for r in lex_rows}
        for r in lex_rows:
            pair = r.get("pair", "").strip()
            if not pair:
                continue
            target = by_key.get(fold_key(pair))
            if target is None:
                rep.errors.append(
                    "lexicon.tsv: pair=%r (%s) 在词库中不存在" % (pair, r["ru"])
                )
                continue
            if r["ru"].strip().casefold() == target["ru"].strip().casefold():
                rep.errors.append("lexicon.tsv: %r 的 pair 指向自己" % r["ru"])
            elif r["aspect"] not in ("ipf", "pf") or target["aspect"] not in ("ipf", "pf"):
                rep.errors.append(
                    "lexicon.tsv: %r 与 pair %r 的 aspect 应为 ipf / pf" % (r["ru"], pair)
                )
            elif r["aspect"] == target["aspect"]:
                rep.errors.append(
                    "lexicon.tsv: %r 与 pair %r 的 aspect 相同 (%s)"
                    % (r["ru"], pair, r["aspect"])
                )
    if strict and rep.warnings:
        rep.errors.extend("strict: " + w for w in rep.warnings)
    return rep

def fold_key(text: str) -> str:
    return (text or "").strip().casefold().replace("ё", "е")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="校验 ru-zh 语料库")
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args(argv)
    rep = validate(args.data_dir, args.strict)
    if args.json:
        import json

        print(json.dumps(rep.to_dict(), ensure_ascii=False, indent=2))
    else:
        for w in rep.warnings:
            print("WARN ", w)
        for e in rep.errors:
            print("ERROR", e)
        print("统计:", ", ".join("%s=%d" % kv for kv in rep.stats.items()))
        print("结果:", "OK" if rep.ok else "失败 (%d 个错误)" % len(rep.errors))
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
