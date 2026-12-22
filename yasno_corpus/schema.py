# -*- coding: utf-8 -*-
"""语料库表结构与枚举值。

每张表的列顺序就是 TSV 文件的表头顺序，validate.py 会严格校验。
新增列时请同步改这里和 README 里的字段说明。
"""

from __future__ import annotations

VERSION = "1.10.0"
CORPUS_NAME = "Yasno ru-zh corpus"
CORPUS_URL = "https://github.com/Ningqifeng2026/yasno-corpus"
DATA_LICENSE = "CC-BY-4.0"
DATA_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"

# ---------------------------------------------------------------- 表结构

NAME_COLUMNS = ("ru", "zh", "alt", "type", "gender", "note", "source", "status")
TERM_COLUMNS = ("ru", "zh", "alt", "domain", "note", "source", "status")
LOAN_COLUMNS = ("ru", "gender", "declension", "zh", "example", "note", "source")
SENTENCE_COLUMNS = ("id", "ru", "zh", "domain", "level", "license", "source")
EVAL_COLUMNS = ("id", "ru", "zh", "tags", "license", "source")
#: 详细词库：原形 / 重音位置（1 起，指向 ru 中的重读元音）/ 中文释义 / 词性 / 性 /
#: 体 / 对应体 / 难度 / 领域 / 例句 / 备注 / 来源 / 状态
LEXICON_COLUMNS = (
    "ru", "stress", "zh", "pos", "gender", "aspect", "pair",
    "level", "domain", "example_ru", "example_zh", "note", "source", "status",
)

#: 文件名 -> (列, 主键, 是否是「必需非空」的列)
TABLES = {
    "names": {
        "file": "names.tsv",
        "columns": NAME_COLUMNS,
        "key": "ru",
        "required": ("ru", "zh", "type", "source", "status"),
    },
    "terms": {
        "file": "terms.tsv",
        "columns": TERM_COLUMNS,
        "key": "ru",
        "required": ("ru", "zh", "domain", "source", "status"),
    },
    "loanwords": {
        "file": "loanwords.tsv",
        "columns": LOAN_COLUMNS,
        "key": "ru",
        "required": ("ru", "gender", "declension", "zh", "source"),
    },
    "sentences": {
        "file": "sentences.tsv",
        "columns": SENTENCE_COLUMNS,
        "key": "id",
        "required": ("id", "ru", "zh", "domain", "level", "license", "source"),
    },
    "eval": {
        "file": "eval_benchmark_v1.tsv",
        "columns": EVAL_COLUMNS,
        "key": "id",
        "required": ("id", "ru", "zh", "tags", "license", "source"),
    },
    "lexicon": {
        "file": "lexicon.tsv",
        "columns": LEXICON_COLUMNS,
        "key": "ru",
        "required": ("ru", "stress", "zh", "pos", "level", "domain", "source", "status"),
    },
}

# ---------------------------------------------------------------- 枚举

NAME_TYPES = {
    "person": "人名（姓氏）",
    "given_m": "男性名字",
    "given_f": "女性名字",
    "place": "地名",
    "org": "机构 / 组织",
    "other": "其他专名",
}
GENDERS = {"m", "f", "mf", ""}
#: 外来词表允许的性别：另有 n（中性）和 pl（只有复数）
LOAN_GENDERS = {"m", "f", "mf", "n", "pl", ""}
STATUSES = {"verified", "review"}
LICENSES = {"CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-2.0-FR", "CC0-1.0"}
LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}
LOAN_DECLENSIONS = {"indecl", "decl"}
DOMAINS = {
    "daily", "tech", "travel", "business", "news", "literature",
    "education", "health", "science", "language", "general",
}
#: 术语表允许的领域：在句子领域之外多一个 legal（法律）
TERM_DOMAINS = DOMAINS | {"legal"}

#: 评测集标签（tags 列用 | 分隔）
EVAL_TAGS = {
    "name", "place", "term", "numeral", "negation", "case", "aspect",
    "word_order", "idiom", "colloquial", "long", "short", "punct",
    "polysemy", "preposition", "particle",
}

# ---------------------------------------------------------------- 词库（lexicon）
#: 词性：与常见俄语词典缩写对应（noun = сущ., verb = глаг., adj = прил., …）
PARTS_OF_SPEECH = {
    "noun": "名词",
    "verb": "动词",
    "adj": "形容词",
    "adv": "副词",
    "pron": "代词",
    "num": "数词",
    "prep": "前置词",
    "conj": "连接词",
    "particle": "语气词",
    "interj": "感叹词",
    "pred": "述语（状态词）",
    "phrase": "固定搭配",
}
#: 词库允许的性：m/f/n（单数）、mf（通性）、pl（只有复数）、""（非名词）
LEX_GENDERS = {"m", "f", "n", "mf", "pl", ""}
#: 体：ipf（未完成体）/ pf（完成体）/ ""（非动词或两体同形）
ASPECTS = {"ipf", "pf", ""}
#: 俄语元音字母（stress 必须指向其中之一）
VOWELS = set("аеёиоуыэюяАЕЁИОУЫЭЮЯ")
