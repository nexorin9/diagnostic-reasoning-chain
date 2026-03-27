#!/usr/bin/env node

/**
 * 诊断推理链逆向重建与偏离检测系统 - Node.js CLI 界面
 *
 * 提供用户友好的命令行界面，调用 Python 后端进行病历分析
 */

import { Command } from 'commander';
import chalk from 'chalk';
import inquirer from 'inquirer';
import ora from 'ora';
import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';

import type {
  ClinicalRecordInput,
  CliOptions
} from './types';

// 获取项目根目录（cli -> diagnostic-reasoning-chain）
const projectRoot = path.resolve(__dirname, '..', '..');
const pythonCliPath = path.join(projectRoot, 'src', 'cli.py');

/**
 * 执行 Python CLI 命令
 */
function runPythonCli(args: string[]): Promise<string> {
  return new Promise((resolve, reject) => {
    const spinner = ora({
      text: chalk.cyan('正在调用分析引擎...'),
      spinner: 'dots'
    }).start();

    // 检查 Python CLI 是否存在
    if (!fs.existsSync(pythonCliPath)) {
      spinner.fail(chalk.red('错误：找不到 Python CLI 模块'));
      reject(new Error(`Python CLI not found at: ${pythonCliPath}`));
      return;
    }

    const pythonProcess: ChildProcess = spawn('python', ['-m', 'src.cli', ...args], {
      cwd: projectRoot,
      shell: true,
      env: { ...process.env }
    });

    let stdout = '';
    let stderr = '';

    pythonProcess.stdout?.on('data', (data: Buffer) => {
      stdout += data.toString();
    });

    pythonProcess.stderr?.on('data', (data: Buffer) => {
      stderr += data.toString();
    });

    pythonProcess.on('close', (code: number | null) => {
      spinner.stop();

      if (code === 0) {
        resolve(stdout);
      } else {
        const errorMsg = stderr || stdout || `Process exited with code ${code}`;
        reject(new Error(errorMsg));
      }
    });

    pythonProcess.on('error', (err: Error) => {
      spinner.fail(chalk.red('错误：无法启动 Python 进程'));
      reject(err);
    });
  });
}

/**
 * 交互式问答模式 - 引导用户输入病历信息
 */
async function interactiveMode(): Promise<void> {
  console.log(chalk.bold.cyan('\n=== 诊断推理链分析 - 交互式输入模式 ===\n'));
  console.log(chalk.gray('请按提示输入病历信息，按 Enter 确认输入。\n'));

  const answers = await inquirer.prompt<ClinicalRecordInput>([
    {
      type: 'input',
      name: 'patient_id',
      message: chalk.green('患者ID:'),
      default: `PAT-${Date.now()}`
    },
    {
      type: 'input',
      name: 'chief_complaint',
      message: chalk.green('主诉（主要症状）:'),
      validate: (input: string) => input.length > 0 || '主诉不能为空'
    },
    {
      type: 'input',
      name: 'history',
      message: chalk.green('现病史:'),
      validate: (input: string) => input.length > 0 || '现病史不能为空'
    },
    {
      type: 'input',
      name: 'physical_exam',
      message: chalk.green('体格检查:'),
    },
    {
      type: 'input',
      name: 'lab_results',
      message: chalk.green('辅助检查（检验/影像）:'),
    },
    {
      type: 'input',
      name: 'diagnosis',
      message: chalk.green('诊断（多个用逗号分隔）:'),
      filter: (input: string) => input.split(',').map(s => s.trim()).filter(s => s.length > 0)
    }
  ]);

  // 构建病历 JSON
  const clinicalRecord = {
    patient_id: answers.patient_id,
    chief_complaint: answers.chief_complaint,
    history: answers.history,
    physical_exam: answers.physical_exam || '',
    lab_results: answers.lab_results || '',
    diagnosis: answers.diagnosis
  };

  // 询问指南选择
  const guidelineAnswer = await inquirer.prompt([
    {
      type: 'list',
      name: 'guideline_choice',
      message: chalk.green('选择临床指南（可选）:'),
      choices: [
        { name: '不使用指南（仅提取推理链）', value: 'none' },
        { name: '发热待查指南', value: 'GL-001' },
        { name: '胸痛评估指南', value: 'GL-002' },
        { name: '自定义输入', value: 'custom' }
      ]
    }
  ]);

  let guidelineId: string | undefined;
  if (guidelineAnswer.guideline_choice === 'custom') {
    const customGuideline = await inquirer.prompt([
      {
        type: 'input',
        name: 'guideline_id',
        message: chalk.green('输入指南ID或文件路径:')
      }
    ]);
    guidelineId = customGuideline.guideline_id;
  } else if (guidelineAnswer.guideline_choice !== 'none') {
    guidelineId = guidelineAnswer.guideline_choice;
  }

  // 创建临时文件
  const tempDir = path.join(projectRoot, 'data', 'temp');
  if (!fs.existsSync(tempDir)) {
    fs.mkdirSync(tempDir, { recursive: true });
  }

  const tempFile = path.join(tempDir, `temp_${Date.now()}.json`);
  fs.writeFileSync(tempFile, JSON.stringify(clinicalRecord, null, 2), 'utf-8');

  console.log(chalk.gray(`\n病历已保存到临时文件: ${tempFile}`));

  try {
    // 构建 Python CLI 参数
    const args: string[] = ['--input', tempFile];

    if (guidelineId) {
      args.push('--guideline', guidelineId);
    }

    args.push('--format', 'markdown');

    console.log(chalk.cyan('\n开始分析...\n'));

    const result = await runPythonCli(args);

    console.log(chalk.bold.green('\n=== 分析报告 ===\n'));
    console.log(result);

    // 清理临时文件
    fs.unlinkSync(tempFile);

  } catch (error) {
    console.error(chalk.red(`\n分析失败: ${(error as Error).message}`));
    // 保留临时文件供调试
  }
}

