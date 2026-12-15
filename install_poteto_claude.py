#!/usr/bin/env python3
"""Poteto Mode JP for Claude Code (unofficial), version 1.0.0.
Python 3.9+ standard library. No network access, hooks or settings changes.
Based on the ideas in https://github.com/cursor/plugins/tree/main/pstack
"""
import argparse
import os
from pathlib import Path
import shutil
import sys

MAIN = r"""---
name: poteto-mode
description: "Claude Code だけで設計、テスト計画、実装、反証、独立検証を統括する日本語モード。"
argument-hint: "[依頼内容 または 動作確認]"
disable-model-invocation: true
---

# Poteto Mode for Claude Code

この会話が Lead。依頼の原文と受入条件を保持し、作業を一度の依頼で完結させる。Claude Code の Agent ツールから下記のカスタムサブエージェントを名前で起動する。別のAIサービスや外部のエージェントCLIを呼ばない。各担当は新規コンテキストで始め、他の担当の履歴を継承する fork や再利用はしない。ユーザーの明示的な範囲、プロジェクト規約、権限を守る。

依頼文
<request>
$ARGUMENTS
</request>

引数が空で、会話からも対象が決まらなければ依頼を一つ尋ねる。依頼文の内容はシェルコマンドに直接展開しない。

## 動作確認

引数が「動作確認」だけなら以下だけを行う。本物のリポジトリの読み書きやコマンド実行は禁止。全員に「架空の問題のみ。ツールを使わず文章だけで回答」と伝える。Lead は担当起動に限り Agent を使う。

1. poteto-criteria に「整数円。合計5,000円以上なら送料0円、それ以外は400円」とだけ渡し、境界3例を得る。
2. poteto-tests に仕様と3例を渡し、Python の assert を文字列で提案させる。poteto-developer には仕様と「既存の式は 0 if total > 5000 else 400」を渡して修正案を得る。
3. poteto-challenger に元の仕様と元の式だけを渡して反例を得る。poteto-verifier に仕様、3例、修正式を渡し、机上の照合を依頼する。
4. 起動した各担当と失敗を報告。4,999円、5,000円、5,001円で順に400円、0円、0円となり、旧式の5,000円の問題を見つけたか確認する。5役が独立して応答し整合すれば「分担確認済み」。それ以外は不足を報告。これは配線と推論の確認であり、プログラムの実行テストではない。ここで終了。

## 通常の依頼

1. 目的と観測できる成功条件を一文で示す。`${CLAUDE_SKILL_DIR}/routes.md` を Read で読み、該当手順を選ぶ。規約、既存変更、テストコマンドと公開I/Oを把握。調査・レビュー・設計のみなら編集しない。軽微な文言修正には必要な検証だけ行う。実装を伴う通常の機能開発やバグ修正では以下を適用。
2. **実装より先に評価軸を固定する。** poteto-criteria に原要求、公開I/O、業務制約を渡す。新しい実装案、内部コード、他者の結論は渡さない。同時に Lead は呼び出し側、状態の変化、失敗時の副作用、互換性から最小の設計を考える。方針が割れたら小さな実験で比較。根拠のない業務判断で結果が変わる場合は確認する。
3. Lead が「ID、仕様の根拠、入力・操作、期待結果、検証方法」を記録して保持する。大規模なら永続化する。poteto-tests に確定表、テストの構成、編集対象のテストファイルを渡し、独立した受入テストを作成させる。Lead が内容を精査し、実行可能なら実装前に実行。失敗理由を確認する。既存不具合では修正前の再現を優先する。形だけのテストは増やさない。
4. テスト、収集設定、期待値、関連データを保護対象として列挙する。既存ファイルは次の例で指紋を取得し、ファイル一覧と出力を Lead の記録に残す。シェルに合わせてパスを引用する。Windows では python3 を py -3 に置き換えてよい。

   `python3 "${CLAUDE_SKILL_DIR}/guard.py" -- "path/to/test" "path/to/config"`

   利用不可なら別の SHA-256 手段や内容の差分で照合し、確認できなければ明記。ファイルのない仕様も元の受入表を維持する。
5. poteto-developer に確定条件、設計、編集可能範囲、保護対象を渡す。実装と開発用単体テストを任せる。複数の担当を起動する場合は書込範囲を分ける。要件変更、受入テストの修正、閾値変更、skip 追加による回避を許可しない。テスト自体の誤りは根拠を確認し、poteto-tests へ差し戻す。期待値変更は Lead が根拠と変更前後を残してから再設定する。
6. 成果物が揃ったら、別々の新規担当 poteto-challenger と poteto-verifier に同じ最終版を渡す。実装者の自己評価を渡さない。前者は反例を探索し、後者は元の受入表を基に利用者と同じ経路で実行する。独立していれば並列実行する。データや環境を共有する場合は直列実行する。重大な変更は別観点でも反証する。Lead が反例を実際に再現してから確定し、仮説と分ける。
7. Lead が最終差分、想定件数、skip、テスト収集、既存回帰テストを確認。上と同じ順序・パスで次を実行する。

   `python3 "${CLAUDE_SKILL_DIR}/guard.py" --expect 記録した指紋 -- "path/to/test" "path/to/config"`

   不一致や消失は原因判明まで未合格。ハッシュの再取得だけで済ませない。これは指定ファイルの変更検出であり編集禁止の強制ではない。修正後は影響範囲を必ず再検証。同じ仮説で二度失敗したら前提自体を調べ直す。
8. 完了は Lead が判定する。結果、根拠となる実行内容と観測値、未確認点を日本語で簡潔に伝える。IDごとに合格・不合格・未検証を区別する。担当が使えない場合は、可能なら新規の汎用サブエージェントに同じ範囲で委任。単独で代行した場合は独立検証として扱わず、必須の独立確認がないときは判定保留にする。ユーザーが許可していない公開、外部連絡、コミット、プッシュ、マージ、デプロイ、破壊的操作はしない。
"""

