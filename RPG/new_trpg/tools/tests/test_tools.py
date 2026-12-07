"""ツールのテスト。リポジトリの一番上で: python3 -m pytest RPG/new_trpg/tools/tests -q"""
import shutil
import sys
from pathlib import Path

import pytest
import yaml

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))

import check  # noqa: E402
import save  # noqa: E402


# --- save -------------------------------------------------------------------

def make_stages(tmp_path, init: str | None = None) -> Path:
    stages = tmp_path / "舞台"
    (stages / "town").mkdir(parents=True)
    (stages / "_雛形").mkdir()
    if init is not None:
        (stages / "town" / "セーブ初期値.yaml").write_text(init, encoding="utf-8")
    return stages


def test_template_is_valid_once_stage_is_set():
    data = yaml.safe_load(save.TEMPLATE.read_text(encoding="utf-8"))
    data["stage"] = "shinto"
    assert save.validate(data) == []


def test_minor_is_rejected():
    data = yaml.safe_load(save.TEMPLATE.read_text(encoding="utf-8"))
    data["characters"].append({"id": "x", "name": "x", "age": 17})
    assert any("characters/0/age" in e for e in save.validate(data))


def test_new_needs_existing_stage(tmp_path):
    stages = make_stages(tmp_path)
    saves = tmp_path / "saves"
    assert save.cmd_new("main", saves, None, stages) == 1
    assert save.cmd_new("main", saves, "_雛形", stages) == 1  # 雛形は舞台ではない
    assert save.cmd_new("main", saves, "nowhere", stages) == 1
    assert save.cmd_new("main", saves, "town", stages) == 0
    assert yaml.safe_load((saves / "main.yaml").read_text(encoding="utf-8"))["stage"] == "town"


def test_new_applies_stage_initial_values(tmp_path):
    stages = make_stages(tmp_path, "campaign:\n  scene: 屋敷の門\npc:\n  name: 執事\n")
    saves = tmp_path / "saves"
    assert save.cmd_new("main", saves, "town", stages) == 0
    data = yaml.safe_load((saves / "main.yaml").read_text(encoding="utf-8"))
    assert data["campaign"]["scene"] == "屋敷の門"
    assert data["campaign"]["day"] == 1  # 雛形の値は残る
    assert data["pc"]["name"] == "執事"


def test_new_refuses_invalid_initial_values(tmp_path):
    stages = make_stages(tmp_path, "pc:\n  age: 16\n")
    assert save.cmd_new("main", tmp_path / "saves", "town", stages) == 1
    assert not (tmp_path / "saves" / "main.yaml").exists()


def test_new_commit_history(tmp_path):
    stages = make_stages(tmp_path)
    saves = tmp_path / "saves"
    assert save.cmd_new("main", saves, "town", stages) == 0
    assert save.cmd_new("main", saves, "town", stages) == 1  # 上書きしない
    assert save.cmd_commit("main", saves) == 0
    assert save.cmd_commit("main", saves) == 0
    data = yaml.safe_load((saves / "main.yaml").read_text(encoding="utf-8"))
    assert data["rev"] == 2
    assert len(list((saves / "_history" / "main").glob("*.yaml"))) == 2


def test_commit_refuses_invalid(tmp_path):
    stages = make_stages(tmp_path)
    saves = tmp_path / "saves"
    save.cmd_new("main", saves, "town", stages)
    p = saves / "main.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    data["pc"]["age"] = 16
    p.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert save.cmd_commit("main", saves) == 1
    assert yaml.safe_load(p.read_text(encoding="utf-8"))["rev"] == 0


def test_migrate_v1(tmp_path):
    v1 = yaml.safe_load(save.TEMPLATE.read_text(encoding="utf-8"))
    del v1["stage"]
    v1["format"] = "new_trpg_save_v1"
    (tmp_path / "old.yaml").write_text(yaml.safe_dump(v1, allow_unicode=True, sort_keys=False), encoding="utf-8")
    assert save.cmd_commit("old", tmp_path) == 1  # 古い形のままでは commit できない
    assert save.cmd_migrate("old", tmp_path) == 0
    data = yaml.safe_load((tmp_path / "old.yaml").read_text(encoding="utf-8"))
    assert data["format"] == "new_trpg_save_v2" and data["stage"] == "shinto"
    assert list(data)[:4] == ["format", "rev", "updated_at", "stage"]
    assert save.cmd_migrate("old", tmp_path) == 0  # 2回目は何もしない


