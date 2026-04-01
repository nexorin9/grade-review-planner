/**
 * Grade Review Planner - TypeScript Main Entry
 * 等级评审达标路径推理器主入口
 */

import * as fs from 'fs';
import * as path from 'path';
import { spawn, ChildProcess } from 'child_process';
import { Spinner, printSection, printKeyValue } from './utils';
import { executeAnalyze, AnalyzeCommandOptions } from './commands/analyze';
import { executeInit, InitCommandOptions } from './commands/init';

export interface AnalyzeOptions {
    standard: string;
    hospital: string;
    output?: string;
    format?: 'json' | 'html' | 'markdown';
    report?: boolean;
    visualize?: boolean;
}

export interface InitOptions {
    projectName: string;
}

/**
 * Run Python script as child process
 */
export function runPython(script: string, args: string[] = []): Promise<number> {
    return new Promise((resolve, reject) => {
        const scriptPath = path.join(__dirname, '..', 'src', script);
        const proc: ChildProcess = spawn('python', [scriptPath, ...args], {
            stdio: ['inherit', 'pipe', 'pipe'],
            shell: true
        });

        let stdoutData = '';
        let stderrData = '';

        if (proc.stdout) {
            proc.stdout.on('data', (data: Buffer) => {
                stdoutData += data.toString();
                process.stdout.write(data);
            });
        }

        if (proc.stderr) {
            proc.stderr.on('data', (data: Buffer) => {
                stderrData += data.toString();
                process.stderr.write(data);
            });
        }

        proc.on('close', (code) => {
            if (code === 0) {
                resolve(code || 0);
            } else {
                const error = new Error(`Python script exited with code ${code}`);
                (error as any).stdout = stdoutData;
                (error as any).stderr = stderrData;
                reject(error);
            }
        });

        proc.on('error', (err) => {
            reject(err);
        });
    });
}

/**
 * Run Python script with progress spinner
 */
export async function runPythonWithProgress(script: string, args: string[] = [], message: string = '执行中'): Promise<number> {
    const spinner = new Spinner();
    spinner.start(message);

    try {
        const code = await runPython(script, args);
        spinner.stop('完成');
        return code;
    } catch (error) {
        spinner.stop('失败');
        throw error;
    }
}

/**
 * Initialize a new grade review project
 */
export async function initProject(options: InitOptions): Promise<void> {
    const { projectName } = options;
    const projectPath = path.join(process.cwd(), projectName);

    if (fs.existsSync(projectPath)) {
        throw new Error(`项目目录 ${projectName} 已存在`);
    }

    fs.mkdirSync(projectPath, { recursive: true });
    console.log(`项目目录已创建: ${projectPath}`);
}

/**
 * Run analysis using Python backend
 */
export async function analyze(options: AnalyzeOptions): Promise<void> {
    const { standard, hospital, output = './output', format = 'json', report, visualize } = options;

    if (!fs.existsSync(standard)) {
        throw new Error(`评审标准文件不存在: ${standard}`);
    }

    if (!fs.existsSync(hospital)) {
        throw new Error(`医院数据文件不存在: ${hospital}`);
    }

    const args: string[] = [
        'analyze',
        '--standard', standard,
        '--hospital', hospital,
        '--output', output,
        '--format', format
    ];

    if (report) args.push('--report');
    if (visualize) args.push('--visualize');

    const exitCode = await runPython('cli.py', args);
    if (exitCode !== 0) {
        throw new Error(`分析失败，退出码: ${exitCode}`);
    }
}

/**
 * Format output for display
 */
export function formatOutput(data: any): string {
    if (typeof data === 'string') {
        return data;
    }
    return JSON.stringify(data, null, 2);
}

/**
 * Check if Python is available
 */
export function checkPython(): Promise<boolean> {
    return new Promise((resolve) => {
        const proc = spawn('python', ['--version'], { shell: true });
        proc.on('close', (code) => {
            resolve(code === 0);
        });
        proc.on('error', () => {
            resolve(false);
        });
    });
}

/**
 * Prompt user for hospital self-assessment data interactively
 */
export async function promptHospitalData(): Promise<string> {
    const readline = require('readline');

    const rl = readline.createInterface({
        input: process.stdin,
        output: process.stdout
    });

    return new Promise((resolve) => {
        console.log('\n请输入医院自评数据（JSON格式）');
        console.log('或者按 Enter 使用默认示例数据\n');

        rl.question('是否使用默认示例数据? (y/n): ', (answer: string) => {
            if (answer.toLowerCase() === 'y' || answer === '') {
                rl.close();
                resolve('data/hospitals/sample_hospital.json');
            } else {
                rl.question('请输入医院数据文件路径: ', (filePath: string) => {
                    rl.close();
                    if (fs.existsSync(filePath)) {
                        resolve(filePath);
                    } else {
                        console.error(`文件不存在: ${filePath}，使用默认示例数据`);
                        resolve('data/hospitals/sample_hospital.json');
                    }
                });
            }
        });
    });
}

/**
 * Display analysis results in a friendly format
 */