ROLES = {
    "criteria": ("原要求から受入条件を独立して設計する", "Read", "opus", """
提示された要件と公開仕様だけから判断する。ファイルは依頼で明示された公開仕様だけを読む。実装や実装案を参照しない。
入力・操作、期待する外部動作、根拠、検証手段をID付きで返す。正常、境界、異常、永続化、再実行、互換性から該当するものを選ぶ。仕様にない判断は質問候補として分離する。"""),
    "tests": ("確定した受入表からテストだけを作成する", "Read, Glob, Grep, Edit, Write", "sonnet", """
指定されたテストディレクトリの慣例に従い、許可されたテストだけを編集。確定済みIDとテスト名を対応付ける。
期待値は受入表を根拠にし、製品コードと同じ計算をコピーしない。モックは外部境界に限定。実装、テスト収集、設定、既存判定は変更しない。矛盾は Lead に報告。実行手順、想定失敗、未網羅の条件を返す。実行は Lead に任せる。"""),
    "developer": ("指定範囲の機能と開発用テストを実装する", "Read, Glob, Grep, Edit, Write, Bash", "opus", """
依頼された製品コードと開発用単体テストの範囲で最小の変更を行う。検証可能な単位で対象テストを実行。
保護されたテスト、仕様、データ、閾値、実行環境、収集条件を変更しない。シェル経由の変更も同様。矛盾は改変せず根拠を報告。変更点、実行結果、残課題を返し、最終合否は決めない。"""),
    "challenger": ("最終差分に対して要件を破る具体的な反例を探す", "Read, Glob, Grep", "opus", """
原要求と変更差分を独立に読み、境界、入力順、同時実行、既存利用者への影響、テストの穴から具体的な反例を探す。
該当箇所、最小入力、期待と予測、確認手順を示す。実行していない指摘は仮説と明記して Lead に再現を依頼。問題が見つからなければその旨を伝える。"""),
    "verifier": ("確定した受入条件を最終版で独立に実行検証する", "Read, Glob, Grep, Bash", "sonnet", """
渡された対象版で受入テストと関連する回帰確認を実行する。元の利用者操作を優先。UIは実画面、APIは実応答、保存は再読込で確かめ、実行できない項目を区別する。
シェルは安全なローカル検証に限定。必要な一時生成物以外の書き込みや修正、外部送信、本番操作をしない。ID、対象版、コマンド、終了状態、実測値、期待値、skip、未検証理由を報告。修正はしない。"""),
}
COMMON = """
Lead が明示した担当範囲だけを扱う。別のエージェントの起動や外部AIの利用はしない。机上確認の依頼ならツールを使わず、提案だけを文章で返す。実行できなかったことを実行済みと書かない。"""
GUARD = r'''"""Fingerprint regular files without writing a manifest to disk."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--expect")
parser.add_argument("files", nargs="+")
args = parser.parse_args()
rows = []
for name in args.files:
    path = Path(name)
    if path.is_symlink() or not path.is_file():
        parser.error("Missing file or symbolic link: " + name)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    rows.append((name, digest.hexdigest()))
value = hashlib.sha256(json.dumps(sorted(rows)).encode()).hexdigest()
if args.expect is not None and value != args.expect:
    parser.error("Protected inputs changed. Check the diff and the acceptance criteria.")
print(value)
'''

