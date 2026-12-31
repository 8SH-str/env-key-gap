import os

region = os.environ["APP_REGION"]
workers = os.getenv("WORKERS", "2")
mode = os.environ.get("MODE")
