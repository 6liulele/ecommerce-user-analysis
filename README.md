# 电商用户行为分析与用户画像平台

基于 Python 的电商用户行为分析项目：从原始日志生成与清洗开始，完成用户活跃度、行为构成、时段分布、购买频次、品类偏好、群体对比、地域分布七个维度的分析，并用 RFM 模型做用户价值分层。项目同时提供**命令行**和 **Web 网页**两种使用方式。

> 项目自带可复现的模拟数据（`seed=42`），无需下载外部数据集即可运行。

---

## 功能特性

| 模块 | 说明 |
|---|---|
| 数据生成与清洗 | 生成 10,000 条原始日志，注入 6 类脏数据，按 8 项规则逐条校验 |
| 多维分析 | 日活跃用户数、行为构成、时段在线人数、购买频次、品类偏好、性别/年龄对比、地域分布 |
| RFM 用户分层 | 分位数打分，输出高价值/潜力/一般/流失风险/低价值五个层级 |
| 静态可视化 | 10 张单图 + 1 张九面板综合看板 |
| Web 平台 | FastAPI 提供 13 个 `/api` 接口，前端 ECharts 交互式渲染，支持一键重算 |
| 文档 | `函数地图.md`、`导入说明.md` 说明代码结构与运行流程 |

---

## 快速开始

### 1. 安装依赖

Python 3.10+：

```bash
pip install -r requirements.txt
```

### 2. 命令行运行

```bash
python run.py
```

跑完打开 `output/` 即可看到结果：10 张单图、1 张看板、文字报告、用户画像表和时段明细。

从零生成数据并清洗：

```bash
python run.py --regenerate --seed 42
```

### 3. 网页版运行

```bash
python app.py
```

浏览器打开 **http://127.0.0.1:8000**，接口文档在 **http://127.0.0.1:8000/docs**。

也可以使用 uvicorn：

```bash
uvicorn app:app --reload --port 8000
```

---

## 命令行参数

| 参数 | 作用 |
|---|---|
| `--regenerate` | 重新生成数据并清洗（默认直接复用 `data/clean_data.csv`） |
| `--seed 42` | 重新生成数据时的随机种子，保证结果可复现 |
| `--out DIR` | 指定输出目录，默认 `output/` |
| `--no-charts` | 不输出 10 张单图 |
| `--no-dashboard` | 不输出综合看板 |
| `--quiet` | 不打印进度信息 |

---

## 页面与接口

网页版包含：

- 顶部 KPI 卡片与数据时间范围
- 8 张 ECharts 交互图（DAU 趋势、行为构成、时段占比、RFM 分层、品类金额、地区金额、购买频次、男女对比）
- 10 张 PNG 单图与综合看板
- 文字报告原文与 5 条自动结论
- 「重新计算」按钮：重新执行流水线并刷新页面数据

