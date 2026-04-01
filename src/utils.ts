/**
 * Utility functions for Grade Review Planner CLI
 */

import * as fs from 'fs';
import * as path from 'path';

/**
 * Check if a file exists
 */
export function fileExists(filePath: string): boolean {
    try {
        return fs.existsSync(filePath);
    } catch {
        return false;
    }
}

/**
 * Read JSON file safely
 */
export function readJsonFile<T = any>(filePath: string): T | null {
    try {
        const content = fs.readFileSync(filePath, 'utf-8');
        return JSON.parse(content) as T;
    } catch (err) {
        console.error(`读取 JSON 文件失败: ${filePath}`, err);
        return null;
    }
}

/**
 * Write JSON file with formatting
 */
export function writeJsonFile(filePath: string, data: any, pretty = true): boolean {
    try {
        const dir = path.dirname(filePath);
        if (!fs.existsSync(dir)) {
            fs.mkdirSync(dir, { recursive: true });
        }
        const content = pretty ? JSON.stringify(data, null, 2) : JSON.stringify(data);
        fs.writeFileSync(filePath, content, 'utf-8');
        return true;
    } catch (err) {
        console.error(`写入 JSON 文件失败: ${filePath}`, err);
        return false;
    }
}

/**
 * Ensure directory exists
 */
export function ensureDir(dirPath: string): boolean {
    try {
        if (!fs.existsSync(dirPath)) {
            fs.mkdirSync(dirPath, { recursive: true });
        }
        return true;
    } catch (err) {
        console.error(`创建目录失败: ${dirPath}`, err);
        return false;
    }
}

/**
 * Get relative path from base
 */
export function relativePath(from: string, to: string): string {
    return path.relative(from, to);
}

/**
 * Format file size for display
 */
export function formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

/**
 * Print a formatted section header
 */
export function printSection(title: string, width = 50): void {
    console.log('');
    console.log('='.repeat(width));
    console.log(title);
    console.log('='.repeat(width));
}

/**
 * Print key-value pairs in aligned format
 */
export function printKeyValue(key: string, value: string, keyWidth = 20): void {
    const padding = keyWidth - key.length;
    console.log(`${key}${' '.repeat(Math.max(1, padding))}: ${value}`);
}

/**
 * Spinner for progress indication
 */
export class Spinner {
    private current = 0;
    private chars = ['|', '/', '-', '\\'];
    private interval: NodeJS.Timeout | null = null;

    start(message: string = '处理中'): void {
        process.stdout.write(`${message} ${this.chars[this.current]}`);
        this.interval = setInterval(() => {
            process.stdout.write(`\b${this.chars[this.current]}`);
            this.current = (this.current + 1) % this.chars.length;
        }, 100);
    }

    stop(message?: string): void {
        if (this.interval) {
            clearInterval(this.interval);
            this.interval = null;
        }
        process.stdout.write('\b \b');
        if (message) {
            console.log(message);
        }
    }
}

/**
 * Load environment variables from .env file
 */
export function loadEnv(envPath: string = '.env'): Record<string, string> {
    const env: Record<string, string> = {};
    try {
        if (fs.existsSync(envPath)) {
            const content = fs.readFileSync(envPath, 'utf-8');
            content.split('\n').forEach(line => {
                const trimmed = line.trim();
                if (trimmed && !trimmed.startsWith('#')) {
                    const [key, ...valueParts] = trimmed.split('=');
                    if (key && valueParts.length > 0) {
                        env[key.trim()] = valueParts.join('=').trim();
                    }
                }
            });
        }
    } catch (err) {
        console.warn('加载 .env 文件失败:', err);
    }
    return env;
}
