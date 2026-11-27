"""Nạp lịch học giả lập vào DB.  python -m app.server.seed [--seed 0] [--if-empty]"""
import argparse

from sqlalchemy import inspect, text

from app.server.config import get_settings
from app.server.db.engine import ensure_extras, make_engine
from app.server.seed.generate import generate, load

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--if-empty", action="store_true", help="chỉ nạp khi DB chưa có dữ liệu")
args = ap.parse_args()

engine = make_engine(get_settings().database_url)
if args.if_empty and inspect(engine).has_table("rooms"):
    with engine.connect() as c:
        if c.execute(text("SELECT count(*) FROM rooms")).scalar():
            ensure_extras(engine)
            print("DB đã có dữ liệu, bỏ qua.")
            raise SystemExit(0)
data = generate(args.seed)
load(engine, data)
print(f"Đã nạp: {len(data.buildings)} tòa, {len(data.rooms)} phòng, {len(data.sessions)} buổi học "
      "(dữ liệu GIẢ LẬP).")
