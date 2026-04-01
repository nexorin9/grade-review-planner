"""医院自评数据模块测试"""

import json
import pytest
from pathlib import Path
from src.models.hospital import (
    ClauseStatus,
    ClauseAssessment,
    HospitalData,
    HospitalDataCollection,
)
from src.loaders.hospital_data import (
    HospitalDataLoader,
    load_hospital_data,
    validate_hospital_data,
    merge_hospital_data,
    get_unmet_clauses,
    create_hospital_template,
)
from src.loaders.hospital_data import HospitalDataValidator


class TestClauseAssessment:
    """条款自评结果测试"""

    def test_create_clause_assessment(self):
        """测试创建条款自评结果"""
        clause = ClauseAssessment(
            clause_id="1.1",
            status=ClauseStatus.MET,
            notes="测试备注",
        )
        assert clause.clause_id == "1.1"
        assert clause.status == ClauseStatus.MET
        assert clause.notes == "测试备注"

    def test_clause_status_enum(self):
        """测试条款状态枚举"""
        assert ClauseStatus.MET.value == "met"
        assert ClauseStatus.PARTIALLY_MET.value == "partially_met"
        assert ClauseStatus.UNMET.value == "unmet"
        assert ClauseStatus.UNKNOWN.value == "unknown"


class TestHospitalData:
    """医院自评数据测试"""

    def test_create_hospital_data(self):
        """测试创建医院自评数据"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.UNMET),
            ],
        )
        assert hospital.hospital_id == "H001"
        assert len(hospital.clauses) == 2

    def test_get_clause_status(self):
        """测试获取条款状态"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.PARTIALLY_MET),
            ],
        )
        assert hospital.get_clause_status("1.1") == ClauseStatus.MET
        assert hospital.get_clause_status("1.2") == ClauseStatus.PARTIALLY_MET
        assert hospital.get_clause_status("9.9") is None

    def test_get_clause_assessment(self):
        """测试获取条款详情"""
        clause = ClauseAssessment(
            clause_id="1.1",
            status=ClauseStatus.MET,
            notes="测试",
        )
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[clause],
        )
        result = hospital.get_clause_assessment("1.1")
        assert result is not None
        assert result.clause_id == "1.1"
        assert result.notes == "测试"

    def test_get_met_clauses(self):
        """测试获取达标条款"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.UNMET),
                ClauseAssessment(clause_id="1.3", status=ClauseStatus.MET),
            ],
        )
        met = hospital.get_met_clauses()
        assert len(met) == 2
        assert all(c.status == ClauseStatus.MET for c in met)

    def test_get_unmet_clauses(self):
        """测试获取未达标条款（包含部分达标）"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.UNMET),
                ClauseAssessment(clause_id="1.3", status=ClauseStatus.PARTIALLY_MET),
            ],
        )
        unmet = hospital.get_unmet_clauses()
        assert len(unmet) == 2
        assert {c.clause_id for c in unmet} == {"1.2", "1.3"}

    def test_get_completion_rate(self):
        """测试完成率计算"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.UNMET),
                ClauseAssessment(clause_id="1.3", status=ClauseStatus.UNKNOWN),
            ],
        )
        # 3个条款，2个已评估，完成率=2/3
        assert abs(hospital.get_completion_rate() - 2/3) < 0.01

    def test_get_met_rate(self):
        """测试达标率计算"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.UNMET),
            ],
        )
        # 已评估2个，达标1个，达标率=1/2
        assert abs(hospital.get_met_rate() - 0.5) < 0.01

    def test_to_dict_from_dict(self):
        """测试字典序列化/反序列化"""
        original = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
            ],
            data_quality_score=0.95,
        )
        d = original.to_dict()
        restored = HospitalData.from_dict(d)
        assert restored.hospital_id == original.hospital_id
        assert len(restored.clauses) == len(original.clauses)


class TestHospitalDataLoader:
    """医院数据加载器测试"""

    @pytest.fixture
    def sample_data_file(self, tmp_path):
        """创建临时测试数据文件"""
        data = {
            "hospital_id": "H002",
            "hospital_name": "测试医院2",
            "assessment_date": "2024-02-01",
            "clauses": [
                {"clause_id": "2.1", "status": "met", "notes": "良好"},
                {"clause_id": "2.2", "status": "partially_met"},
            ],
            "data_quality_score": 0.88,
        }
        file_path = tmp_path / "test_hospital.json"
        file_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return str(file_path)

    def test_load_json(self, sample_data_file):
        """测试加载 JSON 文件"""
        loader = HospitalDataLoader(sample_data_file)
        hospital = loader.load()
        assert hospital.hospital_id == "H002"
        assert hospital.hospital_name == "测试医院2"
        assert len(hospital.clauses) == 2

    def test_load_invalid_format(self, tmp_path):
        """测试不支持格式"""
        file_path = tmp_path / "test.txt"
        file_path.write_text("test")
        with pytest.raises(ValueError, match="不支持的文件格式"):
            HospitalDataLoader(str(file_path))

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        with pytest.raises(FileNotFoundError):
            HospitalDataLoader("nonexistent.json")


