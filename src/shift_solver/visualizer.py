"""結果描画モジュール"""

import pandas as pd
from typing import Optional
from .models import ShiftSolution, ShiftProblem


def visualize_shift_table(
    solution: ShiftSolution,
    problem: ShiftProblem,
    use_pandas: bool = True
) -> pd.DataFrame | str:
    """シフト表を可視化
    
    Args:
        solution: シフト最適化の解
        problem: 元の問題
        use_pandas: pandas DataFrameを使用するか、文字列で返すか
    
    Returns:
        pandas DataFrameまたは文字列形式の表
    """
    # 日ごとのアサインを集計
    assignments_by_day = {}
    for day in problem.days:
        day_assignments = [
            assignment for assignment in solution.assignments
            if assignment.day_id == day.id and assignment.work
        ]
        member_names = [
            next(m.name for m in problem.members if m.id == assignment.member_id)
            for assignment in day_assignments
        ]
        assignments_by_day[day.id] = {
            "date": day.id,
            "weekday": day.weekday,
            "members": member_names
        }
    
    # DataFrameを作成
    data = []
    for day in problem.days:
        day_info = assignments_by_day[day.id]
        data.append({
            "日付": day_info["date"],
            "曜日": day_info["weekday"],
            "配置メンバー": ", ".join(day_info["members"]) if day_info["members"] else "なし"
        })
    
    df = pd.DataFrame(data)
    
    if use_pandas:
        return df
    else:
        # 文字列形式で返す
        return df.to_string(index=False)


def print_shift_summary(solution: ShiftSolution, problem: ShiftProblem):
    """シフト表のサマリーを表示"""
    print("=" * 50)
    print("シフト最適化結果")
    print("=" * 50)
    print(f"状態: {solution.status}")
    print(f"目的関数スコア: {solution.objective_score}")
    print()
    
    # 要望の結果
    print("要望の結果:")
    for req_result in solution.request_results:
        status_icon = "✅" if req_result.satisfied else "❌"
        member_name = next(
            m.name for m in problem.members if m.id == req_result.member_id
        )
        reason_text = f" ({req_result.reason})" if req_result.reason else ""
        print(f"  {status_icon} {member_name}: {req_result.type} on {req_result.day_id}{reason_text}")
    print()
    
    # 個人の勤務日数
    print("個人の勤務日数:")
    for member in problem.members:
        work_days = sum(
            1 for assignment in solution.assignments
            if assignment.member_id == member.id and assignment.work
        )
        print(f"  {member.name}: {work_days}日")
    print()
    
    # 全メンバー全体の勤務日数
    total_days = sum(1 for assignment in solution.assignments if assignment.work)
    print(f"全メンバー全体: {total_days}人日")

