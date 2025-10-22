import re
from typing import List, Dict
from core.base_detector import BaseDetector
from models.audit_result import AuditResult

class DigitDetector(BaseDetector):
    """数值检测器"""
    
    def detect(self, content: str, **kwargs) -> AuditResult:
        """执行数值检测"""
        result = self._audit_and_format_numbers(content)
        
        return AuditResult(
            has_issues=result['total_changes'] > 0,
            issue_count=result['total_changes'],
            report=self._generate_report(result),
            original_content=result['original_text'],
            modified_content=result['formatted_text'],
            detailed_results=result
        )
    
    def _audit_and_format_numbers(self, text: str) -> Dict:
        """稽核文本中的数字并格式化非整数值为两位小数"""
        changes = []
        original_text = text
        
        def format_number(match):
            original_number = match.group()
            start_pos = match.start()
            end_pos = match.end()
            
            try:
                num_value = float(original_number)
                
                if num_value.is_integer():
                    formatted_number = str(int(num_value))
                    if formatted_number != original_number:
                        changes.append({
                            'position': (start_pos, end_pos),
                            'original': original_number,
                            'formatted': formatted_number,
                            'reason': '整数格式化（去除小数部分）'
                        })
                    return formatted_number
                else:
                    formatted_number = format(num_value, '.2f')
                    if formatted_number != original_number:
                        changes.append({
                            'position': (start_pos, end_pos),
                            'original': original_number,
                            'formatted': formatted_number,
                            'reason': f'非整数保留两位小数（{original_number} → {formatted_number}）'
                        })
                    return formatted_number
            except ValueError:
                return original_number
        
        number_pattern = r'-?\d+\.?\d*(?:[eE][+-]?\d+)?'
        formatted_text = re.sub(number_pattern, format_number, text)
        
        return {
            'original_text': original_text,
            'formatted_text': formatted_text,
            'changes': changes,
            'total_changes': len(changes)
        }
    
    def _generate_report(self, audit_result: Dict) -> str:
        """生成数值检测报告"""
        report_lines = []
        report_lines.append("数值格式稽核报告")
        report_lines.append("=" * 60)
        report_lines.append(f"总共发现 {audit_result['total_changes']} 处数值需要格式化")
        
        if audit_result['changes']:
            report_lines.append("\n详细修改说明:")
            report_lines.append("-" * 40)
            for i, change in enumerate(audit_result['changes'], 1):
                start, end = change['position']
                context_start = max(0, start - 10)
                context_end = min(len(audit_result['original_text']), end + 10)
                context = audit_result['original_text'][context_start:context_end]
                
                report_lines.append(f"{i}. 位置 {start}-{end}: {change['original']} → {change['formatted']}")
                report_lines.append(f"   原因: {change['reason']}")
                report_lines.append(f"   上下文: ...{context}...")
                report_lines.append("")
        
        return "\n".join(report_lines)
