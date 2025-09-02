#!/usr/bin/env node
/**
 * PMC项目系统优化脚本
 * 包括缓存优化、性能监控和资源管理
 * 作者：雨俊
 * 日期：2025-01-27
 */

const fs = require('fs').promises;
const path = require('path');
const { exec } = require('child_process');
const util = require('util');
const execAsync = util.promisify(exec);

// 配置参数
const CONFIG = {
    // PMC项目路径
    projectPath: 'S:\\PG-PMC',
    // 缓存目录
    cacheDir: 'S:\\PG-PMC\\data\\cache',
    // 日志目录
    logDir: 'S:\\PG-PMC\\logs',
    // 性能监控配置
    monitoring: {
        interval: 30000, // 30秒监控间隔
        maxLogSize: 10 * 1024 * 1024, // 10MB最大日志文件大小
        retentionDays: 7 // 日志保留天数
    },
    // 缓存优化配置
    cache: {
        maxSize: 100 * 1024 * 1024, // 100MB最大缓存大小
        ttl: 24 * 60 * 60 * 1000, // 24小时TTL
        cleanupInterval: 60 * 60 * 1000 // 1小时清理间隔
    }
};

/**
 * 日志记录函数
 */
function log(message, level = 'INFO') {
    const timestamp = new Date().toISOString();
    const logMessage = `[${timestamp}] [${level}] ${message}`;
    console.log(logMessage);
    return logMessage;
}

/**
 * 确保目录存在
 */
async function ensureDirectory(dirPath) {
    try {
        await fs.access(dirPath);
    } catch (error) {
        await fs.mkdir(dirPath, { recursive: true });
        log(`创建目录: ${dirPath}`);
    }
}

/**
 * 获取目录大小
 */
async function getDirectorySize(dirPath) {
    let totalSize = 0;
    
    try {
        const items = await fs.readdir(dirPath, { withFileTypes: true });
        
        for (const item of items) {
            const itemPath = path.join(dirPath, item.name);
            
            if (item.isDirectory()) {
                totalSize += await getDirectorySize(itemPath);
            } else {
                const stats = await fs.stat(itemPath);
                totalSize += stats.size;
            }
        }
    } catch (error) {
        log(`获取目录大小失败 ${dirPath}: ${error.message}`, 'WARN');
    }
    
    return totalSize;
}

/**
 * 清理过期缓存文件
 */
async function cleanupCache() {
    log('开始清理过期缓存文件');
    
    try {
        await ensureDirectory(CONFIG.cacheDir);
        const items = await fs.readdir(CONFIG.cacheDir, { withFileTypes: true });
        
        let cleanedCount = 0;
        let cleanedSize = 0;
        const now = Date.now();
        
        for (const item of items) {
            const itemPath = path.join(CONFIG.cacheDir, item.name);
            
            try {
                const stats = await fs.stat(itemPath);
                const age = now - stats.mtime.getTime();
                
                // 清理超过TTL的文件
                if (age > CONFIG.cache.ttl) {
                    if (item.isDirectory()) {
                        await fs.rmdir(itemPath, { recursive: true });
                    } else {
                        await fs.unlink(itemPath);
                    }
                    cleanedCount++;
                    cleanedSize += stats.size;
                    log(`清理过期缓存: ${itemPath}`);
                }
            } catch (error) {
                log(`清理缓存文件失败 ${itemPath}: ${error.message}`, 'WARN');
            }
        }
        
        log(`缓存清理完成: 清理了 ${cleanedCount} 个文件，释放 ${(cleanedSize / 1024 / 1024).toFixed(2)} MB`);
        return { cleanedCount, cleanedSize };
        
    } catch (error) {
        log(`缓存清理失败: ${error.message}`, 'ERROR');
        return { cleanedCount: 0, cleanedSize: 0 };
    }
}

/**
 * 检查缓存大小并清理
 */
