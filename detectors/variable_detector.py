import os
import json
import re
from typing import Dict, List, Tuple
from core.base_detector import BaseDetector
from models.audit_result import AuditResult
from llm.llm_client import LLMClient
from llm.prompt_templates import PromptTemplates

class VariableDetector(BaseDetector):
    """变量检测器"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        super().__init__(config_path)
        self.llm_client = LLMClient(config_path)
    
    def detect(self, content: str, **kwargs) -> AuditResult:
        """执行变量检测"""
        detection_report, marked_content = self._detect_variables(content)
        
        return AuditResult(
            has_issues=bool(detection_report and "发现" in detection_report),
            issue_count=self._count_variables(detection_report),
            report=detection_report,
            original_content=content,
            modified_content=marked_content
        )
    
    def _detect_variables(self, content: str) -> Tuple[str, str]:
        """检测正文内容中的变量名"""
        system_prompt = PromptTemplates.VARIABLE_DETECTION

        user_prompt = f"""请检测以下正文内容中存在的所有下划线命名格式的变量名：

# 正文内容
{content}

请仔细检测符合下划线命名规范的变量名。"""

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
                    
                    detected_variables = result.get('detected_variables', [])
                    marked_content = result.get('marked_content', '')
                    
                    detection_report = self._format_detection_report(detected_variables)
                    return detection_report, marked_content
            except json.JSONDecodeError:
                pass
            
            return "大模型响应格式不符合要求，无法解析", content
            
        except Exception as e:
            return f"检测过程出错: {str(e)}", content
    
    def _format_detection_report(self, detected_variables: List[Dict]) -> str:
        """格式化变量检测结果报告"""
        if not detected_variables:
            return "检测完成：未发现任何变量名。"
        
        total_occurrences = sum(len(var.get('occurrences', [])) for var in detected_variables)
        
        report = "变量检测结果报告\n"
        report += "=" * 60 + "\n\n"
        report += f"发现 {len(detected_variables)} 个不同的变量名，共 {total_occurrences} 次出现\n\n"
        
        # 汇总所有变量名
        report += "变量名汇总：\n"
        report += "-" * 40 + "\n"
        all_variables = sorted([var.get('variable_name', '') for var in detected_variables])
        for i, var_name in enumerate(all_variables, 1):
            occurrences_count = len([occ for var in detected_variables 
                                   if var.get('variable_name') == var_name 
                                   for occ in var.get('occurrences', [])])
            report += f"{i:2d}. {var_name} (出现{occurrences_count}次)\n"
        
        return report
    
    def _count_variables(self, report: str) -> int:
        """从报告中统计变量数量"""
        if "未发现任何变量名" in report:
            return 0
        
        # 简单的正则匹配来统计变量数量
        lines = report.split('\n')
        for line in lines:
            if "发现" in line and "个不同的变量名" in line:
                match = re.search(r'发现\s*(\d+)\s*个不同的变量名', line)
                if match:
                    return int(match.group(1))
        return 0
