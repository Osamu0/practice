#!/usr/bin/env python3
"""new_trpg のダイス。GM（Claude）は出目を自分で作らず、必ずこのツールで振る。

使い方（リポジトリの一番上で実行）:
  python3 RPG/new_trpg/tools/dice.py 2d6+1
  python3 RPG/new_trpg/tools/dice.py 1d100 --log RPG/new_trpg/saves/main.dice.jsonl --note "誘惑への抵抗"
  python3 RPG/new_trpg/tools/dice.py d66            # 十の位と一の位を d6 で振る表引き用
  python3 RPG/new_trpg/tools/dice.py 3d6 --seed 42   # テスト用。同じ seed なら同じ出目

式: 項を + / - でつなぐ。項は NdM（N省略で1）、d66、整数。例: 2d6+1d4-2
結果は JSON で出す。--log を付けると同じ JSON を1行ずつ追記し、振った記録が残る。
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

TERM = re.compile(r"([+-]?)\s*(d66|\d*d\d+|\d+)", re.IGNORECASE)
MAX_DICE = 100
MAX_FACES = 1000


class DiceError(ValueError):
    pass


def parse(expr: str) -> list[tuple[int, str]]:
    """式を (符号, 項) の列にする。読めない文字があればエラー。"""
    if re.search(r"\w\s+\w", expr):
        raise DiceError(f"項の間に + か - が必要です: {expr!r}")
    s = expr.replace(" ", "")
    if not s:
        raise DiceError("式が空です")
    terms, pos = [], 0
    for m in TERM.finditer(s):
        if m.start() != pos:
            raise DiceError(f"読めない部分があります: {s[pos:m.start()]!r}")
        sign = -1 if m.group(1) == "-" else 1
        if pos > 0 and not m.group(1):
            raise DiceError(f"項の間に + か - が必要です: {s!r}")
        terms.append((sign, m.group(2).lower()))
        pos = m.end()
    if pos != len(s):
        raise DiceError(f"読めない部分があります: {s[pos:]!r}")
    return terms


def roll(expr: str, rng: random.Random) -> dict:
    parts, total = [], 0
    for sign, term in parse(expr):
        if term == "d66":
            tens, ones = rng.randint(1, 6), rng.randint(1, 6)
            value = tens * 10 + ones
            parts.append({"term": "d66", "sign": sign, "results": [tens, ones], "value": value})
        elif "d" in term:
            n_str, m_str = term.split("d")
            n, m = int(n_str or 1), int(m_str)
            if not (1 <= n <= MAX_DICE) or not (2 <= m <= MAX_FACES):
                raise DiceError(f"ダイスの数は1〜{MAX_DICE}、面は2〜{MAX_FACES}: {term}")
            results = [rng.randint(1, m) for _ in range(n)]
            value = sum(results)
            parts.append({"term": f"{n}d{m}", "sign": sign, "results": results, "value": value})
        else:
            value = int(term)
            parts.append({"term": term, "sign": sign, "value": value})
        total += sign * value
    return {"expr": expr, "parts": parts, "total": total}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("expr", help="ダイスの式（例: 2d6+1, 1d100, d66）")
    ap.add_argument("--seed", type=int, help="再現用の seed（テストのときだけ使う）")
    ap.add_argument("--log", type=Path, help="結果を1行ずつ追記するファイル（.jsonl）")
    ap.add_argument("--note", default="", help="何の判定か（記録に残す）")
    args = ap.parse_args(argv)

    rng = random.Random(args.seed) if args.seed is not None else random.SystemRandom()
    try:
        result = roll(args.expr, rng)
    except DiceError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 2
    result["note"] = args.note
    result["at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if args.seed is not None:
        result["seed"] = args.seed
    line = json.dumps(result, ensure_ascii=False)
    if args.log:
        args.log.parent.mkdir(parents=True, exist_ok=True)
        with args.log.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
