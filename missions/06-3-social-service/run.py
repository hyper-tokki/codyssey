#!/usr/bin/env python3
"""실행 진입점: python3 run.py  (환경변수 SOCIAL_HOST/SOCIAL_PORT/SOCIAL_DB_PATH/SOCIAL_SECRET_KEY)"""
from social_service.app.server import main

if __name__ == "__main__":
    main()
