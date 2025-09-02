#!/usr/bin/env node
/**
 * PMC项目Memory数据恢复脚本
 * 自动生成于: 2025-09-02T13:06:34.299Z
 */

const fs = require('fs').promises;
const path = require('path');

const BACKUP_DIR = 'S:\PG-PMC\data\database\memory-backup\backup_2025-09-02T13-06-34-285Z';
const RESTORE_PATHS = [
  "S:\\PG-PMC\\docs\\02-开发\\memory.json",
  "S:\\PG-PMC\\bak\\github_repo\\docs\\02-开发\\memory.json"
];

async function restore() {
    console.log('开始恢复memory数据...');
    
    for (const originalPath of RESTORE_PATHS) {
        const fileName = path.basename(originalPath);
        const backupFilePath = path.join(BACKUP_DIR, fileName);
        
        try {
            await fs.copyFile(backupFilePath, originalPath);
            console.log(`恢复文件: ${backupFilePath} -> ${originalPath}`);
        } catch (error) {
            console.error(`恢复文件失败 ${originalPath}: ${error.message}`);
        }
    }
    
    console.log('数据恢复完成');
}

restore().catch(console.error);
