/**
 * Init Command - 初始化评审项目
 */

import * as fs from 'fs';
import * as path from 'path';

export interface InitCommandOptions {
    projectName: string;
    force?: boolean;
}

/**
 * Standard project directory structure
 */
const PROJECT_STRUCTURE = {
    'data': {
        'standards': '存放评审标准文件',
        'hospitals': '存放医院自评数据',
        'examples': '存放示例报告'
    },
    'output': {
        'reports': '存放生成的报告',
        'visualizations': '存放可视化文件'
    },
    'config': '配置文件目录'
};

/**
 * Generate standard template content
 */
function generateStandardTemplate(): string {
    return JSON.stringify({
        "name": "三级医院评审标准",
        "version": "2020版",
        "description": "医院等级评审标准模板",
        "clauses": [
            {
                "id": "C.1.1",
                "name": "医院资质与基本条件",
                "level": "core",
                "dependencies": [],
                "dataItems": ["执业许可证", "等级证书"],
                "criteria": "医院具备合法执业资质",
                "weight": 1.0
            }
        ]
    }, null, 2);
}

/**
 * Generate hospital data template
 */
function generateHospitalDataTemplate(): string {
    return JSON.stringify({
        "hospitalId": "HOSPITAL_001",
        "hospitalName": "示例医院",
        "assessmentDate": new Date().toISOString().split('T')[0],
        "assessor": "系统管理员",
        "clauses": [
            {
                "clauseId": "C.1.1",
                "status": "unknown",
                "notes": "",
                "evidence": []
            }
        ]
    }, null, 2);
}

/**
 * Generate .env.example content
 */
function generateEnvExample(): string {
    return `# Grade Review Planner Configuration
# 等级评审达标路径推理器配置

# LLM API Configuration / LLM API 配置
# OpenAI
# OPENAI_API_KEY=your_openai_api_key_here

# Anthropic
# ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Google Gemini
# GOOGLE_GENERATIVE_API_KEY=your_gemini_api_key_here

# Analysis Options / 分析选项
# 设置默认 LLM 后端: openai | anthropic | gemini
# DEFAULT_LLM_BACKEND=openai

# Dry Run Mode (不调用真实API)
# DRY_RUN=true

# Verbose Logging
# VERBOSE=true
`;
}

/**
 * Generate project README
 */
function generateProjectReadme(projectName: string): string {
    return `# ${projectName}

医院等级评审达标路径推理项目

## 项目说明

本项目用于管理医院等级评审达标规划。

## 目录结构

- \`data/standards/\` - 评审标准文件
- \`data/hospitals/\` - 医院自评数据
- \`output/\` - 输出报告

## 快速开始

1. 准备评审标准文件 (JSON格式)
2. 准备医院自评数据 (JSON格式)
3. 执行分析:
   \`\`\`bash
   grplanner analyze --standard data/standards/standard.json --hospital data/hospitals/self_assessment.json
   \`\`\`

## 配置

复制 \`.env.example\` 为 \`.env\` 并配置 API 密钥。
`;
}

/**
 * Create project directory structure
 */