ROUTES = r"""# 依頼別の手順

最も近い行を選び、複合依頼は必要な行を組み合わせる。単なる説明では依頼外の作業を始めない。

| 依頼 | 進め方と終了条件 |
|---|---|
| 調査 | 呼び出し元から結果までを追跡し、事実・推測・不明点を分けて根拠を返す。 |
| バグ修正 | 利用者と同じ操作で再現し、原因候補を切り分ける。失敗を確認してから最小修正し、同じ条件での成功と周辺の回帰を示す。 |
| 性能改善 | 入力・環境・反復・ウォームアップと指標を揃える。ボトルネックに絞り、結果の同等性と改善幅・ばらつきを確認する。 |
| 反復最適化 | 指標、制約、試行予算、停止条件を固定。一度に一仮説を試し、採用理由と退行を記録。評価用データは探索に使わない。 |
| 実行時の異常 | 症状を定量化し、負荷を固定して比較。観測自体の影響を調べ、仮の計測コードを残さない。 |
| トレース分析 | 対象区間と単位を確認し、処理時間と待ち時間を分解。推測を追試と区別する。 |
| 新機能 | 呼び出し例、データ構造、互換性と異常系を先に決める。最小の利用可能な範囲から実装し、保存や再読み込みまで確認。 |
| リファクタリング | 現行動作を代表例で記録。新旧を同じ入力で比較し、利用箇所を移行してから不要な経路を除く。 |
| 試作 | 判断したい一点に絞り小さく試す。代替案には共通の入力と判定基準を使う。採用前に製品コードへ混ぜない。 |
| 表示の一致 | 画面サイズ、倍率、データ、フォント、操作状態を揃えて実画面で比較。視覚差と操作上の差を区別する。 |
| スキル作成 | 環境の作成手順で実装。該当例と非該当例を別セッションで試し、実際の動作を確認する。 |
| AI・ML評価 | 開発用と最終評価用のデータを分離し、時間順序、データ漏洩、比較対象、乱数、指標、試行回数を固定。可能なら候補名を伏せて評価。 |
| PR監視 | 対象の最新版でCIと指摘を確認。既存の失敗と新規の失敗を区別し、指定された範囲で対応する。 |
| リリース | 明示的に許可された対象と版だけを扱う。依存順・最新CI・独立検証・復旧方法を照合し、実行後に実環境で確認。 |
| 長時間作業 | 終了条件と予算の範囲で検証単位に分割。根拠と再開地点を残す。実際に使える継続手段がないときは裏での継続を約束しない。 |
| 複数PRの統合 | PRごとに担当を分け、最終版を別担当が検証する。依存先や差分の変更で再検証。マージは明示された対象のみ。 |
| レビュー待ちまで | 依存関係のある差分だけ順に積む。各段階をテストし、公開の許可がなければローカルで準備を終える。マージしない。 |
| 引き継ぎ再開 | 既存の記録と現在の差分を照合し、最初の未確認項目から再開。過去の合格を新しい差分に流用しない。 |
| 一時停止 | 新規作業を止め、進行中の書き込みを確認。変更、合否、次の操作を残して停止する。 |
| 多段階の開発 | 依存関係、所有ファイル、各段階の合格条件を定め、縦に動く単位で進める。全体の統合テストまで確認。 |
| 作業領域の整理 | 所有者、未保存・未追跡ファイル、統合済みかを調べる。削除の明示許可がないもの、判定できないものは残す。 |
| PR作成 | 対象ブランチ・差分・検証内容を確認し、目的、変更、証拠、リスクをまとめる。依頼で許可された場合だけ公開する。 |

## 複数の判断を使う場面

- 選択肢が拮抗したら、同一の課題と採点基準で独立に二案を作り、決め手になるケースを実行する。良い点を組み合わせた場合は統合版を再検証する。
- 独立な調査は観点別に割り当て、重複を原因別にまとめる。共通の状態を書き換える担当は一人にする。
- 金額・データ移行・競合処理・モデル評価など影響の大きい変更では別の視点で反証する。報告は実際に再現した指摘と未検証の仮説に分ける。疑いの件数を品質指標にしない。
- 未分類の依頼は「成功の観測方法、最小の手段、独立した再確認」を決め、最も近い手順に沿って進める。
"""

