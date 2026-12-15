# Poteto Mode 日本語版 | Claude Code 単独版

Claude Code の親セッションが受入条件の設計、テスト作成、実装、反証、独立検証を5つのサブエージェントに割り振ります。

[Cursor pstack](https://github.com/cursor/plugins/tree/main/pstack) の考え方を参考にした非公式の独自実装です。初版の全ファイルは [インストーラー](install_poteto_claude.py) に埋め込まれています。

## Windows での導入

Python 3.9 以上と Claude Code を用意し、リポジトリ直下の PowerShell で実行します。導入時にモデルへの問い合わせは発生しません。

```powershell
py -3 install_poteto_claude.py
py -3 install_poteto_claude.py --check
```

特定のプロジェクトだけで使うには、両コマンドに `--project "C:\work\my-project"` を付けます。内容の異なる既存ファイルは上書きしません。

標準では親のモデルを継承します。役割別に分けたい場合は、初回導入時に `--mixed` を付けてください。受入条件の設計・実装・反証に Opus、テスト作成・検証に Sonnet を指定します。

## Claude Code で使う

```text
/poteto-mode 動作確認
/poteto-mode 送料計算の境界条件を確認して、不具合を修正し、回帰テストを実行して。
```

「動作確認」は架空の仕様で5役の応答を確認します。モデルの利用枠を消費します。実際のコードのテストは通常の依頼で行います。

## 削除と初版への復元

ユーザー単位の標準導入では `~/.claude/skills/poteto-mode/` と `~/.claude/agents/` 直下の次の5ファイルが対象です。

- `poteto-criteria.md`
- `poteto-tests.md`
- `poteto-developer.md`
- `poteto-challenger.md`
- `poteto-verifier.md`

`CLAUDE_CONFIG_DIR` を設定した場合はそのフォルダが `~/.claude` に相当します。プロジェクト単位なら指定先の `.claude` が起点です。

削除する場合は上記の対象だけを退避してから取り除きます。復元には履歴から「Poteto Mode 初版を保存」のコミットを開き、その版のインストーラーを取得してください。下記の値と照合してから元の導入オプションで再実行します。

```powershell
Get-FileHash .\install_poteto_claude.py -Algorithm SHA256
```

初版の SHA-256 は `f7a2f3bd45aba6e1a9e6cc2730cdc9ac62fa683902f9396232f7c74bbb2ca50a` です。

## 確認範囲

一時フォルダで導入、再実行、上書き防止、保護対象ファイルの変更検出を確認しました。実モデルとの連携は未検証です。ハッシュ照合は変更を検出する仕組みで、書き込み自体を制限するものではありません。
