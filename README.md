# 电商用户行为分析与画像系统 V3.0

把 V1.0 的造数据与清洗、V2.0 的四任务分析，重构为一个**模块化 Python 包**，
并新增**数据看板**与**一键运行**。

---

## 一、快速开始

```bash
cd python_project_3
python run.py
```

跑完打开 `output/` 就能看到全部结果。

**V3 是一个独立项目**：输入数据就在自己的 `data/` 里，不引用任何外部文件夹。
把整个 `python_project_3` 目录拷到任何地方都能直接运行。

想从零跑一遍（自己造数据 + 清洗）：

```bash
python run.py --regenerate --seed 42
```

---

## 二、命令行参数

| 参数 | 作用 |
|---|---|
| `--regenerate` | 重新生成数据并清洗（默认直接用项目自带的 `data/clean_data.csv`） |
| `--seed 42` | 重新生成数据时的随机种子，保证每次结果一样 |
| `--out DIR` | 换输出目录，默认 `output/` |
| `--no-charts` | 不输出 8 张单图 |
| `--no-dashboard` | 不输出看板 |
| `--quiet` | 不打印进度 |

---

## 三、目录结构

```
python_project_3/
├── run.py                    一键入口（命令行）
├── requirements.txt
├── README.md
├── data/                     项目自带数据（不依赖外部目录）
│   ├── clean_data.csv        清洗后的行为数据，默认输入
│   ├── product_info.csv      商品信息表
│   └── ecommerce_log.csv     原始日志（只有 --regenerate 时才生成）
├── ecommerce/                包
│   ├── config.py             路径 / 业务常量 / 配色，全部集中在这里
│   ├── pipeline.py           流水线编排：run()
│   ├── data/
│   │   ├── generator.py      造数据（可传 seed）
│   │   ├── cleaner.py        8 项校验 + 清洗
│   │   └── loader.py         读 CSV、转类型、加派生列
│   ├── analysis/
│   │   ├── overview.py       数据概览
│   │   ├── activity.py       任务一：DAU / 行为分布 / 活跃度
│   │   ├── timeslot.py       各时段在线人数
│   │   ├── rfm.py            任务二：RFM 打分与分层
│   │   ├── category.py       任务三：品类偏好
│   │   ├── audience.py       任务四：性别 / 年龄 / 转化
│   │   └── profile.py        画像宽表 + CSV 落盘
│   ├── viz/
│   │   ├── style.py          中文字体、配色、统一保存
│   │   ├── charts.py         8 张单图
│   │   └── dashboard.py      数据看板（GridSpec 拼图）
│   └── report/
│       └── builder.py        文字报告
└── output/                   所有产出
    ├── charts/               8 张单图
    ├── dashboard.png         看板
    ├── report.txt            文字报告
    ├── user_profile_v3.csv   用户画像表
    └── time_slot_daily.csv   每天 × 时段明细
```

---

## 四、模块职责一览

| 模块 | 对外函数 | 干什么 |
|---|---|---|
| `data.generator` | `generate_records()` / `save_log()` | 造 10000 条日志，含 8% 脏数据 |
| `data.cleaner` | `load_raw_csv()` / `clean_rows()` / `save_clean_csv()` | 逐行校验，分有效/错误/跳过 |
| `data.loader` | `load_clean_data()` / `load_product_info()` | 读 CSV 并补 `date` / `month` / `hour` |
| `analysis.activity` | `daily_active_users()` 等 5 个 | 任务一 |
| `analysis.timeslot` | `time_slot_online()` / `time_slot_daily()` | 各时段在线人数 |
| `analysis.rfm` | `rfm_table()` / `level_distribution()` | 任务二 |
| `analysis.category` | `category_preference()` 等 4 个 | 任务三 |
| `analysis.audience` | `user_base()` / `gender_compare()` 等 | 任务四 |
| `analysis.profile` | `build_user_profile()` / `save_profile()` | 画像宽表 |
| `viz.charts` | `plot_*()` 共 8 个 | 单张图 |
| `viz.dashboard` | `build_dashboard()` | 一张看板 |
| `report.builder` | `build_report()` | 文字报告 |
| `pipeline` | `run()` | 串起全部 |

---

## 五、设计原则

**1. 配置集中**
所有常量在 `config.py`。改时间段划分、改配色、改输出目录，都只改这一个文件。

**2. 分析层是纯函数**
每个分析函数"输入 DataFrame，输出 DataFrame"，不保存状态、不读文件。
好处：可以单独调用、单独测试；流水线里算一次就把结果往下传。

**3. 视觉统一**
字体、配色、DPI 都在 `viz/style.py`。
看板里的图和单图用的是同一套颜色，所以同一含义（比如"购买"）在哪儿都是绿色。

**4. 完全独立**
V3 不引用任何外部路径：数据在 `data/`，输出在 `output/`，代码在 `ecommerce/`。
把文件夹整体拷走就能跑，不依赖 V1.0 / V2.0 是否还在。

**5. 缺数据能自愈**
`data/clean_data.csv` 不存在时，程序会自动造一份再继续，不会报错退出。

---

## 六、和旧版本的关系

| | V1.0 | V2.0 | V3.0 |
|---|---|---|---|
| 形态 | 2 个脚本 | 1 个大脚本（1716 行） | 1 个包（15 个模块） |
| 运行 | 手动跑两个文件 | 手动跑一个文件 | `python run.py` |
| 图表 | 无 | 8 张单图 | 8 张单图 + 1 张看板 |
| 数据 | 自己造、自己洗 | 读 V1 的 CSV | 默认读 V1 的 CSV，也可自己造 |

**结果一致性**：V3 的 `user_profile_v3.csv` 与 V2 的 `user_profile_v2.csv` 逐字节相同（MD5 一致）。

---

## 七、依赖

Python 3.10+，需要 pandas / numpy / matplotlib。

```bash
pip install -r requirements.txt
```

中文字体：程序会自动在「微软雅黑 / 黑体 / 宋体」里找，
找不到时图上的中文会变成方框，但程序不会崩。
`run.py` 启动时会打印实际用的字体，可以据此确认。
