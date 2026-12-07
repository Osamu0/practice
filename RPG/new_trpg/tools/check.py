#!/usr/bin/env python3
"""new_trpg のナレッジ一括検査。ファイルを足したり直したりしたら、毎回これを通す。

使い方（リポジトリの一番上で実行）:
  python3 RPG/new_trpg/tools/check.py          # 人が読む形
  python3 RPG/new_trpg/tools/check.py --json   # 機械が読む形

見ること:
  1. .yaml / .yml / .json がすべて読めるか
  2. saves/*.yaml がセーブのスキーマに合い、stage の舞台があるか
  3. 舞台/<id>/ に 舞台.md があるか（_ で始まる雛形は除く）。先頭の YAML の id がフォルダ名と同じか。
     ほかの舞台の地図を使う（世界: <舞台 id>）なら、その舞台に 世界/都市.yaml があるか
  4. 舞台/<id>/キャラ/*.md の先頭の YAML（--- で囲む）に id・名前・年齢があり、年齢が18以上か。
     id が舞台の中で重複していないか
  5. 舞台/<id>/世界/都市.yaml があれば、その検査と、地図が最新か
  6. .md の中の相対リンク [文字](パス) の行き先があるか
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from save import validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"_history", "__pycache__", ".pytest_cache"}
LINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def files(root: Path, *suffixes: str):
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in suffixes and not SKIP_DIRS & set(p.relative_to(root).parts):
            yield p


def check_characters(chars: Path, ng) -> None:
    seen: dict[str, Path] = {}
    if not chars.is_dir():
        return
    for p in sorted(chars.glob("*.md")):
        if p.name.startswith("_"):
            continue  # _雛形.md など
        m = FRONT.match(p.read_text(encoding="utf-8"))
        if not m:
            ng(p, "character", "先頭に --- で囲んだ YAML（id・名前・年齢）がありません")
            continue
        try:
            meta = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError as e:
            ng(p, "character", f"先頭の YAML が読めません: {str(e).splitlines()[0]}")
            continue
        for key in ("id", "名前", "年齢"):
            if key not in meta:
                ng(p, "character", f"{key} がありません")
        age = meta.get("年齢")
        if "年齢" in meta and not (isinstance(age, int) and not isinstance(age, bool) and age >= 18):
            ng(p, "adult", f"年齢は18以上の整数にしてください（今: {age!r}）")
        cid = meta.get("id")
        if cid is not None:
            if cid in seen:
                ng(p, "character", f"id {cid!r} が {seen[cid].name} と重複しています")
            seen[cid] = p


def check_city(stage: Path, ng) -> None:
    import map as citymap  # noqa: PLC0415
    city_path = citymap.city_path(stage)
    if not city_path.is_file():
        return  # 地図のない舞台
    try:
        city = citymap.load(city_path)
    except yaml.YAMLError:
        return  # 1 で報告済み
    errors = citymap.validate(city)
    for e in errors:
        ng(city_path, "city", e)
    svg = citymap.svg_path(stage)
    if not errors and (not svg.is_file() or svg.read_text(encoding="utf-8") != citymap.render(city)):
        ng(svg, "map", "地図が都市.yaml と合っていません。tools/map.py を実行してください")


def check_stage_entry(stage: Path, ng) -> None:
    entry = stage / "舞台.md"
    if not entry.is_file():
        ng(stage, "stage", "舞台.md がありません（舞台/_雛形/舞台.md を写して作る）")
        return
    m = FRONT.match(entry.read_text(encoding="utf-8"))
    try:
        meta = (yaml.safe_load(m.group(1)) or {}) if m else {}
    except yaml.YAMLError:
        meta = {}
    if meta.get("id") != stage.name:
        ng(entry, "stage", f"先頭の YAML の id をフォルダ名 {stage.name!r} にしてください（今: {meta.get('id')!r}）")
    world = meta.get("世界")
    if world is not None:
        import map as citymap  # noqa: PLC0415
        if not citymap.city_path(stage.parent / str(world)).is_file():
            ng(entry, "stage", f"世界: {world!r} の舞台に 世界/都市.yaml がありません")


def check(root: Path = ROOT) -> list[dict]:
    problems: list[dict] = []

    def ng(path: Path, kind: str, msg: str):
        problems.append({"file": str(path.relative_to(root)), "kind": kind, "message": msg})

    for p in files(root, ".yaml", ".yml", ".json"):
        try:
            text = p.read_text(encoding="utf-8")
            json.loads(text) if p.suffix == ".json" else yaml.safe_load(text)
        except Exception as e:  # noqa: BLE001
            ng(p, "parse", str(e).splitlines()[0])

    stage_root = root / "舞台"
    stages = [d for d in sorted(stage_root.iterdir()) if d.is_dir() and not d.name.startswith((".", "_"))] \
        if stage_root.is_dir() else []

    saves = root / "saves"
    if saves.is_dir():
        for p in sorted(saves.glob("*.yaml")):
            try:
                data = yaml.safe_load(p.read_text(encoding="utf-8"))
            except yaml.YAMLError:
                continue  # 1 で報告済み
            for e in validate(data):
                ng(p, "save", e)
            stage = data.get("stage") if isinstance(data, dict) else None
            if isinstance(stage, str) and stage not in {d.name for d in stages}:
                ng(p, "save", f"stage {stage!r} という舞台がありません（舞台/{stage}/）")

    for stage in stages:
        check_stage_entry(stage, ng)
        check_characters(stage / "キャラ", ng)
        check_city(stage, ng)

    for p in files(root, ".md"):
        for target in LINK.findall(p.read_text(encoding="utf-8")):
            if re.match(r"^[a-z]+:", target):
                continue  # http: などの外部リンク
            if not (p.parent / target).exists():
                ng(p, "link", f"リンク先がありません: {target}")

    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    problems = check()
    if args.json:
        print(json.dumps({"ok": not problems, "problems": problems}, ensure_ascii=False, indent=2))
    else:
        for x in problems:
            print(f"NG [{x['kind']}] {x['file']}: {x['message']}")
        print("OK すべて通りました" if not problems else f"{len(problems)} 件の問題があります")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
