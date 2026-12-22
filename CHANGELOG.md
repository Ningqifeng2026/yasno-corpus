# Changelog

本项目遵循「数据版本 + 代码同仓」的简单约定，`schema.VERSION` 与 `pyproject.toml` 的版本号保持一致。

## v1.1.0 — 2026-12-22

**从 yasnosub 拆分为独立项目**，并大幅扩充语料。

- 独立仓库：包名 `yasno_corpus`，仓库地址 <https://github.com/Ningqifeng2026/yasno-corpus>；路径由 `corpus/` 改为仓库根，构建产物 `dist/`、外部来源 `sources/` 移到仓库根目录。
- 新增 `pyproject.toml`（可 `pip install`）、`CITATION.cff`、`CHANGELOG.md`、独立 `README.md`。
- 数据扩充：
  - 平行句 65 → **300**（新增 sn-0066..sn-0300，覆盖 daily / travel / business / tech / language / education / health / science / news / literature / general）。
  - 评测集 32 → **100**（新增 ev-0033..ev-0100，16 种标签全部覆盖，新增多标签行）。
  - 专名 473 → **636**（新增 163 条：俄罗斯城市与州府、国家、中国城市、欧洲城市、国际与俄罗斯机构、作家 / 科学家 / 艺术家 / 运动员 / 历史人物）。
  - 术语 183 → **297**（新增 114 条：科技 / 商务法律 / 医疗 / 语言 / 科学 / 旅游）。
  - 外来词 82 → **150**（新增 68 条：不变格名词 25、缩略语 11、复数名词 20、新近借词 12）。
- 测试 24 → **28**：新增评测集标签全覆盖、平行句领域覆盖、不变格与复数名词、扩充词条查询测试；条数下限同步提高。

## v1.0.0

- 随 yasnosub `ab65d33` 首次发布：`corpus/` 目录内的专名 473、术语 183、外来词 82、平行句 65、评测集 32，字符级 BLEU / chrF 评测脚本与 Tatoeba 拉取工具。
