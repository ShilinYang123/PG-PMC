#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
临时文件清理工具
安全清理项目中的临时文件、缓存文件和过期日志文件
"""

import os
import sys
import shutil
from datetime import datetime, timedelta
from pathlib import Path
import re

class TempFileCleaner:
    def __init__(self, project_root):
        self.project_root = Path(project_root)
        self.cleaned_files = []
        self.cleaned_dirs = []
        self.errors = []
        
    def clean_debug_logs(self, days_to_keep=7):
        """清理过期的调试日志文件"""
        print("\n=== 清理调试日志文件 ===")
        
        logs_dir = self.project_root / "logs" / "检查报告"
        if not logs_dir.exists():
            return
            
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # 清理调试日志文件
        debug_pattern = re.compile(r'enhanced_check_debug_(\d{8})_(\d{6})\.log')
        
        for log_file in logs_dir.glob("enhanced_check_debug_*.log"):
            match = debug_pattern.match(log_file.name)
            if match:
                date_str = match.group(1)
                time_str = match.group(2)
                try:
                    file_date = datetime.strptime(f"{date_str}_{time_str}", "%Y%m%d_%H%M%S")
                    if file_date < cutoff_date:
                        log_file.unlink()
                        self.cleaned_files.append(str(log_file))
                        print(f"已删除过期调试日志: {log_file.name}")
                except ValueError:
                    print(f"无法解析日期: {log_file.name}")
                    
    def clean_old_reports(self, days_to_keep=30):
        """清理过期的检查报告"""
        print("\n=== 清理过期检查报告 ===")
        
        logs_dir = self.project_root / "logs" / "检查报告"
        if not logs_dir.exists():
            return
            
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # 清理检查报告文件
        report_pattern = re.compile(r'增强版检查报告_(\d{8})_(\d{6})\.md')
        
        for report_file in logs_dir.glob("增强版检查报告_*.md"):
            match = report_pattern.match(report_file.name)
            if match:
                date_str = match.group(1)
                time_str = match.group(2)
                try:
                    file_date = datetime.strptime(f"{date_str}_{time_str}", "%Y%m%d_%H%M%S")
                    if file_date < cutoff_date:
                        report_file.unlink()
                        self.cleaned_files.append(str(report_file))
                        print(f"已删除过期检查报告: {report_file.name}")
                except ValueError:
                    print(f"无法解析日期: {report_file.name}")
                    
    def clean_temp_directories(self):
        """清理临时目录"""
        print("\n=== 清理临时目录 ===")
        
        temp_dirs = [
            self.project_root / "logs" / "temp",
            self.project_root / "logs" / "archive",
        ]
        
        for temp_dir in temp_dirs:
            if temp_dir.exists() and temp_dir.is_dir():
                # 检查目录是否为空或只包含临时文件
                temp_files = list(temp_dir.rglob("*"))
                if not temp_files:
                    print(f"目录为空，跳过: {temp_dir}")
                    continue
                    
                # 清理临时文件
                for item in temp_files:
                    if item.is_file():
                        try:
                            item.unlink()
                            self.cleaned_files.append(str(item))
                            print(f"已删除临时文件: {item.name}")
                        except Exception as e:
                            self.errors.append(f"删除文件失败 {item}: {e}")
                            
    def clean_cache_files(self):
        """清理缓存文件"""
        print("\n=== 清理缓存文件 ===")
        
        # 查找并清理 __pycache__ 目录
        for pycache_dir in self.project_root.rglob("__pycache__"):
            if pycache_dir.is_dir():
                try:
                    shutil.rmtree(pycache_dir)
                    self.cleaned_dirs.append(str(pycache_dir))
                    print(f"已删除缓存目录: {pycache_dir}")
                except Exception as e:
                    self.errors.append(f"删除目录失败 {pycache_dir}: {e}")
                    
        # 清理 .pyc 文件
        for pyc_file in self.project_root.rglob("*.pyc"):
            try:
                pyc_file.unlink()
                self.cleaned_files.append(str(pyc_file))
                print(f"已删除编译文件: {pyc_file.name}")
            except Exception as e:
                self.errors.append(f"删除文件失败 {pyc_file}: {e}")
                
    def clean_log_files(self, days_to_keep=30):
        """清理过期的普通日志文件"""
        print("\n=== 清理过期日志文件 ===")
        
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # 清理根目录下的日志文件
        log_files = [
            self.project_root / "logs" / "application.log",
            self.project_root / "logs" / "errors.log",
            self.project_root / "logs" / "ai_assistant_startup.log",
        ]
        
        for log_file in log_files:
            if log_file.exists():
                try:
                    # 检查文件修改时间
                    mod_time = datetime.fromtimestamp(log_file.stat().st_mtime)
                    if mod_time < cutoff_date:
                        # 不直接删除，而是清空内容
                        with open(log_file, 'w', encoding='utf-8') as f:
                            f.write(f"# 日志文件已于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} 清空\n")
                        print(f"已清空过期日志文件: {log_file.name}")
                except Exception as e:
                    self.errors.append(f"处理日志文件失败 {log_file}: {e}")
                    
    def generate_report(self):
        """生成清理报告"""
        report_path = self.project_root / "logs" / "清理报告" / f"cleanup_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(f"# 临时文件清理报告\n\n")
            f.write(f"- 清理时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"- 清理的文件数量：{len(self.cleaned_files)}\n")
            f.write(f"- 清理的目录数量：{len(self.cleaned_dirs)}\n")
            f.write(f"- 错误数量：{len(self.errors)}\n\n")
            
            if self.cleaned_files:
                f.write("## 已清理的文件\n\n")
                for file_path in self.cleaned_files:
                    f.write(f"- {file_path}\n")
                f.write("\n")
                
            if self.cleaned_dirs:
                f.write("## 已清理的目录\n\n")
                for dir_path in self.cleaned_dirs:
                    f.write(f"- {dir_path}\n")
                f.write("\n")
                
            if self.errors:
                f.write("## 错误信息\n\n")
                for error in self.errors:
                    f.write(f"- {error}\n")
                    
        print(f"\n清理报告已生成: {report_path}")
        
    def run_cleanup(self):
        """执行完整的清理流程"""
        print(f"开始清理项目临时文件: {self.project_root}")
        print("=" * 50)
        
        # 执行各种清理操作
        self.clean_debug_logs(days_to_keep=7)  # 保留7天的调试日志
        self.clean_old_reports(days_to_keep=30)  # 保留30天的检查报告
        self.clean_temp_directories()
        self.clean_cache_files()
        self.clean_log_files(days_to_keep=30)
        
        # 生成报告
        self.generate_report()
        
        print("\n=== 清理完成 ===")
        print(f"清理的文件数量: {len(self.cleaned_files)}")
        print(f"清理的目录数量: {len(self.cleaned_dirs)}")
        if self.errors:
            print(f"遇到错误数量: {len(self.errors)}")
            for error in self.errors:
                print(f"  - {error}")

def main():
    # 获取项目根目录
    if len(sys.argv) > 1:
        project_root = sys.argv[1]
    else:
        project_root = Path(__file__).parent.parent
        
    cleaner = TempFileCleaner(project_root)
    cleaner.run_cleanup()

if __name__ == "__main__":
    main()