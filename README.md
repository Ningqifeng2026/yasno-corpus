# Yasno ru-zh corpus（ясно 俄汉语料库）

[![License: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-brightgreen.svg)](LICENSE-CC-BY-4.0.txt)
[![License: GPL v3](https://img.shields.io/badge/code-GPL%203.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/data-v1.4.0-orange.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-%E2%89%A53.10-3776AB.svg)](pyproject.toml)

> 一个开放、可机读、可复现的**俄汉双语共享语料资产**：平行句、专名/地名/机构名对照、术语表、不变格外来词表，以及带标签的翻译评测集。
> 语料数据以 **CC-BY-4.0** 发布，代码以 **GPL-3.0** 发布。

本仓库由 [yasnosub](https://github.com/Ningqifeng2026/yasnosub)（Yasno「ясно」俄语实时字幕 / 精读阅读器）拆分而来，现在是**独立维护的项目**：任何俄汉翻译、精读、字幕、词典、教学项目都可以直接使用或引用它。

---

## 数据一览（v1.4.0）

| 文件 | 内容 | 条数 | 说明 |
|---|---|---:|---|
| `yasno_corpus/data/sentences.tsv` | 俄汉平行句（原创新写） | **380** | 覆盖 11 个领域、A1–C2 难度 |
| `yasno_corpus/data/eval_benchmark_v1.tsv` | 翻译评测集 | **144** | 16 种难点标签全覆盖，每条可多标签 |
| `yasno_corpus/data/names.tsv` | 专名 / 地名 / 机构名 | **734** | 俄中互译 + 英文/拉丁音译备选（`alt`） |
| `yasno_corpus/data/terms.tsv` | 领域术语表 | **362** | 科技 / 商务 / 法律 / 语言 / 科学 / 医疗 / 旅游 / 教育 / 新闻 / 综合 |
| `yasno_corpus/data/loanwords.tsv` | 外来词与特殊变格词 | **170** | 不变格 87（含 31 条缩略语）与只有复数的词 40 |

**平行句领域分布**：日常 69、旅游 39、商务 38、科技 33、文学 31、新闻 31、综合 30、语言 29、科学 28、教育 27、医疗 25。
**平行句难度分布**：A1 16、A2 108、B1 119、B2 69、C1 34、C2 34。
**评测集标签分布**：短句 24、否定 21、数词 19、格 19、介词 17、语气词 17、长句 17、标点 17、人名 16、术语 16、语序 16、成语 16、多义 16、口语 14、地名 14、体 14。
**专名类型分布**：地名 353、人物 208、机构 77、男名 55、女名 41；状态全部为 `verified`（已校对）。
**外来词**：不变格 87（含 31 条缩略语，如 США / МГУ / СМИ / РЖД / ПВО）、变格 83（按性别：m 75、pl 40、n 39、f 14、mf 2）。
**术语领域分布**：business 69、tech 67、language 59、travel 32、legal 30、news 23、education 23、science 22、general 19、health 18。

> 外部来源（Tatoeba 等）不进仓库，也不计入上面的条数；用 `yasno_corpus.tools.fetch_tatoeba` 拉取到 `sources/`，构建时用 `--with-sources` 一起打包。

---

## 快速上手

### 作为 Python 包

```bash
pip install git+https://github.com/Ningqifeng2026/yasno-corpus.git
# 或者直接 clone 后把仓库根目录加进 sys.path
```

```python
from yasno_corpus import Corpus, get_corpus

c = get_corpus()            # 单例，默认读包内 data/*.tsv
print(c.stats())            # {'names': 734, 'terms': 362, 'loanwords': 170, 'sentences': 380, 'eval': 144}

c.lookup_name("Пушкин")     # -> {'ru': 'Пушкин', 'zh': '普希金', ...}
c.lookup_term("инфляция")   # -> {'ru': 'инфляция', 'zh': '通货膨胀', 'domain': 'business', ...}
c.lookup_loanword("какао")  # -> {'ru': 'какао', 'gender': 'n', 'declension': 'indecl', 'zh': '可可', ...}
c.lookup_zh("海参崴")        # 反向查（中文 → 词条列表）
c.search("Владивосток")     # 模糊查，跨所有名词/术语/外来词表

c.names(); c.terms(); c.loanwords()   # 每张表的完整行（dict 列表）
c.sentences()                         # 平行句
c.eval_set()                          # 评测集
c.table("names")                      # 按表名取

from yasno_corpus import iter_pairs
for row in iter_pairs():              # 统一遍历平行句 {"id","ru","zh","domain","level","license","source"}
    ...
```

或者不装包，直接用 `data/*.tsv`：UTF-8、LF 换行、首行表头、`\t` 分隔、不加引号；多值字段（`alt`、`tags`）用 `|` 分隔；以 `#` 开头的行视为注释。

### 命令行

```bash
# 校验（表头 / 枚举 / 主键重复 / 长度上限 / 俄中相同等）
python -m yasno_corpus.validate
python -m yasno_corpus.validate --strict --json

# 构建分发文件 → dist/（JSONL + SQLite + manifest.json）
python -m yasno_corpus.build                 # 只打仓库内数据
python -m yasno_corpus.build --with-sources  # 把 sources/*.tsv 也打进去

# 评测：字符级 BLEU + chrF（NFKC / 大小写 / 标点归一化）
python -m yasno_corpus.evaluate --hyp hyp.jsonl --out report.json
# hyp.jsonl 每行 {"id": "ev-0001", "text": "..."}；或 hyp.txt 按行与评测集顺序对齐
python -m yasno_corpus.evaluate --hyp hyp.jsonl --tag place   # 只看某一类难点

# 拉取外部 Tatoeba 俄汉句对 → sources/tatoeba_ru_zh.tsv
python -m yasno_corpus.tools.fetch_tatoeba --limit 2000

# 双向查词 CLI：俄语 → 中文、中文 → 俄语（专名 / 术语 / 外来词 + 例句）
python -m yasno_corpus.lookup Пушкин
python -m yasno_corpus.lookup 通货膨胀
python -m yasno_corpus.lookup 海参崴                 # 中文子串 / 备选译名也能命中
python -m yasno_corpus.lookup судебный пристав --examples 0 --limit 5
python -m yasno_corpus.lookup какао --json            # 机器可读
```

### 查词 CLI（`lookup`）

`pip install` 之后也可以直接用控制台命令 `yasno-lookup`（等价于 `python -m yasno_corpus.lookup`）。

- **自动识别语言**：含汉字 → 中文反查（`zh` 全等为精确命中，`zh` / `alt` 子串为「相关」）；含西里尔字母 → 俄语查词（大小写、`ё/е` 不敏感，精确查 `names` / `terms` / `loanwords`，查不到再退回子串匹配）；其它字符（拉丁等）走子串匹配。
- **多词短语**直接写：`python -m yasno_corpus.lookup судебный пристав`（多个位置参数会用空格拼起来）。
- **选项**：`--only name,term,loanword,sentences,eval`（只看某些表，支持别名 `names` / `terms` / `loanwords` / `sent` / `例句` / `评测集`）；`--limit N` 每类最多显示多少条（默认 10）；`--examples N` 附带多少条例句（默认 3，`0` 为关闭；`eval` 需要配合 `--only` 才会搜评测集）；`--json` 输出 `{"query","lang","exact","related","sentences"}`；`--data-dir` 指定其它数据目录。
- **退出码**：`0` 有命中，`1` 没有命中，`2` 参数错误（例如 `--only` 写了未知表名）。
- **Python 调用**：`from yasno_corpus.lookup import lookup; lookup("Пушкин", examples=0)`。

```text
$ python -m yasno_corpus.lookup 海参崴 --examples 0
查询：海参崴

相关（子串 / 备选译名）：
  [专名] Владивосток → 符拉迪沃斯托克
      类型：地名  备选：海参崴
      备注：海参崴为传统中文名
```

### 分发产物（`dist/`，随 Release 提供）

| 文件 | 内容 |
|---|---|
| `ru-zh-corpus-v1.jsonl` | 所有专名 / 术语 / 外来词 / 平行句，一行一条，带 `kind` 字段 |
| `benchmark-v1.jsonl` | 评测集 |
| `ru-zh-corpus-v1.sqlite` | 同样的内容，方便离线 SQL 查询 |
| `manifest.json` | 条数、sha256、许可证、生成时间 |

---

## 表结构

**`names.tsv`** — `ru, zh, alt, type, gender, note, source, status`
`type ∈ {person, given_m, given_f, place, org, other}`；`gender ∈ {m, f, mf, ""}`；`status ∈ {verified, review}`；`alt` 为 `|` 分隔的备选译名（如英语/拉丁转写）。

**`terms.tsv`** — `ru, zh, alt, domain, note, source, status`
`domain ∈ {daily, tech, travel, business, news, literature, education, health, science, language, general, legal}`。

**`loanwords.tsv`** — `ru, gender, declension, zh, example, note, source`
`gender ∈ {m, f, mf, n, pl, ""}`；`declension ∈ {indecl, decl}`；`example` 为一条含该词的短例句。

**`sentences.tsv`** — `id, ru, zh, domain, level, license, source`
`id` 形如 `sn-0001`；`level ∈ {A1, A2, B1, B2, C1, C2}`。

**`eval_benchmark_v1.tsv`** — `id, ru, zh, tags, license, source`
`id` 形如 `ev-0001`；`tags` 用 `|` 分隔，取值来自
`case, aspect, numeral, negation, preposition, word_order, particle, punct, name, place, term, idiom, colloquial, polysemy, short, long`。

`license ∈ {CC-BY-4.0, CC-BY-SA-4.0, CC-BY-2.0-FR, CC0-1.0}`（外部句子保留其原始许可）。
校验常量集中在 [`yasno_corpus/schema.py`](yasno_corpus/schema.py)。

---

## 数据来源与许可

- 本仓库内 `sentences.tsv` / `eval_benchmark_v1.tsv` / `names.tsv` / `terms.tsv` / `loanwords.tsv` 均为**原创人工编写**（`source` 为 `manual` / `yasno-original`），以 **CC-BY-4.0** 授权，署名：`大连逍遥游咨询服务有限公司（Yasno）`。
- `sources/` 下的外部数据（如 Tatoeba）**不进入本仓库**，每行自带 `license` 字段，使用时请遵守其原始许可（Tatoeba 句子为 CC-BY-2.0-FR）。
- **代码**（`yasno_corpus/*.py`、工具与测试）以 **GPL-3.0** 授权，见 [`LICENSE`](LICENSE)；**数据**见 [`LICENSE-CC-BY-4.0.txt`](LICENSE-CC-BY-4.0.txt)。
- `names.tsv` 目前全部为 `status=verified`；`review` 状态仍保留在枚举中，供新增、尚未核对的词条使用。

---

## 贡献

欢迎 PR 扩充或勘误，规则很简单：

1. 改 `yasno_corpus/data/` 下对应的 TSV，保持列数、表头和枚举值不变；不要加引号，空字段留空即可。
2. 新增专名请尽量给出 `source` 与 `status`（不确定的音译标 `review`，并在 `note` 写明「音译待校对」）。
3. 新增平行句需原创或来自明确允许再分发的来源，并填写 `license`、`source`、`domain`、`level`。
4. 本地跑 `python -m yasno_corpus.validate` 与 `python -m pytest yasno_corpus/tests -q`，通过后再提交。
5. 若改动了 `schema.py` 的枚举或表结构，请同步更新测试和本 README。

版本变化见 [`CHANGELOG.md`](CHANGELOG.md)。

---

## 引用

见 [`CITATION.cff`](CITATION.cff)：

```
大连逍遥游咨询服务有限公司（Yasno）. (2026). Yasno ru-zh corpus (v1.4.0) [Data set]. CC-BY-4.0.
https://github.com/Ningqifeng2026/yasno-corpus
```

---

## 与 yasnosub 的关系

Yasno 主项目（[yasnosub](https://github.com/Ningqifeng2026/yasnosub) 俄语实时字幕）与 [yasno-reader](https://github.com/Ningqifeng2026/yasno-reader)（俄语精读阅读器：变格还原 / 重音 / 中文释义 / Anki）在可选的情况下会读取本语料库做专名与术语查词；各项目分开发布、独立演进。阅读器在未安装本语料库时会自动降级，不影响使用。

同属 Yasno 生态的 [yasno-drill](https://github.com/Ningqifeng2026/yasno-drill)（俄语词形填空练习生成器）可以把本语料库的平行句当作句源（`--source corpus --levels A2,B1`），并用这里的术语 / 专名 / 外来词表作为中文释义提示；同样在未安装时自动降级。
