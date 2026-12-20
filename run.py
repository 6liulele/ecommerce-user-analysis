# -*- coding: utf-8 -*-
"""一键运行入口。

python run.py                复用已有数据，输出全部图表和报告
python run.py --regenerate   重新造数据 + 清洗
其他参数见 python run.py --help"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ecommerce.pipeline import run          # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="run.py",
        description="电商用户行为分析与画像系统 V3.0 —— 一键运行",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    p.add_argument("--regenerate", action="store_true",
                   help="重新生成数据并清洗（默认复用 V1.0 的 clean_data.csv）")
    p.add_argument("--seed", type=int, default=42,
                   help="重新生成数据时的随机种子（默认 42，保证可复现）")
    p.add_argument("--out", default=None, help="输出目录（默认 python_project_3/output）")
    p.add_argument("--no-charts", action="store_true", help="不输出 8 张单图")
    p.add_argument("--no-dashboard", action="store_true", help="不输出数据看板")
    p.add_argument("--quiet", action="store_true", help="只输出错误，不打印进度")
    return p


def main() -> int:
    args = build_parser().parse_args()

    try:
        result = run(
            regenerate=args.regenerate,
            seed=args.seed,
            out_dir=args.out,
            make_charts=not args.no_charts,
            make_dashboard=not args.no_dashboard,
            verbose=not args.quiet,
        )
    except FileNotFoundError as e:
        print(f"[错误] 找不到输入文件：{e}", file=sys.stderr)
        print("       如果是第一次运行，请加 --regenerate 让程序自己造数据。",
              file=sys.stderr)
        return 1
    except Exception as e:                                  # noqa: BLE001
        print(f"[错误] 运行失败：{type(e).__name__}: {e}", file=sys.stderr)
        return 1

    if not args.quiet:
        print()
        print("=" * 60)
        print("输出文件：")
        for path in result["charts"]:
            print(f"  图表  {path}")
        if result["dashboard"]:
            print(f"  看板  {result['dashboard']}")
        print(f"  报告  {result['report']}")
        print(f"  画像  {result['profile']}")
        print(f"  明细  {result['slot_csv']}")
        print("=" * 60)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
