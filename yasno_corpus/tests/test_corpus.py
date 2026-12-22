# -*- coding: utf-8 -*-
"""yasno_corpus 包测试：数据校验、查词、构建、评测指标、Tatoeba 解析。

在仓库根目录运行::

    python -m pytest yasno_corpus/tests -q
"""

from __future__ import annotations

import json
import os
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from yasno_corpus import Corpus, schema  # noqa: E402
from yasno_corpus import build as build_mod  # noqa: E402
from yasno_corpus import evaluate as eval_mod  # noqa: E402
from yasno_corpus import validate as validate_mod  # noqa: E402


@pytest.fixture(scope="module")
def corpus():
    return Corpus()


# ---------------------------------------------------------------- 数据校验

def test_validate_data_ok():
    rep = validate_mod.validate()
    assert rep.ok, "\n".join(rep.errors[:20])
    assert not rep.warnings, "\n".join(rep.warnings[:20])


def test_tables_non_trivial(corpus):
    stats = corpus.stats()
    assert stats["names"] >= 1000
    assert stats["terms"] >= 500
    assert stats["loanwords"] >= 250
    assert stats["sentences"] >= 600
    assert stats["eval"] >= 180
    assert stats["lexicon"] >= 3500

def test_eval_covers_all_tags(corpus):
    seen = set()
    for row in corpus.eval_set():
        seen.update(t for t in row["tags"].split("|") if t)
    assert seen == set(schema.EVAL_TAGS), schema.EVAL_TAGS - seen

def test_sentence_levels_cover_c1_c2(corpus):
    levels = {r["level"] for r in corpus.sentences()}
    assert {"A1", "A2", "B1", "B2", "C1", "C2"} <= levels


def test_sentence_domains_and_levels(corpus):
    rows = corpus.sentences()
    assert {r["domain"] for r in rows} == set(schema.DOMAINS)
    assert {r["level"] for r in rows} <= set(schema.LEVELS)


def test_sentences_have_license_and_source(corpus):
    for row in corpus.sentences() + corpus.eval_set():
        assert row["license"] in schema.LICENSES
        assert row["source"], row
        assert row["license"] == "CC-BY-4.0"