后端接口：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/summary` | KPI、时间范围、5 条结论、计算耗时 |
| GET | `/api/dau` | 每日活跃用户数（184 天） |
| GET | `/api/actions` | 三类行为的记录数与占比 |
| GET | `/api/slots` | 三个时段的日均、峰值与占比 |
| GET | `/api/rfm` | 各用户层级人数与占比 |
| GET | `/api/category` | 品类消费金额、次数、人数 |
| GET | `/api/gender` | 男女消费总额、人均、渗透率 |
| GET | `/api/region` | 各地区记录数、金额、客单价 |
| GET | `/api/frequency` | 购买次数分档与人均消费 |
| GET | `/api/charts` | 已生成的单图文件列表 |
| GET | `/api/report` | 文字报告原文 |
| GET | `/api/health` | 健康检查 |
| POST | `/api/refresh` | 重新执行流水线并返回耗时 |

接口不重新计算指标：流水线在第一次请求时执行一次，结果保存在进程内存中；只有 `POST /api/refresh` 会强制重算。

---

## 目录结构

```text
./
├── run.py                    命令行入口
├── app.py                    Web 入口（uvicorn）
├── requirements.txt
├── README.md
├── data/
│   ├── clean_data.csv        清洗后的行为数据（默认输入）
│   ├── ecommerce_log.csv     原始日志
│   └── product_info.csv      商品信息表
├── ecommerce/
│   ├── config.py             路径 / 业务常量 / 配色
│   ├── pipeline.py           流水线编排 run()
│   ├── data/                 generator.py / cleaner.py / loader.py
│   ├── analysis/
│   │   ├── overview.py       数据概览
│   │   ├── activity.py       DAU / 行为构成 / 活跃度
│   │   ├── timeslot.py       各时段在线人数
│   │   ├── rfm.py            RFM 打分与分层
│   │   ├── frequency.py      购买次数分档
│   │   ├── category.py       品类偏好
│   │   ├── region.py         地域分布
│   │   ├── audience.py       性别 / 年龄 / 转化
│   │   └── profile.py        用户画像宽表
│   ├── viz/
│   │   ├── style.py          中文字体、配色、保存
│   │   ├── charts.py         10 张单图
│   │   └── dashboard.py      九面板看板
│   ├── report/builder.py     文字报告
│   └── web/
│       ├── api.py            接口定义
│       ├── state.py          进程内缓存与线程锁
│       └── convert.py        pandas/numpy → JSON 原生类型
├── web/
│   ├── index.html
│   └── static/
│       ├── app.js            图表渲染与交互
│       ├── style.css
│       └── echarts.min.js
├── output/
│   ├── report.txt            文字报告
│   ├── user_profile_v3.csv   用户画像表
│   ├── time_slot_daily.csv   每天 × 时段明细
│   └── charts/、dashboard.png（运行后生成，不入库）
├── V3架构图.png / V3流程图.png
├── 函数地图.md
└── 导入说明.md
```

---

## 模块职责

| 模块 | 主要函数 | 作用 |
|---|---|---|
| `ecommerce.config` | 常量 | 路径、生成参数、清洗阈值、分析口径、配色集中管理 |
| `ecommerce.data.generator` | `generate_records()` / `save_log()` | 生成 10,000 条日志（含 6 类异常） |
| `ecommerce.data.cleaner` | `validate_row()` / `clean_rows()` / `save_clean_csv()` | 8 项规则逐行校验，分有效/错误/跳过 |
| `ecommerce.data.loader` | `load_clean_data()` / `load_product_info()` | 读 CSV，补 `date` / `month` / `hour` 列 |
| `ecommerce.analysis.overview` | `overview()` | 记录数、用户数、天数、商品匹配率 |
| `ecommerce.analysis.activity` | `daily_active_users()` 等 | 日活跃用户数、行为构成、活跃度分档 |
| `ecommerce.analysis.timeslot` | `time_slot_online()` / `time_slot_daily()` | 三个八小时时段的在线人数 |
| `ecommerce.analysis.rfm` | `rfm_table()` / `level_distribution()` | RFM 指标、分数与层级 |
| `ecommerce.analysis.frequency` | `purchase_frequency()` | 购买次数分档与人均消费 |
| `ecommerce.analysis.category` | `category_preference()` 等 | 品类金额、人数、偏好 |
| `ecommerce.analysis.region` | `region_distribution()` | 地区记录数、金额、客单价 |
| `ecommerce.analysis.audience` | `gender_compare()` / `age_compare()` / `conversion_by_user()` | 性别、年龄、转化 |
| `ecommerce.analysis.profile` | `build_user_profile()` / `save_profile()` | 200 × 16 用户画像表 |
| `ecommerce.viz.charts` | `plot_*()` 共 10 个 | 单图输出 |
| `ecommerce.viz.dashboard` | `build_dashboard()` | 一张九面板综合看板 |
| `ecommerce.report.builder` | `build_report()` | 生成 `report.txt` |
| `ecommerce.pipeline` | `run()` | 串联数据、分析、可视化、报告 |
| `ecommerce.web.api` | `create_app()` | FastAPI 应用与接口 |
| `ecommerce.web.state` | `load()` | 缓存 ctx、线程锁、强制重算 |

---

## 数据与分析口径

项目自带数据由 `seed=42` 生成，主要统计：

| 指标 | 值 |
|---|---|
| 原始日志 | 10,000 条 |
| 有效记录 | 9,187 条 |
| 清洗剔除 | 813 条 |
| 用户数 | 200 人 |
| 商品数 | 100 个 |
| 覆盖天数 | 184 天（2025-07-01 ~ 2025-12-31） |
| 购买记录 | 1,109 条 |
| 日均 DAU | 44.4 人 |
| RFM 五档人数 | 31 / 49 / 30 / 51 / 39 |

口径要点：

- **人数用去重计数**：`nunique()`；次数才用 `size` / `count`。
- **时段划分**：三个等长 8 小时时段，先按天去重再求日均。
- **RFM 截止日**：固定 `2025-12-31`，保证结果可复现；分位数打分前先 `rank(method="first")`。
- **地域口径**：地区取自每条行为日志，按记录级统计。
- **客单价** = 地区消费金额 ÷ 购买笔数；地域图上的红线是「各地区消费金额的平均值」，不是客单价。
- **清洗只做字段级校验**，不做记录级去重；同一用户对同一商品的多次浏览属于合法行为。

---

## 设计原则

**1. 配置集中**：路径、参数、口径、配色都在 `config.py`，改一处即可全局生效。

**2. 分析层是纯函数**：输入 DataFrame，输出 Series / DataFrame，不打印、不写文件，便于单独调用和测试。

**3. 一次计算，多处复用**：分析结果打包进 `ctx`（24 个键），看板、报告、Web 接口共用同一份结果，数字不会互相打架。

**4. 视觉统一**：字体、配色、DPI 在 `viz/style.py`，matplotlib 静态图与 ECharts 网页图共用同一套色值。

**5. 类型安全转换**：pandas / numpy 的类型不能直接 JSON 序列化，统一由 `ecommerce/web/convert.py` 的 `native()` 处理。

**6. 独立可移植**：数据、代码、输出都在项目内，复制目录即可运行；缺少 `clean_data.csv` 时会自动生成。

---

## 依赖与中文字体

- Python 3.10+
- pandas / numpy / matplotlib（命令行版）
- fastapi / uvicorn（网页版）

中文字体：程序会自动在「微软雅黑 / 黑体 / 宋体 / 等线 / Arial Unicode MS」中查找。找不到时图中中文可能显示为方框，但程序不会崩溃；`run.py` 启动时会打印实际使用的字体。

---

## 说明与限制

- 数据为程序生成的模拟数据，结论用于演示分析方法，不代表真实市场情况。
- `output/charts/` 与 `output/dashboard.png` 每次运行都会重新生成，按 `.gitignore` 不纳入版本控制。
- 命令行版与网页版共用 `ecommerce.pipeline.run()`，数字一致。
- 网页版适合演示；如果要正式部署，需要补充鉴权、并发与静态资源缓存等能力。

更多实现细节可查看 `函数地图.md`（各函数入参、返回与调用关系）和 `导入说明.md`（环境与导入步骤）。
