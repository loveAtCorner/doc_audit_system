import re
import json
import yaml
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime
from core.base_detector import BaseDetector
from models.audit_result import AuditResult

class RuleReplacerDetector(BaseDetector):
    """规则替换检测器"""
    
    def _load_config(self) -> Dict:
        """加载替换规则配置"""
        config_file = Path(self.config_path)
        
        if not config_file.exists():
            # 创建默认配置文件
            default_config = {
                'rules': [
                    {
                        'name': '替换零值为横线',
                        'pattern': r'(?<![0-9.])(?:(?:0(?:\.0+)?)%?)(?![0-9.%])',
                        'replacement': '-',
                        'description': '将0或0.00%等零值替换为横线，但排除非零值中的0'
                    }
                ]
            }
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(default_config, f, allow_unicode=True, indent=2)
            return default_config['rules']
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            return config.get('rules', [])
        except Exception as e:
            raise Exception(f"加载配置文件失败: {str(e)}")
    
    def _clean_pattern(self, pattern: str) -> str:
        """清理正则表达式模式字符串"""
        if isinstance(pattern, str):
            if pattern.startswith("r'") and pattern.endswith("'"):
                pattern = pattern[2:-1]
            elif pattern.startswith('r"') and pattern.endswith('"'):
                pattern = pattern[2:-1]
        return pattern
    
    def _clean_replacement(self, replacement: str) -> str:
        """清理替换字符串"""
        if isinstance(replacement, str):
            if replacement.startswith("r'") and replacement.endswith("'"):
                replacement = replacement[2:-1]
            elif replacement.startswith('r"') and replacement.endswith('"'):
                replacement = replacement[2:-1]
        return replacement
    
    def _apply_rule(self, text: str, rule: Dict) -> Dict:
        """应用单个规则"""
        pattern = self._clean_pattern(rule['pattern'])
        replacement = self._clean_replacement(rule['replacement'])
        rule_name = rule.get('name', '未命名规则')
        
        matches = []
        
        try:
            regex = re.compile(pattern)
            matches = [(m.start(), m.end(), m.group()) for m in regex.finditer(text)]
            new_text = regex.sub(replacement, text)
            
        except re.error as e:
            raise Exception(f"正则表达式错误: {pattern}, 错误: {str(e)}")
        
        changes = []
        for start, end, original in matches:
            replaced_content = regex.sub(replacement, original)
            changes.append({
                'position': f"{start}-{end}",
                'original': original,
                'replacement': replaced_content,
                'context': self._get_context(text, start, end)
            })
        
        return {
            'text': new_text,
            'changes': changes,
            'rule_applied': rule_name
        }
    
    def _get_context(self, text: str, start: int, end: int, context_length: int = 20) -> str:
        """获取匹配内容的上下文"""
        context_start = max(0, start - context_length)
        context_end = min(len(text), end + context_length)
        
        context = text[context_start:context_end]
        if context_start > 0:
            context = "..." + context
        if context_end < len(text):
            context = context + "..."
        
        return context
    
    def detect(self, content: str, **kwargs) -> AuditResult:
        """执行规则替换检测"""
        if not self.config:
            return AuditResult(
                has_issues=False,
                issue_count=0,
                report="没有配置任何替换规则",
                original_content=content,
                modified_content=content
            )
        
        original_text = content
        all_changes = {}
        current_text = content
        
        for i, rule in enumerate(self.config, 1):
            rule_name = rule.get('name', f'规则{i}')
            result = self._apply_rule(current_text, rule)
            changes = result['changes']
            
            current_text = result['text']
            all_changes[rule_name] = {
                'changes': changes,
                'description': rule.get('description', '')
            }
        
        total_changes = sum(len(changes['changes']) for changes in all_changes.values())
        
        # 生成报告
        report = self._generate_report(original_text, current_text, total_changes, all_changes)
        
        return AuditResult(
            has_issues=total_changes > 0,
            issue_count=total_changes,
            report=report,
            original_content=original_text,
            modified_content=current_text,
            detailed_results={
                'original_text': original_text,
                'audited_text': current_text,
                'total_changes': total_changes,
                'changes_by_rule': all_changes
            }
        )
    
    def _generate_report(self, original_text: str, audited_text: str, 
                        total_changes: int, changes_by_rule: Dict) -> str:
        """生成检测报告"""
        report_lines = []
        report_lines.append("规则替换稽核报告")
        report_lines.append("=" * 60)
        report_lines.append(f"总共进行了 {len(self.config)} 条规则的检查")
        report_lines.append(f"发现并替换了 {total_changes} 处内容")
        
        if total_changes > 0:
            report_lines.append("\n详细改动记录:")
            report_lines.append("-" * 60)
            
            for rule_name, rule_info in changes_by_rule.items():
                if rule_info['changes']:
                    report_lines.append(f"\n规则: {rule_name}")
                    report_lines.append(f"描述: {rule_info['description']}")
                    for i, change in enumerate(rule_info['changes'], 1):
                        report_lines.append(f"  {i}. 位置 {change['position']}:")
                        report_lines.append(f"     原内容: '{change['original']}'")
                        report_lines.append(f"     新内容: '{change['replacement']}'")
                        report_lines.append(f"     上下文: {change['context']}")
        
        return "\n".join(report_lines)
