"""
数据模型定义 - 诊断推理链逆向重建与偏离检测系统

定义核心数据结构：
- ClinicalRecord: 病历记录
- ReasoningNode: 推理节点
- ReasoningChain: 推理链
- GuidelinePath: 指南路径
- Deviation: 偏离
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Any
from datetime import datetime


class NodeType(Enum):
    """推理节点类型"""
    SYMPTOM = "症状"       # 症状描述
    EXAM = "检查"         # 辅助检查
    DIFFERENTIAL = "鉴别"  # 鉴别诊断
    DIAGNOSIS = "诊断"    # 最终诊断


class DeviationType(Enum):
    """偏离类型"""
    SKIP_STEP = "跳步"           # 跳步推理（如缺少鉴别诊断）
    EVIDENCE_GAP = "证据缺失"    # 必要证据缺失
    LOGICAL_ERROR = "逻辑错误"   # 证据与结论矛盾


class Severity(Enum):
    """严重程度"""
    LOW = "轻度"
    MEDIUM = "中度"
    HIGH = "重度"
    CRITICAL = "危重"


@dataclass
class LabResult:
    """检验结果"""
    test_name: str                          # 检验项目名称
    value: Any                              # 检验值
    unit: Optional[str] = None              # 单位
    reference_range: Optional[str] = None  # 参考范围
    is_abnormal: bool = False               # 是否异常


@dataclass
class ClinicalRecord:
    """
    病历记录数据结构

    Attributes:
        patient_id: 患者ID
        chief_complaint: 主诉
        history: 现病史
        physical_exam: 体格检查
        lab_results: 辅助检查/检验结果
        diagnosis: 诊断信息
        admission_date: 入院日期
        discharge_date: 出院日期（可选）
    """
    patient_id: str
    chief_complaint: str
    history: str
    physical_exam: str
    lab_results: List[LabResult] = field(default_factory=list)
    diagnosis: List[str] = field(default_factory=list)
    admission_date: Optional[datetime] = None
    discharge_date: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "patient_id": self.patient_id,
            "chief_complaint": self.chief_complaint,
            "history": self.history,
            "physical_exam": self.physical_exam,
            "lab_results": [
                {
                    "test_name": lr.test_name,
                    "value": lr.value,
                    "unit": lr.unit,
                    "reference_range": lr.reference_range,
                    "is_abnormal": lr.is_abnormal
                }
                for lr in self.lab_results
            ],
            "diagnosis": self.diagnosis,
            "admission_date": self.admission_date.isoformat() if self.admission_date else None,
            "discharge_date": self.discharge_date.isoformat() if self.discharge_date else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ClinicalRecord":
        """从字典创建"""
        lab_results = [
            LabResult(
                test_name=lr.get("test_name", ""),
                value=lr.get("value"),
                unit=lr.get("unit"),
                reference_range=lr.get("reference_range"),
                is_abnormal=lr.get("is_abnormal", False)
            )
            for lr in data.get("lab_results", [])
        ]

        admission_date = data.get("admission_date")
        if admission_date and isinstance(admission_date, str):
            admission_date = datetime.fromisoformat(admission_date)

        discharge_date = data.get("discharge_date")
        if discharge_date and isinstance(discharge_date, str):
            discharge_date = datetime.fromisoformat(discharge_date)

        return cls(
            patient_id=data.get("patient_id", ""),
            chief_complaint=data.get("chief_complaint", ""),
            history=data.get("history", ""),
            physical_exam=data.get("physical_exam", ""),
            lab_results=lab_results,
            diagnosis=data.get("diagnosis", []),
            admission_date=admission_date,
            discharge_date=discharge_date
        )


@dataclass
class ReasoningNode:
    """
    推理节点

    Attributes:
        node_id: 节点唯一标识
        node_type: 节点类型（症状/检查/鉴别/诊断）
        description: 节点描述
        evidence: 支持证据
        timestamp: 时间戳（推理发生顺序）
        parent_nodes: 父节点ID列表
        child_nodes: 子节点ID列表
    """
    node_id: str
    node_type: NodeType
    description: str
    evidence: List[str] = field(default_factory=list)
    timestamp: Optional[datetime] = None
    parent_nodes: List[str] = field(default_factory=list)
    child_nodes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "node_id": self.node_id,
            "node_type": self.node_type.value,
            "description": self.description,
            "evidence": self.evidence,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "parent_nodes": self.parent_nodes,
            "child_nodes": self.child_nodes
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReasoningNode":
        """从字典创建"""
        node_type_str = data.get("node_type", "症状")
        try:
            node_type = NodeType(node_type_str)
        except ValueError:
            node_type = NodeType.SYMPTOM

        timestamp = data.get("timestamp")
        if timestamp and isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        return cls(
            node_id=data.get("node_id", ""),
            node_type=node_type,
            description=data.get("description", ""),
            evidence=data.get("evidence", []),
            timestamp=timestamp,
            parent_nodes=data.get("parent_nodes", []),
            child_nodes=data.get("child_nodes", [])
        )


@dataclass
class ReasoningChain:
    """
    推理链

    Attributes:
        chain_id: 推理链唯一标识
        patient_id: 对应患者ID
        nodes: 推理节点列表
        edges: 节点间关系列表 [(from_node_id, to_node_id)]
        entry_point: 入口节点ID
        conclusion: 最终结论
        created_at: 创建时间
    """
    chain_id: str
    patient_id: str
    nodes: List[ReasoningNode] = field(default_factory=list)
    edges: List[tuple] = field(default_factory=list)
    entry_point: Optional[str] = None
    conclusion: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)

    def add_node(self, node: ReasoningNode) -> None:
        """添加节点"""
        self.nodes.append(node)

    def add_edge(self, from_node_id: str, to_node_id: str) -> None:
        """添加边"""
        self.edges.append((from_node_id, to_node_id))

    def get_node(self, node_id: str) -> Optional[ReasoningNode]:
        """根据ID获取节点"""
        for node in self.nodes:
            if node.node_id == node_id:
                return node
        return None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "chain_id": self.chain_id,
            "patient_id": self.patient_id,
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [{"from": e[0], "to": e[1]} for e in self.edges],
            "entry_point": self.entry_point,
            "conclusion": self.conclusion,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReasoningChain":
        """从字典创建"""
        created_at = data.get("created_at")
        if created_at and isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        nodes = [ReasoningNode.from_dict(n) for n in data.get("nodes", [])]
        edges = [(e.get("from", ""), e.get("to", "")) for e in data.get("edges", [])]

        return cls(
            chain_id=data.get("chain_id", ""),
            patient_id=data.get("patient_id", ""),
            nodes=nodes,
            edges=edges,
            entry_point=data.get("entry_point"),
            conclusion=data.get("conclusion"),
            created_at=created_at or datetime.now()
        )


@dataclass
class GuidelineStep:
    """
    指南步骤

    Attributes:
        step_order: 步骤顺序
        step_type: 步骤类型（问诊/检查/鉴别/诊断）
        description: 步骤描述
        required_evidence: 必要证据
        optional_evidence: 可选证据
        expected_duration: 预期时长（可选）
    """
    step_order: int
    step_type: str
    description: str
    required_evidence: List[str] = field(default_factory=list)
    optional_evidence: List[str] = field(default_factory=list)
    expected_duration: Optional[str] = None


@dataclass
class GuidelinePath:
    """
    指南路径

    Attributes:
        guideline_id: 指南ID
        disease_name: 疾病名称
        disease_code: 疾病编码（如ICD-10）
        standard_steps: 标准诊疗步骤
        required_evidence: 整体必要证据
        source: 指南来源
        version: 指南版本
        effective_date: 生效日期
    """
    guideline_id: str
    disease_name: str
    standard_steps: List[GuidelineStep] = field(default_factory=list)
    required_evidence: List[str] = field(default_factory=list)
    disease_code: Optional[str] = None
    source: Optional[str] = None
    version: Optional[str] = None
    effective_date: Optional[datetime] = None

    def get_required_steps(self) -> List[GuidelineStep]:
        """获取所有必要步骤"""
        return [s for s in self.standard_steps if s.required_evidence]

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "guideline_id": self.guideline_id,
            "disease_name": self.disease_name,
            "disease_code": self.disease_code,
            "standard_steps": [
                {
                    "step_order": s.step_order,
                    "step_type": s.step_type,
                    "description": s.description,
                    "required_evidence": s.required_evidence,
                    "optional_evidence": s.optional_evidence,
                    "expected_duration": s.expected_duration
                }
                for s in self.standard_steps
            ],
            "required_evidence": self.required_evidence,
            "source": self.source,
            "version": self.version,
            "effective_date": self.effective_date.isoformat() if self.effective_date else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GuidelinePath":
        """从字典创建"""
        standard_steps = []
        for s in data.get("standard_steps", []):
            standard_steps.append(GuidelineStep(
                step_order=s.get("step_order", 0),
                step_type=s.get("step_type", ""),
                description=s.get("description", ""),
                required_evidence=s.get("required_evidence", []),
                optional_evidence=s.get("optional_evidence", []),
                expected_duration=s.get("expected_duration")
            ))

        effective_date = data.get("effective_date")
        if effective_date and isinstance(effective_date, str):
            effective_date = datetime.fromisoformat(effective_date)

        return cls(
            guideline_id=data.get("guideline_id", ""),
            disease_name=data.get("disease_name", ""),
            standard_steps=standard_steps,
            required_evidence=data.get("required_evidence", []),
            disease_code=data.get("disease_code"),
            source=data.get("source"),
            version=data.get("version"),
            effective_date=effective_date
        )


@dataclass
class Deviation:
    """
    偏离

    Attributes:
        deviation_id: 偏离ID
        deviation_type: 偏离类型
        location: 偏离位置（节点ID或步骤）
        description: 偏离描述
        severity: 严重程度
        suggestion: 改进建议
        evidence: 支持证据
        guideline_reference: 参考的指南步骤
    """
    deviation_id: str
    deviation_type: DeviationType
    location: str
    description: str
    severity: Severity
    suggestion: Optional[str] = None
    evidence: List[str] = field(default_factory=list)
    guideline_reference: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "deviation_id": self.deviation_id,
            "deviation_type": self.deviation_type.value,
            "location": self.location,
            "description": self.description,
            "severity": self.severity.value,
            "suggestion": self.suggestion,
            "evidence": self.evidence,
            "guideline_reference": self.guideline_reference
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Deviation":
        """从字典创建"""
        deviation_type_str = data.get("deviation_type", "跳步")
        try:
            deviation_type = DeviationType(deviation_type_str)
        except ValueError:
            deviation_type = DeviationType.SKIP_STEP

        severity_str = data.get("severity", "轻度")
        try:
            severity = Severity(severity_str)
        except ValueError:
            severity = Severity.LOW

        return cls(
            deviation_id=data.get("deviation_id", ""),
            deviation_type=deviation_type,
            location=data.get("location", ""),
            description=data.get("description", ""),
            severity=severity,
            suggestion=data.get("suggestion"),
            evidence=data.get("evidence", []),
            guideline_reference=data.get("guideline_reference")
        )


@dataclass
class AnalysisReport:
    """
    分析报告

    Attributes:
        report_id: 报告ID
        patient_id: 患者ID
        clinical_record: 原始病历
        reasoning_chain: 推理链
        guideline: 对应指南
        deviations: 偏离列表
        deviation_score: 偏离评分
        llm_narrative: LLM叙述性分析
        learning_suggestions: 学习建议
        created_at: 创建时间
    """
    report_id: str
    patient_id: str
    clinical_record: Optional[ClinicalRecord] = None
    reasoning_chain: Optional[ReasoningChain] = None
    guideline: Optional[GuidelinePath] = None
    deviations: List[Deviation] = field(default_factory=list)
    deviation_score: float = 0.0
    llm_narrative: Optional[str] = None
    learning_suggestions: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "report_id": self.report_id,
            "patient_id": self.patient_id,
            "clinical_record": self.clinical_record.to_dict() if self.clinical_record else None,
            "reasoning_chain": self.reasoning_chain.to_dict() if self.reasoning_chain else None,
            "guideline": self.guideline.to_dict() if self.guideline else None,
            "deviations": [d.to_dict() for d in self.deviations],
            "deviation_score": self.deviation_score,
            "llm_narrative": self.llm_narrative,
            "learning_suggestions": self.learning_suggestions,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
