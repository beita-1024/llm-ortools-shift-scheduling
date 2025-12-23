"""LLM変換モジュール"""

import json
import os
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

from .prompts import build_prompt
from .models import ShiftProblem



# 環境変数を読み込み
load_dotenv()


class LLMConverter:
    """自然言語からJSON形式のDSLに変換するクラス"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-5-mini"):
        """LLMConverterを初期化
        
        Args:
            api_key: OpenAI APIキー（Noneの場合は環境変数OPENAI_API_KEYを使用）
            model: 使用するモデル名
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI APIキーが設定されていません。環境変数OPENAI_API_KEYを設定するか、api_key引数を指定してください。")
        
        # api_keyが提供された場合は環境変数に設定（ChatOpenAIは環境変数から自動読み込み）
        if api_key:
            os.environ["OPENAI_API_KEY"] = api_key
        
        # ChatOpenAIを初期化（temperature=0で安定出力）
        self.llm = ChatOpenAI(model=model, temperature=0)
        self.model = model
    
    def convert_to_json(self, constraints_text: str) -> dict:
        """自然言語の制約をJSON形式に変換
        
        Args:
            constraints_text: 自然言語で記述された制約
        
        Returns:
            JSON形式の辞書
        
        Raises:
            ValueError: JSONのパースに失敗した場合
            Exception: API呼び出しに失敗した場合
        """
        # プロンプトを構築
        prompt = build_prompt(constraints_text)
        
        try:
            # ChatOpenAIでAPIを呼び出す
            messages = [
                SystemMessage(content="あなたは自然言語をJSON形式に変換する専門家です。正確なJSONのみを出力してください。"),
                HumanMessage(content=prompt)
            ]
            response = self.llm.invoke(messages)
            
            # レスポンスからJSONを抽出
            content = str(response.content).strip()
            
            # JSONコードブロックを除去（もしあれば）
            if content.startswith("```json"):
                content = content[7:]  # "```json"を除去
            if content.startswith("```"):
                content = content[3:]  # "```"を除去
            if content.endswith("```"):
                content = content[:-3]  # 末尾の"```"を除去
            content = content.strip()
            
            # JSONをパース
            try:
                json_data = json.loads(content)
                return json_data
            except json.JSONDecodeError as e:
                raise ValueError(f"JSONのパースに失敗しました: {e}\nレスポンス内容: {content}")
        
        except Exception as e:
            raise Exception(f"LLM API呼び出しに失敗しました: {e}")
    
    def convert_to_problem(self, constraints_text: str) -> ShiftProblem:
        """自然言語の制約をShiftProblemに変換
        
        Args:
            constraints_text: 自然言語で記述された制約
        
        Returns:
            ShiftProblemオブジェクト
        
        Raises:
            ValueError: JSONのパースまたはバリデーションに失敗した場合
            Exception: API呼び出しに失敗した場合
        """
        json_data = self.convert_to_json(constraints_text)
        
        try:
            problem = ShiftProblem(**json_data)
            return problem
        except Exception as e:
            raise ValueError(f"ShiftProblemのバリデーションに失敗しました: {e}\nJSONデータ: {json.dumps(json_data, indent=2, ensure_ascii=False)}")

