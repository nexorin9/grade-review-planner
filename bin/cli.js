#!/usr/bin/env node

/**
 * Grade Review Planner CLI Entry Point
 * 医院等级评审达标路径推理器 - Node.js CLI 包装器
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

function runPython(script, args = []) {
    return new Promise((resolve, reject) => {
        const pythonScript = path.join(__dirname, '..', 'src', script);
        const proc = spawn('python', [pythonScript, ...args], {
            stdio: 'inherit',
            shell: true
        });
        proc.on('close', (code) => {
            if (code === 0) {
                resolve(0);
            } else {
                reject(new Error(`Python script exited with code ${code}`));
            }
        });
        proc.on('error', (err) => {
            reject(err);
        });
    });
}

async function main() {
    const args = process.argv.slice(2);
    const command = args[0];

    if (!command) {
        console.log('grade-review-planner - 医院等级评审达标路径推理器');
        console.log('用法: grplanner <命令> [选项]');
        console.log('');
        console.log('可用命令:');
        console.log('  init       初始化新的评审项目');
        console.log('  analyze    执行达标分析');
        console.log('  help       显示帮助信息');
        console.log('');
        console.log('示例:');
        console.log('  grplanner init my-project');
        console.log('  grplanner analyze --standard data/standards.json --hospital data/hospital.json');
        process.exit(0);
    }

    if (command === 'help' || command === '--help' || command === '-h') {
        console.log('grade-review-planner - 医院等级评审达标路径推理器');
        console.log('');
        console.log('用法: grplanner <命令> [选项]');
        console.log('');
        console.log('可用命令:');
        console.log('  init [name]           初始化新的评审项目');
        console.log('  analyze [选项]       执行达标分析');
        console.log('    --standard <文件>   评审标准文件路径');
        console.log('    --hospital <文件>   医院自评数据文件路径');
        console.log('    --report            生成LLM叙事化报告');
        console.log('    --visualize         生成HTML可视化');
        console.log('    --output <目录>     输出目录');
        console.log('    --format <格式>     输出格式 (json|html|markdown)');
        console.log('    --interactive       交互式数据输入');
        console.log('  help                 显示帮助信息');
        process.exit(0);
    }

    if (command === 'init') {
        const projectName = args[1] || 'grade-review-project';
        console.log(`正在初始化项目: ${projectName}`);
        const projectPath = path.join(process.cwd(), projectName);
        if (fs.existsSync(projectPath)) {
            console.error(`错误: 目录 ${projectName} 已存在`);
            process.exit(1);
        }
        fs.mkdirSync(projectPath, { recursive: true });
        console.log(`项目目录已创建: ${projectPath}`);
        process.exit(0);
    }

    if (command === 'analyze') {
        const { Command } = require('commander');
        const program = new Command();
        const readline = require('readline');

        program
            .name('grplanner analyze')
            .description('执行等级评审达标分析')
            .option('--standard <file>', '评审标准文件路径')
            .option('--hospital <file>', '医院自评数据文件路径')
            .option('--report', '生成LLM叙事化报告')
            .option('--visualize', '生成HTML可视化')
            .option('--output <dir>', '输出目录', './output')
            .option('--format <format>', '输出格式', 'json')
            .option('--interactive', '启动交互式数据输入流程')
            .parse(process.argv);

        const opts = program.opts();

        // Interactive mode: prompt for missing files
        if (opts.interactive) {
            const rl = readline.createInterface({
                input: process.stdin,
                output: process.stdout
            });

            const question = (prompt) => new Promise((resolve) => rl.question(prompt, resolve));

            console.log('\n=== 交互式数据输入 ===\n');

            // Get standard file
            if (!opts.standard) {
                const defaultStandard = path.join(process.cwd(), 'data', 'standards', 'sample_grade_standard.json');
                console.log('评审标准文件路径:');
                console.log(`  (直接回车使用默认: ${defaultStandard})`);
                const standardAnswer = await question('  请输入路径: ');
                opts.standard = standardAnswer.trim() || defaultStandard;
            }

            // Get hospital file
            if (!opts.hospital) {
                const defaultHospital = path.join(process.cwd(), 'data', 'hospitals', 'sample_hospital.json');
                console.log('\n医院自评数据文件路径:');
                console.log(`  (直接回车使用默认: ${defaultHospital})`);
                const hospitalAnswer = await question('  请输入路径: ');
                opts.hospital = hospitalAnswer.trim() || defaultHospital;
            }

            rl.close();
            console.log('');
        }

        if (!opts.standard || !opts.hospital) {
            console.error('错误: 需要指定 --standard 和 --hospital 参数');
            console.error('用法: grplanner analyze --standard <文件> --hospital <文件>');
            console.error('或使用 --interactive 交互式输入');
            process.exit(1);
        }

        // Validate files exist
        if (!fs.existsSync(opts.standard)) {
            console.error(`错误: 评审标准文件不存在: ${opts.standard}`);
            process.exit(1);
        }
        if (!fs.existsSync(opts.hospital)) {
            console.error(`错误: 医院数据文件不存在: ${opts.hospital}`);
            process.exit(1);
        }

        console.log('正在执行分析...');
        console.log(`评审标准: ${opts.standard}`);
        console.log(`医院数据: ${opts.hospital}`);

        // Call Python backend for analysis
        const pythonArgs = [
            path.join(__dirname, '..', 'src', 'cli.py'),
            'analyze',
            '--standard', opts.standard,
            '--hospital', opts.hospital,
            '--output', opts.output,
            '--format', opts.format
        ];

        if (opts.report) pythonArgs.push('--report');
        if (opts.visualize) pythonArgs.push('--visualize');

        const proc = spawn('python', pythonArgs, { stdio: 'inherit' });
        proc.on('close', (code) => process.exit(code || 0));
        proc.on('error', (err) => {
            console.error('执行分析时出错:', err.message);
            process.exit(1);
        });
        return;
    }

    console.error(`未知命令: ${command}`);
    console.error('运行 "grplanner help" 查看可用命令');
    process.exit(1);
}

main();
