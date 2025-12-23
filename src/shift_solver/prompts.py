"""LLM用のプロンプト定義"""

PROMPT_TEMPLATE = """以下の自然言語で記述されたシフト制約を、JSON形式に変換してください。

制約の内容を正確に理解し、以下のJSONスキーマに従って出力してください。

JSONスキーマ:
{{
  "period": {{
    "start": "YYYY-MM-DD",
    "end": "YYYY-MM-DD"
  }},
  "days": [
    {{
      "id": "YYYY-MM-DD",
      "weekday": "Mon|Tue|Wed|Thu|Fri|Sat|Sun",
      "tags": ["weekday"|"weekend"|"holiday"]
    }}
  ],
  "members": [
    {{
      "id": "member_id",
      "name": "名前",
      "projects": ["プロジェクト名"]
    }}
  ],
  "requests": [
    {{
      "member_id": "member_id",
      "type": "must_off|prefer_off|prefer_work",
      "day_id": "YYYY-MM-DD",
      "reason": "理由（オプション）"
    }}
  ],
  "constraints": [
    {{
      "type": "member_total_days_range",
      "member_id": "member_id",
      "min": 数値,
      "max": 数値
    }},
    {{
      "type": "team_total_days_range",
      "min": 数値,
      "max": 数値
    }},
    {{
      "type": "day_required_staff_range",
      "day_pattern": "weekday|weekend",
      "min": 数値,
      "max": 数値
    }},
    {{
      "type": "member_max_consecutive_days",
      "member_id": "member_id",
      "max": 数値
    }},
    {{
      "type": "project_required_man_days",
      "project": "プロジェクト名",
      "min_man_days": 数値
    }},
    {{
      "type": "member_must_work_on_day",
      "member_id": "member_id",
      "day_id": "YYYY-MM-DD",
      "label": "ラベル（オプション）"
    }}
  ],
  "optimization": {{
    "type": "weighted_requests",
    "weights": {{
      "prefer_off": 数値,
      "prefer_work": 数値
    }}
  }}
}}

制約の説明:
- must_off: 絶対に休みたい（ハード制約）
- prefer_off: できれば休みたい（ソフト制約）
- prefer_work: できれば入りたい（ソフト制約）
- member_total_days_range: 個人の勤務日数レンジ
- team_total_days_range: 全メンバー全体の勤務日数レンジ
- day_required_staff_range: 各日の必要人数レンジ
- member_max_consecutive_days: 連勤の上限
- project_required_man_days: プロジェクトごとの必要工数
- member_must_work_on_day: 特定日の必須勤務

自然言語の制約:
{constraints_text}

JSON形式で出力してください。JSON以外のテキストは含めないでください。
"""


def build_prompt(constraints_text: str) -> str:
    """プロンプトを構築
    
    Args:
        constraints_text: 自然言語で記述された制約
    
    Returns:
        構築されたプロンプト
    """
    return PROMPT_TEMPLATE.format(constraints_text=constraints_text)

