import os
import json
from typing import Dict, List, Tuple
from core.base_detector import BaseDetector
from models.audit_result import AuditResult
from llm.llm_client import LLMClient
from llm.prompt_templates import PromptTemplates

class DataVerifier(BaseDetector):
    """数据验证检测器"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        super().__init__(config_path)
        self.llm_client = LLMClient(config_path)
    
    def detect(self, content: str, **kwargs) -> AuditResult:
        """执行数据验证检测"""
        main_content = content
        appendix_content = kwargs.get('appendix_content', '')
        main_file = kwargs.get('main_file', '')
        appendix_file = kwargs.get('appendix_file', '')
        
        if appendix_content:
            # 直接使用提供的附表内容
            audit_report, modified_content = self._audit_data_with_appendix(main_content, appendix_content)
        elif main_file and appendix_file:
            # 从文件读取内容
            with open(main_file, 'r', encoding='utf-8') as f:
                main_content = f.read()
            with open(appendix_file, 'r', encoding='utf-8') as f:
                appendix_content = f.read()
            audit_report, modified_content = self._audit_data_with_appendix(main_content, appendix_content)
        else:
            audit_report = "无法执行数据验证：缺少附表内容或文件路径"
            modified_content = main_content
        
        return AuditResult(
            has_issues=bool(modified_content and modified_content != main_content),
            issue_count=0,  # 具体问题数量在报告中体现
            report=audit_report,
            original_content=main_content,
            modified_content=modified_content
        )
    
    def _audit_data_with_appendix(self, main_content: str, appendix_content: str) -> Tuple[str, str]:
        """使用附表内容稽核正文数据"""
        system_prompt = PromptTemplates.DATA_VERIFICATION

        user_prompt = f"""请根据以下附表内容，稽核正文中明确标注了"具体情况详见附表"的数据准确性：

# 正文内容
{main_content}

# 附表内容
{appendix_content}

请仔细检查正文中明确标注了"具体情况详见附表"的数据项。"""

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
                    
                    audit_results = result.get('audit_results', [])
                    modified_content = result.get('modified_content', '')
                    
                    audit_report = self._format_audit_report(audit_results)
                    return audit_report, modified_content
            except json.JSONDecodeError:
                pass
            
            return "大模型响应格式不符合要求，无法解析", main_content
            
        except Exception as e:
            return f"稽核过程出错: {str(e)}", main_content
    
    def _format_audit_report(self, audit_results: List[Dict]) -> str:
        """格式化稽核结果报告"""
        if not audit_results:
            return "稽核完成：所有标注了详见附表的数据一致，无需修改。"
        
        report = "数据稽核结果：\n\n"
        report += "发现以下标注了详见附表的数据不一致，建议修改：\n\n"
        
        for i, result in enumerate(audit_results, 1):
            original = result.get('original_text', '')
            modified = result.get('modified_text', '')
            reason = result.get('reason', '')
            
            report += f"{i}. 修改内容：\n"
            report += f"   原始：{original}\n"
            report += f"   修改后：{modified}\n"
            report += f"   理由：{reason}\n\n"
        
        report += f"共发现 {len(audit_results)} 处需要修改的标注数据。"
        return report