async function manageCacheSize() {
    try {
        const cacheSize = await getDirectorySize(CONFIG.cacheDir);
        log(`当前缓存大小: ${(cacheSize / 1024 / 1024).toFixed(2)} MB`);
        
        if (cacheSize > CONFIG.cache.maxSize) {
            log('缓存大小超过限制，开始清理最旧的文件');
            
            const items = await fs.readdir(CONFIG.cacheDir, { withFileTypes: true });
            const fileStats = [];
            
            for (const item of items) {
                const itemPath = path.join(CONFIG.cacheDir, item.name);
                try {
                    const stats = await fs.stat(itemPath);
                    fileStats.push({ path: itemPath, mtime: stats.mtime, size: stats.size, isDirectory: item.isDirectory() });
                } catch (error) {
                    log(`获取文件状态失败 ${itemPath}: ${error.message}`, 'WARN');
                }
            }
            
            // 按修改时间排序，最旧的在前
            fileStats.sort((a, b) => a.mtime - b.mtime);
            
            let currentSize = cacheSize;
            let cleanedCount = 0;
            
            for (const file of fileStats) {
                if (currentSize <= CONFIG.cache.maxSize) break;
                
                try {
                    if (file.isDirectory) {
                        await fs.rmdir(file.path, { recursive: true });
                    } else {
                        await fs.unlink(file.path);
                    }
                    currentSize -= file.size;
                    cleanedCount++;
                    log(`清理缓存文件: ${file.path}`);
                } catch (error) {
                    log(`清理文件失败 ${file.path}: ${error.message}`, 'WARN');
                }
            }
            
            log(`缓存大小管理完成: 清理了 ${cleanedCount} 个文件`);
        }
        
    } catch (error) {
        log(`缓存大小管理失败: ${error.message}`, 'ERROR');
    }
}

/**
 * 获取系统性能信息
 */
async function getSystemPerformance() {
    const performance = {
        timestamp: new Date().toISOString(),
        memory: process.memoryUsage(),
        uptime: process.uptime(),
        cpu: process.cpuUsage()
    };
    
    try {
        // 获取磁盘使用情况
        const { stdout: diskInfo } = await execAsync('wmic logicaldisk get size,freespace,caption');
        performance.disk = diskInfo;
        
        // 获取进程信息
        const { stdout: processInfo } = await execAsync('tasklist /fi "imagename eq node.exe" /fo csv');
        performance.processes = processInfo;
        
    } catch (error) {
        log(`获取系统信息失败: ${error.message}`, 'WARN');
    }
    
    return performance;
}

/**
 * 写入性能监控日志
 */
async function writePerformanceLog(performance) {
    await ensureDirectory(CONFIG.logDir);
    
    const logFile = path.join(CONFIG.logDir, `performance-${new Date().toISOString().split('T')[0]}.log`);
    const logEntry = JSON.stringify(performance) + '\n';
    
    try {
        await fs.appendFile(logFile, logEntry);
        
        // 检查日志文件大小
        const stats = await fs.stat(logFile);
        if (stats.size > CONFIG.monitoring.maxLogSize) {
            // 轮转日志文件
            const rotatedFile = logFile.replace('.log', `-${Date.now()}.log`);
            await fs.rename(logFile, rotatedFile);
            log(`日志文件轮转: ${logFile} -> ${rotatedFile}`);
        }
        
    } catch (error) {
        log(`写入性能日志失败: ${error.message}`, 'ERROR');
    }
}

/**
 * 清理过期日志文件
 */
async function cleanupLogs() {
    try {
        const items = await fs.readdir(CONFIG.logDir);
        const now = Date.now();
        const retentionTime = CONFIG.monitoring.retentionDays * 24 * 60 * 60 * 1000;
        
        let cleanedCount = 0;
        
        for (const item of items) {
            const itemPath = path.join(CONFIG.logDir, item);
            
            try {
                const stats = await fs.stat(itemPath);
                const age = now - stats.mtime.getTime();
                
                if (age > retentionTime && item.endsWith('.log')) {
                    await fs.unlink(itemPath);
                    cleanedCount++;
                    log(`清理过期日志: ${itemPath}`);
                }
            } catch (error) {
                log(`清理日志文件失败 ${itemPath}: ${error.message}`, 'WARN');
            }
        }
        
        log(`日志清理完成: 清理了 ${cleanedCount} 个文件`);
        
    } catch (error) {
        log(`日志清理失败: ${error.message}`, 'ERROR');
    }
}

/**
 * 优化mcp-knowledge-graph性能
 */
async function optimizeMcpKnowledgeGraph() {
    log('开始优化mcp-knowledge-graph性能');
    
    const mcpPath = path.join(CONFIG.projectPath, 'tools', 'MCP', 'servers', 'mcp-knowledge-graph');
    const memoryFile = path.join(mcpPath, '.aim', 'memory.jsonl');
    
    try {
        // 检查memory文件大小
        const stats = await fs.stat(memoryFile);
        const fileSizeMB = stats.size / 1024 / 1024;
        
        log(`mcp-knowledge-graph memory文件大小: ${fileSizeMB.toFixed(2)} MB`);
        
        if (fileSizeMB > 50) { // 如果文件大于50MB
            log('memory文件较大，建议进行数据压缩或归档');
            
            // 创建备份
            const backupFile = memoryFile.replace('.jsonl', `-backup-${Date.now()}.jsonl`);
            await fs.copyFile(memoryFile, backupFile);
            log(`创建memory文件备份: ${backupFile}`);
            
            // 这里可以添加数据压缩逻辑
            // 例如：移除重复数据、压缩观察记录等
        }
        
        // 检查.aim目录结构
        const aimDir = path.join(mcpPath, '.aim');
        const aimItems = await fs.readdir(aimDir);
        log(`mcp-knowledge-graph .aim目录包含 ${aimItems.length} 个文件`);
        
    } catch (error) {
        log(`优化mcp-knowledge-graph失败: ${error.message}`, 'WARN');
    }
}

