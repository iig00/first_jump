---
name: edit-plan
description: plans編集を行う。docs/plans 配下で機能や変更の計画を作り、仕様、設計、実装・検証の指示、作業状況をそろえる。既存の計画を編集する場合は最新の plan を対象とする。 ARCHITECTURE.md の作成・編集にも使う。
---

# plans編集

## planの構成

`docs/plans/<通し番号>_<計画タイトル>/` に、`spec.md`、`design.md`、`status.md` と `exec-prompt/` を置く。

テストコード以外の確認手順が必要な場合は、`noncode-test/` にテストの実行方法を記述する。

## 最新planの編集

1. `docs/plans/` で通し番号が最大の plan を特定し、そのplanを最新のplanとする
2. 最新のplanのみを編集する。
3. 最新のplanのみを参照する。  
    planを超えて参照を行う場合にはdocs/references/に資料を置き、planの中では参照するのみとする。

## 参照先

[plan作成](assets/create-plan.md):create-plan.md\
[仕様作成](assets/spec.md):spec.md\
[設計書作成](assets/design.md):design.md\
[実装指示書作成](assets/exec-prompt.md):exec-prompt.md\
[作業状況表作成](assets/status.md):status.md\
[テストの実行方法](assets/noncode-test.md):noncode-test.md\
[アーキテクチャ文書の作成・編集](assets/architecture.md)

## docsディレクトリ構成

docs/                          # 実装計画と参考資料
├── plans/                     # 実装計画ごとのディレクトリ
│   ├── 1_firstplan/           # 過去の実装計画の例
│   └── 2_plantitle/           # 最新の実装計画の例（通し番号_計画タイトル）
│       ├── spec.md            # 製品・機能の仕様
│       ├── design.md          # 設計方針と技術的な判断
│       ├── status.md           # 現在地、各工程の状態、検証結果
│       ├── noncode-test/      # テストコード以外の確認手順
│       └── exec-prompt/       # 実装指示のためのプロンプト
│           ├── active/       # 未完了のプロンプト
│           │   └── 1_prompttitle.md
│           └── completed/    # 完了したプロンプト
└── references/                # 外部資料・技術資料

