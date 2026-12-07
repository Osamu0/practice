#!/usr/bin/env python3
"""new_trpg のセーブ管理。セーブは saves/<名前>.yaml、世代は saves/_history/<名前>/。

使い方（リポジトリの一番上で実行）:
  python3 RPG/new_trpg/tools/save.py new main --stage shinto  # 舞台 shinto で saves/main.yaml を作る
  python3 RPG/new_trpg/tools/save.py check main    # スキーマで検査するだけ
  python3 RPG/new_trpg/tools/save.py commit main   # 検査 → rev を1上げる → 世代を残す
  python3 RPG/new_trpg/tools/save.py migrate main  # 古い format のセーブを今の形に直す

new は セーブ雛形.yaml に、舞台の 舞台/<id>/セーブ初期値.yaml（あれば）を重ねて作る。

GM はセーブ YAML を直接書き換えてから commit する。検査に落ちたら rev は上がらず、
世代も残らない（直してからもう一度 commit する）。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SAVES = ROOT / "saves"
TEMPLATE = ROOT / "セーブ雛形.yaml"
STAGES = ROOT / "舞台"
FORMAT = "new_trpg_save_v2"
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


def merge(base: dict, over: dict) -> dict:
    """over を base に重ねる（辞書は中まで、それ以外は over で置き換える）。"""
    out = dict(base)
    for k, v in over.items():
        out[k] = merge(out[k], v) if isinstance(out.get(k), dict) and isinstance(v, dict) else v
    return out


def stage_ids(stages: Path = STAGES) -> list[str]:
    if not stages.is_dir():
        return []
    return [d.name for d in sorted(stages.iterdir()) if d.is_dir() and not d.name.startswith((".", "_"))]


def cmd_new(name: str, saves: Path = SAVES, stage: str | None = None, stages: Path = STAGES) -> int:
    path = save_path(name, saves)
    if path.exists():
        print(f"もうあります: {path}（上書きしません）", file=sys.stderr)
        return 1
    if stage not in stage_ids(stages):
        print(f"舞台を --stage で選んでください（ある舞台: {', '.join(stage_ids(stages)) or 'なし'}）", file=sys.stderr)
        return 1
    data = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8"))
    init = stages / stage / "セーブ初期値.yaml"
    if init.is_file():
        data = merge(data, yaml.safe_load(init.read_text(encoding="utf-8")) or {})
    data["stage"] = stage
    errors = validate(data)
    if errors:
        for e in errors:
            print(f"NG {e}", file=sys.stderr)
        print("雛形と舞台のセーブ初期値を重ねたものが検査に落ちました", file=sys.stderr)
        return 1
    saves.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"作りました: {path}（舞台: {stage}）")
    return 0


def migrate(data: dict) -> dict:
    """古い format を今の形に直す。v1 は舞台が新都だけだったので stage: shinto を入れる。"""
    if data.get("format") == "new_trpg_save_v1":
        out = {}
        for k, v in data.items():
            out[k] = "new_trpg_save_v2" if k == "format" else v
            if k == "updated_at":
                out["stage"] = "shinto"  # stage を updated_at のすぐ後ろに置く
        out.setdefault("stage", "shinto")
        data = out
    return data


def cmd_migrate(name: str, saves: Path = SAVES) -> int:
    path = save_path(name, saves)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if data.get("format") == FORMAT:
        print(f"OK {path} はもう {FORMAT} です")
        return 0
    new = migrate(data)
    errors = validate(new)
    if errors:
        for e in errors:
            print(f"NG {e}", file=sys.stderr)
        return 1
    path.write_text(yaml.safe_dump(new, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"OK {path} を {FORMAT} に直しました（commit で世代を残してください）")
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
    ap.add_argument("command", choices=["new", "check", "commit", "migrate"])
    ap.add_argument("name", help="セーブ名（例: main）")
    ap.add_argument("--stage", help="new のとき：舞台の id（舞台/<id>/）")
    args = ap.parse_args(argv)
    if args.command == "new":
        return cmd_new(args.name, stage=args.stage)
    return {"check": cmd_check, "commit": cmd_commit, "migrate": cmd_migrate}[args.command](args.name)


if __name__ == "__main__":
    sys.exit(main())
