"""制約ソルバへの変換処理"""

from typing import Dict, List
from ortools.sat.python import cp_model
from ortools.sat.cp_model_pb2 import CpSolverStatus

from .models import (
    ShiftProblem,
    MemberTotalDaysRange,
    TeamTotalDaysRange,
    DayRequiredStaffRange,
    MemberMaxConsecutiveDays,
    ProjectRequiredManDays,
    MemberMustWorkOnDay,
    Request,
)


class ShiftSolver:
    """シフト最適化問題をOR-Toolsで解くソルバ"""

    def __init__(self, problem: ShiftProblem):
        self.problem = problem
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        
        # 日付IDとインデックスのマッピング
        self.day_id_to_idx: Dict[str, int] = {
            day.id: idx for idx, day in enumerate(problem.days)
        }
        self.day_idx_to_id: Dict[int, str] = {
            idx: day.id for idx, day in enumerate(problem.days)
        }
        
        # メンバーIDとインデックスのマッピング
        self.member_id_to_idx: Dict[str, int] = {
            member.id: idx for idx, member in enumerate(problem.members)
        }
        self.member_idx_to_id: Dict[int, str] = {
            idx: member.id for idx, member in enumerate(problem.members)
        }
        
        # 決定変数: work[day_idx][member_idx]
        # メンバーがその日に勤務してたら1、そうでないなら0
        num_days = len(problem.days)
        num_members = len(problem.members)
        self.work = {}
        for day_idx in range(num_days):
            for member_idx in range(num_members):
                self.work[day_idx, member_idx] = self.model.NewBoolVar(
                    f"work_day{day_idx}_member{member_idx}"
                )
        
        # ソフト制約用の変数
        self.soft_vars: Dict[str, cp_model.IntVar] = {}
        
    def _get_day_idx(self, day_id: str) -> int:
        """日付IDからインデックスを取得"""
        return self.day_id_to_idx[day_id]
    
    def _get_member_idx(self, member_id: str) -> int:
        """メンバーIDからインデックスを取得"""
        return self.member_id_to_idx[member_id]
    
    def _is_weekday(self, day_id: str) -> bool:
        """平日かどうかを判定"""
        day = next(d for d in self.problem.days if d.id == day_id)
        return "weekday" in day.tags
    
    def _is_weekend(self, day_id: str) -> bool:
        """週末かどうかを判定"""
        day = next(d for d in self.problem.days if d.id == day_id)
        return "weekend" in day.tags
    
    def add_hard_constraints(self):
        """ハード制約を追加"""
        # must_offリクエスト: 絶対に休みたい
        for request in self.problem.requests:
            if request.type == "must_off":
                self._add_member_must_off(request)
        
        # 各制約タイプごとに処理
        for constraint in self.problem.constraints:
            if isinstance(constraint, MemberTotalDaysRange):
                self._add_member_total_days_range(constraint)
            elif isinstance(constraint, TeamTotalDaysRange):
                self._add_team_total_days_range(constraint)
            elif isinstance(constraint, DayRequiredStaffRange):
                self._add_day_required_staff_range(constraint)
            elif isinstance(constraint, MemberMaxConsecutiveDays):
                self._add_member_max_consecutive_days(constraint)
            elif isinstance(constraint, ProjectRequiredManDays):
                self._add_project_required_man_days(constraint)
            elif isinstance(constraint, MemberMustWorkOnDay):
                self._add_member_must_work_on_day(constraint)
    
    def _add_member_total_days_range(self, constraint: MemberTotalDaysRange):
        """個人の勤務日数レンジ制約"""
        member_idx = self._get_member_idx(constraint.member_id)
        num_days = len(self.problem.days)
        
        # そのメンバーの総勤務日数
        total_days = sum(
            self.work[day_idx, member_idx] for day_idx in range(num_days)
        )
        
        self.model.Add(total_days >= constraint.min)
        self.model.Add(total_days <= constraint.max)
    
    def _add_team_total_days_range(self, constraint: TeamTotalDaysRange):
        """全メンバー全体の勤務日数レンジ制約"""
        num_days = len(self.problem.days)
        num_members = len(self.problem.members)
        
        # 全メンバー全体の総勤務日数
        total_days = sum(
            self.work[day_idx, member_idx]
            for day_idx in range(num_days)
            for member_idx in range(num_members)
        )
        
        self.model.Add(total_days >= constraint.min)
        self.model.Add(total_days <= constraint.max)
    
    def _add_day_required_staff_range(self, constraint: DayRequiredStaffRange):
        """各日の必要人数レンジ制約"""
        num_members = len(self.problem.members)
        
        # 該当するパターンの日を取得
        target_days = []
        for day in self.problem.days:
            if constraint.day_pattern == "weekday" and self._is_weekday(day.id):
                target_days.append(day.id)
            elif constraint.day_pattern == "weekend" and self._is_weekend(day.id):
                target_days.append(day.id)
        
        # 各日について、必要人数の制約を追加
        for day_id in target_days:
            day_idx = self._get_day_idx(day_id)
            staff_count = sum(
                self.work[day_idx, member_idx] for member_idx in range(num_members)
            )
            self.model.Add(staff_count >= constraint.min)
            self.model.Add(staff_count <= constraint.max)
    
    def _add_member_max_consecutive_days(self, constraint: MemberMaxConsecutiveDays):
        """連勤の上限制約"""
        member_idx = self._get_member_idx(constraint.member_id)
        num_days = len(self.problem.days)
        
        # 連勤の上限をチェック
        # 各開始日について、連続して勤務する日数をチェック
        for start_day_idx in range(num_days):
            # 最大連勤日数分の日をチェック
            consecutive_days = []
            for offset in range(constraint.max + 1):
                if start_day_idx + offset < num_days:
                    consecutive_days.append(
                        self.work[start_day_idx + offset, member_idx]
                    )
            
            # 連続して勤務する日数がmaxを超えないようにする
            # これは、max+1日連続して勤務しないことを意味する
            if len(consecutive_days) == constraint.max + 1:
                # max+1日連続して勤務しない = 少なくとも1日は休む
                self.model.Add(sum(consecutive_days) <= constraint.max)
    
    def _add_project_required_man_days(self, constraint: ProjectRequiredManDays):
        """プロジェクトごとの必要工数制約"""
        num_days = len(self.problem.days)
        
        # そのプロジェクトに所属するメンバーのインデックス
        project_members = [
            idx for idx, member in enumerate(self.problem.members)
            if constraint.project in member.projects
        ]
        
        # プロジェクトの総人日数
        total_man_days = sum(
            self.work[day_idx, member_idx]
            for day_idx in range(num_days)
            for member_idx in project_members
        )
        
        self.model.Add(total_man_days >= constraint.min_man_days)
    
    def _add_member_must_off(self, request: Request):
        """特定日の必須休暇制約"""
        day_idx = self._get_day_idx(request.day_id)
        member_idx = self._get_member_idx(request.member_id)
        self.model.Add(self.work[day_idx, member_idx] == 0)
    
    def _add_member_must_work_on_day(self, constraint: MemberMustWorkOnDay):
        """特定日の必須勤務制約（業務上の制約）
        
        定例MTGや定例会議など、業務上の理由により特定日に必ず勤務する必要がある場合に使用。
        スタッフ個人の要望（prefer_work）とは異なり、ハード制約として扱われる。
        """
        day_idx = self._get_day_idx(constraint.day_id)
        member_idx = self._get_member_idx(constraint.member_id)
        self.model.Add(self.work[day_idx, member_idx] == 1)
    
    def add_soft_constraints(self):
        """ソフト制約（最適化目標）を追加
        
        各ソフト制約に対して、満たされたかどうかを表す中間変数（0/1）を作成します。
        重みはここでは設定せず、set_objective()で適用されます。
        この分離により、重みを変更してもこのメソッドを変更する必要がありません。
        """
        # prefer_off, prefer_workリクエストをソフト制約として追加
        for request in self.problem.requests:
            if request.type in ["prefer_off", "prefer_work"]:
                day_idx = self._get_day_idx(request.day_id)
                member_idx = self._get_member_idx(request.member_id)
                
                # ソフト制約用の変数を作成
                var_name = f"soft_{request.type}_{request.member_id}_{request.day_id}"
                soft_var = self.model.NewBoolVar(var_name)
                self.soft_vars[var_name] = soft_var
                
                if request.type == "prefer_off":
                    # prefer_off: 休みたい = work == 0 の場合にスコア
                    self.model.Add(soft_var == 1).OnlyEnforceIf(
                        self.work[day_idx, member_idx].Not()
                    )
                    self.model.Add(soft_var == 0).OnlyEnforceIf(
                        self.work[day_idx, member_idx]
                    )
                elif request.type == "prefer_work":
                    # prefer_work: 入りたい = work == 1 の場合にスコア
                    self.model.Add(soft_var == 1).OnlyEnforceIf(
                        self.work[day_idx, member_idx]
                    )
                    self.model.Add(soft_var == 0).OnlyEnforceIf(
                        self.work[day_idx, member_idx].Not()
                    )
    
    def set_objective(self):
        """目的関数を設定
        
        add_soft_constraints()で作成した中間変数（0/1）に重みを掛けて、
        その和を最大化する目的関数を設定します。
        """
        # 重み付きスコアを最大化
        weights = self.problem.optimization.weights
        
        objective_terms = []
        for var_name, soft_var in self.soft_vars.items():
            # var_nameからリクエストタイプを抽出
            if "prefer_off" in var_name:
                weight = weights.get("prefer_off", 0)
            elif "prefer_work" in var_name:
                weight = weights.get("prefer_work", 0)
            else:
                weight = 0
            
            if weight > 0:
                objective_terms.append(soft_var * weight)
        
        if objective_terms:
            self.model.Maximize(sum(objective_terms))
    
    def solve(self) -> CpSolverStatus:
        """問題を解く"""
        # 制約を追加
        self.add_hard_constraints()
        self.add_soft_constraints()
        self.set_objective()
        
        # 解を求める
        status = self.solver.Solve(self.model)
        return status
    
    def get_solution_status(self) -> str:
        """解の状態を取得"""
        status = self.solver.Solve(self.model)
        if status == cp_model.OPTIMAL:
            return "optimal"
        elif status == cp_model.FEASIBLE:
            return "feasible"
        elif status == cp_model.INFEASIBLE:
            return "infeasible"
        else:
            return "unknown"
    
    def get_objective_value(self) -> int:
        """目的関数の値を取得"""
        return int(self.solver.ObjectiveValue())
    
    def get_work_assignments(self) -> Dict[tuple[int, int], int]:
        """勤務アサインを取得"""
        assignments = {}
        num_days = len(self.problem.days)
        num_members = len(self.problem.members)
        
        for day_idx in range(num_days):
            for member_idx in range(num_members):
                value = self.solver.Value(self.work[day_idx, member_idx])
                assignments[(day_idx, member_idx)] = value
        
        return assignments