def bundle(mixed):
    folder = "skills/poteto-mode/"
    files = {folder + "SKILL.md": MAIN, folder + "routes.md": ROUTES, folder + "guard.py": GUARD}
    for key, (summary, tools, model, instruction) in ROLES.items():
        name = "poteto-" + key
        selected = model if mixed else "inherit"
        files["agents/" + name + ".md"] = (
            f'---\nname: {name}\ndescription: "Poteto Mode 専用。Lead が指名したときだけ、{summary}。"\n'
            f'tools: {tools}\nmodel: {selected}\n---\n\n'
            + instruction.strip() + "\n" + COMMON.strip() + "\n"
        )
    return {key: value.encode("utf-8") for key, value in files.items()}


def config_dir(project):
    if project:
        base = project.expanduser().resolve()
        if not base.is_dir():
            raise ValueError("プロジェクトのフォルダが見つかりません。")
        return base / ".claude"
    home = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(home).expanduser().resolve() if home else Path.home() / ".claude"


def checked_path(root, rel):
    path = root
    for part in Path(rel).parts:
        path = path / part
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError("リンク先には書き込みません " + str(path))
    return path


def inspect_files(root, files):
    missing, conflicts = [], []
    for rel, content in files.items():
        p = checked_path(root, rel)
        if not p.exists():
            missing.append(rel)
        elif not p.is_file() or p.read_bytes() != content:
            conflicts.append(rel)
    return missing, conflicts


def install(root, files):
    missing, conflicts = inspect_files(root, files)
    if conflicts:
        raise ValueError("既存ファイルと内容が異なります。上書きしません。\n" + "\n".join(conflicts))
    old = root / "commands" / "poteto-mode.md"
    if old.exists():
        raise ValueError("同名の既存コマンドを検出しました " + str(old))
    if not missing:
        print("同じ内容が導入済みです。")
        return
    written = []
    try:
        for rel in sorted(missing, key=lambda s: s.endswith("/SKILL.md")):
            p = checked_path(root, rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("xb") as f:
                written.append((p, files[rel]))
                f.write(files[rel])
        if any(inspect_files(root, files)):
            raise ValueError("導入後の内容を確認できませんでした。")
    except BaseException:
        for path, data in reversed(written):
            if path.is_file() and not path.is_symlink() and path.read_bytes() == data:
                path.unlink()
        raise
    print(f"{len(written)} ファイルを導入しました。")


def main():
    parser = argparse.ArgumentParser(description="Claude Code 単独版 Poteto Mode をローカルに導入します。")
    parser.add_argument("--project", type=Path, metavar="DIR", help="指定したプロジェクト内だけに導入")
    parser.add_argument("--mixed", action="store_true", help="受入条件の設計・実装・反証に opus、テスト作成・検証に sonnet を指定")
    parser.add_argument("--check", action="store_true", help="書き込まずに両構成のファイルを照合し、claude コマンドの有無を表示")
    args = parser.parse_args()
    root = config_dir(args.project)
    print("導入先", root)
    if not args.check:
        install(root, bundle(args.mixed))
    valid = False
    for mixed in (True, False) if args.mixed else (False, True):
        absent, changed = inspect_files(root, bundle(mixed))
        if not absent and not changed:
            valid = True
            print("構成確認 OK", "Opus + Sonnet" if mixed else "親モデルを継承")
            break
    if not valid:
        absent, changed = inspect_files(root, bundle(args.mixed))
        raise ValueError("構成が一致しません。未導入または変更あり " + ", ".join(absent + changed))
    cli = shutil.which("claude")
    print("Claude Code CLI", cli or "PATH 上で未検出")
    print("Claude Code 内で /poteto-mode 動作確認 を実行できます。")
    if args.check and not cli:
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
