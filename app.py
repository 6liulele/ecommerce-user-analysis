# -*- coding: utf-8 -*-
"""Web 服务入口（和命令行入口 run.py 互不影响）。

启动：python app.py            → http://127.0.0.1:8000
部署：uvicorn app:app --host 0.0.0.0 --port 8000"""

from __future__ import annotations

import sys
from pathlib import Path

# 和 run.py 一样：把项目根目录放进 sys.path 最前面，
# 这样不管在哪个目录敲命令，都能 import 到 ecommerce 这个包。
PROJECT_DIR = Path(__file__).resolve().parent   #resolve():将路径解析为绝对路径
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from ecommerce.web import create_app  # noqa: E402

app = create_app()


if __name__ == "__main__":
    import uvicorn

    print("=" * 56)
    print("  电商用户行为分析与画像平台")
    print("  浏览器打开：http://127.0.0.1:8000")
    print("  接口文档：  http://127.0.0.1:8000/docs")
    print("=" * 56)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
