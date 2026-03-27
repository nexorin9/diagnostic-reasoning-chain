/**
 * 诊断推理链逆向重建与偏离检测系统 - Python-TS 接口层
 *
 * 处理 TypeScript CLI 与 Python 后端的通信
 */

import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import * as os from 'os';
import {
  ClinicalRecord,
  ReasoningChain,
  GuidelinePath,
  Deviation,
  AnalysisReport,
  AnalyzeOptions,
  PythonCliResult,
  validateClinicalRecord,
  validateReasoningChain
} from './types';

// 项目根目录
function getProjectRoot(): string {
  // cli/src/python-interface.ts -> cli/ -> project root
  return path.resolve(__dirname, '..', '..');
}

/**
 * 检查 Python 环境是否可用
 */
export async function checkPythonEnvironment(): Promise<{ available: boolean; version?: string; error?: string }> {
  return new Promise((resolve) => {
    const pythonProcess = spawn('python', ['--version'], { shell: true });

    pythonProcess.on('close', (code) => {
      if (code === 0) {
        resolve({ available: true });
      } else {
        resolve({ available: false, error: 'Python not found' });
      }
    });

    pythonProcess.on('error', () => {
      resolve({ available: false, error: 'Failed to start Python' });
    });

    // Set timeout
    setTimeout(() => {
      pythonProcess.kill();
      resolve({ available: false, error: 'Python check timeout' });
    }, 5000);
  });
}

/**
 * 执行 Python CLI 命令
 */
export function runPythonCli(args: string[], options: { timeout?: number } = {}): Promise<PythonCliResult> {
  return new Promise((resolve) => {
    const { timeout = 120000 } = options; // Default 2 minutes timeout
    const projectRoot = getProjectRoot();
    const pythonCliPath = path.join(projectRoot, 'src', 'cli.py');

    // Check if Python CLI exists
    if (!fs.existsSync(pythonCliPath)) {
      resolve({
        success: false,
        error: `Python CLI not found at: ${pythonCliPath}`
      });
      return;
    }

    const pythonProcess: ChildProcess = spawn('python', ['-m', 'src.cli', ...args], {
      cwd: projectRoot,
      shell: true,
      env: { ...process.env }
    });

    let stdout = '';
    let stderr = '';
    let timedOut = false;

    const timer = setTimeout(() => {
      timedOut = true;
      pythonProcess.kill();
      resolve({
        success: false,
        error: `Command timed out after ${timeout}ms`,
        stdout,
        stderr
      });
    }, timeout);

    pythonProcess.stdout?.on('data', (data: Buffer) => {
      stdout += data.toString();
    });

    pythonProcess.stderr?.on('data', (data: Buffer) => {
      stderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
      clearTimeout(timer);

      if (timedOut) {
        return; // Already resolved in timer callback
      }

      resolve({
        success: code === 0,
        stdout,
        stderr,
        error: code !== 0 ? `Process exited with code ${code}` : undefined
      });
    });

    pythonProcess.on('error', (err) => {
      clearTimeout(timer);
      resolve({
        success: false,
        error: `Failed to start Python process: ${err.message}`,
        stdout,
        stderr
      });
    });
  });
}

/**
 * 分析病历文件
 */
export async function analyzeClinicalRecord(
  filePath: string,
  options: {
    guideline?: string;
    format?: 'text' | 'markdown' | 'json';
    model?: string;
    provider?: string;
    skipLlm?: boolean;
    verbose?: boolean;
  } = {}
): Promise<{ report?: AnalysisReport; error?: string }> {
  const args: string[] = ['--input', filePath];

  if (options.guideline) {
    args.push('--guideline', options.guideline);
  }

  if (options.format) {
    args.push('--format', options.format);
  } else {
    args.push('--format', 'json'); // Default to JSON for programmatic access
  }

  if (options.model) {
    args.push('--model', options.model);
  }

  if (options.provider) {
    args.push('--provider', options.provider);
  }

  if (options.skipLlm) {
    args.push('--skip-llm');
  }

  if (options.verbose) {
    args.push('--verbose');
  }

  const result = await runPythonCli(args);

  if (!result.success || !result.stdout) {
    return { error: result.error || 'Unknown error' };
  }

  try {
    const data = JSON.parse(result.stdout);
    return { report: data as AnalysisReport };
  } catch {
    return { error: `Failed to parse output: ${result.stdout.slice(0, 200)}` };
  }
}

/**
 * 从文本分析病历
 */
