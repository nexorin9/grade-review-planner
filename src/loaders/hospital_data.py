"""医院自评数据加载器

支持从 JSON/YAML 文件加载医院自评数据，
提供数据验证、合并等功能。
"""

import json
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
import yaml

from src.models.hospital import (
    HospitalData,
    HospitalDataCollection,
    ClauseStatus,
    ClauseAssessment,
)


class HospitalDataLoader:
    """医院自评数据加载器"""

    SUPPORTED_FORMATS = {".json", ".yaml", ".yml"}

    def __init__(self, file_path: str):
        """初始化加载器

        Args:
            file_path: 数据文件路径
        """
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {file_path}")
        if self.file_path.suffix not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"不支持的文件格式: {self.file_path.suffix}，"
                f"支持格式: {self.SUPPORTED_FORMATS}"
            )

    def load(self) -> HospitalData:
        """加载医院自评数据

        Returns:
            HospitalData: 医院自评数据对象

        Raises:
            ValueError: 数据格式错误
        """
        if self.file_path.suffix == ".json":
            return self._load_json()
        else:
            return self._load_yaml()

    def _load_json(self) -> HospitalData:
        """从 JSON 文件加载"""
        with open(self.file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return HospitalData.from_dict(data)

    def _load_yaml(self) -> HospitalData:
        """从 YAML 文件加载"""
        with open(self.file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return HospitalData.from_dict(data)

    @classmethod
    def load_multiple(cls, file_paths: List[str]) -> List[HospitalData]:
        """批量加载多个医院数据文件

        Args:
            file_paths: 文件路径列表

        Returns:
            List[HospitalData]: 医院数据列表
        """
        hospitals = []
        for path in file_paths:
            loader = cls(path)
            hospitals.append(loader.load())
        return hospitals


class HospitalDataValidator:
    """医院自评数据验证器"""

    def __init__(self, hospital_data: HospitalData):
        """初始化验证器

        Args:
            hospital_data: 待验证的医院数据
        """
        self.hospital_data = hospital_data
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def validate(self) -> Tuple[bool, List[str], List[str]]:
        """执行完整验证

        Returns:
            Tuple[bool, List[str], List[str]]: (是否通过, 错误列表, 警告列表)
        """
        self.errors = []
        self.warnings = []

        self._validate_required_fields()
        self._validate_clause_ids()
        self._validate_data_quality()
        self._validate_assessment_coverage()

        return (len(self.errors) == 0, self.errors, self.warnings)

    def _validate_required_fields(self) -> None:
        """验证必填字段"""
        if not self.hospital_data.hospital_id:
            self.errors.append("医院编号不能为空")
        if not self.hospital_data.hospital_name:
            self.errors.append("医院名称不能为空")
        if not self.hospital_data.assessment_date:
            self.errors.append("自评日期不能为空")

    def _validate_clause_ids(self) -> None:
        """验证条款编号唯一性"""
        clause_ids = [c.clause_id for c in self.hospital_data.clauses]
        if len(clause_ids) != len(set(clause_ids)):
            duplicates = [cid for cid in clause_ids if clause_ids.count(cid) > 1]
            self.errors.append(f"条款编号重复: {set(duplicates)}")

    def _validate_data_quality(self) -> None:
        """验证数据质量评分"""
        score = self.hospital_data.data_quality_score
        if score < 0.7:
            self.warnings.append(
                f"数据质量评分较低 ({score:.2f})，建议核实数据准确性"
            )
        elif score > 1.0 or score < 0.0:
            self.errors.append(f"数据质量评分超出有效范围: {score}")

    def _validate_assessment_coverage(self) -> None:
        """验证自评覆盖率"""
        unknown_count = len(self.hospital_data.get_unknown_clauses())
        total_count = len(self.hospital_data.clauses)
        if total_count == 0:
            self.warnings.append("没有任何条款自评数据")
        elif unknown_count / total_count > 0.5:
            self.warnings.append(
                f"有 {unknown_count}/{total_count} 个条款状态未知，"
                "覆盖率偏低"
            )

    def validate_with_standard(
        self,
        standard_clause_ids: List[str]
    ) -> Tuple[bool, List[str], List[str]]:
        """基于评审标准验证数据完整性

        Args:
            standard_clause_ids: 标准文档中的所有条款编号

        Returns:
            Tuple[bool, List[str], List[str]]: (是否通过, 缺失条款列表, 警告列表)
        """
        self.errors = []
        self.warnings = []

        data_clause_ids = {c.clause_id for c in self.hospital_data.clauses}
        standard_ids = set(standard_clause_ids)

        # 检查缺失的条款
        missing = standard_ids - data_clause_ids
        if missing:
            self.warnings.append(f"以下条款缺少自评数据: {sorted(missing)}")

        # 检查多余的条款（标准中不存在的）
        extra = data_clause_ids - standard_ids
        if extra:
            self.warnings.append(f"以下条款编号不在标准中: {sorted(extra)}")

        return (len(self.errors) == 0, list(missing), self.warnings)


def load_hospital_data(file_path: str) -> HospitalData:
    """便捷函数：从文件加载医院自评数据

    Args:
        file_path: 数据文件路径

    Returns:
        HospitalData: 医院自评数据
    """
    loader = HospitalDataLoader(file_path)
    return loader.load()


def validate_hospital_data(
    hospital_data: HospitalData,
    standard_clause_ids: Optional[List[str]] = None
) -> Dict[str, Any]:
    """便捷函数：验证医院自评数据

    Args:
        hospital_data: 待验证数据
        standard_clause_ids: 标准条款编号列表（可选）

    Returns:
        Dict[str, Any]: 验证结果
            - is_valid: bool
            - errors: List[str]
            - warnings: List[str]
            - missing_clauses: List[str] (如有标准)
    """
    validator = HospitalDataValidator(hospital_data)

    if standard_clause_ids:
        is_valid, errors, warnings = validator.validate_with_standard(standard_clause_ids)
        missing = list(set(standard_clause_ids) - {c.clause_id for c in hospital_data.clauses})
    else:
        is_valid, errors, warnings = validator.validate()
        missing = []

    return {
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "missing_clauses": missing,
    }


def merge_hospital_data(
    hospitals: List[HospitalData],
    strategy: str = "override"
) -> HospitalData:
    """合并多个医院的自评数据

    Args:
        hospitals: 医院数据列表
        strategy: 合并策略
            - "override": 后者覆盖前者
            - "keep_first": 保留第一个
            - "aggregate": 聚合（取多数状态）

    Returns:
        HospitalData: 合并后的医院数据
    """
    if not hospitals:
        raise ValueError("没有要合并的医院数据")
    if len(hospitals) == 1:
        return hospitals[0]

    if strategy == "keep_first":
        merged = hospitals[0].model_copy(deep=True)
        for hospital in hospitals[1:]:
            for clause in hospital.clauses:
                existing = merged.get_clause_assessment(clause.clause_id)
                if existing is None:
                    merged.clauses.append(clause.model_copy(deep=True))
        return merged

    elif strategy == "override":
        merged = hospitals[0].model_copy(deep=True)
        for hospital in hospitals[1:]:
            for clause in hospital.clauses:
                existing = merged.get_clause_assessment(clause.clause_id)
                if existing is not None:
                    idx = merged.clauses.index(existing)
                    merged.clauses[idx] = clause.model_copy(deep=True)
                else:
                    merged.clauses.append(clause.model_copy(deep=True))
        return merged

    elif strategy == "aggregate":
        # 按 clause_id 分组，取最多出现的状态
        clause_map: Dict[str, List[ClauseAssessment]] = {}
        for hospital in hospitals:
            for clause in hospital.clauses:
                if clause.clause_id not in clause_map:
                    clause_map[clause.clause_id] = []
                clause_map[clause.clause_id].append(clause)

        merged = hospitals[0].model_copy(deep=True)
        merged.clauses = []
        for clause_id, clauses in clause_map.items():
            # 统计各状态出现次数
            status_counts: Dict[ClauseStatus, int] = {}
            for c in clauses:
                status_counts[c.status] = status_counts.get(c.status, 0) + 1
            # 取最多出现的状态
            majority_status = max(status_counts, key=status_counts.get)
            # 取备注最长的作为参考
            best_clause = max(clauses, key=lambda c: len(c.notes or ""))
            merged.clauses.append(ClauseAssessment(
                clause_id=clause_id,
                status=majority_status,
                notes=best_clause.notes,
            ))
        return merged

    else:
        raise ValueError(f"未知的合并策略: {strategy}")


def get_unmet_clauses(
    hospital_data: HospitalData,
    include_unknown: bool = False
) -> List[ClauseAssessment]:
    """获取所有未达标的条款

    Args:
        hospital_data: 医院自评数据
        include_unknown: 是否包含未知状态的条款

    Returns:
        List[ClauseAssessment]: 未达标条款列表
    """
    unmet = hospital_data.get_unmet_clauses()
    if include_unknown:
        unmet.extend(hospital_data.get_unknown_clauses())
    return unmet


def create_hospital_template() -> HospitalData:
    """创建空白医院自评数据模板

    Returns:
        HospitalData: 空白模板
    """
    return HospitalData(
        hospital_id="H999",
        hospital_name="待自评医院",
        assessment_date="2024-01-01",
        clauses=[],
        data_quality_score=1.0,
        overall_notes="",
    )
