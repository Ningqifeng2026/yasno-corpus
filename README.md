# Yasno ru-zh corpus（ясно 俄汉语料库）

[![License: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-brightgreen.svg)](LICENSE-CC-BY-4.0.txt)
[![License: GPL v3](https://img.shields.io/badge/code-GPL%203.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/data-v1.12.0-orange.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-%E2%89%A53.10-3776AB.svg)](pyproject.toml)

> 一个开放、可机读、可复现的**俄汉双语共享语料资产**：平行句、专名/地名/机构名对照、术语表、不变格外来词表、带重音的详细词库，以及带标签的翻译评测集。
> 语料数据以 **CC-BY-4.0** 发布，代码以 **GPL-3.0** 发布。

本仓库由 [yasnosub](https://github.com/Ningqifeng2026/yasnosub)（Yasno「ясно」俄语实时字幕 / 精读阅读器）拆分而来，现在是**独立维护的项目**：任何俄汉翻译、精读、字幕、词典、教学项目都可以直接使用或引用它。

---

## 数据一览（v1.12.0）

| 文件 | 内容 | 条数 | 说明 |
|---|---|---:|---|
| `yasno_corpus/data/sentences.tsv` | 俄汉平行句（原创新写） | **601** | 覆盖 11 个领域、A1–C2 难度，难度 × 领域 66 格无空缺 |
| `yasno_corpus/data/eval_benchmark_v1.tsv` | 翻译评测集 | **180** | 16 种难点标签全覆盖，每条可多标签，最少 19 条 |
| `yasno_corpus/data/names.tsv` | 专名 / 地名 / 机构名 | **1000** | 俄中互译 + 英文/拉丁音译备选（`alt`） |
| `yasno_corpus/data/terms.tsv` | 领域术语表 | **500** | 商务 / 科技 / 语言 / 法律 / 科学 / 旅游 / 综合 / 医疗 / 教育 / 新闻 / 文学 / 日常 |
| `yasno_corpus/data/loanwords.tsv` | 外来词与特殊变格词 | **250** | 不变格 122（含 28 条缩略语）与可变格 128（含只有复数的词 42） |
| `yasno_corpus/data/lexicon.tsv` | 详细词库（重音 / 词性 / 性数体 / 例句） | **4000** | 12 种词性、A1–C2 全难度、10 个领域；每条含重音位置、中文释义、语法信息、双语例句与备注 |

**平行句领域分布**：日常 88、商务 57、旅游 55、新闻 51、教育 50、综合 50、医疗 50、语言 50、文学 50、科学 50、科技 50。
**平行句难度分布**：A1 51、A2 148、B1 158、B2 104、C1 70、C2 70。
**评测集标签分布**：短句 31、否定 30、长句 25、语气词 25、格 23、口语 22、数词 22、语序 22、体 21、成语 21、人名 21、地名 21、介词 21、标点 21、术语 21、多义 19。
**专名类型分布**：地名 448、人物 285、机构 116、男名 81、女名 70；状态全部为 `verified`（已核对）。
**外来词**：不变格 122（其中 28 条为缩略语，如 США / МГУ / СМИ / РЖД / ПВО / ВИЧ / МЧС）、变格 128（按性别统计：m 122、n 59、pl 42、f 24、mf 3）。
**术语领域分布**：business 71、tech 67、language 59、legal 40、science 40、travel 40、general 38、health 38、education 35、news 35、literature 22、daily 15。
**词库（4000 条）**：词性分布：名词 1770、动词 1006、形容词 510、副词 224、固定搭配（phrase）207、前置词 55、数词 52、述语（状态词）40、代词 39、语气词 34、连接词 33、感叹词 30；难度分布：A1 361、A2 854、B1 1214、B2 835、C1 595、C2 141；领域分布：日常 1546、综合 433、商务 335、新闻 291、文学 271、科学 251、医疗 248、科技 201、旅游 183、教育 148、语言 93；性别分布：阳性 821、阴性 688、中性 238、只有复数 21、阳/阴性（共性）2；动词 1006 条中未完成体 504、完成体 468、兼体 34，934 条标注了体对应词（如 говорить ↔ сказать）；4000 条全部带双语例句，3730 条带用法备注。v1.12.0 在 3555 条基础上新增 445 条：医疗健康名词 40（疾病、检查、科室与治疗）、科技与计算机名词 35、教育升学名词 30（学制、职务、校园生活）、旅游出行名词 25、语言学术语 20、形容词 60（评价、性格、性质）、副词 30、固定搭配（phrase）30、体对应动词 30 对（60 条，未完成体 ↔ 完成体）、功能词 55（连接词 10、前置词 12、语气词 8、数词 8、述语 6、感叹词 6、代词 5）。v1.10.0 在 2630 条基础上新增 925 条：抽象/学术名词（语言学、文学、哲学、社会学等领域），政治法律与新闻名词、商务金融名词、科学与科技名词、医疗健康名词、文学艺术名词、地理与日常名词，形容词（评价、性质、关系形容词）、副词（方式/程度/评价副词），动词体对应（新增 46 对未完成体↔完成体 + 30 个兼体动词）、固定搭配（phrase 52 条）以及语言/教育领域词汇（语言学术语 языкознание / лексикология / синтаксис 等、教学与考试词汇，含 6 条动词）。
**难度 × 领域交叉分布**：运行 `python -m yasno_corpus.stats` 可直接查看完整矩阵；`python -m yasno_corpus.audit` 做质量体检（同译名 / 近重复 / 跨表同名 / 分布空缺），当前结论为「通过」。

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
print(c.stats())            # {'names': 1000, 'terms': 500, 'loanwords': 250, 'sentences': 601, 'eval': 180, 'lexicon': 4000}

c.distributions()           # 分布统计：难度/领域/交叉矩阵/标签/类型/性别（可直接 json.dumps）

c.lookup_name("Пушкин")     # -> {'ru': 'Пушкин', 'zh': '普希金', ...}
c.lookup_term("инфляция")   # -> {'ru': 'инфляция', 'zh': '通货膨胀', 'domain': 'business', ...}
c.lookup_loanword("какао")  # -> {'ru': 'какао', 'gender': 'n', 'declension': 'indecl', 'zh': '可可', ...}
c.lookup_lexicon("говорить")  # -> {'ru': 'говорить', 'stress': '6', 'zh': '说；讲（某种语言）', 'pos': 'verb', 'aspect': 'ipf', 'pair': 'сказать', ...}
c.lookup("молоко")         # -> ('lexicon', {'ru': 'молоко', 'stress': '6', 'zh': '牛奶', ...})
c.lookup_zh("海参崴")        # 反向查（中文 → 词条列表）
c.search("Владивосток")     # 模糊查，跨所有词表（专名 / 术语 / 外来词 / 词库）

c.names(); c.terms(); c.loanwords()   # 每张表的完整行（dict 列表）
c.lexicon()                           # 词库（重音 / 词性 / 性数体 / 例句）
from yasno_corpus import apply_stress
apply_stress("молоко", "6")          # -> 'молоко\u0301'（带尖音符的 молоко́）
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

# 分布统计：难度 × 领域矩阵、评测集标签覆盖、专名类型、术语领域、外来词变格/性别
python -m yasno_corpus.stats
python -m yasno_corpus.stats --json          # 机器可读（等价于 Corpus.distributions()）
python -m yasno_corpus.stats --data-dir path/to/data

# 质量体检：同译名 / 近重复句子 / 跨表同名 / 难度×领域空缺
python -m yasno_corpus.audit
python -m yasno_corpus.audit --json --threshold 0.9

# 构建分发文件 → dist/（JSONL + SQLite + manifest.json）
python -m yasno_corpus.build                 # 只打仓库内数据
python -m yasno_corpus.build --with-sources  # 把 sources/*.tsv 也打进去

# 评测：字符级 BLEU + chrF（NFKC / 大小写 / 标点归一化）
python -m yasno_corpus.evaluate --hyp hyp.jsonl --out report.json
# hyp.jsonl 每行 {"id": "ev-0001", "text": "..."}；或 hyp.txt 按行与评测集顺序对齐
python -m yasno_corpus.evaluate --hyp hyp.jsonl --tag place   # 只看某一类难点

# 拉取外部 Tatoeba 俄汉句对 → sources/tatoeba_ru_zh.tsv
python -m yasno_corpus.tools.fetch_tatoeba --limit 2000

# 双向查词 CLI：俄语 → 中文、中文 → 俄语（专名 / 术语 / 外来词 / 词库 + 例句）
python -m yasno_corpus.lookup Пушкин
python -m yasno_corpus.lookup 通货膨胀
python -m yasno_corpus.lookup 海参崴                 # 中文子串 / 备选译名也能命中
python -m yasno_corpus.lookup судебный пристав --examples 0 --limit 5
python -m yasno_corpus.lookup какао --json            # 机器可读
python -m yasno_corpus.lookup говорить                # 词库词条：重音、词性、体、例句
python -m yasno_corpus.lookup 牛奶 --only lexicon      # 中文反查词库
```

### 查词 CLI（`lookup`）

`pip install` 之后也可以直接用控制台命令 `yasno-lookup`（等价于 `python -m yasno_corpus.lookup`）。

- **自动识别语言**：含汉字 → 中文反查（`zh` 全等为精确命中，`zh` / `alt` 子串为「相关」）；含西里尔字母 → 俄语查词（大小写、`ё/е` 不敏感，精确查 `names` / `terms` / `loanwords` / `lexicon`（依次），查不到再退回子串匹配）；其它字符（拉丁等）走子串匹配。
- **多词短语**直接写：`python -m yasno_corpus.lookup судебный пристав`（多个位置参数会用空格拼起来）。
- **选项**：`--only name,term,loanword,lexicon,sentences,eval`（只看某些表，支持别名 `names` / `terms` / `loanwords` / `lexicon` / `lex` / `词库` / `sent` / `例句` / `评测集`）；`--limit N` 每类最多显示多少条（默认 10）；`--examples N` 附带多少条例句（默认 3，`0` 为关闭；`eval` 需要配合 `--only` 才会搜评测集）；`--json` 输出 `{"query","lang","exact","related","sentences"}`；`--data-dir` 指定其它数据目录。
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

```text
$ python -m yasno_corpus.lookup говорить --examples 0
查询：говорить

[词库] говори́ть → 说；讲（某种语言）  [动词 · A1]
    体：未完成体  对应体：сказать  领域：语言
    备注：未完成体；变位 говорю́, говори́шь。
```

### 分布统计 CLI（`stats`）

`pip install` 之后也可以直接用控制台命令 `yasno-stats`（等价于 `python -m yasno_corpus.stats`）。它把 `Corpus.distributions()` 的结果打印成中文报表，方便核对数据是否「偏科」：句子在难度和领域上是否覆盖均匀、评测集 16 类难点是否都有题、专名/术语/外来词的结构是否合理。

```text
$ python -m yasno_corpus.stats
Yasno ru-zh corpus v1.12.0
总计    平行句 601 · 评测集 180 · 专名 1000 · 术语 500 · 外来词 250 · 词库 4000

平行句 601
  难度    A1 51 · A2 148 · B1 158 · B2 104 · C1 70 · C2 70
  领域    日常 88 · 商务 57 · 旅游 55 · 新闻 51 · 教育 50 · 综合 50 · 医疗 50 · 语言 50 · 文学 50 · 科学 50 · 科技 50
  难度 × 领域
            日常   旅游   商务   科技   文学   新闻   综合   语言   科学   教育   医疗
  A1      17   10   1    1    1    1    5    4    1    3    7
  A2      46   18   9    10   4    7    9    12   6    14   13
  B1      21   16   21   16   12   13   9    15   12   12   11
  B2      2    5    13   11   11   13   14   7    13   9    6
  C1      1    4    7    6    9    8    6    6    9    7    7
  C2      1    2    6    6    13   9    7    6    9    5    6

评测集 180（标签覆盖 16/16）
  标签    短句 31 · 否定 30 · 长句 25 · 语气词 25 · 格 23 · 口语 22 · 数词 22 · 语序 22 · 体 21 · 成语 21 · 人名 21 · 地名 21 · 介词 21 · 标点 21 · 术语 21 · 多义 19

词库 4000（例句 4000 · 备注 3730 · 体对应 934）
  词性    名词 1770 · 动词 1006 · 形容词 510 · 副词 224 · 固定搭配 207 · 前置词 55 · 数词 52 · 述语（状态词） 40 · 代词 39 · 语气词 34 · 连接词 33 · 感叹词 30
  难度    A1 361 · A2 854 · B1 1214 · B2 835 · C1 595 · C2 141
  领域    日常 1546 · 综合 433 · 商务 335 · 新闻 291 · 文学 271 · 科学 251 · 医疗 248 · 科技 201 · 旅游 183 · 教育 148 · 语言 93
  体      未完成体 504 · 完成体 468 · — 34
  性别    未标 2230 · 阳性 821 · 阴性 688 · 中性 238 · 复数 21 · 阳/阴性 2
...
```

- `--json` 输出与 `Corpus.distributions()` 完全一致的 JSON（可管道给 `jq`）；`--data-dir DIR` 指向别的数据目录（例如外部合并语料或只含表头的空表，用来做脚本校验）。
- 领域、难度、标签、专名类型等中文名映射集中在 `yasno_corpus/stats.py`，新增枚举时在对应字典里补一行即可。
- 退出码：`0` 成功，`2` 参数错误。

### 质量体检 CLI（`audit`）

`validate` 回答「格式对不对」，`audit` 回答「内容像不像样」。控制台命令 `yasno-audit` 等价于 `python -m yasno_corpus.audit`：

- **同译名**：中文相同、俄语不同的词条（专名 / 术语 / 外来词 / 词库里多为异名、近义或缩写与全称，仅供人工复核；句子与评测集里出现则算重复）；
- **近重复句子**：把俄语文本归一化（小写、`ё→е`、标点转空格、压缩空白）后用 `difflib` 计算相似度，列出 ≥ 阈值（默认 0.85，`--threshold` 可调）的句子对（平行句 + 评测集合在一起比）；
- **跨表同名**：同一个俄语词同时出现在专名 / 术语 / 外来词的多张表里（例如缩略语既在 `names` 又在 `loanwords`，供人工确认是否刻意重复）；
- **分布空缺**：难度 × 领域矩阵里计数为 0 的格子。

```text
$ python -m yasno_corpus.audit
Yasno ru-zh corpus v1.12.0 · 质量体检
总计    平行句 601 · 评测集 180 · 专名 1000 · 术语 500 · 外来词 250 · 词库 4000

同译名（中文相同、俄语不同；多为异名/近义，供人工复核）
  平行句   0 组
  评测集   0 组
  专名    4 组：世界贸易组织（2） · 外交部（2） · 特列季亚科夫画廊（2） · 索菲娅（2）
  术语    7 组：保险（2） · 公司（2） · 合同（2） · 后果（2） · 诉讼时效（2） · 课程论文（2） · 账户（2）
  外来词   2 组：夫人（2） · 小姐（2）
  词库   62 组：关于（3） · 再见（3） · 因为（3） · 得出结论（3） · 诊断（3） · 不稳定的（2） · 为了（2） · 为了；以便（2） …

近重复句子（规范化俄语相似度 ≥ 0.85）：0 对

跨表同名（同一俄语词出现在多张表）：38 个
  ВОЗ〔loanwords+names〕 · ЕС〔loanwords+names〕 · ...

分布空缺（难度 × 领域 = 0）：0 格

结论：通过（无近重复、无句子同译文重复）
```

- `--json` 输出完整结构 `{version, threshold, totals, zh_duplicates, near_duplicates, cross_table, gaps, problems}`；`--data-dir DIR` 指定数据目录；`--threshold 0.9` 调整近重复阈值（必须在 `(0, 1]` 内，否则退出码 2）。
- **退出码**：`0` 无告警；`1` 句子/评测集存在近重复或同译文重复（`problems > 0`），适合放进 CI 或提交前检查。
- **Python 调用**：`from yasno_corpus.audit import audit, near_duplicates, cross_table, gaps`。

### 导出 CLI（`export`）—— Anki / CSV

`pip install` 之后也可以直接用控制台命令 `yasno-export`（等价于 `python -m yasno_corpus.export`）。它把语料表导出成 **Anki 可导入的 TSV** 或 **Excel 能直接打开的 CSV**：

```bash
# Anki：A1+A2 的日常名词，自定义牌组名
python -m yasno_corpus.export --format anki --levels A1,A2 --domains daily --pos noun --out yasno-a1a2.tsv
# CSV：整个词库（带 stressed 列，UTF-8 BOM，Excel 直接双击）
python -m yasno_corpus.export --format csv --table lexicon --out yasno-lexicon.csv
# 其它表：专名 / 术语 / 外来词 / 平行句 / 评测集（CSV）
python -m yasno_corpus.export --format csv --table names --out names.csv
```

- **Anki 格式**（仅 `--table lexicon`）：文件头 5 行 `#separator:tab` / `#html:true` / `#notetype:Basic` / `#deck:Yasno::词库` / `#tags column:3`，之后每行「正面 \t 背面 \t 标签」：
  - 正面 = 带重音的词形（`молоко́`）+ 一行小字提示（名词 · 中性 / 未完成体）；
  - 背面 = 中文释义 + 性 + 体（含对应体）+ 备注 + 例句（俄 / 中）+ 出处（CC-BY-4.0）；
  - 标签 = `yasno-lexicon <难度> <领域> <词性>`（如 `yasno-lexicon a1 daily noun`）。
  - `--deck "Yasno::日常旅游"` 自定义牌组名；`--no-examples` 背面不带例句。
  - 导入：Anki →「文件 → 导入」选 `.tsv`，分隔符选 Tab，勾选「允许 HTML」。
- **CSV 格式**（全部 6 张表）：写文件时默认 UTF-8 带 BOM（Excel 不乱码），CRLF 行尾，标准引号转义；`lexicon` 的列是
  `ru, stressed, stress, zh, pos, gender, aspect, pair, level, domain, example_ru, example_zh, note, source, status`。
- **过滤**：`--levels A1,A2` / `--domains daily,travel` / `--pos noun,verb`（对没有该列的表使用过滤会报错）；`--out FILE`（缺省写标准输出）；`--json` 只输出 `{format, table, rows, out}`。
- **退出码**：`0` 成功 · `2` 参数 / 过滤值错误，或 `--format anki` 用了非 `lexicon` 表 · `1` 过滤后没有词条。
- **Python 调用**：`from yasno_corpus.export import anki_lexicon, to_csv, lexicon_rows, filter_rows, main`。

```text
$ python -m yasno_corpus.export --format anki --levels A1 --domains daily --pos noun --deck "Yasno::A1日常名词" --out daily-a1.tsv
# daily-a1.tsv 前几行（制表符用 ⇥ 示意）：
#separator:tab
#html:true
#notetype:Basic
#deck:Yasno::A1日常名词
#tags column:3
молоко́<br><small>名词 · 中性</small>⇥<b>牛奶</b><br><small>备注：中性名词；变格时重音后移：молока́。</small><br>Дети пьют молоко на завтрак.<br><small>孩子们早餐喝牛奶。</small><br><small>来源：Yasno ru-zh corpus · CC-BY-4.0</small>⇥yasno-lexicon a1 daily noun
```

### 分发产物（`dist/`，随 Release 提供）

| 文件 | 内容 |
|---|---|
| `ru-zh-corpus-v1.jsonl` | 所有专名 / 术语 / 外来词 / 平行句 / 词库，一行一条，带 `kind` 字段 |
| `benchmark-v1.jsonl` | 评测集 |
| `ru-zh-corpus-v1.sqlite` | 同样的内容，方便离线 SQL 查询 |
| `manifest.json` | 条数、sha256、许可证、生成时间 |

---

## 表结构

**`names.tsv`** — `ru, zh, alt, type, gender, note, source, status`
`type ∈ {person, given_m, given_f, place, org, other}`；`gender ∈ {m, f, mf, ""}`；`status ∈ {verified, review}`；`alt` 为 `|` 分隔的备选译名（如英语/拉丁转写）。

**`terms.tsv`** — `ru, zh, alt, domain, note, source, status`
`domain ∈ {daily, tech, travel, business, news, literature, education, health, science, language, general, legal}`（`legal` 只用于术语表；句子表不使用，见 `schema.TERM_DOMAINS`）。

**`loanwords.tsv`** — `ru, gender, declension, zh, example, note, source`
`gender ∈ {m, f, mf, n, pl, ""}`；`declension ∈ {indecl, decl}`；`example` 为一条含该词的短例句。

**`lexicon.tsv`** — `ru, stress, zh, pos, gender, aspect, pair, level, domain, example_ru, example_zh, note, source, status`
`stress` 为 1 起的字符序号，指向 `ru` 里的**元音**（`а е ё и о у ы э ю я`；`ё` 自带重音；无元音的 `в` / `с` / `к` 等前置词记 `0`），用 `yasno_corpus.apply_stress(ru, stress)` 可还原成带尖音符的写法（`молоко` + `6` → `молоко́`）。
`pos ∈ {noun, verb, adj, adv, pron, num, prep, conj, particle, interj, pred, phrase}`；`gender ∈ {m, f, n, mf, pl, ""}`（名词必填）；`aspect ∈ {ipf, pf, ""}`（`""` 表示兼体动词或无对应）；`pair` 填对应体动词的原形（须在本表中存在且体相反，如 `говорить` ↔ `сказать`）；`level ∈ {A1, A2, B1, B2, C1, C2}`；`domain` 取 `schema.DOMAINS`（与句子相同，不含 `legal`）；`example_ru` / `example_zh` 成对填写或同时留空；`status ∈ {verified, review}`。

**`sentences.tsv`** — `id, ru, zh, domain, level, license, source`
`id` 形如 `sn-0001`；`level ∈ {A1, A2, B1, B2, C1, C2}`。

**`eval_benchmark_v1.tsv`** — `id, ru, zh, tags, license, source`
`id` 形如 `ev-0001`；`tags` 用 `|` 分隔，取值来自
`case, aspect, numeral, negation, preposition, word_order, particle, punct, name, place, term, idiom, colloquial, polysemy, short, long`。

`license ∈ {CC-BY-4.0, CC-BY-SA-4.0, CC-BY-2.0-FR, CC0-1.0}`（外部句子保留其原始许可）。
校验常量集中在 [`yasno_corpus/schema.py`](yasno_corpus/schema.py)。

---

## 数据来源与许可

- 本仓库内 `sentences.tsv` / `eval_benchmark_v1.tsv` / `names.tsv` / `terms.tsv` / `loanwords.tsv` / `lexicon.tsv` 均为**原创人工编写**（`source` 为 `manual` / `yasno-original`），以 **CC-BY-4.0** 授权，署名：`大连逍遥游咨询服务有限公司（Yasno）`。
- `sources/` 下的外部数据（如 Tatoeba）**不进入本仓库**，每行自带 `license` 字段，使用时请遵守其原始许可（Tatoeba 句子为 CC-BY-2.0-FR）。
- **代码**（`yasno_corpus/*.py`、工具与测试）以 **GPL-3.0** 授权，见 [`LICENSE`](LICENSE)；**数据**见 [`LICENSE-CC-BY-4.0.txt`](LICENSE-CC-BY-4.0.txt)。
- `names.tsv` 目前全部为 `status=verified`；`review` 状态仍保留在枚举中，供新增、尚未核对的词条使用。

---

## 贡献

欢迎 PR 扩充或勘误，规则很简单：

1. 改 `yasno_corpus/data/` 下对应的 TSV，保持列数、表头和枚举值不变；不要加引号，空字段留空即可。
2. 新增专名请尽量给出 `source` 与 `status`（不确定的音译标 `review`，并在 `note` 写明「音译待校对」）。
3. 新增平行句需原创或来自明确允许再分发的来源，并填写 `license`、`source`、`domain`、`level`。
   新增词库词条请填好 `stress`（指向元音的 1 起序号）、`pos`、`level`、`domain`；动词尽量填 `aspect` 与 `pair`；例句成对填写且不要与既有例句重复。
4. 本地跑 `python -m yasno_corpus.validate` 与 `python -m pytest yasno_corpus/tests -q`，通过后再提交。
5. 若改动了 `schema.py` 的枚举或表结构，请同步更新测试和本 README。

版本变化见 [`CHANGELOG.md`](CHANGELOG.md)。

---

## 引用

见 [`CITATION.cff`](CITATION.cff)：

```
大连逍遥游咨询服务有限公司（Yasno）. (2026). Yasno ru-zh corpus (v1.12.0) [Data set]. CC-BY-4.0.
https://github.com/Ningqifeng2026/yasno-corpus
```

---

## 与 yasnosub 的关系

Yasno 主项目（[yasnosub](https://github.com/Ningqifeng2026/yasnosub) 俄语实时字幕）与 [yasno-reader](https://github.com/Ningqifeng2026/yasno-reader)（俄语精读阅读器：变格还原 / 重音 / 中文释义 / Anki）在可选的情况下会读取本语料库做专名与术语查词；自 yasno-reader v0.2.0 起，还会用 `lexicon.tsv`（带重音详细词库）给核心词典没覆盖的词做**重音兜底**（原形 `corpus-lexicon`，变形词 `corpus-transfer` 词干迁移）和**释义 / 例句 / 备注兜底**（`gloss_source = "corpus-lexicon"`）；各项目分开发布、独立演进。阅读器在未安装本语料库时会自动降级，不影响使用。

同属 Yasno 生态的 [yasno-drill](https://github.com/Ningqifeng2026/yasno-drill)（俄语词形填空练习生成器）可以把本语料库的平行句当作句源（`--source corpus --levels A2,B1`），并用这里的术语 / 专名 / 外来词表作为中文释义提示；自 yasno-drill v0.2.0 起，还可以用 `--source lexicon` 直接拿 `lexicon.tsv`（4000 条带重音词库）出**词库专项练习**——重音填空（重音在第几个元音）、体对应（未完成体 ↔ 完成体）、例句挖空（例句里的变格 / 变位词形）；yasno-drill v0.3.0 起同一条词库还能出**名词变格**（格 + 数）、**形容词比较级**、**形容词短尾**三类形态题；yasno-drill v0.5.0 起再增**动词变位**（现在时 / 将来时，6 个人称 / 数，按体貌选时态）与**动词过去时**（阳 / 阴 / 中 / 复数）（同样在未安装时自动降级）。
