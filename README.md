## 前提環境

- Python: **3.11**
- パッケージ管理: **Poetry**
- LLM API: **OpenAI API**（`OPENAI_API_KEY` が必要）


## セットアップ

1. **リポジトリをクローン**

```bash
git clone <このリポジトリのURL>
cd llm-ortools-shift-scheduling
```

2. **Poetry のインストール（未導入の場合）**

```bash
curl -sSL https://install.poetry.org | python3 -
# もしくは
pip install poetry
```

3. **依存関係のインストール**

```bash
poetry install
```

4. **OpenAI API キーの設定**

`.env` などで `OPENAI_API_KEY` を設定してください（`langchain-openai` が参照します）。

例:

```bash
echo "OPENAI_API_KEY=sk-xxxx" > .env
```