/**
 * 处理单文件分析
 */
async function handleSingleFile(inputPath: string, options: CliOptions): Promise<void> {
  const spinner = ora({
    text: chalk.cyan('正在加载病历文件...'),
    spinner: 'dots'
  }).start();

  if (!fs.existsSync(inputPath)) {
    spinner.fail(chalk.red(`错误：文件不存在 ${inputPath}`));
    process.exit(1);
  }

  spinner.stop();

  const args: string[] = ['--input', inputPath];

  if (options.guideline) {
    args.push('--guideline', options.guideline);
  }

  if (options.output) {
    args.push('--output', options.output);
  }

  if (options.format) {
    args.push('--format', options.format);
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

  try {
    const result = await runPythonCli(args);
    console.log(result);
  } catch (error) {
    console.error(chalk.red(`\n错误：${(error as Error).message}`));
    process.exit(1);
  }
}

/**
 * 处理文本输入
 */
async function handleTextInput(text: string, options: CliOptions): Promise<void> {
  // 创建临时文件存储文本
  const tempDir = path.join(projectRoot, 'data', 'temp');
  if (!fs.existsSync(tempDir)) {
    fs.mkdirSync(tempDir, { recursive: true });
  }

  const tempFile = path.join(tempDir, `temp_text_${Date.now()}.json`);
  const tempRecord = {
    patient_id: `PAT-${Date.now()}`,
    text_content: text
  };

  fs.writeFileSync(tempFile, JSON.stringify(tempRecord, null, 2), 'utf-8');

  try {
    const args: string[] = ['--input', tempFile];

    if (options.guideline) {
      args.push('--guideline', options.guideline);
    }

    if (options.output) {
      args.push('--output', options.output);
    }

    args.push('--format', options.format || 'markdown');

    if (options.verbose) {
      args.push('--verbose');
    }

    const result = await runPythonCli(args);
    console.log(result);

    // 清理临时文件
    fs.unlinkSync(tempFile);

  } catch (error) {
    console.error(chalk.red(`\n错误：${(error as Error).message}`));
    process.exit(1);
  }
}

/**
 * 主程序
 */
async function main(): Promise<void> {
  const program = new Command();

  program
    .name('drc')
    .description('诊断推理链逆向重建与偏离检测系统\n从电子病历中提取诊断决策链并与标准指南对比')
    .version('1.0.0');

  program
    .command('analyze')
    .description('分析病历文件')
    .option('-i, --input <path>', '输入病历文件路径（JSON格式）')
    .option('-t, --text <text>', '直接输入病历文本')
    .option('-g, --guideline <id>', '指南ID或文件路径')
    .option('-o, --output <path>', '输出报告文件路径')
    .option('-f, --format <type>', '输出格式: text/markdown/json', 'markdown')
    .option('-m, --model <name>', '指定LLM模型')
    .option('-p, --provider <name>', '指定LLM提供商: openai/anthropic/mock')
    .option('--skip-llm', '跳过LLM推理链提取，仅使用规则分析')
    .option('-v, --verbose', '显示详细输出')
    .action(async (opts) => {
      if (opts.input) {
        await handleSingleFile(opts.input, opts);
      } else if (opts.text) {
        await handleTextInput(opts.text, opts);
      } else {
        console.log(chalk.yellow('请指定 --input 或 --text'));
        process.exit(1);
      }
    });

  program
    .command('interactive')
    .alias('i')
    .description('启动交互式问答模式，引导输入病历')
    .action(async () => {
      await interactiveMode();
    });

  program
    .command('list-guidelines')
    .alias('lg')
    .description('列出可用的临床指南')
    .action(() => {
      const spinner = ora({
        text: chalk.cyan('加载指南列表...'),
        spinner: 'dots'
      }).start();

      const guidelinesDir = path.join(projectRoot, 'data');

      if (!fs.existsSync(guidelinesDir)) {
        spinner.stop();
        console.log(chalk.yellow('指南目录不存在'));
        return;
      }

      const files = fs.readdirSync(guidelinesDir).filter(f => f.endsWith('.json'));

      spinner.stop();

      if (files.length === 0) {
        console.log(chalk.gray('未找到任何指南文件'));
        return;
      }

      console.log(chalk.bold.cyan('\n可用的临床指南：\n'));
      files.forEach((file, index) => {
        console.log(chalk.green(`${index + 1}. ${file}`));
      });
      console.log('');
    });

  // 默认行为：如果没有子命令，使用原有参数解析
  if (process.argv.length === 2) {
    // 无参数时启动交互模式
    await interactiveMode();
  } else {
    await program.parseAsync(process.argv);
  }
}

// 运行主程序
main().catch((error) => {
  console.error(chalk.red(`\n致命错误: ${error.message}`));
  process.exit(1);
});
