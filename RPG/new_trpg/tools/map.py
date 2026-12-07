#!/usr/bin/env python3
"""舞台の 世界/都市.yaml から地図（世界/地図.svg）を作る。都市のデータを直したら毎回実行する。

都市.yaml を持たない舞台（地図のない舞台）は飛ばす。

使い方（リポジトリの一番上で実行）:
  python3 RPG/new_trpg/tools/map.py                 # すべての舞台の地図を書き出す
  python3 RPG/new_trpg/tools/map.py shinto          # 舞台 shinto だけ
  python3 RPG/new_trpg/tools/map.py --check         # データの検査と、地図が最新かの確認だけ
"""
from __future__ import annotations

import argparse
import sys
from html import escape
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
STAGES = ROOT / "舞台"


def city_path(stage_dir: Path) -> Path:
    return stage_dir / "世界" / "都市.yaml"


def svg_path(stage_dir: Path) -> Path:
    return stage_dir / "世界" / "地図.svg"


def stages_with_city(stages: Path = STAGES) -> list[Path]:
    """都市.yaml を持つ舞台のフォルダ（_ で始まる雛形は除く）。"""
    if not stages.is_dir():
        return []
    return [d for d in sorted(stages.iterdir())
            if d.is_dir() and not d.name.startswith((".", "_")) and city_path(d).is_file()]

W, H = 1000, 720
BOX_W, BOX_H = 196, 164


def load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validate(city: dict) -> list[str]:
    errors: list[str] = []
    districts = city.get("地区") or []
    ids: set[str] = set()
    for d in districts:
        for key in ("id", "名前", "種類", "x", "y", "空気", "場所"):
            if key not in d:
                errors.append(f"地区 {d.get('id', '?')}: {key} がありません")
        if d.get("id") in ids:
            errors.append(f"id {d['id']!r} が重複しています")
        ids.add(d.get("id"))
        if not (0 <= d.get("x", -1) <= W and 0 <= d.get("y", -1) <= H):
            errors.append(f"地区 {d.get('id')}: x, y が地図の外です")
        for s in d.get("場所") or []:
            for key in ("id", "名前", "種類"):
                if key not in s:
                    errors.append(f"場所 {s.get('id', '?')}（{d.get('id')}）: {key} がありません")
            if s.get("id") in ids:
                errors.append(f"id {s['id']!r} が重複しています")
            ids.add(s.get("id"))
    district_ids = {d.get("id") for d in districts}
    for line in city.get("路線") or []:
        stations = line.get("駅") or []
        for st in stations:
            if st not in district_ids:
                errors.append(f"路線 {line.get('id')}: 駅 {st!r} という地区がありません")
        legs = len(stations) if line.get("輪") else len(stations) - 1
        if len(line.get("所要分") or []) != legs:
            errors.append(f"路線 {line.get('id')}: 所要分の数は {legs} 個にしてください")
    return errors