def test_validate_catches_broken_row(tmp_path):
    """往临时数据目录塞一行坏数据，validate 必须报错。"""
    for name in os.listdir(validate_mod.DATA_DIR):
        if name.endswith(".tsv"):
            src = os.path.join(validate_mod.DATA_DIR, name)
            with open(src, "r", encoding="utf-8") as fh:
                data = fh.read()
            with open(tmp_path / name, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(data)
    with open(tmp_path / "terms.tsv", "a", encoding="utf-8", newline="\n") as fh:
        fh.write("banana\t香蕉\t\ttech\t\tmanual\tverified\n")
        fh.write("сервер\t服务器\t\ttech\t\tmanual\twrong-status\n")
    rep = validate_mod.validate(str(tmp_path))
    assert not rep.ok
    joined = "\n".join(rep.errors)
    assert "banana" in joined
    assert "wrong-status" in joined


# ---------------------------------------------------------------- 查词

def test_lookup_name_case_and_yo(corpus):
    assert corpus.lookup_name("пушкин")["zh"] == "普希金"
    assert corpus.lookup_name("ПУШКИН")["zh"] == "普希金"
    assert corpus.lookup_name("Петр I")["zh"] == "彼得一世"  # ё/е 等价
    assert corpus.lookup_name("Санкт-Петербург")["zh"] == "圣彼得堡"
    assert corpus.lookup_name("нет-такого") is None


def test_lookup_term_and_loanword(corpus):
    assert corpus.lookup_term("сервер")["zh"] == "服务器"
    loan = corpus.lookup_loanword("Метро")
    assert loan["zh"] == "地铁" and loan["declension"] == "indecl"


def test_lookup_any_order(corpus):
    kind, row = corpus.lookup("Москва")
    assert kind == "name" and row["zh"] == "莫斯科"
    kind, row = corpus.lookup("перевод")
    assert kind == "term" and row["zh"] == "翻译"
    assert corpus.lookup("абракадабра") == (None, None)


def test_alt_and_reverse_lookup(corpus):
    hits = corpus.search("海参崴")
    assert any(r["ru"] == "Владивосток" for _, r in hits)
    rev = corpus.lookup_zh("莫斯科")
    assert any(k == "name" and r["ru"] == "Москва" for k, r in rev)


def test_loanword_gender_values(corpus):
    by_ru = {r["ru"]: r for r in corpus.loanwords()}
    assert by_ru["кофе"]["gender"] == "m"
    assert by_ru["метро"]["gender"] == "n"
    assert by_ru["ООН"]["gender"] == "f"
    assert by_ru["джинсы"]["gender"] == "pl"
    assert all(r["gender"] in schema.LOAN_GENDERS for r in corpus.loanwords())

def test_loanword_indeclinable_and_pluralia(corpus):
    by_ru = {r["ru"]: r for r in corpus.loanwords()}
    for w in ("какао", "фойе", "СМИ", "МГУ"):
        assert by_ru[w]["declension"] == "indecl", w
    assert by_ru["какао"]["gender"] == "n"
    assert by_ru["СМИ"]["gender"] == "pl"
    for w in ("сутки", "ворота", "выборы", "духи"):
        assert by_ru[w]["gender"] == "pl" and by_ru[w]["declension"] == "decl", w

def test_expanded_entries_lookup(corpus):
    assert corpus.lookup_name("Алфёров")["zh"] == "阿尔费罗夫"
    assert corpus.lookup_name("ВТО")["zh"]
    assert corpus.lookup_term("алгоритм")["domain"] == "tech"
    assert corpus.lookup_term("инфляция")["zh"] == "通货膨胀"


# ---------------------------------------------------------------- 构建

def test_build_manifest(tmp_path):
    manifest = build_mod.build(str(tmp_path))
    assert manifest["license"] == "CC-BY-4.0"
    counts = manifest["counts"]
    for name in ("ru-zh-corpus-v1.jsonl", "benchmark-v1.jsonl", "ru-zh-corpus-v1.sqlite"):
        assert name in manifest["files"]
        assert os.path.getsize(tmp_path / name) > 0
    # 主语料 JSONL 的行数 = 五张表之和
    with open(tmp_path / "ru-zh-corpus-v1.jsonl", encoding="utf-8") as fh:
        lines = [json.loads(l) for l in fh if l.strip()]
    assert len(lines) == sum(
        counts[k] for k in ("names", "terms", "loanwords", "sentences", "lexicon")
    )
    assert counts["lexicon"] >= 3500
    assert {r["kind"] for r in lines} == {"names", "terms", "loanwords", "sentences", "lexicon"}
    lex_recs = [r for r in lines if r["kind"] == "lexicon"]
    assert all("stress" in r and "pos" in r for r in lex_recs)
    # 清单里的 sha256 与文件一致
    import hashlib
    for name, meta in manifest["files"].items():
        if "sha256" in meta:
            h = hashlib.sha256(open(tmp_path / name, "rb").read()).hexdigest()
            assert h == meta["sha256"]


def test_build_sqlite_roundtrip(tmp_path):
    import sqlite3

    build_mod.build(str(tmp_path))
    conn = sqlite3.connect(str(tmp_path / "ru-zh-corpus-v1.sqlite"))
    try:
        n = conn.execute("SELECT COUNT(*) FROM names").fetchone()[0]
        assert n >= 1000
        row = conn.execute("SELECT zh FROM terms WHERE ru = ?", ("сервер",)).fetchone()
        assert row and row[0] == "服务器"
        n_lex = conn.execute("SELECT COUNT(*) FROM lexicon").fetchone()[0]
        assert n_lex >= 3500
        row = conn.execute("SELECT zh FROM lexicon WHERE ru = ?", ("молоко",)).fetchone()
        assert row and row[0] == "牛奶"
    finally:
        conn.close()


# ---------------------------------------------------------------- 评测指标

def test_normalize():
    assert eval_mod.normalize("Привет, мир! 你好，世界！ ") == "приветмир你好世界"


def test_chrf_identity_is_100():
    assert eval_mod.sentence_chrf("今天天气很好。", "今天天气很好。") == 100.0
    assert eval_mod.corpus_chrf(["今天天气很好"] * 3, ["今天天气很好"] * 3) == 100.0


def test_chrf_zero_for_unrelated():
    assert eval_mod.sentence_chrf("абвгд", "天地玄黄") == 0.0
    assert eval_mod.sentence_chrf("", "你好") == 0.0


def test_chrf_partial_between():
    score = eval_mod.sentence_chrf("今天天气不错", "今天天气很好")
    assert 0 < score < 100


def test_bleu_identity_is_100():
    refs = ["今天天气很好", "昨天我们去公园了", "这本书很有意思"]
    assert eval_mod.corpus_bleu(refs, refs) == 100.0


def test_bleu_lower_for_worse():
    refs = ["今天天气很好", "昨天我们去公园了", "这本书很有意思"]
    good = eval_mod.corpus_bleu(refs, refs)
    bad = eval_mod.corpus_bleu(["今天天气不错", "昨天我们去公园了", "这本书很无聊"], refs)
    assert bad < good


def test_evaluate_identity_and_missing(corpus):
    refs = corpus.eval_set()
    hyps = {r["id"]: r["zh"] for r in refs}
    report = eval_mod.evaluate(hyps, refs)
    assert report["n"] == len(refs)
    assert report["missing"] == []
    assert report["bleu_char"] == 100.0
    assert report["chrf_char"] == 100.0
    assert report["exact_match"] == len(refs)
    assert report["exact_match_pct"] == 100.0
    assert "by_tag" in report and report["by_tag"]

    # 去掉一条并打乱一条
    incomplete = dict(hyps)
    del incomplete[refs[0]["id"]]
    first_id = refs[1]["id"]
    incomplete[first_id] = "完全不相干的译文"
    report2 = eval_mod.evaluate(incomplete, refs)
    assert report2["missing"] == [refs[0]["id"]]
    assert report2["exact_match"] == len(refs) - 2
    assert report2["chrf_char"] < 100.0


def test_evaluate_by_tag(corpus):
    refs = eval_mod.load_refs(tag="name")
    assert refs and all("name" in r["tags"].split("|") for r in refs)


def test_load_hyps_jsonl_and_txt(tmp_path):
    refs = [{"id": "ev-0001"}, {"id": "ev-0002"}]
    p_jsonl = tmp_path / "h.jsonl"
    p_jsonl.write_text(
        '{"id": "ev-0001", "text": "甲"}\n{"id": "ev-0002", "text": "乙"}\n', encoding="utf-8"
    )
    assert eval_mod.load_hyps(str(p_jsonl), refs) == {"ev-0001": "甲", "ev-0002": "乙"}
    p_txt = tmp_path / "h.txt"
    p_txt.write_text("甲\n\n", encoding="utf-8")  # 第二行空 -> 缺失
    assert eval_mod.load_hyps(str(p_txt), refs) == {"ev-0001": "甲", "ev-0002": ""}
    p_bad = tmp_path / "bad.txt"
    p_bad.write_text("a\nb\nc\n", encoding="utf-8")
    with pytest.raises(ValueError):
        eval_mod.load_hyps(str(p_bad), refs)


# ---------------------------------------------------------------- Tatoeba 解析

def _load_fetch_module():
    import importlib.util

    path = os.path.join(REPO_ROOT, "yasno_corpus", "tools", "fetch_tatoeba.py")
    spec = importlib.util.spec_from_file_location("fetch_tatoeba", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


SAMPLE_PAYLOAD = {
    "paging": {"Sentences": {"pageCount": 1}},
    "results": [
        {
            "id": 1,
            "text": "Привет,  мир!",
            "lang": "rus",
            "user": {"username": "alice"},
            "translations": [
                [],
                [
                    {"text": "你好，世界！", "lang": "cmn", "user": {"username": "bob"}},
                    {"text": "Hello, world!", "lang": "eng", "user": None},
                ],
            ],
        },
        {
            "id": 2,
            "text": "без перевода",
            "lang": "rus",
            "translations": [[{"text": "no translation", "lang": "eng"}]],
        },
    ],
}


def test_extract_pairs():
    mod = _load_fetch_module()
    pairs = mod.extract_pairs(SAMPLE_PAYLOAD)
    assert len(pairs) == 1
    ru, zh, attr = pairs[0]
    assert ru == "Привет, мир!"  # 多余空格被压掉
    assert zh == "你好，世界！"
    assert "ru:alice" in attr and "zh:bob" in attr


def test_filter_pairs():
    mod = _load_fetch_module()
    raw = [
        ("Привет мир", "你好世界", "tatoeba.org"),
        ("Привет мир", "你好世界", "tatoeba.org"),  # 重复
        ("Hello", "你好", "tatoeba.org"),           # 无西里尔字母
        ("Привет", "Hello", "tatoeba.org"),         # 无汉字
        ("Да", "是", "tatoeba.org"),                # 太短
    ]
    out = mod.filter_pairs(raw, limit=10)
    assert out == [("Привет мир", "你好世界", "tatoeba.org")]


def test_write_and_read_source_tsv(tmp_path):
    mod = _load_fetch_module()
    path = tmp_path / "tatoeba.tsv"
    n = mod.write_tsv(str(path), [("Привет мир", "你好世界", "tatoeba.org")])
    assert n == 1
    from yasno_corpus.loaders import read_tsv

    rows = read_tsv(str(path), ("id", "ru", "zh", "license", "source"))
    assert rows[0]["id"] == "tat-00001"
    assert rows[0]["license"] == "CC-BY-2.0-FR"


def test_build_includes_sources_when_asked(tmp_path, monkeypatch):
    """--with-sources：把 sources/*.tsv 作为 external 记录并入主语料。"""
    src_dir = tmp_path / "sources"
    src_dir.mkdir()
    with open(src_dir / "tatoeba_ru_zh.tsv", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("id\tru\tzh\tlicense\tsource\n")
        fh.write("tat-00001\tПривет мир\t你好世界\tCC-BY-2.0-FR\ttatoeba.org\n")
    monkeypatch.setattr(build_mod, "SOURCES_DIR", str(src_dir))
    monkeypatch.setattr(build_mod, "CORPUS_DIR", str(tmp_path))
    out_dir = tmp_path / "dist"
    manifest = build_mod.build(str(out_dir), with_sources=True)
    with open(out_dir / "ru-zh-corpus-v1.jsonl", encoding="utf-8") as fh:
        kinds = [json.loads(l)["kind"] for l in fh if l.strip()]
    assert kinds.count("external") == 1
    assert manifest["files"]["ru-zh-corpus-v1.jsonl"]["records"] == len(kinds)


# ---------------------------------------------------------------- 查词 CLI（lookup）

def test_lookup_cli_ru_exact(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["Пушкин", "--examples", "0"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "普希金" in out and "专名" in out


def test_lookup_cli_case_insensitive():
    from yasno_corpus import lookup as lk

    res = lk.lookup("пушкин", examples=0)
    assert res["exact"][0]["kind"] == "name"
    assert res["exact"][0]["zh"] == "普希金"


def test_lookup_cli_zh_exact(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["通货膨胀", "--examples", "0"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "инфляция" in out and "术语" in out


def test_lookup_cli_zh_alt_related(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["海参崴", "--examples", "0"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "Владивосток" in out


def test_lookup_cli_loanword_with_examples(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["какао", "--examples", "2"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "可可" in out and "不变格" in out and "例句（" in out


def test_lookup_cli_multiword_phrase():
    from yasno_corpus import lookup as lk

    res = lk.lookup("судебный пристав", examples=0)
    assert res["exact"][0]["kind"] == "term"
    assert res["exact"][0]["zh"] == "执达员"


def test_lookup_cli_json_output(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["Пушкин", "--json", "--examples", "0"])
    out = capsys.readouterr().out
    assert rc == 0
    data = json.loads(out)
    assert set(data) == {"query", "lang", "exact", "related", "sentences"}
    assert data["lang"] == "ru"
    assert data["exact"][0]["zh"] == "普希金"
    assert data["sentences"] == []


def test_lookup_cli_not_found(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["абракадабра"])
    assert rc == 1
    assert "没有找到" in capsys.readouterr().out


def test_lookup_cli_only_and_bad_table(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["Москва", "--only", "names", "--examples", "0"])
    out = capsys.readouterr().out
    assert rc == 0 and "莫斯科" in out
    assert "术语" not in out
    assert lk.main(["Москва", "--only", "bogus"]) == 2


def test_lookup_cli_sentences_only():
    from yasno_corpus import lookup as lk

    res = lk.lookup("Москва", only=["sentences"], examples=50)
    assert res["exact"] == [] and res["related"] == []
    assert res["sentences"], "应至少有包含 Москва 的例句"
    assert all(s["kind"] == "sentence" for s in res["sentences"])
    assert all("Москва" in s["ru"] for s in res["sentences"])


# ---------------------------------------------------------------- 分布统计（stats）

def test_distributions_matches_stats(corpus):
    d = corpus.distributions()
    st = corpus.stats()
    assert d["version"] == schema.VERSION
    assert d["totals"] == st
    # 句子：难度 / 领域 / 难度×领域矩阵 三者的总数都应等于句子总数
    sent = d["sentences"]
    assert sum(sent["levels"].values()) == st["sentences"]
    assert sum(sent["domains"].values()) == st["sentences"]
    assert list(sent["levels"]) == ["A1", "A2", "B1", "B2", "C1", "C2"]
    matrix = sent["matrix"]
    assert list(matrix) == ["A1", "A2", "B1", "B2", "C1", "C2"]
    assert sum(sum(row.values()) for row in matrix.values()) == st["sentences"]
    for lv, row in matrix.items():
        assert sum(row.values()) == sent["levels"][lv], lv
    # 评测集：16 个标签全部有覆盖
    tags = d["eval"]["tags"]
    assert set(schema.EVAL_TAGS) <= set(tags)
    assert all(v > 0 for v in tags.values())
    # 专名 / 术语 / 外来词
    assert sum(d["names"]["types"].values()) == st["names"]
    assert sum(d["names"]["statuses"].values()) == st["names"]
    assert set(d["names"]["types"]) <= set(schema.NAME_TYPES)
    assert sum(d["terms"]["domains"].values()) == st["terms"]
    assert set(d["terms"]["domains"]) <= set(schema.TERM_DOMAINS)
    loans = d["loanwords"]
    assert sum(loans["declensions"].values()) == st["loanwords"]
    assert sum(loans["genders"].values()) == st["loanwords"]
    assert set(loans["declensions"]) <= set(schema.LOAN_DECLENSIONS)
    assert set(loans["genders"]) <= set(schema.LOAN_GENDERS) | {"—"}
    # 词库：词性 / 难度 / 领域 / 体
    lex = d["lexicon"]
    assert sum(lex["pos"].values()) == st["lexicon"]
    assert set(lex["pos"]) <= set(schema.PARTS_OF_SPEECH)
    assert sum(lex["levels"].values()) == st["lexicon"]
    assert sum(lex["domains"].values()) == st["lexicon"]
    assert set(lex["domains"]) <= set(schema.DOMAINS)
    assert sum(lex["genders"].values()) == st["lexicon"]
    assert set(lex["genders"]) <= set(schema.LEX_GENDERS) | {"—"}
    verb_rows = [r for r in corpus.lexicon() if r["pos"] == "verb"]
    assert sum(lex["aspects"].values()) == len(verb_rows)
    assert set(lex["aspects"]) <= set(schema.ASPECTS) | {"—"}
    assert lex["with_examples"] >= 3500
    assert lex["with_notes"] >= 800
    assert lex["pairs"] >= 200
    # 可直接 json.dumps / 可还原
    assert json.loads(json.dumps(d, ensure_ascii=False)) == d


def test_terms_domains_include_legal(corpus):
    domains = {r["domain"] for r in corpus.terms()}
    assert "legal" in domains
    assert domains <= set(schema.TERM_DOMAINS)
    assert "legal" not in schema.DOMAINS  # 句子表不使用 legal


def test_stats_cli_text(capsys):
    from yasno_corpus import stats as st

    rc = st.main([])
    out = capsys.readouterr().out
    assert rc == 0
    assert schema.CORPUS_NAME in out
    assert "难度 × 领域" in out
    n_tags = len(schema.EVAL_TAGS)
    assert "标签覆盖 %d/%d" % (n_tags, n_tags) in out
    # 中文渲染：难度顺序 A1..C2、外来词变格/性别
    assert "A1" in out and "C2" in out
    assert "不变格" in out and "阳性" in out


def test_stats_cli_json(capsys):
    from yasno_corpus import stats as st

    rc = st.main(["--json"])
    out = capsys.readouterr().out
    assert rc == 0
    data = json.loads(out)
    assert data["version"] == schema.VERSION
    assert data["totals"]["sentences"] >= 600
    assert data["totals"]["eval"] >= 180
    assert sum(data["sentences"]["domains"].values()) == data["totals"]["sentences"]
    assert len(data["eval"]["tags"]) >= len(schema.EVAL_TAGS)


def test_stats_cli_data_dir(tmp_path, capsys):
    """--data-dir 指向临时目录：只有表头也能正常输出（全 0）。"""
    from yasno_corpus import stats as st

    for name, spec in schema.TABLES.items():
        header = "\t".join(spec["columns"]) + "\n"
        (tmp_path / spec["file"]).write_text(header, encoding="utf-8", newline="\n")
    rc = st.main(["--data-dir", str(tmp_path), "--json"])
    out = capsys.readouterr().out
    assert rc == 0
    data = json.loads(out)
    assert data["totals"]["sentences"] == 0
    assert data["totals"]["names"] == 0
    assert data["totals"]["lexicon"] == 0
    assert data["sentences"]["levels"] == {}
    assert data["sentences"]["domains"] == {}
    assert data["eval"]["tags"] == {}
    assert data["lexicon"]["pos"] == {}
    assert data["lexicon"]["levels"] == {}


# ---------------------------------------------------------------- 质量体检（audit）

def _write_empty_tables(d):
    for spec in schema.TABLES.values():
        header = "\t".join(spec["columns"]) + "\n"
        (d / spec["file"]).write_text(header, encoding="utf-8", newline="\n")


def test_audit_clean_on_real_data(corpus):
    from yasno_corpus import audit as au

    rep = au.audit(corpus)
    assert rep["version"] == schema.VERSION
    assert rep["threshold"] == au.DEFAULT_THRESHOLD
    assert rep["totals"] == corpus.stats()
    # 句子/评测集：无近重复、无同译文重复、难度×领域无空缺
    assert rep["near_duplicates"] == []
    assert rep["zh_duplicates"]["sentences"] == []
    assert rep["zh_duplicates"]["eval"] == []
    assert rep["gaps"]["cells"] == []
    assert rep["problems"] == 0
    # 专名/术语/外来词允许合理的同译名（异名、缩写与全称），只做信息展示
    assert isinstance(rep["zh_duplicates"]["names"], list)
    assert isinstance(rep["cross_table"], list)
    assert json.loads(json.dumps(rep, ensure_ascii=False)) == rep


def test_audit_near_duplicates_ignores_punctuation():
    from yasno_corpus import audit as au

    rows = [
        {"id": "a", "ru": "Он читает книгу."},
        {"id": "b", "ru": "Он читает книгу!"},
        {"id": "c", "ru": "Сегодня идёт сильный дождь."},
    ]
    pairs = au.near_duplicates(rows, threshold=0.9)
    assert len(pairs) == 1
    assert {pairs[0]["a"], pairs[0]["b"]} == {"a", "b"}
    assert pairs[0]["ratio"] == 1.0  # 仅标点不同 → 归一化后完全相同
    assert len(au.near_duplicates(rows, threshold=1.0)) == 1
    assert au.near_duplicates(rows[:1], threshold=0.9) == []


def test_audit_cross_table_and_gaps(corpus):
    from yasno_corpus import audit as au

    ct = au.cross_table(corpus)
    assert all(x["total"] == len(x["tables"]) >= 2 for x in ct)
    gp = au.gaps(corpus)
    assert gp["levels"] == ["A1", "A2", "B1", "B2", "C1", "C2"]
    assert len(gp["domains"]) == len(schema.DOMAINS)
    # 601 句全部落在矩阵内，空缺 = 66 格 - 出现的格子数
    total_cells = len(gp["levels"]) * len(gp["domains"])
    seen = {(r["level"], r["domain"]) for r in corpus.sentences()}
    assert len(gp["cells"]) == total_cells - len(seen)


def test_audit_cli_text(capsys):
    from yasno_corpus import audit as au

    rc = au.main([])
    out = capsys.readouterr().out
    assert rc == 0
    assert "质量体检" in out
    assert "近重复句子" in out
    assert "跨表同名" in out
    assert "分布空缺" in out
    assert "结论：通过" in out


def test_audit_cli_json(capsys):
    from yasno_corpus import audit as au

    rc = au.main(["--json", "--threshold", "1.0"])
    out = capsys.readouterr().out
    assert rc == 0
    data = json.loads(out)
    assert data["threshold"] == 1.0
    assert data["problems"] == 0
    assert data["totals"]["sentences"] >= 600
    assert data["totals"]["names"] >= 1000


def test_audit_cli_bad_threshold():
    from yasno_corpus import audit as au

    with pytest.raises(SystemExit) as e:
        au.main(["--threshold", "1.5"])
    assert e.value.code == 2
    with pytest.raises(SystemExit) as e:
        au.main(["--threshold", "0"])
    assert e.value.code == 2


def test_audit_cli_detects_problems_in_temp_dataset(tmp_path, capsys):
    from yasno_corpus import audit as au

    _write_empty_tables(tmp_path)
    spec = schema.TABLES["sentences"]
    header = "\t".join(spec["columns"])
    rows = [
        ("s1", "Он читает книгу.", "他在读书。", "daily", "A1", "CC-BY-4.0", "test"),
        ("s2", "Он читает книгу!", "他在读书。", "daily", "A1", "CC-BY-4.0", "test"),
    ]
    text = "\n".join([header] + ["\t".join(r) for r in rows]) + "\n"
    (tmp_path / spec["file"]).write_text(text, encoding="utf-8", newline="\n")
    rc = au.main(["--data-dir", str(tmp_path), "--json"])
    data = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert data["problems"] == 2  # 1 对近重复 + 1 组同译文重复
    assert len(data["near_duplicates"]) == 1
    assert data["near_duplicates"][0]["ratio"] == 1.0
    assert len(data["zh_duplicates"]["sentences"]) == 1
    assert data["zh_duplicates"]["sentences"][0]["ru"] == ["Он читает книгу.", "Он читает книгу!"]
    assert data["gaps"]["cells"]  # 空表：矩阵全 0

# ---------------------------------------------------------------- 词库 lexicon (v1.7.0)

def test_lexicon_rows_well_formed(corpus):
    lex = corpus.lexicon()
    assert len(lex) >= 3500
    seen = set()
    for r in lex:
        assert r["pos"] in schema.PARTS_OF_SPEECH, r
        assert r["gender"] in schema.LEX_GENDERS, r
        assert r["aspect"] in schema.ASPECTS, r
        assert r["level"] in schema.LEVELS, r
        assert r["domain"] in schema.DOMAINS, r
        assert r["status"] in schema.STATUSES, r
        stress = int(r["stress"])
        vowels = [i + 1 for i, ch in enumerate(r["ru"]) if ch in schema.VOWELS]
        if vowels:
            assert stress in vowels, (r["ru"], stress)
        else:
            assert stress == 0, (r["ru"], stress)
        assert bool(r["example_ru"]) == bool(r["example_zh"]), r["ru"]
        assert r["ru"].casefold() not in seen
        seen.add(r["ru"].casefold())

def test_lexicon_levels_and_c2_present(corpus):
    levels = {r["level"] for r in corpus.lexicon()}
    assert levels == set(schema.LEVELS)  # A1..C2 全覆盖
    pos = {r["pos"] for r in corpus.lexicon()}
    assert {"noun", "verb", "adj", "adv", "pron", "num", "prep", "conj",
            "particle", "interj", "pred", "phrase"} <= pos

def test_lexicon_verb_aspect_pairs(corpus):
    lex = {r["ru"]: r for r in corpus.lexicon()}
    by_fold = {r["ru"].casefold().replace("ё", "е"): r for r in corpus.lexicon()}
    n_pairs = 0
    for r in lex.values():
        if r["pos"] != "verb":
            assert r["aspect"] == "" and r["pair"] == "", r["ru"]
            continue
        if r["aspect"] == "":
            assert r["pair"] == "", r["ru"]
        if r["pair"]:
            target = by_fold[r["pair"].casefold().replace("ё", "е")]
            assert target["pos"] == "verb"
            assert {r["aspect"], target["aspect"]} == {"ipf", "pf"}, (r["ru"], r["pair"])
            n_pairs += 1
    assert n_pairs >= 200
    # 抽查典型对应
    assert lex["говорить"]["pair"] == "сказать" and lex["говорить"]["aspect"] == "ipf"
    assert lex["сказать"]["pair"] == "говорить" and lex["сказать"]["aspect"] == "pf"
    assert lex["читать"]["pair"] == "прочитать"
    assert lex["класть"]["pair"] == "положить"
    assert lex["стать"]["pair"] == "становиться"
    # 兼体动词
    assert lex["использовать"]["aspect"] == "" and lex["использовать"]["pair"] == ""
    assert lex["исследовать"]["aspect"] == "" and lex["исследовать"]["pair"] == ""
    # 重音位置抽查
    assert lex["молоко"]["stress"] == "6"
    assert lex["говорить"]["stress"] == "6"
    assert lex["ребёнок"]["stress"] == "4"  # ё 自动作重音
    assert lex["в"]["stress"] == "0"  # 无元音前置词

def test_lexicon_lookup_and_zh(corpus):
    kind, row = corpus.lookup("молоко")
    assert kind == "lexicon"
    assert row["zh"] == "牛奶" and row["pos"] == "noun" and row["gender"] == "n"
    assert corpus.lookup_lexicon("МОЛОКО") == row
    assert corpus.lookup_lexicon("абракадабра") is None
    # ё/е 折叠
    for r in corpus.lexicon():
        if "ё" in r["ru"]:
            assert corpus.lookup_lexicon(r["ru"].replace("ё", "е")) == r
            break
    else:  # pragma: no cover
        pytest.fail("词库里应至少有一个含 ё 的词")
    hits = corpus.lookup_zh("牛奶")
    assert any(k == "lexicon" and r["ru"] == "молоко" for k, r in hits)
    assert any(k == "lexicon" for k, _ in corpus.search("молоко"))

def test_apply_stress():
    from yasno_corpus.loaders import apply_stress

    assert apply_stress("молоко", "6") == "молоко\u0301"
    assert apply_stress("в", "0") == "в"
    assert apply_stress("молоко", "99") == "молоко"
    assert apply_stress("молоко", "1") == "молоко"  # 该位置不是元音
    assert apply_stress("молоко", "abc") == "молоко"

def test_lookup_cli_lexicon(capsys):
    from yasno_corpus import lookup as lk

    rc = lk.main(["говорить", "--only", "lexicon", "--examples", "0"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "词库" in out and "говори\u0301ть" in out
    assert "未完成体" in out and "对应体：сказать" in out
    assert "变位" in out  # 备注

    rc = lk.main(["牛奶", "--only", "词库", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert any(e["kind"] == "lexicon" and e["ru"] == "молоко" for e in data["exact"])
    assert data["exact"][0]["pos"] == "noun"
    assert data["exact"][0]["stress"] == "6"

def test_validate_lexicon_detects_bad_rows(tmp_path):
    for name in os.listdir(validate_mod.DATA_DIR):
        if name.endswith(".tsv"):
            src = os.path.join(validate_mod.DATA_DIR, name)
            with open(src, "r", encoding="utf-8") as fh:
                data = fh.read()
            with open(tmp_path / name, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(data)
    with open(tmp_path / "lexicon.tsv", "a", encoding="utf-8", newline="\n") as fh:
        # stress 指向辅音；pair 不在词库；例句只填了俄语
        fh.write("прыгать\t1\t跳\tverb\t\tipf\tпрыгнуть\tA1\tdaily\t\t\t\tyasno-original\tverified\n")
        fh.write("псевдослово\t5\t伪词\tnoun\tn\t\t\tA1\tdaily\tПример.\t\t\tyasno-original\tverified\n")
        fh.write("дубль\t2\t重复\tnoun\tm\t\t\tA1\tdaily\t\t\t\tyasno-original\tverified\n")
        fh.write("дубль\t2\t重复\tnoun\tm\t\t\tA1\tdaily\t\t\t\tyasno-original\tverified\n")
    rep = validate_mod.validate(str(tmp_path))
    assert not rep.ok
    joined = "\n".join(rep.errors)
    assert "stress" in joined
    assert "pair='прыгнуть'" in joined
    assert "example_ru 与 example_zh 应同时填写" in joined
    assert "折叠后相同" in joined

def test_lexicon_examples_are_not_duplicated(corpus):
    """词库例句应当互不相同，也不应原样照搬平行句。"""
    from collections import Counter

    ex = [r["example_ru"] for r in corpus.lexicon() if r["example_ru"]]
    dup = [k for k, v in Counter(ex).items() if v > 1]
    assert not dup, dup[:5]
    sent_ru = {r["ru"] for r in corpus.sentences()}
    assert not (set(ex) & sent_ru), sorted(set(ex) & sent_ru)[:5]

def test_stats_cli_lexicon_section(capsys):
    from yasno_corpus import stats as st_mod

    rc = st_mod.main([])
    out = capsys.readouterr().out
    assert rc == 0
    assert "词库" in out and "词性" in out  # 统计块
    assert "未完成体" in out and "完成体" in out

# ---------------------------------------------------------------- 导出（export）

def test_export_filter_and_rows(corpus):
    from yasno_corpus import export as ex_mod

    rows = ex_mod.lexicon_rows(corpus, levels=("A1",), domains=("daily",), pos=("noun",))
    assert rows, "A1/daily/noun 应该有词条"
    assert all(r["level"] == "A1" and r["domain"] == "daily" and r["pos"] == "noun" for r in rows)
    assert len(rows) < len(corpus.lexicon())
    # 过滤值不认识 → ValueError；没有该列的表用 --levels → ValueError
    with pytest.raises(ValueError):
        ex_mod.check_filters("lexicon", levels=("Z9",))
    with pytest.raises(ValueError):
        ex_mod.check_filters("names", levels=("A1",))
    with pytest.raises(ValueError):
        ex_mod.check_filters("bogus")


def test_export_anki_lexicon(corpus):
    from yasno_corpus import export as ex_mod

    rows = ex_mod.lexicon_rows(corpus, levels=("A1",), domains=("daily",), pos=("noun",))
    text = ex_mod.anki_lexicon(corpus, rows=rows)
    lines = text.rstrip("\n").split("\n")
    assert lines[:5] == ["#separator:tab", "#html:true", "#notetype:Basic", "#deck:Yasno::词库", "#tags column:3"]
    data = lines[5:]
    assert len(data) == len(rows)
    cols = [ln.split("\t") for ln in data]
    assert all(len(c) == 3 for c in cols)
    front, back, tags = cols[0]
    assert "\u0301" in front  # 正面是带重音的词形
    assert "<b>" in back and "来源：Yasno ru-zh corpus" in back
    assert tags.split()[0] == "yasno-lexicon" and "a1" in tags.split() and "noun" in tags.split()
    # 每个词条的正面都是带重音的（整个词库都有 stress）
    assert all("\u0301" in c[0] for c in cols)
    # --deck 自定义牌组名
    assert "#deck:My::Deck" in ex_mod.anki_lexicon(corpus, rows=rows[:1], deck="My::Deck")


def test_export_anki_without_examples(corpus):
    from yasno_corpus import export as ex_mod

    row = corpus.lexicon()[0]
    with_ex = ex_mod.anki_back(row, include_examples=True)
    without = ex_mod.anki_back(row, include_examples=False)
    assert row["example_ru"] in with_ex
    assert row["example_ru"] not in without


def test_export_csv_lexicon(corpus):
    from yasno_corpus import export as ex_mod

    rows = ex_mod.lexicon_rows(corpus, pos=("noun",))
    text = ex_mod.to_csv("lexicon", rows)
    lines = text.splitlines()
    assert lines[0].split(",")[:4] == ["ru", "stressed", "stress", "zh"]
    assert "stressed" in ex_mod.csv_header("lexicon")
    import csv as _csv
    import io as _io

    recs = list(_csv.DictReader(_io.StringIO(text)))
    assert len(recs) == len(rows)
    assert all(r["stressed"].replace("\u0301", "") == r["ru"] for r in recs)
    assert all(r["pos"] == "noun" for r in recs)


def test_export_cli_csv_and_anki(tmp_path, capsys):
    from yasno_corpus import export as ex_mod

    csv_path = tmp_path / "lex.csv"
    rc = ex_mod.main(["--format", "csv", "--table", "lexicon", "--pos", "noun", "--levels", "A1", "--out", str(csv_path), "--json"])
    assert rc == 0
    raw = csv_path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # 写文件默认带 BOM
    info = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert info["format"] == "csv" and info["table"] == "lexicon" and info["rows"] > 0

    anki_path = tmp_path / "anki.tsv"
    rc = ex_mod.main(["--format", "anki", "--levels", "A2", "--out", str(anki_path)])
    assert rc == 0
    text = anki_path.read_text(encoding="utf-8")
    assert text.startswith("#separator:tab\n") and "#deck:Yasno::词库" in text
    assert len(text.rstrip("\n").split("\n")) >= 6


def test_export_cli_errors(capsys):
    from yasno_corpus import export as ex_mod

    assert ex_mod.main(["--levels", "Z9"]) == 2
    assert ex_mod.main(["--format", "anki", "--table", "names"]) == 2
    assert ex_mod.main(["--format", "csv", "--table", "lexicon", "--levels", "C1", "--domains", "legal"]) == 1
    assert "没有符合条件" in capsys.readouterr().err
