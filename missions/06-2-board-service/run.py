#!/usr/bin/env python3
"""게시판 서비스 진입점.

실행: python3 run.py
환경변수: HOST(기본 127.0.0.1), PORT(기본 8000), BOARD_DB_PATH(기본 data/board.db)
"""

from __future__ import annotations

import os

from board_service.app.routes import create_server
from board_service.app.services import BoardService


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    service = BoardService()
    server = create_server(host, port, service)
    print(f"게시판 서비스 실행 중: http://{host}:{port} (DB: {service.db_path})")
    print("종료하려면 Ctrl+C를 누르세요.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