def render(city: dict) -> str:
    districts = {d["id"]: d for d in city["地区"]}
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="\'Hiragino Sans\',\'Noto Sans JP\',\'Yu Gothic\',sans-serif">',
        f'<title>{escape(city["都市"]["名前"])} 地図</title>',
        '<rect width="100%" height="100%" fill="#ece8df"/>',
        # 湾と川（飾り。データには持たない）
        '<path d="M 520 720 C 600 650 690 640 740 600 C 800 550 880 470 1000 430 L 1000 720 Z" fill="#a9c7d9"/>',
        '<path d="M 690 0 C 700 120 680 220 690 330 C 700 440 720 520 700 640" fill="none" '
        'stroke="#a9c7d9" stroke-width="16" stroke-linecap="round"/>',
        f'<text x="{W - 40}" y="{H - 40}" text-anchor="end" font-size="16" fill="#5b7f95" '
        'font-style="italic">新都湾</text>',
    ]
    # 路線（地区の箱の下に引く）。同じ区間を通る路線は並べてずらす
    legs = []
    for line in city.get("路線") or []:
        stations = list(line["駅"]) + ([line["駅"][0]] if line.get("輪") else [])
        for a, b, minutes in zip(stations, stations[1:], line["所要分"]):
            legs.append((line, a, b, minutes))
    shared: dict[frozenset, list] = {}
    for leg in legs:
        shared.setdefault(frozenset(leg[1:3]), []).append(leg)
    labels = []
    for line, a, b, minutes in legs:
        group = shared[frozenset((a, b))]
        i, n = group.index((line, a, b, minutes)), len(group)
        (x1, y1), (x2, y2) = (districts[a]["x"], districts[a]["y"]), (districts[b]["x"], districts[b]["y"])
        dx, dy = x2 - x1, y2 - y1
        length = (dx * dx + dy * dy) ** 0.5 or 1
        # 向きをそろえてからずらす（a→b と b→a で同じ側にならないように）
        sign = 1 if (a, b) == tuple(sorted((a, b))) else -1
        off = (i - (n - 1) / 2) * 9 * sign
        ox, oy = -dy / length * off, dx / length * off
        out.append(f'<line x1="{x1 + ox:.1f}" y1="{y1 + oy:.1f}" x2="{x2 + ox:.1f}" y2="{y2 + oy:.1f}" '
                   f'stroke="{line["色"]}" stroke-width="7" stroke-linecap="round"/>')
        # ラベルは二つの箱のあいだの見えている部分に置く
        def exit_t(ddx: float, ddy: float) -> float:
            tx = (BOX_W / 2) / abs(ddx) if ddx else float("inf")
            ty = (BOX_H / 2) / abs(ddy) if ddy else float("inf")
            return min(tx, ty)
        t0, t1 = exit_t(dx, dy), 1 - exit_t(dx, dy)
        t = t0 + (t1 - t0) * (i + 1) / (n + 1)
        labels.append((x1 + dx * t + ox * 2.4, y1 + dy * t + oy * 2.4, line["色"], minutes))
    for mx, my, color, minutes in labels:
        out.append(f'<rect x="{mx - 19:.1f}" y="{my - 11:.1f}" width="38" height="22" rx="11" '
                   f'fill="#fff" stroke="{color}" stroke-width="2"/>')
        out.append(f'<text x="{mx:.1f}" y="{my + 5:.1f}" text-anchor="middle" font-size="12" '
                   f'fill="#333">{minutes}分</text>')
    # 地区
    for d in city["地区"]:
        x0, y0 = d["x"] - BOX_W / 2, d["y"] - BOX_H / 2
        out.append(f'<g id="{escape(d["id"])}">')
        out.append(f'<rect x="{x0}" y="{y0}" width="{BOX_W}" height="{BOX_H}" rx="14" '
                   'fill="#fffdf8" stroke="#4a4540" stroke-width="2"/>')
        out.append(f'<text x="{d["x"]}" y="{y0 + 28}" text-anchor="middle" font-size="21" '
                   f'font-weight="bold" fill="#2a2622">{escape(d["名前"])}</text>')
        out.append(f'<text x="{d["x"]}" y="{y0 + 47}" text-anchor="middle" font-size="12" '
                   f'fill="#7a6f64">{escape(d["種類"])}</text>')
        for i, s in enumerate(d["場所"][:5]):
            if s.get("拠点"):
                out.append(f'<text x="{x0 + 14}" y="{y0 + 70 + i * 18}" font-size="12.5" '
                           f'font-weight="bold" fill="#c0392b">★{escape(s["名前"])}</text>')
            else:
                out.append(f'<text x="{x0 + 14}" y="{y0 + 70 + i * 18}" font-size="12.5" '
                           f'fill="#3b3631">・{escape(s["名前"])}</text>')
        out.append('</g>')
    # 凡例と題
    out.append(f'<text x="30" y="46" font-size="28" font-weight="bold" fill="#2a2622">'
               f'{escape(city["都市"]["名前"])}</text>')
    out.append(f'<text x="30" y="70" font-size="13" fill="#6a6058">{escape(city["都市"]["ひとこと"])}</text>')
    ly = H - 30 - 22 * len(city.get("路線") or [])
    for i, line in enumerate(city.get("路線") or []):
        y = ly + i * 22
        out.append(f'<line x1="30" y1="{y}" x2="62" y2="{y}" stroke="{line["色"]}" stroke-width="7" '
                   'stroke-linecap="round"/>')
        out.append(f'<text x="72" y="{y + 5}" font-size="13" fill="#333">{escape(line["名前"])}</text>')
    out.append(f'<text x="30" y="{ly - 26}" font-size="13" font-weight="bold" fill="#c0392b">★ PC の拠点</text>')
    out.append(f'<text x="{W - 40}" y="50" text-anchor="middle" font-size="16" font-weight="bold" '
               'fill="#4a4540">N</text>')
    out.append(f'<path d="M {W - 40} 56 L {W - 47} 78 L {W - 40} 72 L {W - 33} 78 Z" fill="#4a4540"/>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stages", nargs="*", help="舞台の id（省略するとすべて）")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    if args.stages:
        dirs = [STAGES / s for s in args.stages]
        for d in dirs:
            if not city_path(d).is_file():
                print(f"NG 舞台 {d.name} に 世界/都市.yaml がありません", file=sys.stderr)
                return 1
    else:
        dirs = stages_with_city()
    rc = 0
    for d in dirs:
        city = load(city_path(d))
        errors = validate(city)
        for e in errors:
            print(f"NG [{d.name}] {e}", file=sys.stderr)
        if errors:
            rc = 1
            continue
        svg = render(city)
        out = svg_path(d)
        if args.check:
            if not out.exists() or out.read_text(encoding="utf-8") != svg:
                print(f"NG [{d.name}] 地図が都市.yaml と合っていません。tools/map.py を実行してください", file=sys.stderr)
                rc = 1
            else:
                print(f"OK [{d.name}] 地図は最新です")
            continue
        out.write_text(svg, encoding="utf-8")
        print(f"書き出しました: {out}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
