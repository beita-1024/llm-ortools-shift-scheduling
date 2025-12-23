"""解の出力処理"""

from .models import ShiftProblem, ShiftSolution, Assignment, RequestResult
from .constraint_builder import ShiftSolver


def build_solution(problem: ShiftProblem, solver: ShiftSolver) -> ShiftSolution:
    """OR-Toolsの解をShiftSolution形式に変換"""
    
    # 解の状態を取得
    status = solver.get_solution_status()
    
    # 目的関数の値を取得
    objective_score = solver.get_objective_value() if status != "infeasible" else 0
    
    # アサイン情報を取得
    work_assignments = solver.get_work_assignments()
    
    # Assignmentリストを作成
    assignments = []
    for (day_idx, member_idx), work_value in work_assignments.items():
        day_id = solver.day_idx_to_id[day_idx]
        member_id = solver.member_idx_to_id[member_idx]
        assignments.append(
            Assignment(
                day_id=day_id,
                member_id=member_id,
                work=bool(work_value)
            )
        )
    
    # RequestResultリストを作成
    request_results = []
    for request in problem.requests:
        day_idx = solver._get_day_idx(request.day_id)
        member_idx = solver._get_member_idx(request.member_id)
        work_value = work_assignments.get((day_idx, member_idx), 0)
        
        satisfied = False
        if request.type == "must_off":
            # must_off: 休みたい = work == 0 の場合に満たされる
            satisfied = (work_value == 0)
        elif request.type == "prefer_off":
            # prefer_off: 休みたい = work == 0 の場合に満たされる
            satisfied = (work_value == 0)
        elif request.type == "prefer_work":
            # prefer_work: 入りたい = work == 1 の場合に満たされる
            satisfied = (work_value == 1)
        
        request_results.append(
            RequestResult(
                member_id=request.member_id,
                type=request.type,
                day_id=request.day_id,
                satisfied=satisfied,
                reason=request.reason
            )
        )
    
    return ShiftSolution(
        status=status,
        objective_score=objective_score,
        assignments=assignments,
        request_results=request_results
    )

