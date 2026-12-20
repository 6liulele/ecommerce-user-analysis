# -*- coding: utf-8 -*-
"""Web 层的"算一次"缓存：整个进程只跑一次 run()，所有接口共享同一份 ctx。

加锁是因为刷新按钮可能被连点，两个请求会同时往 output/ 写文件。"""

from __future__ import annotations

import threading
import time
from datetime import datetime

from ..pipeline import run

_LOCK = threading.Lock()

_CTX = None
_META = {"elapsed": 0.0, "refreshed_at": "", "runs": 0}


def load(force: bool = False):
    """取缓存；force=True 时重新跑一遍流水线。

    返回 (ctx, meta)。meta 里是这次计算花了多久、什么时候算的、算过几次，
    页面上会显示出来，方便演示时说明"数据是现算的"。
    """
    global _CTX, _META
    with _LOCK:
        if _CTX is None or force:
            t0 = time.time()
            # 不出图、不打日志：Web 只需要数据，图早在 output/ 里了
            result = run(make_charts=False, make_dashboard=False, verbose=False)
            _CTX = result["ctx"]
            _META = {
                "elapsed": round(time.time() - t0, 2),
                "refreshed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "runs": int(_META.get("runs", 0)) + 1,
            }
        return _CTX, dict(_META)
