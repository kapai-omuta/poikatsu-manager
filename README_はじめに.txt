# AIポイ活管理システム（無料スターター）

## できること
- 登録したモッピー等の案件を「目安ポイント ÷ 目安分数」で並べ替える
- 自分で記録した確定・判定中ポイントと作業時間を集計する
- GitHub Actionsで日本時間の朝・昼・夜にレポートを作成する（PCの電源OFFでも実行）

## 大事な制限
これは最初の安全な土台です。**ポイントサイトにログインして案件やアンケートを自動取得・自動回答するものではありません。**
サイトの規約・公式APIの有無を確認せずにスクレイピングや自動クリックを追加しないでください。
アンケートは本人の実体験・属性・意見に基づいて本人が回答します。AIは質問の言い換えや条件整理に使います。
このスターターは外部AI APIを呼びません。ChatGPT無料版に自動接続する機能もありません。

## 1. GitHubに非公開リポジトリを作る
1. https://github.com/ を開き、アカウントを作成またはログイン。
2. 右上の `+` → `New repository`。
3. Repository name: `poikatsu-manager`
4. **Private** を選び、`Create repository`。
5. 個人情報、アンケート回答、ログイン情報、Cookie、パスワードは絶対にリポジトリへ保存しない。

## 2. ファイルをアップロード
1. リポジトリ画面で `Add file` → `Upload files`。
2. このZIPを展開し、中身のファイルと `.github` フォルダをアップロード。
3. `Commit changes` を押す。
   - `.github/workflows/poikatsu.yml` が正しい場所に入っていること。
   - `data/tasks.csv` と `data/transactions.csv` が `data` フォルダ内にあること。

## 3. Actionsを有効にする
1. リポジトリの `Actions` タブを開く。
2. `I understand my workflows, go ahead and enable them` が表示されたら押す。
3. 左側の `ポイ活レポート定期作成` を選び、`Run workflow` → `Run workflow`。
4. 実行が終わったら実行履歴を開き、`Artifacts` の `poikatsu-report` をダウンロード。
5. ZIP内の `report.md` を開く。

## 4. 案件を登録する
`data/tasks.csv` を編集し、次の列を埋めます。
- `title`: 案件名
- `site`: モッピー等のサイト名
- `points`: 表示されているポイント数
- `minutes`: 自分が見積もる所要時間（分）
- `minimum_age`: 案件の最低年齢
- `status`: 未確認 / 条件確認済 / 完了 / 対象外
- `url`: 公式案件ページURL
- `notes`: 初回限定・期限などの注意点

`example.com` のサンプル行は削除し、公式ページで確認した情報だけ入力してください。

## 5. 獲得記録を登録する
`data/transactions.csv` に1行ずつ追加します。
- `date`: 日付（YYYY-MM-DD）
- `site`: サイト名
- `points`: 獲得ポイント
- `status`: 確定 または 判定中
- `minutes`: その作業に使った分数
- `memo`: メモ

サンプル行は自分の実績に置き換えてください。ポイントの確定前に「確定」と入力しないでください。

## 6. 定期実行について
- 設定は日本時間 08:17 / 13:17 / 20:17 を目安にしています。
- GitHubのスケジュール実行は混雑時に遅れる場合があり、時刻ぴったりの保証はありません。
- GitHub FreeはPrivateリポジトリで月2,000分のActions利用枠があります（現行条件は公式ページで再確認）。この短い集計処理なら通常ごく少量です。
- 公開リポジトリは実行時間が無料でも、データが公開されるため、この用途ではPrivateを推奨します。
- 24時間常時動作ではなく、指定時刻にクラウドで短時間実行する方式です。PCを閉じていても実行できます。

## 7. ローカルでテスト（任意）
Python 3を入れたPCなら、フォルダ内で次を実行:
`python main.py`

## Streamlit版を使う場合
`app.py` はSupabase Authのメール認証コードでログインします。共通パスワードは使いません。

Streamlit Community Cloudのアプリ設定 **Settings → Secrets** に次の2項目を設定してください。

```toml
SUPABASE_URL = "SupabaseプロジェクトのURL"
SUPABASE_KEY = "Supabaseのanonまたはpublishable APIキー"
```

ログインするメールアドレスはSupabase Authにユーザーとして登録しておく必要があります。Supabaseの **Authentication → Email Templates → Magic Link** で、メール本文に `{{ .Token }}` を使って6桁コードを表示してください（`{{ .ConfirmationURL }}` のリンク形式ではなくコード形式にします）。プロジェクトでテンプレートを編集できない場合は、SupabaseのカスタムSMTP設定が必要です。

Supabase Authの一般ユーザー登録を無効にし、許可するユーザーを限定してください。テーブルへのアクセスはSupabaseの `authenticated` ロールと、そのユーザーだけを許可するRLSポリシーで制限します。`anon` や `service_role` に公開権限を付与しないでください。`SUPABASE_KEY` にservice-roleキーを使わず、APIキーはリポジトリに保存しないでください。

## AIに案件を確認してもらうときのテンプレート
以下をChatGPTに貼り、案件条件の読み違いがないか確認します。氏名・住所・電話番号・会員番号・回答内容などは貼らないでください。

「次のポイ活案件について、年齢条件、初回利用条件、達成条件、期限、費用・解約条件、ポイント付与時期、対象外条件を表に整理してください。分からない点は推測せず『公式ページで要確認』としてください。自分が実行すべきかは、費用とリスクを含めて判断材料を示してください。案件情報：ここに公開されている案件説明を貼る」

## トラブル
- Actionsが動かない: `Actions` タブでワークフローが有効か、ファイルがデフォルトブランチにあるか確認。
- レポートが空: `data/tasks.csv` と `data/transactions.csv` の列名を変更していないか確認。
- スケジュールが遅れる: GitHub側の混雑で遅延することがあります。`Run workflow` で手動実行できます。
