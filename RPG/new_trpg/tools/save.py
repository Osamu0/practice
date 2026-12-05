#!/usr/bin/env python3
"""new_trpg のセーブ管理。セーブは saves/<名前>.yaml、世代は saves/_history/<名前>/。

使い方（リポジトリの一番上で実行）:
  python3 RPG/new_trpg/tools/save.py new main      # 雛形から saves/main.yaml を作る
  python3 RPG/new_trpg/tools/save.py check main    # スキーマで検査するだけ
  python3 RPG/new_trpg/tools/save.py commit main   # 検査 → rev を1上げる → 世代を残す

GM はセーブ YAML を直接書き換えてから commit する。検査に落ちたら rev は上がらず、
世代も残らない（直してからもう一度 commit する）。
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SAVES = ROOT / "saves"
TEMPLATE = ROOT / "セーブ雛形.yaml"
SCHEMA = ROOT / "schemas" / "save.schema.json"


def load_schema() -> dict:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


def validate(data: object) -> list[str]:
    v = Draft202012Validator(load_schema())
    return [f"{'/'.join(map(str, e.absolute_path)) or '(全体)'}: {e.message}"
            for e in sorted(v.iter_errors(data), key=lambda e: list(map(str, e.absolute_path)))]


def save_path(name: str, saves: Path = SAVES) -> Path:
    if not name or "/" in name or name.startswith((".", "_")):
        raise SystemExit(f"セーブ名が不正です: {name!r}")
    return saves / f"{name}.yaml"


def cmd_new(name: str, saves: Path = SAVES) -> int:
    path = save_path(name, saves)
    if path.exists():
        print(f"もうあります: {path}（上書きしません）", file=sys.stderr)
        return 1
    saves.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE, path)
    print(f"作りました: {path}")
    return 0


def cmd_check(name: str, saves: Path = SAVES) -> int:
    path = save_path(name, saves)
    errors = validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    for e in errors:
        print(f"NG {e}", file=sys.stderr)
    if not errors:
        print(f"OK {path}")
    return 1 if errors else 0


def cmd_commit(name: str, saves: Path = SAVES) -> int:
    path = save_path(name, saves)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    errors = validate(data)
    if errors:
        for e in errors:
            print(f"NG {e}", file=sys.stderr)
        print("検査に落ちたので commit しませんでした", file=sys.stderr)
        return 1
    now = datetime.now(timezone.utc)
    data["rev"] = int(data.get("rev", 0)) + 1
    data["updated_at"] = now.isoformat(timespec="seconds")
    text = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
    path.write_text(text, encoding="utf-8")
    hist = saves / "_history" / name
    hist.mkdir(parents=True, exist_ok=True)
    snap = hist / f"{now.strftime('%Y%m%dT%H%M%SZ')}-rev{data['rev']}.yaml"
    snap.write_text(text, encoding="utf-8")
    print(f"OK rev{data['rev']} → {snap}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["new", "check", "commit"])
    ap.add_argument("name", help="セーブ名（例: main）")
    args = ap.parse_args(argv)
    return {"new": cmd_new, "check": cmd_check, "commit": cmd_commit}[args.command](args.name)


if __name__ == "__main__":
    sys.exit(main())
