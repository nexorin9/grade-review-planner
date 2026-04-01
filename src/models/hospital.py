"""医院自评数据模型

定义医院等级评审自评数据的数据结构，包括医院信息、
各条款完成状态、数据质量评分等。
"""

from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ClauseStatus(str, Enum):
    """条款完成状态"""
    MET = "met"                    # 达标
    PARTIALLY_MET = "partially_met"  # 部分达标
    UNMET = "unmet"                # 未达标
    UNKNOWN = "unknown"             # 未知/未评估


class ClauseAssessment(BaseModel):
    """条款自评结果"""
    clause_id: str = Field(..., description="条款编号")
    status: ClauseStatus = Field(..., description="完成状态")
    notes: Optional[str] = Field(None, description="自评备注/说明")
    evidence_refs: List[str] = Field(default_factory=list, description="支撑材料编号列表")
    assessor: Optional[str] = Field(None, description="自评人")
    assessed_at: Optional[str] = Field(None, description="自评时间")

    class Config:
        use_enum_values = True


class HospitalData(BaseModel):
    """医院自评数据"""
    hospital_id: str = Field(..., description="医院编号")
    hospital_name: str = Field(..., description="医院名称")
    assessment_date: str = Field(..., description="自评日期")
    clauses: List[ClauseAssessment] = Field(default_factory=list, description="各条款自评结果")
    data_quality_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="数据质量评分 0-1"
    )
    overall_notes: Optional[str] = Field(None, description="整体自评说明")
    assessor: Optional[str] = Field(None, description="自评负责人")
    contact: Optional[str] = Field(None, description="联系方式")

    def get_clause_status(self, clause_id: str) -> Optional[ClauseStatus]:
        """获取指定条款的状态"""
        for clause in self.clauses:
            if clause.clause_id == clause_id:
                return clause.status
        return None

    def get_clause_assessment(self, clause_id: str) -> Optional[ClauseAssessment]:
        """获取指定条款的自评详情"""
        for clause in self.clauses:
            if clause.clause_id == clause_id:
                return clause
        return None

    def get_clauses_by_status(self, status: ClauseStatus) -> List[ClauseAssessment]:
        """获取指定状态的所有条款"""
        return [c for c in self.clauses if c.status == status]

    def get_met_clauses(self) -> List[ClauseAssessment]:
        """获取所有达标的条款"""
        return self.get_clauses_by_status(ClauseStatus.MET)

    def get_unmet_clauses(self) -> List[ClauseAssessment]:
        """获取所有未达标的条款（包含部分达标）"""
        return [
            c for c in self.clauses
            if c.status in (ClauseStatus.UNMET, ClauseStatus.PARTIALLY_MET)
        ]

    def get_unknown_clauses(self) -> List[ClauseAssessment]:
        """获取所有未评估的条款"""
        return self.get_clauses_by_status(ClauseStatus.UNKNOWN)

    def get_completion_rate(self) -> float:
        """获取已评估条款的完成率（已评估/总条款数）"""
        if not self.clauses:
            return 0.0
        assessed = len([c for c in self.clauses if c.status != ClauseStatus.UNKNOWN])
        return assessed / len(self.clauses)

    def get_met_rate(self) -> float:
        """获取达标率（达标/已评估）"""
        assessed = [c for c in self.clauses if c.status != ClauseStatus.UNKNOWN]
        if not assessed:
            return 0.0
        met = len([c for c in assessed if c.status == ClauseStatus.MET])
        return met / len(assessed)

    def to_dict(self) -> Dict[str, Any]:
        """转为字典格式"""
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HospitalData":
        """从字典创建"""
        return cls(**data)


class HospitalDataCollection(BaseModel):
    """多医院自评数据集（用于对比分析）"""
    hospitals: List[HospitalData] = Field(default_factory=list, description="医院列表")
    collection_date: str = Field(..., description="数据集收集日期")
    description: Optional[str] = Field(None, description="数据集说明")

    def get_hospital(self, hospital_id: str) -> Optional[HospitalData]:
        """获取指定医院数据"""
        for hospital in self.hospitals:
            if hospital.hospital_id == hospital_id:
                return hospital
        return None

    def add_hospital(self, hospital: HospitalData) -> None:
        """添加医院数据"""
        self.hospitals.append(hospital)

    def merge(self, other: "HospitalDataCollection") -> "HospitalDataCollection":
        """合并另一个数据集"""
        combined = HospitalDataCollection(
            hospitals=self.hospitals + other.hospitals,
            collection_date=self.collection_date,
            description=self.description
        )
        return combined
