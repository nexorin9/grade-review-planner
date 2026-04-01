"""评审条款数据模型

定义医院等级评审标准的数据结构，包括条款编号、名称、级别、
前置条款、所需数据项、达标条件等。
"""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ClauseLevel(str, Enum):
    """条款级别"""
    CORE = "core"       # 核心条款（★）
    BASIC = "basic"      # 基本条款（A）
    OPTIONAL = "optional"  # 可选条款（B）


class ClauseItem(BaseModel):
    """条款数据模型"""
    id: str = Field(..., description="条款编号，如 '1.1.1'")
    name: str = Field(..., description="条款名称")
    level: ClauseLevel = Field(..., description="条款级别：core(核心)/basic(基本)/optional(可选)")
    parent_id: Optional[str] = Field(None, description="父条款编号，用于构建条款层级")
    prerequisites: List[str] = Field(default_factory=list, description="前置条款编号列表")
    required_data_items: List[str] = Field(default_factory=list, description="需要的数据项/材料")
    compliance_condition: str = Field(..., description="达标条件描述")
    weight: float = Field(1.0, description="相对工作量权重，用于时间估算")
    category: Optional[str] = Field(None, description="条款分类，如 '医疗质量'、'医院管理' 等")

    class Config:
        use_enum_values = True


class StandardDocument(BaseModel):
    """评审标准文档"""
    title: str = Field(..., description="标准文档标题")
    version: str = Field(..., description="标准版本")
    hospital_level: str = Field(..., description="医院等级，如 '三级甲等'")
    clauses: List[ClauseItem] = Field(default_factory=list, description="条款列表")

    def get_clause(self, clause_id: str) -> Optional[ClauseItem]:
        """获取指定条款"""
        for clause in self.clauses:
            if clause.id == clause_id:
                return clause
        return None

    def get_clauses_by_level(self, level: ClauseLevel) -> List[ClauseItem]:
        """获取指定级别的所有条款"""
        return [c for c in self.clauses if c.level == level]

    def get_root_clauses(self) -> List[ClauseItem]:
        """获取顶级条款（无父条款的条款）"""
        return [c for c in self.clauses if c.parent_id is None]

    def get_child_clauses(self, parent_id: str) -> List[ClauseItem]:
        """获取指定条款的子条款"""
        return [c for c in self.clauses if c.parent_id == parent_id]