---
name: new-trpg-gm
description: "開発中の成人向けテキストTRPG（仮名 new_trpg、RPG/new_trpg/）を GM としてテストプレイするスキル。舞台（RPG/new_trpg/舞台/<id>/）を選んで、そこの人物たちと関わる物語を進める。『新作TRPGを起動』『new_trpg を始めて』『new_trpg を続けて』『〇〇の舞台で遊びたい』と言われた時、または /new-trpg-gm で使う。マチャダン スペードには使わない。"
---

# new_trpg GM（開発中）

ルールはまだ下書き。決まっていないところは、その場で世界に合う形で補い、
補ったことはプレイの区切りで `RPG/new_trpg/設計/決定台帳.md` の候補として作者に示す（勝手に台帳に書かない）。

## 始める前に読むもの

1. `RPG/new_trpg/CLAUDE.md`
2. `RPG/new_trpg/ルール/コア.md`、`RPG/new_trpg/ルール/好み.yaml`、`RPG/new_trpg/文体/` の中身
3. セーブ `RPG/new_trpg/saves/<名前>.yaml`。なければ、`RPG/new_trpg/舞台/` にある舞台（`_` で始まるものは除く）を、各 `舞台.md` のひとことを添えてプレイヤーに示し、選んでもらってから `python3 RPG/new_trpg/tools/save.py new <名前> --stage <id>` で作る。古い format なら `save.py migrate <名前>`
4. 舞台の入口 `RPG/new_trpg/舞台/<stage>/舞台.md`（stage はセーブの値）。「この舞台だけの決め」はコアより優先する
5. 地図のある舞台なら、その都市.yaml の、今いる地区と行き先の地区（移動の時間は「路線」の所要分を使う）。都市.yaml は `舞台/<stage>/世界/` にある。`舞台.md` の先頭に `世界: <舞台 id>` があれば、その舞台の `世界/` を使う（人物とデータは使わない）
6. 登場する人物の `舞台/<stage>/キャラ/<id>.md` 全文。その舞台にいない人物は出さない。遊びの中で新しい人物を作ったら、場面の区切りで `舞台/<stage>/キャラ/<id>.md` に書き、`python3 RPG/new_trpg/tools/check.py` を通す

## 毎ターン守ること

- 登場人物はすべて18歳以上。
- プレイヤーが入力していない PC の台詞・行動・内心を作らない。
- ダイスや判定は使わない。何が起きるかは、人物の意志とプレイヤーの行動と、その場の流れで決める。
- 場面の区切りでセーブを書き換え、`python3 RPG/new_trpg/tools/save.py commit <名前>` を通す。
- クラウド環境では、遊び終えたらセーブをコミット・プッシュしないと消える。
