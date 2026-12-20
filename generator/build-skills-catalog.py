#!/usr/bin/env python3
"""Build sanitized personal skill catalog JSON from ~/.claude/skills/."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SKILLS_DIR = Path.home() / ".claude" / "skills"
OUT_PATH = Path(__file__).resolve().parent.parent / "docs" / "data" / "skills.json"

# Pure allowlist mode: only skills explicitly curated in SKILL_META are included.
GENERIC_FORBIDDEN_PATTERNS = [
    r"192\.168\.",
    r"10\.0\.",
    r"127\.0\.0\.1",
    r"localhost:\d+",
]

CATEGORIES = [
    {"id": "all", "label": "すべて", "short": "すべて"},
    {"id": "research", "label": "リサーチ・分析", "short": "リサーチ"},
    {"id": "visual", "label": "図解・スライド・動画", "short": "図解・スライド"},
    {"id": "writing", "label": "文章・企画・設計", "short": "文章・企画"},
    {"id": "dev", "label": "開発・品質・運用", "short": "開発・運用"},
    {"id": "design", "label": "UI・デザイン・Stitch", "short": "UI・Stitch"},
    {"id": "automation", "label": "ブラウザ・PC操作", "short": "ブラウザ・PC"},
    {"id": "creative", "label": "画像・音声・創作", "short": "画像・創作"},
]

# Curated Japanese metadata for all general skills (clinic-free, public-safe).
SKILL_META: dict[str, dict[str, object]] = {
    # 1. リサーチ・分析
    "imozuru": {
        "category": "research",
        "title": "芋づる式・一次情報ディープリサーチ",
        "summary": "知らない分野を用語・中心人物・媒体から芋づる式に掘り、原文を要約せず保存。3ギア制＋学術7DB横断検索（v3.1）対応。",
        "when": "論文・先行研究・一次情報を漏れなく集めたいとき、最新動向を根拠つきで比較したいとき",
        "prompt": "/imozuru このテーマの一次情報と主要論文を芋づる式に調べて原文で集めて",
        "tags": ["リサーチ", "一次情報", "論文", "3ギア", "RSS"],
    },
    "imogui": {
        "category": "research",
        "title": "原文統合・洞察＆知識の地図",
        "summary": "imozuru で集めた原文や手元の一次資料を統合し、数値接地・反証監査を経て紙面風 view.html や横断棚（知識の地図）を組む相棒スキル。",
        "when": "集めた原文から判断材料・原理・前提崩壊条件まで整理したいとき",
        "prompt": "/imogui 集めた原文から判断材料と前提が崩れる条件をまとめて",
        "tags": ["統合", "洞察", "知識の地図", "監査", "imozuru相棒"],
    },
    "grove-search": {
        "category": "research",
        "title": "深掘り検索（Grove Search）",
        "summary": "検索語をそのまま投げても届かない情報を、検索クエリ自体を深く展開して掘り起こすディープリサーチ。",
        "when": "現状のニュースや複数ソースを幅広く正確に集めて整理したいとき",
        "prompt": "/grove-search このテーマの最新動向を複数ソースから深掘り検索して整理して",
        "tags": ["検索", "ニュース", "網羅調査"],
    },
    "grove-insight": {
        "category": "research",
        "title": "問いの木・抽象化リサーチ（Grove Insight）",
        "summary": "問いの木を深く伸ばし、集めた事実を一度抽象化してから一本の論に組み直す構造化ディープリサーチ。",
        "when": "単なる情報収集ではなく、構造や本質を1本の論として整理したいとき",
        "prompt": "/grove-insight この課題の背景と構造を掘り下げて1本の論にまとめて",
        "tags": ["構造化", "抽象化", "ディープリサーチ"],
    },
    "awake": {
        "category": "research",
        "title": "朝の個人ブリーフィング",
        "summary": "セッション開始時に最近の活動ログやニュースを要約提示するブリーフィングスキル。",
        "when": "作業開始時に最近の進捗やキャッチアップ情報をまとめて確認したいとき",
        "prompt": "/awake 最近の活動ログとニュースをまとめて教えて",
        "tags": ["ブリーフィング", "ログ要約", "朝活"],
    },
    # 2. 図解・スライド・動画
    "gif-zukan-creator": {
        "category": "visual",
        "title": "動くGIF図鑑ビルダー",
        "summary": "再利用できる3Dアイコン部品と5パターンの動き分類を使い、ぱっと見で仕組みが分かる動くGIF図鑑とWebページを構築。",
        "when": "用語集・手順・UIの動きをGIFアニメーション図鑑としてまとめたいとき",
        "prompt": "/gif-zukan-creator このテーマの用語を5パターン分類で動くGIF図鑑にして",
        "tags": ["GIF", "図鑑", "3Dアイコン", "Playwright"],
    },
    "creating-visual-explainers": {
        "category": "visual",
        "title": "図解HTMLエクスプレイナー生成",
        "summary": "任意のトピックを分かりやすいイラスト・図入りの1枚HTML解説ページとして生成するスキル。",
        "when": "複雑な仕組みや概念を1ページのビジュアル解説HTMLにまとめたいとき",
        "prompt": "/creating-visual-explainers この仕組みを図解たっぷりの1枚HTML解説にして",
        "tags": ["HTML", "図解", "解説ページ"],
    },
    "eli5": {
        "category": "visual",
        "title": "前提知識ゼロ向け・絵でわかる解説（ELI5）",
        "summary": "前提知識がない人向けに、専門用語をかみ砕いた絵ファーストのHTML解説を作るスキル。",
        "when": "難しい技術や概念を初心者にも直感的に伝わる絵つき解説にしたいとき",
        "prompt": "/eli5 この概念を前提知識ゼロでも分かる絵ファーストの解説にして",
        "tags": ["初心者向け", "かみ砕き", "ビジュアル解説"],
    },
    "slide-deck": {
        "category": "visual",
        "title": "汎用 PowerPoint スライド生成",
        "summary": "原稿から「一言」を抜き、構成→1枚仕上げ→全体展開の順で汎用 PowerPoint（.pptx）スライドを組み立てる。",
        "when": "企画書・発表資料の .pptx スライドをゼロから構成して作りたいとき",
        "prompt": "/slide-deck この原稿から伝わる構成でPowerPointスライドを作って",
        "tags": ["スライド", "PPTX", "構成設計"],
    },
    "notebooklm-slides": {
        "category": "visual",
        "title": "NotebookLM スライド生成・改善",
        "summary": "NotebookLM を使ったスライド生成のプロンプト設計やブラッシュアップを支援するスキル。",
        "when": "資料を NotebookLM に渡して見やすいスライドを作らせたいとき",
        "prompt": "/notebooklm-slides この資料からNotebookLMでスライドを作る指示を組み立てて",
        "tags": ["NotebookLM", "スライド", "資料作成"],
    },
    "screencast-explainer": {
        "category": "visual",
        "title": "画面録画→解説動画仕上げ",
        "summary": "生の画面録画 MP4 に HTML/PNG オーバーレイや音声ナレーションを加えて解説動画へ仕上げるスキル。",
        "when": "操作デモの録画をテロップ・解説音声つきの分かりやすい動画にしたいとき",
        "prompt": "/screencast-explainer この画面録画MP4に解説テロップとナレーションを付けて",
        "tags": ["動画", "画面録画", "オーバーレイ", "解説"],
    },
    "remotion": {
        "category": "visual",
        "title": "Remotion ウォークスルー動画生成",
        "summary": "Stitch プロジェクト等からスムーズな遷移・ズーム・テキストオーバーレイ付きの動画を Remotion で生成。",
        "when": "UIデモやプロダクト紹介のモーション動画をコードベースで作りたいとき",
        "prompt": "/remotion この画面構成からズームとテロップ付きのウォークスルー動画を作って",
        "tags": ["Remotion", "動画生成", "React", "モーション"],
    },
    # 3. 文章・企画・設計
    "yomiyasu": {
        "category": "writing",
        "title": "AI日本語の自然推敲（yomiyasu v3.6）",
        "summary": "意味と条件を保ったまま、不自然な比喩・曖昧な主述・AIっぽい装飾を機械検査（lint/diff）付きで自然な日本語に整える。",
        "when": "AIが書いた文章やドラフトを違和感のない自然な日本語へ推敲したいとき",
        "prompt": "/yomiyasu この文章の意味を変えずに自然な日本語へ推敲して",
        "tags": ["推敲", "日本語", "校正", "脱AI臭"],
    },
    "tsuzuri": {
        "category": "writing",
        "title": "要件定義→一文設計の精密執筆（tsuzuri）",
        "summary": "日本語文章の要件定義書と設計書を決め、「執筆意図→一文→文機能」の順で精密に執筆・レビューする。",
        "when": "重要な告知文・記事・ドキュメントを1文ずつ意図を揃えて書き上げたいとき",
        "prompt": "/tsuzuri このテーマの文章要件を整理して一文ずつ設計しながら書いて",
        "tags": ["執筆", "文章設計", "レビュー"],
    },
    "writing-proposals": {
        "category": "writing",
        "title": "結論ファースト提案書ビルダー",
        "summary": "対話で材料を引き出し、意思決定者に刺さる結論ファーストの提案文書・提案書を作成するスキル。",
        "when": "新しい企画や改善案を通すための提案文・提案書を書きたいとき",
        "prompt": "/writing-proposals この案を通すための結論ファーストな提案書を作って",
        "tags": ["提案書", "企画", "結論ファースト"],
    },
    "writing-goal-conditions": {
        "category": "writing",
        "title": "/goal 完了条件ビルダー",
        "summary": "自律実行（/goal 等）にそのまま貼れる、検証可能で曖昧さのない完了条件を1本に書き上げるスキル。",
        "when": "長時間・自律タスクを任せる前にブレない完了条件を言語化したいとき",
        "prompt": "/writing-goal-conditions このタスクの検証可能な完了条件を1本にまとめて",
        "tags": ["完了条件", "要件定義", "自律実行"],
    },
    "grilling": {
        "category": "writing",
        "title": "徹底追詰め・穴探し（Grilling）",
        "summary": "計画・設計・アイデアを design tree に見立てて対話で叩き、前提の穴や未決事項を潰す追詰めスキル。",
        "when": "着手前に計画の抜け漏れ・前提の甘さ・不要な複雑さを徹底的に洗い出したいとき",
        "prompt": "/grilling この設計方針を前提から叩いて穴を見つけて",
        "tags": ["壁打ち", "設計レビュー", "穴探し"],
    },
    "journey-map": {
        "category": "writing",
        "title": "仮説ベース・ユーザージャーニーマップ",
        "summary": "UI設計や業務改善の前に、利用者の行動・感情・離脱ポイントを仮説ベースのジャーニーマップに可視化。",
        "when": "画面設計や体験改善の前にユーザーの流れと詰まりどころを整理したいとき",
        "prompt": "/journey-map この体験のユーザージャーニーマップと詰まりポイントを整理して",
        "tags": ["UX", "ジャーニーマップ", "体験設計"],
    },
    "transcribe-audio": {
        "category": "writing",
        "title": "ローカル音声の文字起こし＆要約",
        "summary": "手元の音声ファイル（m4a/mp3/wav 等）を安全に文字起こしし、要点を見やすく整理するスキル。",
        "when": "録音メモや会議音声をローカルで安全に文字起こし・整理したいとき",
        "prompt": "/transcribe-audio この音声ファイルを文字起こしして要点をまとめて",
        "tags": ["文字起こし", "音声", "要約"],
    },
    # 4. 開発・品質・運用
    "ds930-dev-flow": {
        "category": "dev",
        "title": "5段階AI駆動開発フロー",
        "summary": "計画・実装・検証・独立レビュー・公開前ゲートまで、AI駆動開発のフェーズとテンプレートをガイド。",
        "when": "中〜大規模な機能開発を手戻りなく安全なゲート付きで進めたいとき",
        "prompt": "/ds930-dev-flow この開発タスクを5段階フローの計画から整理して",
        "tags": ["開発フロー", "品質ゲート", "テンプレート"],
    },
    "systematic-debugging": {
        "category": "dev",
        "title": "体系的デバッグ（根本原因特定）",
        "summary": "場当たり的な修正を避け、再現→仮説→切り分け→根本原因修正の順でバグを確実に潰すスキル。",
        "when": "原因がはっきりしないバグやテスト失敗、修正が再発した問題に当たったとき",
        "prompt": "/systematic-debugging このエラーの根本原因を再現と切り分けから特定して",
        "tags": ["デバッグ", "原因特定", "トラブルシュート"],
    },
    "evaluate": {
        "category": "dev",
        "title": "2層独立評価器（GAN式 Evaluate）",
        "summary": "コード・文書・UI などの成果物に対し、Layer1（機械チェック）→ Layer2（意味評価）の2層検証と構造化フィードバックを返す。",
        "when": "作った成果物を第三者目線で厳密に採点・改善ポイント抽出したいとき",
        "prompt": "/evaluate この成果物を機械チェックと意味評価の2層で独立レビューして",
        "tags": ["評価", "品質保証", "レビュー"],
    },
    "ponytail": {
        "category": "dev",
        "title": "過剰実装・重複の横断監査（Ponytail）",
        "summary": "リポジトリ横断で「書かずに済んだはずの過剰実装・重複コード」を判断ラダー7段で根拠つき監査。",
        "when": "コードベースが肥大化してきたので無駄な抽象化や重複を棚卸ししたいとき",
        "prompt": "/ponytail このディレクトリに過剰実装や重複がないか横断監査して",
        "tags": ["リファクタ", "シンプル化", "コード監査"],
    },
    "splitting-into-prs": {
        "category": "dev",
        "title": "混在変更の独立PR分割",
        "summary": "1つのブランチに混ざった複数関心事の未コミット変更を、レビューしやすい独立PR群へ安全に切り分ける。",
        "when": "作業が膨らんで1ブランチに複数の変更が混ざってしまったとき",
        "prompt": "/splitting-into-prs 今の未コミット変更を関心事ごとの独立PRに切り分けて",
        "tags": ["Git", "PR分割", "ブランチ整理"],
    },
    "handoff": {
        "category": "dev",
        "title": "進捗・引き継ぎサマリー（Handoff）",
        "summary": "直近の Git 活動や計画ファイル一覧を整理し、次セッションや別担当へ迷わず引き継げる状態にする。",
        "when": "作業の区切りで現在地と残タスクをきれいに引き継ぎたいとき",
        "prompt": "/handoff 直近の作業内容と残タスクを引き継ぎサマリーにまとめて",
        "tags": ["引き継ぎ", "Git履歴", "進捗管理"],
    },
    "writing-skills": {
        "category": "dev",
        "title": "スキル設計・作成・検証ガイド",
        "summary": "新しいエージェントスキルの発火条件（description）・構成・参照分離・品質検証まで一貫して支援。",
        "when": "再利用したい手順や知見を新しい SKILL.md として体系化したいとき",
        "prompt": "/writing-skills この手順を再利用可能なSKILL.mdとして設計・検証して",
        "tags": ["スキル作成", "SKILL.md", "標準化"],
    },
    "evolve": {
        "category": "dev",
        "title": "スキル継続改善（Evolve）",
        "summary": "蓄積した学びや運用フィードバックを振り返り、既存スキルの改善・標準化を進めるスキル。",
        "when": "運用で見つかった落とし穴を既存スキルへ反映して育てたいとき",
        "prompt": "/evolve 最近の運用で得た学びをこのスキルに反映する改善案を出して",
        "tags": ["改善", "学習反映", "メンテナンス"],
    },
    "orchestration": {
        "category": "dev",
        "title": "マルチエージェント並列統括",
        "summary": "複数ワーカーエージェントへ仕事を分解・並列委譲し、結果を集約して1つの成果へまとめる手順。",
        "when": "独立した複数タスクを並列ワーカーで一気にさばきたいとき",
        "prompt": "/orchestration この作業を並列ワーカーに分解して結果を集約して",
        "tags": ["並列処理", "マルチエージェント", "オーケストレーション"],
    },
    "orca-linear": {
        "category": "dev",
        "title": "Linear チケット連携（Orca）",
        "summary": "Linear の Issue 確認・ステータス更新・完了コメント・フォローアップ起票を CLI 経由で安全に進める。",
        "when": "Linear チケットと紐づけて実装・PRリンク記録・状態遷移を管理したいとき",
        "prompt": "/orca-linear 対象のLinearチケットを確認して完了コメントと状態更新を進めて",
        "tags": ["Linear", "チケット管理", "タスク連携"],
    },
    # 5. UI・デザイン・Stitch
    "material-design-3-ui": {
        "category": "design",
        "title": "Material Design 3 UI 設計",
        "summary": "Material Design 3 のトークン・コンポーネント・アクセシビリティ基準に沿ってモダンな UI を設計・実装。",
        "when": "整った余白・配色・階層を持つ Material Design 3 準拠の画面を作りたいとき",
        "prompt": "/material-design-3-ui この画面をMaterial Design 3準拠のUIで設計して",
        "tags": ["MD3", "デザインシステム", "UI"],
    },
    "shadcn-ui": {
        "category": "design",
        "title": "shadcn/ui コンポーネント実装ガイド",
        "summary": "shadcn/ui コンポーネントの選定・導入・カスタマイズをベストプラクティスに沿って支援。",
        "when": "React / Tailwind アプリで shadcn/ui を使った洗練された UI を組みたいとき",
        "prompt": "/shadcn-ui このUIをshadcn/uiコンポーネントでクリーンに組んで",
        "tags": ["shadcn/ui", "React", "Tailwind"],
    },
    "taste-design": {
        "category": "design",
        "title": "脱テンプレート・DESIGN.md 生成（Taste Design）",
        "summary": "安っぽい汎用AIデザインを避け、タイポグラフィ・配色・非対称レイアウト・モーション基準を DESIGN.md に定義。",
        "when": "プロダクトの視覚品質を一段引き上げる DESIGN.md 憲法を作りたいとき",
        "prompt": "/taste-design このプロダクト向けに脱テンプレートのDESIGN.mdを作って",
        "tags": ["DESIGN.md", "審美眼", "タイポグラフィ"],
    },
    "enhance-prompt": {
        "category": "design",
        "title": "UIプロンプト強化（Enhance Prompt）",
        "summary": "ざっくりした UI アイデアを、UI/UX 用語とデザインシステム文脈を補った高精度プロンプトへ変換。",
        "when": "あいまいな画面イメージをデザイン生成向けの具体的な指示文に磨きたいとき",
        "prompt": "/enhance-prompt この画面アイデアをUI生成向けの高精度プロンプトに磨いて",
        "tags": ["プロンプト", "UI設計", "Stitch"],
    },
    "site-md": {
        "category": "design",
        "title": "サイト構成憲法（SITE.md）生成",
        "summary": "サイト要件からページ構造・導線・方針をまとめたプロジェクト憲法 SITE.md を合成するスキル。",
        "when": "複数ページ構成のWebサイトを作り始める前に全体設計図を固めたいとき",
        "prompt": "/site-md この要件からサイト全体の設計憲法SITE.mdを作って",
        "tags": ["SITE.md", "情報設計", "Web制作"],
    },
    "stitch-loop": {
        "category": "design",
        "title": "Stitch 自律ビルド・ループ",
        "summary": "SITE.md / DESIGN.md を軸に、Stitch とコード実装をバトンリレー形式で反復構築するワークフロー。",
        "when": "複数画面のサイトをデザイン生成と実装を回しながら連続構築したいとき",
        "prompt": "/stitch-loop SITE.mdに沿って複数画面を反復ビルドして",
        "tags": ["Stitch", "反復開発", "サイト構築"],
    },
    "react-vite-dashboard": {
        "category": "design",
        "title": "React + Vite ダッシュボード変換",
        "summary": "Stitch デザインを TanStack Query やアクセシブルなトークン付きの React + Vite ダッシュボードへ変換。",
        "when": "デザイン案をそのまま実用的な管理画面・ダッシュボード実装に落としたいとき",
        "prompt": "/react-vite-dashboard このデザインをReact + Viteのダッシュボード実装に変換して",
        "tags": ["React", "Vite", "ダッシュボード"],
    },
    "stitch-generate-design": {
        "category": "design",
        "title": "Stitch 画面デザイン生成・編集",
        "summary": "テキストや参考画像から Stitch 上で新規画面を生成・編集し、複数バリエーションを比較検討。",
        "when": "画面モックやデザイン案を素早く複数パターン生成して比べたいとき",
        "prompt": "/stitch-generate-design この要件でStitchの画面デザイン案を3パターン作って",
        "tags": ["Stitch", "画面生成", "バリエーション"],
    },
    "stitch-manage-design-system": {
        "category": "design",
        "title": "Stitch デザインシステム管理",
        "summary": "Stitch 上のデザインシステムの作成・更新・画面への一括適用を管理するスキル。",
        "when": "複数画面の色・フォント・部品ルールを Stitch のデザインシステムで統一したいとき",
        "prompt": "/stitch-manage-design-system DESIGN.mdからStitchのデザインシステムを作って適用して",
        "tags": ["Stitch", "デザインシステム", "トークン"],
    },
    "stitch-react-components": {
        "category": "design",
        "title": "Stitch → React コンポーネント変換",
        "summary": "Stitch の画面デザインをモジュール化された Vite / React コンポーネントへ変換・同期するスキル。",
        "when": "確定した Stitch 画面をきれいな React コンポーネントへ落とし込みたいとき",
        "prompt": "/stitch-react-components このStitch画面をReactコンポーネントとして書き出して",
        "tags": ["Stitch", "React", "コンポーネント"],
    },
    "stitch-extract-design-md": {
        "category": "design",
        "title": "既存コードから DESIGN.md 抽出",
        "summary": "既存のフロントエンドコード（React/Vue/CSS 等）から色・余白・タイポグラフィを解析して DESIGN.md を生成。",
        "when": "既存アプリのデザインルールを言語化して今後のUI開発に引き継ぎたいとき",
        "prompt": "/stitch-extract-design-md このフロントエンドコードからDESIGN.mdを抽出して",
        "tags": ["DESIGN.md", "リバースエンジニアリング", "解析"],
    },
    "stitch-extract-static-html": {
        "category": "design",
        "title": "静的1枚HTMLスナップショット抽出",
        "summary": "ビルド済みアプリや React 画面から CSS・画像をインライン化した単体 HTML を抽出するスキル。",
        "when": "特定のUI状態を単体HTMLとして共有したり Stitch へアップロードしたいとき",
        "prompt": "/stitch-extract-static-html この画面をCSS・画像込みの静的HTMLとして書き出して",
        "tags": ["HTML抽出", "スナップショット", "共有"],
    },
    "stitch-code-to-design": {
        "category": "design",
        "title": "既存コード → Stitch デザイン取り込み",
        "summary": "既存のフロントエンド画面を静的HTML化して Stitch プロジェクトへ取り込み、デザイン編集可能にする。",
        "when": "実装済みの画面を Stitch に取り込んでリデザインしたいとき",
        "prompt": "/stitch-code-to-design この既存画面をStitchプロジェクトへ取り込んで",
        "tags": ["Stitch", "リデザイン", "コード連携"],
    },
    "stitch-upload-to-stitch": {
        "category": "design",
        "title": "ローカル素材の Stitch アップロード",
        "summary": "画像・モックアップ・抽出HTML・DESIGN.md を容量制限を避けて確実に Stitch へアップロード。",
        "when": "手元の参考画像やHTMLを Stitch プロジェクトへ安全にアップしたいとき",
        "prompt": "/stitch-upload-to-stitch この参考画像とHTMLをStitchプロジェクトへアップして",
        "tags": ["Stitch", "アップロード", "アセット"],
    },
    # 6. ブラウザ・PC操作
    "agent-browser": {
        "category": "automation",
        "title": "CLI ブラウザ自動操作（agent-browser）",
        "summary": "AIエージェント向けの高速ブラウザ自動操作 CLI。ページ遷移・入力・スナップショット・スクリーンショット確認を実行。",
        "when": "Web画面の動作確認・フォーム操作・表示検証をCLIから自動実行したいとき",
        "prompt": "/agent-browser このURLを開いて画面表示とボタン動作を確認して",
        "tags": ["ブラウザ自動化", "Playwright", "E2E検証"],
    },
    "cua-driver": {
        "category": "automation",
        "title": "ネイティブGUIアプリ操作（cua-driver）",
        "summary": "Windows / macOS のネイティブアプリをアクセシビリティツリー・メニュー・座標経由で安全に自動操作・検証。",
        "when": "ブラウザ以外のデスクトップアプリを自動操作・状態確認したいとき",
        "prompt": "/cua-driver このデスクトップアプリの画面状態を取得して操作して",
        "tags": ["デスクトップ自動化", "GUI操作", "Windows"],
    },
    "orca-computer-use": {
        "category": "automation",
        "title": "コンピュータ操作ワークフロー（Orca）",
        "summary": "画面認識と入力操作を組み合わせてデスクトップ上の定型操作を進めるコンピュータユース手順。",
        "when": "APIがないGUIアプリの操作を視覚ベースで自動化したいとき",
        "prompt": "/orca-computer-use 画面を確認しながらこのGUI操作手順を実行して",
        "tags": ["Computer Use", "GUI", "自動化"],
    },
    # 7. 画像・音声・創作
    "generate-image": {
        "category": "creative",
        "title": "ComfyUI 対話型画像生成",
        "summary": "ComfyUI API を使い、モデル・LoRA 選定、タグ変換、自動ダウンロードまで対話しながら画像を生成。",
        "when": "ローカル ComfyUI で狙った画風・構図のイラストや画像を生成したいとき",
        "prompt": "/generate-image このイメージに合うモデルとプロンプトでComfyUI画像生成して",
        "tags": ["ComfyUI", "画像生成", "LoRA"],
    },
    "animate": {
        "category": "creative",
        "title": "静止画→動画生成（プロバイダ自動選択）",
        "summary": "音声有無・リップシンク要否・品質/コストに応じて複数プロバイダから最適解を選び、静止画を動画化。",
        "when": "手元のイラストや静止画を自然な動きのショート動画にしたいとき",
        "prompt": "/animate この静止画に自然な動きを付けた動画を作って",
        "tags": ["動画生成", "I2V", "モーション"],
    },
    "compare-styles": {
        "category": "creative",
        "title": "画風A/B一括比較ジェネレータ",
        "summary": "同一シードで同じキャラクターを複数画風・複数モデルで一括生成し、並べてA/B比較できるスキル。",
        "when": "どの画風・LoRAが一番しっくり来るかを同条件で並べて比べたいとき",
        "prompt": "/compare-styles このキャラを3つの画風で同シード一括生成して比較して",
        "tags": ["画風比較", "A/Bテスト", "ComfyUI"],
    },
    "find-lora": {
        "category": "creative",
        "title": "Civitai LoRA 検索・導入",
        "summary": "Civitai から目当ての LoRA を検索し、推奨設定の抽出・ダウンロード・登録までを自動化。",
        "when": "特定の画風や要素を再現する LoRA を探してローカルへ導入したいとき",
        "prompt": "/find-lora この画風に合うLoRAをCivitaiから探して推奨設定をまとめて",
        "tags": ["LoRA", "Civitai", "画像生成"],
    },
    "generate-manga": {
        "category": "creative",
        "title": "縦スクロール4コマ漫画ジェネレータ",
        "summary": "キャラとムードを選び、ストーリー設計→画像生成→縦スクロール配置・吹き出し・擬音まで一気通貫で制作。",
        "when": "アイデアから縦読み4コマ漫画をサクッと形にしたいとき",
        "prompt": "/generate-manga このネタで縦スクロールの4コマ漫画を構成から作って",
        "tags": ["4コマ漫画", "ストーリー", "吹き出し"],
    },
    "generation-report": {
        "category": "creative",
        "title": "画像生成ログ分析レポート",
        "summary": "ローカルの画像生成ログを集計し、キャラ別内訳・パラメータ傾向・成功率をレポート化するスキル。",
        "when": "これまでの生成パラメータ傾向や歩留まりを振り返りたいとき",
        "prompt": "/generation-report 最近の画像生成ログを集計して傾向レポートを出して",
        "tags": ["ログ分析", "レポート", "ComfyUI"],
    },
    "hatch-pet": {
        "category": "creative",
        "title": "アニメーション・ペットスプライト制作",
        "summary": "デスクトップ・エージェント向けのアニメ付きペットスプライトシートを生成・検証・プレビュー・パッケージ化。",
        "when": "動くドット絵・キャラのスプライトシートを規格通りに作りたいとき",
        "prompt": "/hatch-pet このキャラのアニメーション付きスプライトシートを作って検証して",
        "tags": ["スプライト", "ドット絵", "アニメーション"],
    },
    "draw": {
        "category": "creative",
        "title": "お絵描き練習・伴走コンパニオン",
        "summary": "液タブ等で描いた練習絵を受け取り、同じドリルの過去作と比較して成長点と観察コメントを返す伴走スキル。",
        "when": "イラスト練習のドリル結果を過去作と比べて客観的なフィードバックをもらいたいとき",
        "prompt": "/draw today 今日の練習絵を過去作と比べて観察コメントをください",
        "tags": ["お絵描き", "ドリル", "過去作比較"],
    },
    "speak": {
        "category": "creative",
        "title": "Irodori-TTS 音声読み上げ",
        "summary": "ローカルの Irodori-TTS サーバーを自動起動し、通常・感情・ささやき・通信機モード等でテキストを読み上げ。",
        "when": "テキストをローカルTTSで自然な声にして聴きたい・音声化したいとき",
        "prompt": "/speak このセリフを感情モードで読み上げて",
        "tags": ["TTS", "音声読み上げ", "ローカルAI"],
    },
    "voice-drama": {
        "category": "creative",
        "title": "ボイスドラマ台本→一括音声化",
        "summary": "シチュエーション指定から掛け合い台本を自動生成し、Irodori-TTS API で一括音声化するパイプライン。",
        "when": "シチュエーションからショートボイスドラマを台本〜音声までまとめて作りたいとき",
        "prompt": "/voice-drama このシチュエーションでボイスドラマ台本を作って音声化して",
        "tags": ["ボイスドラマ", "台本生成", "TTS"],
    },
}


def read_skill_frontmatter(skill_dir: Path) -> tuple[str, bool]:
    md = skill_dir / "SKILL.md"
    txt = md.read_text(encoding="utf-8", errors="ignore")
    name = skill_dir.name
    manual_only = False
    m = re.match(r"^---\s*\n(.*?)\n---", txt, re.S)
    if m:
        fm = m.group(1)
        mn = re.search(r"^name:\s*(.+)$", fm, re.M)
        if mn:
            name = mn.group(1).strip().strip("\"'")
        if re.search(r"^disable-model-invocation:\s*true", fm, re.M):
            manual_only = True
    return name, manual_only


def main() -> int:
    if not SKILLS_DIR.exists():
        print(f"ERROR: {SKILLS_DIR} not found", file=sys.stderr)
        return 1

    found_dirs = [
        SKILLS_DIR / skill_id
        for skill_id in sorted(SKILL_META.keys())
        if (SKILLS_DIR / skill_id / "SKILL.md").exists()
    ]

    items = []
    for d in found_dirs:
        name, manual_only = read_skill_frontmatter(d)
        meta = SKILL_META[d.name]
        items.append(
            {
                "id": d.name,
                "name": name,
                "command": f"/{d.name}",
                "category": meta["category"],
                "title": meta["title"],
                "summary": meta["summary"],
                "when": meta["when"],
                "prompt": meta["prompt"],
                "tags": meta["tags"],
                "manualOnly": manual_only,
            }
        )

    # Order by CATEGORIES order, then alphabetically by id
    cat_rank = {c["id"]: i for i, c in enumerate(CATEGORIES)}
    items.sort(key=lambda x: (cat_rank.get(x["category"], 99), x["id"]))

    active_cats = {x["category"] for x in items}
    used_categories = [c for c in CATEGORIES if c["id"] == "all" or c["id"] in active_cats]

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "total": len(items),
        "categories": used_categories,
        "skills": items,
    }

    serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

    # Generic local-network leak guard
    leaks = []
    for pat in GENERIC_FORBIDDEN_PATTERNS:
        if re.search(pat, serialized, re.I):
            leaks.append(pat)
    if leaks:
        print(f"LEAK GUARD FAILED! Matched forbidden patterns: {leaks}", file=sys.stderr)
        return 2

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(serialized, encoding="utf-8", newline="\n")
    print(f"OK: Generated {OUT_PATH} with {len(items)} skills (0 leaks).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