export async function analyzeText(
  text: string,
  options: {
    guideline?: string;
    format?: 'text' | 'markdown' | 'json';
    model?: string;
    provider?: string;
    verbose?: boolean;
  } = {}
): Promise<{ report?: AnalysisReport; error?: string }> {
  // Create temporary file
  const tempDir = path.join(getProjectRoot(), 'data', 'temp');
  if (!fs.existsSync(tempDir)) {
    fs.mkdirSync(tempDir, { recursive: true });
  }

  const tempFile = path.join(tempDir, `temp_text_${Date.now()}.json`);
  const tempRecord = {
    patient_id: `PAT-${Date.now()}`,
    text_content: text
  };

  try {
    fs.writeFileSync(tempFile, JSON.stringify(tempRecord, null, 2), 'utf-8');

    const result = await analyzeClinicalRecord(tempFile, options);

    // Clean up
    fs.unlinkSync(tempFile);

    return result;
  } catch (err) {
    // Clean up on error
    if (fs.existsSync(tempFile)) {
      fs.unlinkSync(tempFile);
    }
    return { error: (err as Error).message };
  }
}

/**
 * 批量处理病历
 */
export async function batchAnalyze(
  inputDir: string,
  options: {
    guideline?: string;
    format?: 'text' | 'markdown' | 'json';
    model?: string;
    provider?: string;
    verbose?: boolean;
  } = {}
): Promise<{
  results: Array<{ file: string; report?: AnalysisReport; error?: string }>;
  summary: {
    total: number;
    success: number;
    failed: number;
  };
}> {
  const results: Array<{ file: string; report?: AnalysisReport; error?: string }> = [];

  if (!fs.existsSync(inputDir)) {
    return {
      results: [{ file: inputDir, error: 'Directory does not exist' }],
      summary: { total: 0, success: 0, failed: 0 }
    };
  }

  const files = fs.readdirSync(inputDir).filter(f => f.endsWith('.json'));

  for (const file of files) {
    const filePath = path.join(inputDir, file);
    const result = await analyzeClinicalRecord(filePath, options);
    results.push({ file, ...result });
  }

  return {
    results,
    summary: {
      total: files.length,
      success: results.filter(r => !r.error).length,
      failed: results.filter(r => r.error).length
    }
  };
}

/**
 * 获取指南列表
 */
export async function listGuidelines(): Promise<{
  guidelines: Array<{ id: string; name: string; path: string }>;
  error?: string;
}> {
  const dataDir = path.join(getProjectRoot(), 'data');

  if (!fs.existsSync(dataDir)) {
    return { guidelines: [], error: 'Data directory does not exist' };
  }

  const files = fs.readdirSync(dataDir).filter(f => f.endsWith('.json'));
  const guidelines = files.map(file => ({
    id: file.replace('.json', ''),
    name: file.replace('.json', '').replace(/_/g, ' '),
    path: path.join(dataDir, file)
  }));

  return { guidelines };
}

/**
 * 加载指南
 */
export async function loadGuideline(guidelineId: string): Promise<{
  guideline?: GuidelinePath;
  error?: string;
}> {
  const dataDir = path.join(getProjectRoot(), 'data');
  const possiblePaths = [
    path.join(dataDir, `${guidelineId}.json`),
    guidelineId // Direct path
  ];

  for (const filePath of possiblePaths) {
    if (fs.existsSync(filePath)) {
      try {
        const content = fs.readFileSync(filePath, 'utf-8');
        const guideline = JSON.parse(content) as GuidelinePath;
        return { guideline };
      } catch (err) {
        return { error: `Failed to parse guideline: ${(err as Error).message}` };
      }
    }
  }

  return { error: `Guideline not found: ${guidelineId}` };
}

/**
 * 验证病历数据
 */
export function validateRecord(record: unknown): { valid: boolean; errors?: string[] } {
  return validateClinicalRecord(record);
}

/**
 * 验证推理链数据
 */
export function validateChain(chain: unknown): { valid: boolean; errors?: string[] } {
  return validateReasoningChain(chain);
}

/**
 * 从 Python 转换为 TypeScript 类型（运行时转换辅助）
 */
export function pythonToJsDate(dateStr: string | null | undefined): string | undefined {
  if (!dateStr) return undefined;
  return dateStr;
}

/**
 * 创建模拟分析报告（用于测试或无API密钥时）
 */
export function createMockReport(patientId: string): AnalysisReport {
  return {
    report_id: `RPT-MOCK-${Date.now()}`,
    patient_id: patientId,
    deviations: [],
    deviation_score: 0,
    learning_suggestions: [
      '这是模拟报告，请配置有效的 API 密钥以获取真实分析结果'
    ],
    created_at: new Date().toISOString()
  };
}

export { getProjectRoot };