export async function createProjectStructure(projectPath: string): Promise<void> {
    // Create base directories
    for (const [dir, description] of Object.entries(PROJECT_STRUCTURE)) {
        const dirPath = path.join(projectPath, dir);
        if (!fs.existsSync(dirPath)) {
            fs.mkdirSync(dirPath, { recursive: true });
            console.log(`创建目录: ${dir}/`);
        }
    }

    // Create data subdirectories
    const dataStandardsPath = path.join(projectPath, 'data', 'standards');
    const dataHospitalsPath = path.join(projectPath, 'data', 'hospitals');
    const dataExamplesPath = path.join(projectPath, 'data', 'examples');
    const outputReportsPath = path.join(projectPath, 'output', 'reports');
    const outputVizPath = path.join(projectPath, 'output', 'visualizations');
    const configPath = path.join(projectPath, 'config');

    [dataStandardsPath, dataHospitalsPath, dataExamplesPath, outputReportsPath, outputVizPath, configPath].forEach(dir => {
        if (!fs.existsSync(dir)) {
            fs.mkdirSync(dir, { recursive: true });
            console.log(`创建目录: ${path.relative(projectPath, dir)}/`);
        }
    });

    // Generate template files
    const standardTemplate = generateStandardTemplate();
    const hospitalTemplate = generateHospitalDataTemplate();
    const envExample = generateEnvExample();
    const readme = generateProjectReadme(path.basename(projectPath));

    // Write template files
    fs.writeFileSync(path.join(dataStandardsPath, 'standard.template.json'), standardTemplate);
    console.log('创建文件: data/standards/standard.template.json');

    fs.writeFileSync(path.join(dataHospitalsPath, 'hospital.template.json'), hospitalTemplate);
    console.log('创建文件: data/hospitals/hospital.template.json');

    fs.writeFileSync(path.join(projectPath, '.env.example'), envExample);
    console.log('创建文件: .env.example');

    fs.writeFileSync(path.join(projectPath, 'README.md'), readme);
    console.log('创建文件: README.md');
}

/**
 * Get list of files to be created
 */
function getFilesToBeCreated(projectPath: string): string[] {
    const files: string[] = [];
    const projectName = path.basename(projectPath);

    files.push(`${projectName}/data/standards/standard.template.json`);
    files.push(`${projectName}/data/hospitals/hospital.template.json`);
    files.push(`${projectName}/.env.example`);
    files.push(`${projectName}/README.md`);

    return files;
}

/**
 * Prompt user for confirmation
 */
function promptConfirmation(message: string): Promise<boolean> {
    const readline = require('readline');
    const rl = readline.createInterface({
        input: process.stdin,
        output: process.stdout
    });

    return new Promise((resolve) => {
        rl.question(`${message} (y/n): `, (answer: string) => {
            rl.close();
            resolve(answer.toLowerCase() === 'y');
        });
    });
}

/**
 * Execute init command
 */
export async function executeInit(options: InitCommandOptions): Promise<number> {
    const { projectName, force = false } = options;
    const projectPath = path.join(process.cwd(), projectName);

    console.log('='.repeat(50));
    console.log('初始化等级评审项目');
    console.log('='.repeat(50));
    console.log(`项目名称: ${projectName}`);
    console.log(`项目路径: ${projectPath}`);
    console.log('='.repeat(50));

    // Check if directory exists
    if (fs.existsSync(projectPath)) {
        if (force) {
            console.log(`警告: 目录已存在，将覆盖原有内容`);
        } else {
            console.error(`错误: 项目目录 ${projectName} 已存在`);
            console.error(`使用 --force 覆盖或选择其他名称`);
            return 1;
        }
    }

    // Show files to be created
    console.log('\n将要创建的文件列表:');
    console.log('-'.repeat(40));
    const files = getFilesToBeCreated(projectPath);
    files.forEach((file) => console.log(`  + ${file}`));
    console.log('-'.repeat(40));
    console.log('');

    // Interactive confirmation
    const confirmed = await promptConfirmation('确认创建以上文件?');
    if (!confirmed) {
        console.log('已取消操作');
        return 0;
    }

    try {
        await createProjectStructure(projectPath);
        console.log('');
        console.log('='.repeat(50));
        console.log('项目初始化完成!');
        console.log('='.repeat(50));
        console.log('');
        console.log('下一步:');
        console.log(`  1. cd ${projectName}`);
        console.log(`  2. 编辑 data/standards/standard.template.json 添加评审标准`);
        console.log(`  3. 编辑 data/hospitals/hospital.template.json 添加自评数据`);
        console.log(`  4. 运行: grplanner analyze --standard data/standards/standard.json --hospital data/hospitals/self_assessment.json`);
        return 0;
    } catch (err) {
        console.error('初始化失败:', err);
        return 1;
    }
}
