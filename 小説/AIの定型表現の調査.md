# AIの定型表現の調査

> 2026年12月に調べたもの。スキル `spicy_novel_writing_jp` の `reference/ai_tells.md` に足すかどうかを決めるための資料。
> 出典は解説記事・個人の経験談・研究論文が混ざっている。公的な調査ではないものは、そう書いてある。

## 大きな傾向

| 傾向 | 中身 | 出典 |
|---|---|---|
| 整えすぎ | AIっぽさは下手だからではなく、文章をきれいに整えすぎることから出る | カクヨム（あちゅ和尚、経験談）[^1] |
| 揺らぎがない | 語尾と文の長さがそろいすぎる。段落のリズムが同じ。人の文章にある話題のずれ・感情の余白がない | Smart Watch Life[^2]、Gizmodo[^3]、電通大の研究（文長のばらつき・感情の揺らぎを識別に使う）[^4] |
| 筋が整いすぎ | AIの物語はテーマを説明しすぎ、きれいな一本道の筋を好む。人の物語はあいまいさや時系列の入れ替えが多い。文体を書き換えても、筋の特徴だけで約93%見分けられた | StoryScope（研究論文、査読前）[^5] |
| 使いすぎが問題 | 「XではなくY」もダッシュも、表現そのものではなく頻度が問題。プロンプトで禁止すると、対比が必要な中身まで消えることがある。書いたあとで人が間引くほうが安全 | Daniel Miessler（論考）[^6]、Habr（検証記事）[^7]、RIT（ダッシュは弱い手がかり）[^8] |

## 具体的な型

| 型 | 例 | 出典 | `ai_tells.md` に |
|---|---|---|---|
| 決まった語の乱発 | 「微かな」「静寂」「息を呑む」「交錯する」「空気」「一拍」 | 知恵袋（個人の回答）[^9]、小説家になろうの記事（個人）[^10] | 一部ある（息を呑む） |
| 最大強度の記号的な表現 | 「激しい衝撃を受けた」「言葉を失った」 | 知恵袋[^9] | **ない** |
| 同じ動作の言い回しの反復 | 「ふと息を漏らした」「静かに頷いた」が何十回も | AI PICKS[^11] | ある（定番の体の反応） |
| 台詞の意味を地の文で言い直す | 台詞のあとに、その意味を説明する | カクヨム[^1] | ある |
| 感情を言葉で説明する | 「〜と感じた」 | カクヨム[^1]、AI PICKS[^11] | ある（気持ちの名指し） |
| 左右対称の文 | 対になる言葉を並べる構文 | カクヨム[^1] | 一部ある（対比での回収） |
| 直喩の詰めこみ | 一つの段落に「〜のように」「〜のごとく」がいくつも。何かにつけて「まるで〜のようだった」で締める | AI PICKS[^11] | ある（多用）。**数の目安がない** |
| 全員が同じ語彙・丁寧さ | 主人公も敵も老人も子どもも同じ話し方 | AI PICKS[^11] | ある |
| 段落末・節末のまとめ | まとめの一文で締める | Wikipedia「Signs of AI writing」[^12] | ある |
| 大げさな言い方・語り手の論評 | 「〜を物語っている」「〜に注目すべきだ」 | Wikipedia[^12] | 小説ではあまり出ない |

## `ai_tells.md` に足したもの

作者の「足して」で、1〜5と6の考えを足した。

1. **最大強度の記号的な表現**：「言葉を失った」「激しい衝撃」「頭が真っ白になった」のように、いちばん強い決まり文句で気持ちを済ませる
2. **頻出語の追加**：「微か」「静寂」「交錯」「一拍」「空気」を、地の文の使いすぎの一覧に足す
3. **比喩の数**：比喩（「〜のように」）は一つの段落に一つまで
4. **リズムの均一**：文の長さと語尾がそろいすぎる。短い文の連打、同じ長さの文の並びを崩す
5. **筋の整いすぎ**（組み立て）：テーマを言葉で説明しない。都合よく一本道に進めない
6. **注意書き**：型は禁止ではなく、使いすぎが問題。書く前に禁止するより、書いたあとに間引く（`ai_tells.md` の冒頭の考えと同じ）

## 出典

[^1]: あちゅ和尚「第4話 AIっぽい文章は、なぜAIっぽく見えるのか。長編小説を直し続けて分かった6つの癖」カクヨム https://kakuyomu.jp/works/2912051606811158444/episodes/2912051606946681544 （6つの癖のうち、検索で確認できたのは一部だけ）
[^2]: 「AI文章はどこでバレるのか？」Smart Watch Life https://www.smartwatchlife.jp/60468/
[^3]: 「『AIが作った文章』を見抜く眼力の鍛えかた」GIZMODO https://www.gizmodo.jp/2024/01/how-to-identify-ai-generated-sentences.html
[^4]: 言語処理学会 2026年年次大会 P9-11 https://www.anlp.jp/proceedings/annual_meeting/2026/pdf_dir/P9-11.pdf
[^5]: Russell ほか「StoryScope: Investigating idiosyncrasies in AI fiction」arXiv 2604.03136 https://arxiv.org/abs/2604.03136v1 ／解説 https://towardsdatascience.com/what-makes-ai-written-stories-feel-off
[^6]: Daniel Miessler「AI Cliches Are Old Rhetoric on Autoplay」https://danielmiessler.com/drafts/ai-cliches-old-rhetoric-on-autoplay
[^7]: Habr https://habr.com/ru/article/1032620/
[^8]: RIT Reporter「Em dashes: useful for writers, overused by AI」https://reporter.rit.edu/7526/views/em-dashes-useful-for-writers-overused-by-ai/
[^9]: Yahoo!知恵袋 https://detail.chiebukuro.yahoo.co.jp/qa/question_detail/q10329322725
[^10]: 「AI小説のみわけかた」小説家になろう https://ncode.syosetu.com/n8715mb/
[^11]: 「AI小説がバレる5つの文体特徴と、規約を守って自然な文章に直す推敲の手順」AI PICKSマガジン https://aipicks.jp/mag/ai-novel-detection-reasons-editing ／「AI小説をプロ品質に見せる9つのコツ」https://aipicks.jp/mag/ai-novel-tips-pro-quality
[^12]: Wikipedia「Signs of AI writing」（紹介記事：TechCrunch）https://techcrunch.com/2025/11/20/the-best-guide-to-spotting-ai-writing-comes-from-wikipedia/

注：この環境のネットワーク設定で、AI PICKS と Smart Watch Life の記事本文は開けなかった。上の中身は検索結果に出た部分だけ。
