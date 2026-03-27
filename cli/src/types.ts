/**
 * 诊断推理链逆向重建与偏离检测系统 - TypeScript 类型定义
 *
 * 定义与 Python 后端数据结构对应的 TypeScript 类型
 */

// ============ 枚举类型 ============

export enum NodeType {
  SYMPTOM = '症状',       // 症状描述
  EXAM = '检查',          // 辅助检查
  DIFFERENTIAL = '鉴别',  // 鉴别诊断
  DIAGNOSIS = '诊断'     // 最终诊断
}

export enum DeviationType {
  SKIP_STEP = '跳步',         // 跳步推理（如缺少鉴别诊断）
  EVIDENCE_GAP = '证据缺失',   // 必要证据缺失
  LOGICAL_ERROR = '逻辑错误'  // 证据与结论矛盾
}

export enum Severity {
  LOW = '轻度',
  MEDIUM = '中度',
  HIGH = '重度',
  CRITICAL = '危重'
}

// ============ 检验结果 ============

export interface LabResult {
  test_name: string;           // 检验项目名称
  value: unknown;              // 检验值
  unit?: string;               // 单位
  reference_range?: string;    // 参考范围
  is_abnormal: boolean;        // 是否异常
}

// ============ 病历记录 ============

export interface ClinicalRecord {
  patient_id: string;
  chief_complaint: string;    // 主诉
  history: string;             // 现病史
  physical_exam: string;      // 体格检查
  lab_results: LabResult[];   // 检验结果
  diagnosis: string[];         // 诊断信息
  admission_date?: string;     // 入院日期 (ISO format)
  discharge_date?: string;     // 出院日期 (ISO format)
}

// ============ 推理节点 ============

export interface ReasoningNode {
  node_id: string;
  node_type: NodeType | string;  // 节点类型
  description: string;           // 节点描述
  evidence: string[];            // 支持证据
  timestamp?: string;            // ISO format
  parent_nodes: string[];        // 父节点ID列表
  child_nodes: string[];         // 子节点ID列表
}

// ============ 推理链 ============

export interface ReasoningChainEdge {
  from: string;   // 起始节点ID
  to: string;     // 终止节点ID
}

export interface ReasoningChain {
  chain_id: string;
  patient_id: string;
  nodes: ReasoningNode[];
  edges: ReasoningChainEdge[];
  entry_point?: string;      // 入口节点ID
  conclusion?: string;        // 最终结论
  created_at?: string;         // ISO format
}

// ============ 指南步骤 ============

export interface GuidelineStep {
  step_order: number;
  step_type: string;                // 步骤类型（问诊/检查/鉴别/诊断）
  description: string;
  required_evidence: string[];
  optional_evidence: string[];
  expected_duration?: string;
}

// ============ 指南路径 ============

export interface GuidelinePath {
  guideline_id: string;
  disease_name: string;
  disease_code?: string;             // ICD-10
  standard_steps: GuidelineStep[];
  required_evidence: string[];
  source?: string;                    // 指南来源
  version?: string;
  effective_date?: string;            // ISO format
}

// ============ 偏离 ============

export interface Deviation {
  deviation_id: string;
  deviation_type: DeviationType | string;
  location: string;                  // 偏离位置（节点ID或步骤）
  description: string;
  severity: Severity | string;
  suggestion?: string;               // 改进建议
  evidence: string[];
  guideline_reference?: string;       // 参考的指南步骤
}

// ============ 分析报告 ============

export interface AnalysisReport {
  report_id: string;
  patient_id: string;
  clinical_record?: ClinicalRecord;
  reasoning_chain?: ReasoningChain;
  guideline?: GuidelinePath;
  deviations: Deviation[];
  deviation_score: number;           // 偏离评分 (0-100)
  llm_narrative?: string;            // LLM叙述性分析
  learning_suggestions: string[];
  created_at?: string;                // ISO format
}

// ============ CLI 类型 ============

export interface CliOptions {
  input?: string;
  text?: string;
  guideline?: string;
  output?: string;
  format?: 'text' | 'markdown' | 'json';
  model?: string;
  provider?: 'openai' | 'anthropic' | 'mock';
  skipLlm?: boolean;
  verbose?: boolean;
  quiet?: boolean;
  batch?: boolean;
}

export interface ClinicalRecordInput {
  patient_id: string;
  chief_complaint: string;
  history: string;
  physical_exam: string;
  lab_results: string;
  diagnosis: string[];
}

export interface BatchResult {
  total: number;
  success: number;
  failed: number;
  reports: AnalysisReport[];
  aggregated_deviations: AggregatedDeviations;
}