class TestHospitalDataValidator:
    """医院数据验证器测试"""

    def test_validate_valid_data(self):
        """测试验证有效数据"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.MET),
            ],
            data_quality_score=0.9,
        )
        validator = HospitalDataValidator(hospital)
        is_valid, errors, warnings = validator.validate()
        assert is_valid
        assert len(errors) == 0

    def test_validate_missing_required_fields(self):
        """测试缺少必填字段"""
        hospital = HospitalData(
            hospital_id="",
            hospital_name="",
            assessment_date="2024-01-15",
            clauses=[],
        )
        validator = HospitalDataValidator(hospital)
        is_valid, errors, warnings = validator.validate()
        assert not is_valid
        assert any("医院编号不能为空" in e for e in errors)

    def test_validate_duplicate_clause_ids(self):
        """测试重复条款编号"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
            ],
        )
        validator = HospitalDataValidator(hospital)
        is_valid, errors, warnings = validator.validate()
        assert not is_valid
        assert any("条款编号重复" in e for e in errors)

    def test_validate_with_standard(self):
        """测试基于标准验证"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                # 缺少 1.2, 1.3
            ],
        )
        validator = HospitalDataValidator(hospital)
        is_valid, missing, warnings = validator.validate_with_standard(
            ["1.1", "1.2", "1.3"]
        )
        assert "1.2" in missing
        assert "1.3" in missing


class TestMergeHospitalData:
    """医院数据合并测试"""

    def test_merge_keep_first(self):
        """测试保留第一个策略"""
        h1 = HospitalData(
            hospital_id="H001",
            hospital_name="医院1",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.UNMET),
            ],
        )
        h2 = HospitalData(
            hospital_id="H002",
            hospital_name="医院2",
            assessment_date="2024-01-16",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.UNMET),
                ClauseAssessment(clause_id="1.3", status=ClauseStatus.MET),
            ],
        )
        merged = merge_hospital_data([h1, h2], strategy="keep_first")
        # 1.1 应保留 h1 的状态
        assert merged.get_clause_status("1.1") == ClauseStatus.MET
        # 1.2 来自 h1
        assert merged.get_clause_status("1.2") == ClauseStatus.UNMET
        # 1.3 来自 h2
        assert merged.get_clause_status("1.3") == ClauseStatus.MET

    def test_merge_override(self):
        """测试覆盖策略"""
        h1 = HospitalData(
            hospital_id="H001",
            hospital_name="医院1",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
            ],
        )
        h2 = HospitalData(
            hospital_id="H002",
            hospital_name="医院2",
            assessment_date="2024-01-16",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.UNMET),
            ],
        )
        merged = merge_hospital_data([h1, h2], strategy="override")
        # 1.1 应被 h2 覆盖
        assert merged.get_clause_status("1.1") == ClauseStatus.UNMET

    def test_merge_empty(self):
        """测试空列表"""
        with pytest.raises(ValueError):
            merge_hospital_data([], strategy="keep_first")


class TestGetUnmetClauses:
    """获取未达标条款测试"""

    def test_get_unmet_clauses_with_unknown(self):
        """测试包含未知状态"""
        hospital = HospitalData(
            hospital_id="H001",
            hospital_name="测试医院",
            assessment_date="2024-01-15",
            clauses=[
                ClauseAssessment(clause_id="1.1", status=ClauseStatus.MET),
                ClauseAssessment(clause_id="1.2", status=ClauseStatus.UNMET),
                ClauseAssessment(clause_id="1.3", status=ClauseStatus.UNKNOWN),
            ],
        )
        unmet = get_unmet_clauses(hospital, include_unknown=False)
        assert len(unmet) == 1
        assert unmet[0].clause_id == "1.2"

        unmet_with_unknown = get_unmet_clauses(hospital, include_unknown=True)
        assert len(unmet_with_unknown) == 2


class TestCreateHospitalTemplate:
    """创建医院模板测试"""

    def test_create_template(self):
        """测试创建空白模板"""
        template = create_hospital_template()
        assert template.hospital_id == "H999"
        assert template.hospital_name == "待自评医院"
        assert len(template.clauses) == 0
        assert template.data_quality_score == 1.0


class TestLoadHospitalDataFromFile:
    """从文件加载测试"""

    def test_load_sample_hospital(self):
        """测试加载示例医院数据"""
        data_path = Path(__file__).parent.parent / "data" / "hospitals" / "sample_hospital.json"
        if data_path.exists():
            hospital = load_hospital_data(str(data_path))
            assert hospital.hospital_id == "H001"
            assert len(hospital.clauses) > 0
