<p align="center">
  <img src="assets/brand/potato-box-mark.svg" width="112" height="112" alt="potato box ロゴ">
</p>

<h1 align="center">potato box</h1>

<p align="center"><strong>資料を検査可能なナレッジベースへ変換する、ローカル優先の AI ワークスペース。</strong></p>

<p align="center">Based on <a href="https://github.com/nashsu/llm_wiki">LLM Wiki</a> by Yong Su (GPL-3.0).</p>

<p align="center">
  <a href="https://github.com/potatohoney-p/potato_wiki_box/actions/workflows/ci.yml"><img alt="CI ステータス" src="https://github.com/potatohoney-p/potato_wiki_box/actions/workflows/ci.yml/badge.svg?branch=main"></a>
</p>

<p align="center"><a href="README.md">English</a> | <a href="README_KO.md">한국어</a> | <a href="README_CN.md">中文</a> | 日本語</p>

<p align="center">
  <img src="assets/readme/potato-box-cover.jpg" alt="文書とナレッジノードを接続するモジュール式 potato box">
</p>

potato box は文書を取り込み、構造化された Markdown ページ、リンク、出典を維持します。検索、レビュー、Knowledge Health、バックアップと復元を備え、プロジェクトは Git、Obsidian、一般的な Markdown ツールでそのまま利用できます。

## LLM Wiki との関係

potato box は Yong Su による [LLM Wiki](https://github.com/nashsu/llm_wiki)（GPL-3.0）の改変版です。LLM Wiki v0.4.24（コミット `d0437e8`、2026-06-16）を起点とし、上流のコミット履歴をすべて保持しています。v0.4.24 以降の上流の変更は取り込まれていません。コードの大部分は上流の成果です。変更内容、計測方法、コミットごとの記録は [docs/DIFFERENCES_FROM_UPSTREAM.md](docs/DIFFERENCES_FROM_UPSTREAM.md) を参照してください。

![potato box ナレッジグラフ](assets/readme/workspace-graph.png)

## 主な機能

- 永続化された取り込みキュー、クラッシュ復旧、差分キャッシュ、ソース監視
- PDF/Office のテキスト・画像抽出と任意の画像キャプション
- Markdown、YAML frontmatter、wikilink、出典追跡
- キーワード、グラフ、任意の LanceDB ベクトル検索
- Deep Research、Review、Lint、Knowledge Health
- ZIP バックアップ、新規フォルダーへの安全な復元、秘匿化された診断出力
- トークン必須の localhost API、MCP Server、ブラウザークリッパー

![potato box ナレッジワークフロー](assets/readme/knowledge-loop.svg)

## 開発開始

まだリリースは公開されていません。リポジトリにタグはなく、[Releases ページ](https://github.com/potatohoney-p/potato_wiki_box/releases)も空のため、現時点ではソースからビルドする必要があります。

Node.js 22 以降、Rust stable、`protoc`、OS ごとの [Tauri 2 前提条件](https://v2.tauri.app/start/prerequisites/)が必要です。

```bash
npm ci
npm ci --prefix mcp-server
npm run mcp:build
npm run tauri dev
```

`npm ci --prefix mcp-server` は必須です。`npm run build` は同梱の MCP Server もコンパイルするため、その依存関係がないと失敗します。

初めて `npm run tauri dev` または `cargo test` を実行する前と、`mcp-server/src/` を変更した後には `npm run mcp:build` を実行してください。`src-tauri/tauri.conf.json` は `mcp-server/dist/index.js` をリソースとして同梱し、リソースファイルがないと Tauri のビルドスクリプトは停止します。このファイルはビルドで生成され、Git には含まれません。`npm run tauri dev` は Rust のコンパイル前に Vite（`npm run dev`）だけを起動するため、このファイルを作りません。`npm run build`、`npm test`、`npm run tauri build` はこのファイルを作ります。

リリースビルド：

```bash
npm run build
npm run tauri build
```

## セキュリティ

ローカル API は `127.0.0.1` のみに bind しますが、`X-Potato-Box-Token` または Bearer token を必須とします。公開プロジェクト ID は UUID で、別名は `current` のみです。ファイルシステムパスは API ID として受け付けません。

## ドキュメント

- [Architecture](docs/ARCHITECTURE.md)
- [Local API reference](docs/API.md)
- [Threat model](docs/THREAT_MODEL.md)
- [Privacy](docs/PRIVACY.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)

## ライセンスと由来

potato box は GNU GPL v3.0 only で配布されます。LLM Wiki の改変版であり、元の著作権表示は `LLM Wiki — Copyright (C) 2024-2026 Yong Su` です。改変部分は Copyright (C) 2026 potato box contributors です。全文は [LICENSE](LICENSE)、保持すべき由来と第三者表記は [NOTICE](NOTICE) を参照してください。
