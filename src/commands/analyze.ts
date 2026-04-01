/**
 * Analyze Command - 执行达标分析
 */

import * as fs from 'fs';
import * as path from 'path';
import { spawn } from 'child_process';

export interface AnalyzeCommandOptions {
    standard: string;
    hospital: string;
    output?: string;
    format?: 'json' | 'html' | 'markdown';
    report?: boolean;
    visualize?: boolean;
    interactive?: boolean;
}

/**
 * Validate that required files exist
 */
export function validateFiles(standard?: string, hospital?: string): { valid: boolean; error?: string } {
    if (!standard) {
        return { valid: false, error: '评审标准文件未指定 (--standard)' };
    }
    if (!hospital) {
        return { valid: false, error: '医院数据文件未指定 (--hospital)' };
    }
    if (!fs.existsSync(standard)) {
        return { valid: false, error: `评审标准文件不存在: ${standard}` };
    }
    if (!fs.existsSync(hospital)) {
        return { valid: false, error: `医院数据文件不存在: ${hospital}` };
    }
    return { valid: true };
}

/**
 * Prompt user for files interactively
 */
export async function promptForFiles(): Promise<{ standard: string; hospital: string }> {
    const readline = require('readline');

    const rl = readline.createInterface({
        input: process.stdin,
        output: process.stdout
    });

    const question = (prompt: string): Promise<string> => new Promise((resolve) => {
        rl.question(prompt, (answer: string) => resolve(answer.trim()));
    });

    console.log('\n=== 交互式数据输入 ===\n');

    // Get standard file
    const defaultStandard = path.join(process.cwd(), 'data', 'standards', 'sample_grade_standard.json');
    console.log('评审标准文件路径:');
    console.log(`  (直接回车使用默认: ${defaultStandard})`);
    const standardAnswer = await question('  请输入路径: ');
    const standard = standardAnswer || defaultStandard;

    // Get hospital file
    const defaultHospital = path.join(process.cwd(), 'data', 'hospitals', 'sample_hospital.json');
    console.log('\n医院自评数据文件路径:');
    console.log(`  (直接回车使用默认: ${defaultHospital})`);
    const hospitalAnswer = await question('  请输入路径: ');
    const hospital = hospitalAnswer || defaultHospital;

    rl.close();
    console.log('');

    return { standard, hospital };
}

/**
 * Execute analysis by calling Python backend
 */
export async function executeAnalyze(options: AnalyzeCommandOptions): Promise<number> {
    const { standard: initialStandard, hospital: initialHospital, output = './output', format = 'json', report, visualize, interactive } = options;

    let standard = initialStandard;
    let hospital = initialHospital;

    // Interactive mode: prompt for missing files
    if (interactive) {
        const prompted = await promptForFiles();
        standard = standard || prompted.standard;
        hospital = hospital || prompted.hospital;
    }

    const validation = validateFiles(standard, hospital);
    if (!validation.valid) {
        console.error(`错误: ${validation.error}`);
        if (interactive) {
            console.error('或使用 --interactive 交互式输入');
        }
        return 1;
    }

    console.log('='.repeat(50));
    console.log('等级评审达标路径分析');
    console.log('='.repeat(50));
    console.log(`评审标准: ${standard}`);
    console.log(`医院数据: ${hospital}`);
    console.log(`输出格式: ${format}`);
    console.log(`输出目录: ${output}`);
    if (report) console.log('生成 LLM 叙事化报告: 是');
    if (visualize) console.log('生成 HTML 可视化: 是');
    console.log('='.repeat(50));

    // Ensure output directory exists
    if (!fs.existsSync(output)) {
        fs.mkdirSync(output, { recursive: true });
    }

    // Call Python CLI
    return new Promise((resolve) => {
        const pythonArgs = [
            path.join(__dirname, '..', '..', 'src', 'cli.py'),
            'analyze',
            '--standard', standard,
            '--hospital', hospital,
            '--output', output,
            '--format', format
        ];

        if (report) pythonArgs.push('--report');
        if (visualize) pythonArgs.push('--visualize');

        const proc = spawn('python', pythonArgs, {
            stdio: 'inherit',
            shell: true
        });

        proc.on('close', (code) => resolve(code || 0));
        proc.on('error', (err) => {
            console.error('执行分析时出错:', err.message);
            resolve(1);
        });
    });
}

/**
 * Format analysis results for display
 */
export function formatResults(data: any): string {
    if (!data) return '无数据';

    const lines: string[] = [];
    lines.push('\n达标分析结果:\n');

    if (data.summary) {
        lines.push(`达标率: ${data.summary.completionRate || 0}%`);
        lines.push(`总条款数: ${data.summary.totalClauses || 0}`);
        lines.push(`已达标: ${data.summary.metClauses || 0}`);
        lines.push(`未达标: ${data.summary.unmetClauses || 0}`);
    }

    if (data.criticalPath && data.criticalPath.length > 0) {
        lines.push('\n关键路径条款:');
        data.criticalPath.forEach((clause: string, idx: number) => {
            lines.push(`  ${idx + 1}. ${clause}`);
        });
    }

    if (data.topUnmet && data.topUnmet.length > 0) {
        lines.push('\n优先处理条款 (Top 5):');
        data.topUnmet.forEach((clause: any, idx: number) => {
            lines.push(`  ${idx + 1}. [${clause.id}] ${clause.name} (优先级: ${clause.priority})`);
        });
    }

    return lines.join('\n');
}
