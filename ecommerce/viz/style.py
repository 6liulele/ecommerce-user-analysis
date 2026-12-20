# -*- coding: utf-8 -*-
"""
统一视觉：字体、配色、尺寸。

为什么要单独一个模块：
    8 张单图 + 1 张看板，如果每处自己写颜色和字号，
    改一个颜色要翻 9 个文件。集中在这里，改一处全局生效。
"""

from __future__ import annotations

import matplotlib

# 必须在 import pyplot 之前指定后端。
# Agg 表示"只把图画成文件，不弹窗口"，这样脚本能一口气跑完不卡住等人关窗口。
matplotlib.use("Agg")

import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib import font_manager                   # noqa: E402

from ..config import DPI, FONT_CANDIDATES              # noqa: E402


def setup_font() -> str:
    """按优先级找一个能用的中文字体，返回字体名；找不到返回空字符串。

    找不到中文字体时，图上的中文会变成小方框（豆腐块），
    所以调用方最好把返回值打印出来确认一下。
    """
    for name in FONT_CANDIDATES:
        if any(f.name == name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["axes.unicode_minus"] = False   # 负号正常显示
            return name

    plt.rcParams["axes.unicode_minus"] = False
    return ""


def save_fig(fig, out_dir, name: str, dpi: int = DPI):
    """统一的保存动作：调边距 → 存盘 → 关掉画布。

    关画布很重要：图多了不关会一直占内存，几十张之后可能撑爆。
    """
    from pathlib import Path

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    path = out_dir / name
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
    return path