export function displayResults(data: any): void {
    printSection('分析结果');

    if (data.summary) {
        const summary = data.summary;
        printKeyValue('总条款数', String(summary.totalClauses || 0));
        printKeyValue('已达标', String(summary.metClauses || 0));
        printKeyValue('部分达标', String(summary.partiallyMetClauses || 0));
        printKeyValue('未达标', String(summary.unmetClauses || 0));
        printKeyValue('达标率', `${summary.completionRate || 0}%`);
    }

    if (data.criticalPath && data.criticalPath.length > 0) {
        console.log('\n关键路径条款:');
        data.criticalPath.forEach((clause: string, idx: number) => {
            console.log(`  ${idx + 1}. ${clause}`);
        });
    }

    if (data.topUnmet && data.topUnmet.length > 0) {
        console.log('\n优先处理条款 (Top 5):');
        data.topUnmet.slice(0, 5).forEach((clause: any, idx: number) => {
            const statusBadge = clause.status === 'met' ? '[达标]' :
                               clause.status === 'partially_met' ? '[部分达标]' : '[未达标]';
            console.log(`  ${idx + 1}. ${statusBadge} [${clause.id}] ${clause.name}`);
        });
    }

    if (data.risks && data.risks.length > 0) {
        console.log('\n风险提示:');
        data.risks.forEach((risk: string) => {
            console.log(`  ! ${risk}`);
        });
    }

    console.log('');
}

/**
 * Handle errors with friendly messages
 */
export function handleError(error: any, context: string = '操作'): void {
    console.error(`\n错误: ${context}失败`);

    if (error.message) {
        // Check for common Python errors
        if (error.message.includes('No module named')) {
            console.error('Python 依赖模块未安装，请运行: pip install -r requirements.txt');
        } else if (error.message.includes('FileNotFoundError') || error.message.includes('文件不存在')) {
            console.error('请检查文件路径是否正确');
        } else if (error.message.includes('JSONDecodeError') || error.message.includes('JSON')) {
            console.error('请检查 JSON 文件格式是否正确');
        } else {
            console.error(error.message);
        }
    }

    if ((error as any).stderr) {
        console.error('\nPython 错误输出:');
        console.error((error as any).stderr);
    }
}

// Main entry point when run directly
if (require.main === module) {
    const args = process.argv.slice(2);
    const command = args[0];

    if (!command) {
        console.log('Grade Review Planner - 等级评审达标路径推理器');
        console.log('用法: grplanner <命令> [选项]');
        console.log('');
        console.log('可用命令:');
        console.log('  init [name]       初始化新的评审项目');
        console.log('  analyze           执行达标分析');
        console.log('  help              显示帮助信息');
        console.log('');
        console.log('示例:');
        console.log('  grplanner init my-project');
        console.log('  grplanner analyze --standard data/standards.json --hospital data/hospital.json');
        process.exit(0);
    }

    if (command === 'help' || command === '--help' || command === '-h') {
        console.log('Grade Review Planner - 等级评审达标路径推理器');
        console.log('');
        console.log('用法: grplanner <命令> [选项]');
        console.log('');
        console.log('可用命令:');
        console.log('  init [name]           初始化新的评审项目');
        console.log('  analyze [选项]        执行达标分析');
        console.log('    --standard <文件>   评审标准文件路径');
        console.log('    --hospital <文件>    医院自评数据文件路径');
        console.log('    --report            生成LLM叙事化报告');
        console.log('    --visualize         生成HTML可视化');
        console.log('    --output <目录>      输出目录');
        console.log('    --format <格式>      输出格式 (json|html|markdown)');
        console.log('  help                  显示帮助信息');
        process.exit(0);
    }

    if (command === 'init') {
        const projectName = args[1] || 'grade-review-project';
        executeInit({ projectName })
            .then((code) => process.exit(code))
            .catch((err) => {
                handleError(err, '初始化项目');
                process.exit(1);
            });
        // No return needed - process.exit() is called above
    }

    if (command === 'analyze') {
        // Parse analyze-specific arguments
        const analyzeArgs = args.slice(1);
        const options: AnalyzeCommandOptions = {
            standard: '',
            hospital: ''
        };

        for (let i = 0; i < analyzeArgs.length; i++) {
            const arg = analyzeArgs[i];
            if (arg === '--standard' && i + 1 < analyzeArgs.length) {
                options.standard = analyzeArgs[++i];
            } else if (arg === '--hospital' && i + 1 < analyzeArgs.length) {
                options.hospital = analyzeArgs[++i];
            } else if (arg === '--output' && i + 1 < analyzeArgs.length) {
                options.output = analyzeArgs[++i];
            } else if (arg === '--format' && i + 1 < analyzeArgs.length) {
                options.format = analyzeArgs[++i] as any;
            } else if (arg === '--report') {
                options.report = true;
            } else if (arg === '--visualize') {
                options.visualize = true;
            } else if (arg === '--interactive') {
                options.interactive = true;
            }
        }

        executeAnalyze(options)
            .then((code) => process.exit(code))
            .catch((err) => {
                handleError(err, '执行分析');
                process.exit(1);
            });
        // No return needed - process.exit() is called above
    }

    console.error(`未知命令: ${command}`);
    console.error('运行 "grplanner help" 查看可用命令');
    process.exit(1);
}
