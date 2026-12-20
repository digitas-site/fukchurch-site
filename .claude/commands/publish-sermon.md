---
description: 確認済みの説教記事を公開する（ページ生成→GitHubへ反映）
argument-hint: <YYYY-MM-DD> <承認者名>
---

確認が済んだ説教記事を公開します。入力: $ARGUMENTS

## 手順

1. `content/drafts/<日付>.json` を読む。なければ止まって伝える。
2. 公開前チェック（どれか一つでも当てはまれば、直さずに止まってユーザーに聞く）
   - 「[要確認]」が残っている
   - `scripture.verified` が true でない → 「聖書本文を聖書（訳名）と照らして確認しましたか？」と聞き、ユーザーが確認済みと答えたときだけ true にする
   - 承認者名が引数にない
   - 韓国語の全文（`title_ko` `intro_ko` 各 point の `heading_ko` `body_ko` `application_ko`）がそろっていない → 足りない項目を示して止まる
   - 「韓国語の文も、韓国語のわかる方（牧師など）が確認しましたか？」と聞き、確認済みと答えたときだけ進む
   - `scripture.text_ko` があるのに、韓国語の聖書と照らした確認が済んでいない（`verified` は日本語・韓国語の両方を確認してから true）
   - 信徒の個人名や病気などの私的な話が残っていないか、もう一度読む。見つけたら該当箇所を示して聞く
3. `approved_by` に承認者名、`status` を "published" にして、ファイルを `content/sermons/<日付>.json` へ移す（drafts からは消す）。
4. `python tools/build.py --check` → 問題がなければ `python tools/build.py`。
5. 生成された `site/sermons.html` と `site/sermon-<日付>.html` をブラウザで開いて（または中身を読んで）、表示とリンクを確認する。
6. 変更内容をユーザーに見せ、「GitHubに反映してよいか」を確認してから
   `git add site content/sermons && git commit -m "説教 <日付> を公開" && git push`
   を実行する。push の前に必ず確認を取ること（公開されると誰でも読めるため）。
7. 数分後に公開URLで表示を確認し、URLを伝える。
