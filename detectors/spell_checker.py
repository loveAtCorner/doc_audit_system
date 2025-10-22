import os
import json
from typing import Dict, List, Tuple
from core.base_detector import BaseDetector
from models.audit_result import AuditResult
from llm.llm_client import LLMClient
from llm.prompt_templates import PromptTemplates

class SpellChecker(BaseDetector):
    """错别字检测器"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        super().__init__(config_path)
        self.llm_client = LLMClient(config_path)
    
    def detect(self, content: str, **kwargs) -> AuditResult:
        """执行错别字检测"""
        proofreading_report, corrected_text = self._check_spelling(content)
        
        return AuditResult(
            has_issues=bool(proofreading_report and "发现" in proofreading_report),
            issue_count=self._count_spelling_errors(proofreading_report),
            report=proofreading_report,
            original_content=content,
            modified_content=corrected_text
        )
    
    def _check_spelling(self, content: str) -> Tuple[str, str]:
        """检测文本中的错别字"""
        system_prompt = PromptTemplates.SPELL_CHECK

        user_prompt = f"""请对以下文本进行错别字检测和修正：

# 待校对文本
{content}

请仔细检查文本中的错别字、音近字、形近字等用字错误，并返回修正结果。"""

        try:
            response = self.llm_client.call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.1,
                max_tokens=16384
            )
            
            try:
                json_start = response.find('{')
                json_end = response.rfind('}') + 1
                if json_start != -1 and json_end != -1:
                    json_str = response[json_start:json_end]
                    result = json.loads(json_str)
                    
                    original_text = result.get('original_text', '')
                    corrected_text = result.get('corrected_text', '')
                    corrections = result.get('corrections', [])
                    
                    proofreading_report = self._format_proofreading_report(original_text, corrected_text, corrections)
                    return proofreading_report, corrected_text
            except json.JSONDecodeError:
                pass
            
            return "大模型响应格式不符合要求，无法解析", content
            
        except Exception as e:
            return f"检测过程出错: {str(e)}", content
    
    def _format_proofreading_report(self, original_text: str, corrected_text: str, corrections: List[Dict]) -> str:
        """格式化错别字检测报告"""
        report = "错别字检测报告\n"
        report += "=" * 60 + "\n\n"
        
        if not corrections:
            report += "✓ 检测完成：未发现错别字，文本规范。\n"
            return report
        
        report += f"发现 {len(corrections)} 处错别字，已进行修正：\n\n"
        
        # 详细列出每处修正
        report += "详细修正说明：\n"
        report += "-" * 40 + "\n"
        
        for i, correction in enumerate(corrections, 1):
            position = correction.get('position', '位置未知')
            original_word = correction.get('original_word', '')
            corrected_word = correction.get('corrected_word', '')
            reason = correction.get('reason', '')
            
            report += f"{i}. 位置：{position}\n"
            report += f"   错误：'{original_word}' → 正确：'{corrected_word}'\n"
            report += f"   理由：{reason}\n\n"
        
        # 统计信息
        report += "统计信息：\n"
        report += "-" * 40 + "\n"
        report += f"总字数：{len(original_text)} 字\n"
        report += f"发现错别字：{len(corrections)} 处\n"
        report += f"错误率：{len(corrections)/max(len(original_text), 1)*100:.2f}%\n"
        
        return report
    
    def _count_spelling_errors(self, report: str) -> int:
        """从报告中统计错别字数量"""
        if "未发现错别字" in report:
            return 0
        
        lines = report.split('\n')
        for line in lines:
            if "发现" in line and "处错别字" in line:
                import re
                match = re.search(r'发现\s*(\d+)\s*处错别字', line)
                if match:
                    return int(match.group(1))
        return 0
