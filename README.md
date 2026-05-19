# gpt-image-creator

OpenAI `gpt-image-1` を使う、ローカル個人用の画像生成 Web アプリ。

## 注意（課金）

OpenAI の画像生成 API は**有料（トークンベースの従量課金）**です。単価は
モデル・バージョンで変わるため、利用前に必ず公式の価格ページで確認して
ください。本アプリにコスト制御機能はありません。

## セットアップ

```
python3 -m pip install -r requirements.txt
cp .env.example .env
# .env を編集して OPENAI_API_KEY を設定
```

> macOS でシステム Python が externally-managed の場合は仮想環境を使う:
> `python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt`

## 起動

```
uvicorn main:app
```

仮想環境を使う場合は `.venv/bin/uvicorn main:app`。
ブラウザで http://127.0.0.1:8000 を開く。

## 使い方

プロンプトを入力し、サイズ・品質・枚数を選んで「生成」。生成画像は
`output/` に PNG 保存され、`output/gallery.json` に履歴が記録されます。
履歴は画面下部のギャラリーに新しい順で表示されます。

## テスト

```
python3 -m pytest -q
```

仮想環境を使う場合は `.venv/bin/python -m pytest -q`。
テストは OpenAI API を呼びません（全てモック。課金なし）。

## 手動スモークテスト（実 API・課金あり）

1. `.env` に有効な `OPENAI_API_KEY` を設定
2. `uvicorn main:app` で起動
3. ブラウザで簡単なプロンプト（例: `a red apple`）を枚数 1・品質 low で生成
4. 画像が表示され、`output/` にファイルと `gallery.json` が作られることを確認
