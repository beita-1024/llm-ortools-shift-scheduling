"""Pydantic models for shift optimization DSL."""

from typing import Literal, Union
from pydantic import BaseModel, Field


# ===== 入力DSL用のモデル =====

class Period(BaseModel):
    """期間の定義"""
    start: str = Field(..., description="開始日 (YYYY-MM-DD)")
    end: str = Field(..., description="終了日 (YYYY-MM-DD)")


class Day(BaseModel):
    """日の定義"""
    id: str = Field(..., description="日付ID (YYYY-MM-DD)")
    weekday: str = Field(..., description="曜日 (Mon, Tue, Wed, Thu, Fri, Sat, Sun)")
    tags: list[str] = Field(default_factory=list, description="タグ (weekday, weekend, holiday等)")


class Member(BaseModel):
    """スタッフの定義"""
    id: str = Field(..., description="スタッフID")
    name: str = Field(..., description="スタッフ名")
    projects: list[str] = Field(default_factory=list, description="所属プロジェクト")


class Request(BaseModel):
    """スタッフの要望"""
    member_id: str = Field(..., description="スタッフID")
    type: Literal["must_off", "prefer_off", "prefer_work"] = Field(..., description="要望の種類")
    day_id: str = Field(..., description="日付ID")
    reason: str | None = Field(None, description="理由（オプション）")


# ===== 制約タイプのモデル =====

class MemberTotalDaysRange(BaseModel):
    """個人の勤務日数レンジ"""
    type: Literal["member_total_days_range"] = "member_total_days_range"
    member_id: str = Field(..., description="スタッフID")
    min: int = Field(..., description="最小勤務日数")
    max: int = Field(..., description="最大勤務日数")


class TeamTotalDaysRange(BaseModel):
    """全メンバー全体の勤務日数レンジ"""
    type: Literal["team_total_days_range"] = "team_total_days_range"
    min: int = Field(..., description="最小勤務日数")
    max: int = Field(..., description="最大勤務日数")


class DayRequiredStaffRange(BaseModel):
    """各日の必要人数レンジ"""
    type: Literal["day_required_staff_range"] = "day_required_staff_range"
    day_pattern: Literal["weekday", "weekend"] = Field(..., description="日パターン")
    min: int = Field(..., description="最小人数")
    max: int = Field(..., description="最大人数")


class MemberMaxConsecutiveDays(BaseModel):
    """連勤の上限"""
    type: Literal["member_max_consecutive_days"] = "member_max_consecutive_days"
    member_id: str = Field(..., description="スタッフID")
    max: int = Field(..., description="最大連勤日数")


class ProjectRequiredManDays(BaseModel):
    """プロジェクトごとの必要工数"""
    type: Literal["project_required_man_days"] = "project_required_man_days"
    project: str = Field(..., description="プロジェクト名")
    min_man_days: int = Field(..., description="最小人日数")


class MemberMustWorkOnDay(BaseModel):
    """特定日の必須勤務"""
    type: Literal["member_must_work_on_day"] = "member_must_work_on_day"
    member_id: str = Field(..., description="スタッフID")
    day_id: str = Field(..., description="日付ID")
    label: str | None = Field(None, description="ラベル（オプション）")


# 制約のUnion型
Constraint = Union[
    MemberTotalDaysRange,
    TeamTotalDaysRange,
    DayRequiredStaffRange,
    MemberMaxConsecutiveDays,
    ProjectRequiredManDays,
    MemberMustWorkOnDay,
]


class Optimization(BaseModel):
    """最適化の設定"""
    type: Literal["weighted_requests"] = "weighted_requests"
    weights: dict[str, int] = Field(..., description="重み設定 (prefer_off, prefer_work等)")


class ShiftProblem(BaseModel):
    """シフト最適化問題の全体"""
    period: Period = Field(..., description="期間")
    days: list[Day] = Field(..., description="日のリスト")
    members: list[Member] = Field(..., description="スタッフのリスト")
    requests: list[Request] = Field(default_factory=list, description="要望のリスト")
    constraints: list[Constraint] = Field(default_factory=list, description="制約のリスト")
    optimization: Optimization = Field(..., description="最適化設定")


# ===== 出力用のモデル =====

class Assignment(BaseModel):
    """アサイン情報"""
    day_id: str = Field(..., description="日付ID")
    member_id: str = Field(..., description="スタッフID")
    work: bool = Field(..., description="勤務するかどうか")


class RequestResult(BaseModel):
    """要望の結果"""
    member_id: str = Field(..., description="スタッフID")
    type: Literal["must_off", "prefer_off", "prefer_work"] = Field(..., description="要望の種類")
    day_id: str = Field(..., description="日付ID")
    satisfied: bool = Field(..., description="満たされたかどうか")
    reason: str | None = Field(None, description="理由（オプション）")


class ShiftSolution(BaseModel):
    """シフト最適化の解"""
    status: Literal["optimal", "feasible", "infeasible"] = Field(..., description="解の状態")
    objective_score: int = Field(..., description="目的関数のスコア")
    assignments: list[Assignment] = Field(..., description="アサイン情報のリスト")
    request_results: list[RequestResult] = Field(..., description="要望の結果のリスト")