/**
 * 生成系统优化报告
 */
async function generateOptimizationReport() {
    const report = {
        timestamp: new Date().toISOString(),
        system: await getSystemPerformance(),
        cache: {
            size: await getDirectorySize(CONFIG.cacheDir),
            maxSize: CONFIG.cache.maxSize
        },
        logs: {
            directory: CONFIG.logDir,
            retentionDays: CONFIG.monitoring.retentionDays
        },
        recommendations: []
    };
    
    // 生成建议
    if (report.cache.size > report.cache.maxSize * 0.8) {
        report.recommendations.push('缓存使用率较高，建议增加清理频率');
    }
    
    if (report.system.memory.heapUsed > 100 * 1024 * 1024) {
        report.recommendations.push('内存使用较高，建议监控内存泄漏');
    }
    
    // 写入报告文件
    const reportFile = path.join(CONFIG.logDir, `optimization-report-${new Date().toISOString().split('T')[0]}.json`);
    await fs.writeFile(reportFile, JSON.stringify(report, null, 2));
    
    log(`生成优化报告: ${reportFile}`);
    return report;
}

/**
 * 主优化函数
 */
async function optimize() {
    try {
        log('开始PMC项目系统优化');
        
        // 1. 清理过期缓存
        await cleanupCache();
        
        // 2. 管理缓存大小
        await manageCacheSize();
        
        // 3. 清理过期日志
        await cleanupLogs();
        
        // 4. 优化mcp-knowledge-graph
        await optimizeMcpKnowledgeGraph();
        
        // 5. 记录性能信息
        const performance = await getSystemPerformance();
        await writePerformanceLog(performance);
        
        // 6. 生成优化报告
        const report = await generateOptimizationReport();
        
        log('PMC项目系统优化完成');
        
        // 输出优化摘要
        console.log('\n=== 优化摘要 ===');
        console.log(`缓存大小: ${(report.cache.size / 1024 / 1024).toFixed(2)} MB / ${(report.cache.maxSize / 1024 / 1024).toFixed(2)} MB`);
        console.log(`内存使用: ${(report.system.memory.heapUsed / 1024 / 1024).toFixed(2)} MB`);
        console.log(`运行时间: ${(report.system.uptime / 60).toFixed(2)} 分钟`);
        
        if (report.recommendations.length > 0) {
            console.log('\n建议:');
            report.recommendations.forEach((rec, index) => {
                console.log(`${index + 1}. ${rec}`);
            });
        }
        
        return report;
        
    } catch (error) {
        log(`系统优化失败: ${error.message}`, 'ERROR');
        throw error;
    }
}

/**
 * 启动性能监控
 */
function startMonitoring() {
    log('启动性能监控');
    
    const monitoringInterval = setInterval(async () => {
        try {
            const performance = await getSystemPerformance();
            await writePerformanceLog(performance);
            
            // 检查是否需要清理缓存
            const cacheSize = await getDirectorySize(CONFIG.cacheDir);
            if (cacheSize > CONFIG.cache.maxSize) {
                await manageCacheSize();
            }
            
        } catch (error) {
            log(`性能监控错误: ${error.message}`, 'ERROR');
        }
    }, CONFIG.monitoring.interval);
    
    // 缓存清理定时器
    const cacheCleanupInterval = setInterval(async () => {
        try {
            await cleanupCache();
        } catch (error) {
            log(`定时缓存清理错误: ${error.message}`, 'ERROR');
        }
    }, CONFIG.cache.cleanupInterval);
    
    // 优雅关闭
    process.on('SIGINT', () => {
        log('收到关闭信号，停止监控');
        clearInterval(monitoringInterval);
        clearInterval(cacheCleanupInterval);
        process.exit(0);
    });
    
    return { monitoringInterval, cacheCleanupInterval };
}

// 如果直接运行此脚本
if (require.main === module) {
    const args = process.argv.slice(2);
    
    if (args.includes('--monitor')) {
        startMonitoring();
    } else {
        optimize().catch(error => {
            console.error('优化失败:', error);
            process.exit(1);
        });
    }
}

module.exports = { optimize, startMonitoring, CONFIG };