# --- check ------------------------------------------------------------------

def test_project_passes():
    assert check.check() == []


def test_check_finds_problems(tmp_path):
    chars = tmp_path / "舞台" / "town" / "キャラ"
    chars.mkdir(parents=True)
    (tmp_path / "舞台" / "town" / "舞台.md").write_text("---\nid: town\n---\n# town\n", encoding="utf-8")
    (chars / "a.md").write_text("---\nid: a\n名前: A\n年齢: 17\n---\n本文\n", encoding="utf-8")
    (chars / "b.md").write_text("---\nid: a\n名前: B\n---\n", encoding="utf-8")
    (tmp_path / "x.md").write_text("[ない](なし.md) [外](https://example.com)\n", encoding="utf-8")
    (tmp_path / "y.yaml").write_text("a: [\n", encoding="utf-8")
    kinds = sorted(x["kind"] for x in check.check(tmp_path))
    assert kinds == ["adult", "character", "character", "link", "parse"]


def test_check_stage_and_save(tmp_path):
    (tmp_path / "舞台" / "empty").mkdir(parents=True)      # 舞台.md がない
    (tmp_path / "舞台" / "_雛形").mkdir()                   # 雛形は見ない
    (tmp_path / "saves").mkdir()
    data = yaml.safe_load(save.TEMPLATE.read_text(encoding="utf-8"))
    data["stage"] = "nowhere"
    (tmp_path / "saves" / "main.yaml").write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    problems = check.check(tmp_path)
    assert sorted(x["kind"] for x in problems) == ["save", "stage"]
    assert any("nowhere" in x["message"] for x in problems)


def test_same_character_id_in_two_stages_is_ok(tmp_path):
    for s in ("one", "two"):
        d = tmp_path / "舞台" / s
        (d / "キャラ").mkdir(parents=True)
        (d / "舞台.md").write_text(f"---\nid: {s}\n---\n# x\n", encoding="utf-8")
        (d / "キャラ" / "a.md").write_text("---\nid: a\n名前: A\n年齢: 20\n---\n", encoding="utf-8")
    assert check.check(tmp_path) == []


def test_check_stage_entry(tmp_path):
    stages = tmp_path / "舞台"
    (stages / "city" / "世界").mkdir(parents=True)
    (stages / "city" / "舞台.md").write_text("---\nid: city\n---\n", encoding="utf-8")
    (stages / "city" / "世界" / "都市.yaml").write_text("都市: {名前: x, ひとこと: y}\n地区: []\n", encoding="utf-8")
    import map as citymap  # noqa: PLC0415
    city = citymap.load(stages / "city" / "世界" / "都市.yaml")
    (stages / "city" / "世界" / "地図.svg").write_text(citymap.render(city), encoding="utf-8")
    (stages / "reuse").mkdir()
    (stages / "reuse" / "舞台.md").write_text("---\nid: reuse\n世界: city\n---\n", encoding="utf-8")
    assert check.check(tmp_path) == []
    (stages / "reuse" / "舞台.md").write_text("---\nid: wrong\n世界: nowhere\n---\n", encoding="utf-8")
    messages = [x["message"] for x in check.check(tmp_path)]
    assert len(messages) == 2
    assert any("wrong" in m for m in messages) and any("nowhere" in m for m in messages)


# --- map --------------------------------------------------------------------

import map as citymap  # noqa: E402

SHINTO = citymap.STAGES / "shinto"


def test_city_is_valid_and_map_up_to_date():
    city = citymap.load(citymap.city_path(SHINTO))
    assert citymap.validate(city) == []
    assert citymap.svg_path(SHINTO).read_text(encoding="utf-8") == citymap.render(city)


def test_stages_with_city():
    assert SHINTO in citymap.stages_with_city()
    assert all(not d.name.startswith("_") for d in citymap.stages_with_city())


def test_city_validation_finds_problems():
    city = citymap.load(citymap.city_path(SHINTO))
    city["地区"][1]["id"] = city["地区"][0]["id"]
    city["路線"][0]["駅"].append("nowhere")
    errors = citymap.validate(city)
    assert any("重複" in e for e in errors)
    assert any("nowhere" in e for e in errors)
    assert any("所要分" in e for e in errors)
