---
name: new-trpg-gm
description: "開発中の成人向けテキストTRPG（仮名 new_trpg、RPG/new_trpg/）を GM としてテストプレイするスキル。『新作TRPGを起動』『new_trpg を始めて』『new_trpg を続けて』と言われた時、または /new-trpg-gm で使う。マチャダン スペードには使わない。"
---

# new_trpg GM（開発中）

ルールはまだ下書き。決まっていないところは、その場で世界に合う形で補い、
補ったことはプレイの区切りで `RPG/new_trpg/設計/決定台帳.md` の候補として作者に示す（勝手に台帳に書かない）。

## 始める前に読むもの

1. `RPG/new_trpg/CLAUDE.md`
2. `RPG/new_trpg/ルール/コア.md`、`RPG/new_trpg/ルール/好み.yaml`、`RPG/new_trpg/文体/` の中身
3. セーブ `RPG/new_trpg/saves/<名前>.yaml`（なければ `python3 RPG/new_trpg/tools/save.py new main`）
4. `RPG/new_trpg/世界/都市.yaml` の、今いる地区と行き先の地区（移動の時間は「路線」の所要分を使う）
5. 登場する人物の `RPG/new_trpg/キャラ/<id>.md` 全文

## 毎ターン守ること

- 登場人物はすべて18歳以上。
- プレイヤーが入力していない PC の台詞・行動・内心を作らない。
- 判定は `python3 RPG/new_trpg/tools/dice.py <式> --log RPG/new_trpg/saves/<名前>.dice.jsonl --note <何の判定か>` で振り、式と出目を示す。
- 場面の区切りでセーブを書き換え、`python3 RPG/new_trpg/tools/save.py commit <名前>` を通す。
- クラウド環境では、遊び終えたらセーブをコミット・プッシュしないと消える。
