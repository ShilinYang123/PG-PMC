#!/usr/bin/env node
/**
 * PMC项目Memory数据迁移脚本
 * 将原有的memory.json数据迁移到mcp-knowledge-graph格式
 * 作者：雨俊
 * 日期：2025-01-27
 */

const fs = require('fs').promises;
const path = require('path');

// 配置路径
const CONFIG = {
    // 原有memory数据文件路径
    oldMemoryFiles: [
        'S:\\PG-PMC\\docs\\02-开发\\memory.json',
        'S:\\PG-PMC\\bak\\github_repo\\docs\\02-开发\\memory.json'
    ],
    // 新的mcp-knowledge-graph存储路径
    newMemoryPath: 'S:\\PG-PMC\\tools\\MCP\\servers\\mcp-knowledge-graph\\.aim',
    // 备份目录
    backupPath: 'S:\\PG-PMC\\data\\database\\memory-backup',
    // 迁移日志文件
    logFile: 'S:\\PG-PMC\\logs\\memory-migration.log'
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
 * 读取原有memory.json文件
 */
async function readOldMemoryData() {
    const allData = {
        entities: [],
        relations: []
    };
    
    for (const filePath of CONFIG.oldMemoryFiles) {
        try {
            const data = await fs.readFile(filePath, 'utf8');
            const parsed = JSON.parse(data);
            
            if (parsed.entities && Array.isArray(parsed.entities)) {
                allData.entities.push(...parsed.entities);
            }
            if (parsed.relations && Array.isArray(parsed.relations)) {
                allData.relations.push(...parsed.relations);
            }
            
            log(`成功读取原有数据文件: ${filePath}`);
        } catch (error) {
            log(`读取文件失败 ${filePath}: ${error.message}`, 'WARN');
        }
    }
    
    return allData;
}

/**
 * 转换数据格式到mcp-knowledge-graph格式
 */
function convertToMcpFormat(oldData) {
    const mcpData = [];
    
    // 添加文件头标识
    mcpData.push({
        type: '_aim',
        source: 'mcp-knowledge-graph',
        migrated_from: 'PMC-legacy-memory',
        migration_date: new Date().toISOString()
    });
    
    // 转换实体数据
    if (oldData.entities && oldData.entities.length > 0) {
        oldData.entities.forEach((entity, index) => {
            mcpData.push({
                type: 'entity',
                id: entity.id || `migrated_entity_${index}`,
                name: entity.name || `未命名实体_${index}`,
                entityType: entity.type || entity.entityType || 'general',
                observations: entity.observations || entity.description ? [entity.description] : [],
                migrated: true,
                original_data: entity
            });
        });
        log(`转换了 ${oldData.entities.length} 个实体`);
    }
    
    // 转换关系数据
    if (oldData.relations && oldData.relations.length > 0) {
        oldData.relations.forEach((relation, index) => {
            mcpData.push({
                type: 'relation',
                from: relation.from || relation.source,
                to: relation.to || relation.target,
                relationType: relation.type || relation.relationType || 'related_to',
                migrated: true,
                original_data: relation
            });
        });
        log(`转换了 ${oldData.relations.length} 个关系`);
    }
    
    return mcpData;
}

/**
 * 创建备份
 */
async function createBackup() {
    await ensureDirectory(CONFIG.backupPath);
    
    const backupTimestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const backupDir = path.join(CONFIG.backupPath, `backup_${backupTimestamp}`);
    await ensureDirectory(backupDir);
    
    // 备份原有文件
    for (const filePath of CONFIG.oldMemoryFiles) {
        try {
            const fileName = path.basename(filePath);
            const backupFilePath = path.join(backupDir, fileName);
            await fs.copyFile(filePath, backupFilePath);
            log(`备份文件: ${filePath} -> ${backupFilePath}`);
        } catch (error) {
            log(`备份文件失败 ${filePath}: ${error.message}`, 'WARN');
        }
    }
    
    return backupDir;
}

/**
 * 写入新的memory数据
 */
async function writeNewMemoryData(mcpData) {
    await ensureDirectory(CONFIG.newMemoryPath);
    
    const memoryFilePath = path.join(CONFIG.newMemoryPath, 'memory.jsonl');
    
    // 将数据写入JSONL格式
    const jsonlContent = mcpData.map(item => JSON.stringify(item)).join('\n');
    
    await fs.writeFile(memoryFilePath, jsonlContent, 'utf8');
    log(`成功写入新的memory数据文件: ${memoryFilePath}`);
    log(`写入了 ${mcpData.length} 条记录`);
    
    return memoryFilePath;
}

/**
 * 验证迁移结果
 */
async function validateMigration(memoryFilePath) {
    try {
        const content = await fs.readFile(memoryFilePath, 'utf8');
        const lines = content.trim().split('\n');
        
        let entityCount = 0;
        let relationCount = 0;
        let hasHeader = false;
        
        lines.forEach(line => {
            const item = JSON.parse(line);
            if (item.type === '_aim') hasHeader = true;
            else if (item.type === 'entity') entityCount++;
            else if (item.type === 'relation') relationCount++;
        });
        
        log(`验证结果: 文件头=${hasHeader}, 实体=${entityCount}, 关系=${relationCount}`);
        return { hasHeader, entityCount, relationCount, totalLines: lines.length };
    } catch (error) {
        log(`验证失败: ${error.message}`, 'ERROR');
        return null;
    }
}

/**
 * 创建恢复脚本
 */
async function createRestoreScript(backupDir) {
    const restoreScript = `#!/usr/bin/env node
/**
 * PMC项目Memory数据恢复脚本
 * 自动生成于: ${new Date().toISOString()}
 */

const fs = require('fs').promises;
const path = require('path');

const BACKUP_DIR = '${backupDir}';
const RESTORE_PATHS = ${JSON.stringify(CONFIG.oldMemoryFiles, null, 2)};

async function restore() {
    console.log('开始恢复memory数据...');
    
    for (const originalPath of RESTORE_PATHS) {
        const fileName = path.basename(originalPath);
        const backupFilePath = path.join(BACKUP_DIR, fileName);
        
        try {
            await fs.copyFile(backupFilePath, originalPath);
            console.log(\`恢复文件: \${backupFilePath} -> \${originalPath}\`);
        } catch (error) {
            console.error(\`恢复文件失败 \${originalPath}: \${error.message}\`);
        }
    }
    
    console.log('数据恢复完成');
}

restore().catch(console.error);
`;
    
    const restoreScriptPath = path.join(backupDir, 'restore.js');
    await fs.writeFile(restoreScriptPath, restoreScript, 'utf8');
    log(`创建恢复脚本: ${restoreScriptPath}`);
    
    return restoreScriptPath;
}

/**
 * 写入迁移日志
 */
async function writeLog(logMessages) {
    await ensureDirectory(path.dirname(CONFIG.logFile));
    const logContent = logMessages.join('\n') + '\n';
    await fs.writeFile(CONFIG.logFile, logContent, 'utf8');
}

/**
 * 主迁移函数
 */
async function migrate() {
    const logMessages = [];
    
    try {
        logMessages.push(log('开始PMC项目Memory数据迁移'));
        
        // 1. 创建备份
        logMessages.push(log('步骤1: 创建数据备份'));
        const backupDir = await createBackup();
        
        // 2. 读取原有数据
        logMessages.push(log('步骤2: 读取原有memory数据'));
        const oldData = await readOldMemoryData();
        
        if (oldData.entities.length === 0 && oldData.relations.length === 0) {
            logMessages.push(log('原有数据为空，创建空的mcp-knowledge-graph文件'));
            await ensureDirectory(CONFIG.newMemoryPath);
            const emptyData = [{
                type: '_aim',
                source: 'mcp-knowledge-graph',
                created: new Date().toISOString(),
                note: 'PMC项目初始化memory文件'
            }];
            await writeNewMemoryData(emptyData);
        } else {
            // 3. 转换数据格式
            logMessages.push(log('步骤3: 转换数据格式'));
            const mcpData = convertToMcpFormat(oldData);
            
            // 4. 写入新格式数据
            logMessages.push(log('步骤4: 写入新格式数据'));
            const memoryFilePath = await writeNewMemoryData(mcpData);
            
            // 5. 验证迁移结果
            logMessages.push(log('步骤5: 验证迁移结果'));
            const validation = await validateMigration(memoryFilePath);
            if (validation) {
                logMessages.push(log(`迁移验证成功: ${JSON.stringify(validation)}`));
            }
        }
        
        // 6. 创建恢复脚本
        logMessages.push(log('步骤6: 创建恢复脚本'));
        const restoreScriptPath = await createRestoreScript(backupDir);
        
        logMessages.push(log('PMC项目Memory数据迁移完成'));
        logMessages.push(log(`备份目录: ${backupDir}`));
        logMessages.push(log(`恢复脚本: ${restoreScriptPath}`));
        
    } catch (error) {
        logMessages.push(log(`迁移失败: ${error.message}`, 'ERROR'));
        throw error;
    } finally {
        await writeLog(logMessages);
    }
}

// 如果直接运行此脚本
if (require.main === module) {
    migrate().catch(error => {
        console.error('迁移失败:', error);
        process.exit(1);
    });
}

module.exports = { migrate, CONFIG };