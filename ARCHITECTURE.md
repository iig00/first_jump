# システム構成

## アーキテクチャ図

### 全体図

```mermaid
flowchart LR
    subgraph FirstJump["first_jump/"]
        Application["application"]
        Controls["controls/"]
        Display["display/"]
        Window["window/"]
        Gameplay["gameplay/"]
        Shared["shared definitions"]

        Application -.-> Controls
        Application -.-> Display
        Application -.-> Window
        Application -.-> Gameplay
        Application -.-> Shared

        Display -.-> Gameplay
        Controls -.-> Shared
        Display -.-> Shared
        Window -.-> Shared
        Gameplay -.-> Shared
    end
```

### 詳細図 · shared definitions

```mermaid
flowchart LR
    subgraph FirstJump["first_jump/"]
        Controls["controls/"]
        Gameplay["gameplay/"]
        Display["display/"]
        Window["window/"]
        Application["application"]

        subgraph Shared["shared definitions"]
            Contracts["contracts"]
            Geometry["geometry"]
        end

        Controls -.-> Contracts
        Gameplay -.-> Contracts
        Display -.-> Contracts

        Gameplay -.-> Geometry
        Display -.-> Geometry
        Window -.-> Geometry
        Application -.-> Geometry
    end
```

### 詳細図 · gameplay/

```mermaid
flowchart LR
    subgraph FirstJump["first_jump/"]
        Application["application"]
        Display["display/"]

        subgraph Gameplay["gameplay/"]
            Session["game session"]
            Model["game model"]
            Stage["stage settings"]
            Collision["collision detection"]
            Enemy["enemy behavior"]
        end

        subgraph Shared["shared definitions"]
            Contracts["contracts"]
            Geometry["geometry"]
        end

        Application -.-> Session
        Application -.-> Stage
        Display -.-> Model
        Display -.-> Stage

        Session -.-> Model
        Session -.-> Stage
        Session -.-> Collision
        Session -.-> Enemy
        Session -.-> Contracts
        Session -.-> Geometry
        Stage -.-> Model
        Collision -.-> Stage
        Collision -.-> Model
        Collision -.-> Geometry
        Enemy -.-> Model
    end
```

### 構成要素の説明

- `first_jump/` はゲーム本体のパッケージ。
- `application` はゲームの起動と各構成要素の組み立てを担当する。
- `controls/` は入力機器の状態をゲーム操作に変換し、再開時に入力を同期する。
- `gameplay/` はゲームの進行とルールを扱う。
  - `game session` はゲームの更新と再開を管理する。
  - `game model` はプレイヤー、足場、敵の状態と型を定義する。
  - `stage settings` は足場と敵の配置、物理定数を定義する。
  - `collision detection` は足場への着地と敵への接触を判定する。
  - `enemy behavior` は敵の位置、方向、動作段階を更新する。
- `display/` はゲーム状態を読み取り、ゲーム画面と操作案内を描画する。
- `window/` はウィンドウを管理し、クリック位置を論理座標に変換する。
- `shared definitions` は複数の構成要素が使う定義をまとめる。
  - `contracts` は操作入力と入力機器の型を定義する。
  - `geometry` は論理画面の寸法と矩形を定義する。

## ファイル構成

```text
src/                   # 製品コードの配置先
└── first_jump/        # ゲーム本体。起動、組み立て、共有定義を含む
    ├── controls/      # 操作入力の取得と変換
    ├── gameplay/      # ゲーム進行、ステージ設定、敵の動作、衝突判定
    ├── display/       # ゲーム画面と操作案内の描画
    └── window/        # ウィンドウの操作と座標変換
```
