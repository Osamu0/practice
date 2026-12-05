"""ツールのテスト。リポジトリの一番上で: python3 -m pytest RPG/new_trpg/tools/tests -q"""
import random
import shutil
import sys
from pathlib import Path

import pytest
import yaml

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))

import check  # noqa: E402
import dice  # noqa: E402
import save  # noqa: E402


# --- dice -------------------------------------------------------------------

def test_roll_is_reproducible_with_seed():
    a = dice.roll("3d6+2", random.Random(1))
    b = dice.roll("3d6+2", random.Random(1))
    assert a == b
    assert a["total"] == sum(a["parts"][0]["results"]) + 2


@pytest.mark.parametrize("expr", ["2d6", "d20", "1d100-5", "2d6+1d4-2", "d66"])
def test_roll_ranges(expr):
    rng = random.Random(0)
    for _ in range(300):
        r = dice.roll(expr, rng)
        for part in r["parts"]:
            if "results" in part:
                faces = 6 if part["term"] == "d66" else int(part["term"].split("d")[1])
                assert all(1 <= x <= faces for x in part["results"])


def test_d66_value():
    r = dice.roll("d66", random.Random(3))
    tens, ones = r["parts"][0]["results"]
    assert r["total"] == tens * 10 + ones


@pytest.mark.parametrize("bad", ["", "2x6", "2d6 3", "0d6", "1d1", "2d6+", "abc"])
def test_roll_rejects_bad_expr(bad):
    with pytest.raises(dice.DiceError):
        dice.roll(bad, random.Random(0))


def test_dice_log(tmp_path):
    log = tmp_path / "x.dice.jsonl"
    assert dice.main(["1d6", "--seed", "5", "--log", str(log), "--note", "テスト"]) == 0
    assert dice.main(["1d6", "--seed", "5", "--log", str(log)]) == 0
    assert len(log.read_text(encoding="utf-8").splitlines()) == 2


# --- save -------------------------------------------------------------------

def test_template_is_valid():
    assert save.validate(yaml.safe_load(save.TEMPLATE.read_text(encoding="utf-8"))) == []


def test_minor_is_rejected():
    data = yaml.safe_load(save.TEMPLATE.read_text(encoding="utf-8"))
    data["characters"].append({"id": "x", "name": "x", "age": 17})
    assert any("characters/0/age" in e for e in save.validate(data))


def test_new_commit_history(tmp_path):
    assert save.cmd_new("main", tmp_path) == 0
    assert save.cmd_new("main", tmp_path) == 1  # 上書きしない
    assert save.cmd_commit("main", tmp_path) == 0
    assert save.cmd_commit("main", tmp_path) == 0
    data = yaml.safe_load((tmp_path / "main.yaml").read_text(encoding="utf-8"))
    assert data["rev"] == 2
    assert len(list((tmp_path / "_history" / "main").glob("*.yaml"))) == 2


def test_commit_refuses_invalid(tmp_path):
    save.cmd_new("main", tmp_path)
    p = tmp_path / "main.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    data["pc"]["age"] = 16
    p.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert save.cmd_commit("main", tmp_path) == 1
    assert yaml.safe_load(p.read_text(encoding="utf-8"))["rev"] == 0


# --- check ------------------------------------------------------------------

def test_project_passes():
    assert check.check() == []


def test_check_finds_problems(tmp_path):
    (tmp_path / "キャラ").mkdir()
    (tmp_path / "キャラ" / "a.md").write_text("---\nid: a\n名前: A\n年齢: 17\n---\n本文\n", encoding="utf-8")
    (tmp_path / "キャラ" / "b.md").write_text("---\nid: a\n名前: B\n---\n", encoding="utf-8")
    (tmp_path / "x.md").write_text("[ない](なし.md) [外](https://example.com)\n", encoding="utf-8")
    (tmp_path / "y.yaml").write_text("a: [\n", encoding="utf-8")
    kinds = sorted(x["kind"] for x in check.check(tmp_path))
    assert kinds == ["adult", "character", "character", "link", "parse"]


# --- map --------------------------------------------------------------------

import map as citymap  # noqa: E402


def test_city_is_valid_and_map_up_to_date():
    city = citymap.load()
    assert citymap.validate(city) == []
    assert citymap.SVG.read_text(encoding="utf-8") == citymap.render(city)


def test_city_validation_finds_problems():
    city = citymap.load()
    city["地区"][1]["id"] = city["地区"][0]["id"]
    city["路線"][0]["駅"].append("nowhere")
    errors = citymap.validate(city)
    assert any("重複" in e for e in errors)
    assert any("nowhere" in e for e in errors)
    assert any("所要分" in e for e in errors)