export interface AggregatedDeviations {
  by_type: Record<string, number>;    // 按类型统计
  by_severity: Record<string, number>; // 按严重程度统计
  common_patterns: DeviationPattern[];
}

export interface DeviationPattern {
  pattern: string;                   // 偏离模式描述
  count: number;                      // 出现次数
  severity: Severity | string;
}

// ============ Python 接口类型 ============

export interface PythonCliResult {
  success: boolean;
  data?: unknown;
  error?: string;
  stdout?: string;
  stderr?: string;
}

export interface AnalyzeOptions {
  input: string;
  guideline?: string;
  output?: string;
  format?: 'text' | 'markdown' | 'json';
  model?: string;
  provider?: string;
  skipLlm?: boolean;
  verbose?: boolean;
}

// ============ JSON Schema 定义 ============

export const ClinicalRecordSchema = {
  type: 'object',
  required: ['patient_id', 'chief_complaint', 'history', 'physical_exam'],
  properties: {
    patient_id: { type: 'string' },
    chief_complaint: { type: 'string' },
    history: { type: 'string' },
    physical_exam: { type: 'string' },
    lab_results: {
      type: 'array',
      items: {
        type: 'object',
        required: ['test_name', 'value', 'is_abnormal'],
        properties: {
          test_name: { type: 'string' },
          value: {},
          unit: { type: 'string' },
          reference_range: { type: 'string' },
          is_abnormal: { type: 'boolean' }
        }
      }
    },
    diagnosis: {
      type: 'array',
      items: { type: 'string' }
    },
    admission_date: { type: 'string' },
    discharge_date: { type: 'string' }
  }
};

export const ReasoningChainSchema = {
  type: 'object',
  required: ['chain_id', 'patient_id', 'nodes'],
  properties: {
    chain_id: { type: 'string' },
    patient_id: { type: 'string' },
    nodes: {
      type: 'array',
      items: {
        type: 'object',
        required: ['node_id', 'node_type', 'description'],
        properties: {
          node_id: { type: 'string' },
          node_type: { type: 'string', enum: ['症状', '检查', '鉴别', '诊断'] },
          description: { type: 'string' },
          evidence: { type: 'array', items: { type: 'string' } },
          timestamp: { type: 'string' },
          parent_nodes: { type: 'array', items: { type: 'string' } },
          child_nodes: { type: 'array', items: { type: 'string' } }
        }
      }
    },
    edges: {
      type: 'array',
      items: {
        type: 'object',
        required: ['from', 'to'],
        properties: {
          from: { type: 'string' },
          to: { type: 'string' }
        }
      }
    },
    entry_point: { type: 'string' },
    conclusion: { type: 'string' },
    created_at: { type: 'string' }
  }
};

export const DeviationSchema = {
  type: 'object',
  required: ['deviation_id', 'deviation_type', 'location', 'description', 'severity'],
  properties: {
    deviation_id: { type: 'string' },
    deviation_type: { type: 'string', enum: ['跳步', '证据缺失', '逻辑错误'] },
    location: { type: 'string' },
    description: { type: 'string' },
    severity: { type: 'string', enum: ['轻度', '中度', '重度', '危重'] },
    suggestion: { type: 'string' },
    evidence: { type: 'array', items: { type: 'string' } },
    guideline_reference: { type: 'string' }
  }
};

// ============ Schema 验证函数 ============

export function validateAgainstSchema(data: unknown, schema: object): { valid: boolean; errors?: string[] } {
  const errors: string[] = [];

  // Basic validation - in production, use a library like ajv
  if (!data || typeof data !== 'object') {
    return { valid: false, errors: ['Data must be an object'] };
  }

  const obj = data as Record<string, unknown>;

  // Check required fields
  const required = (schema as { required?: string[] }).required || [];
  for (const field of required) {
    if (obj[field] === undefined) {
      errors.push(`Missing required field: ${field}`);
    }
  }

  return { valid: errors.length === 0, errors: errors.length > 0 ? errors : undefined };
}

export function validateClinicalRecord(data: unknown): { valid: boolean; errors?: string[] } {
  return validateAgainstSchema(data, ClinicalRecordSchema);
}

export function validateReasoningChain(data: unknown): { valid: boolean; errors?: string[] } {
  return validateAgainstSchema(data, ReasoningChainSchema);
}

export function validateDeviation(data: unknown): { valid: boolean; errors?: string[] } {
  return validateAgainstSchema(data, DeviationSchema);
}
