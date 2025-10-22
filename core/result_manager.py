import json
import os
from datetime import datetime
from typing import Dict, Any, List
from models.audit_result import AuditResult
from utils.logger import get_logger

logger = get_logger(__name__)

class ResultManager:
    """结果管理器"""
    
    def __init__(self, output_dir: str):
        """
        初始化结果管理器
        :param output_dir: 输出目录
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def save_detector_result(self, result: AuditResult, detector_name: str, base_filename: str):
        """
        保存单个检测器结果
        :param result: 检测结果
        :param detector_name: 检测器名称
        :param base_filename: 基础文件名
        """
        try:
            # 保存详细结果
            if result.detailed_results:
                json_path = os.path.join(self.output_dir, f"{base_filename}_{detector_name}_details.json")
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(result.detailed_results, f, indent=2, ensure_ascii=False)
                logger.debug(f"详细结果已保存: {json_path}")
            
            # 保存报告
            if result.report:
                report_path = os.path.join(self.output_dir, f"{base_filename}_{detector_name}_report.txt")
                with open(report_path, 'w', encoding='utf-8') as f:
                    f.write(result.report)
                logger.debug(f"检测报告已保存: {report_path}")
            
            # 保存修改后的内容
            if result.modified_content:
                content_path = os.path.join(self.output_dir, f"{base_filename}_{detector_name}_modified.txt")
                with open(content_path, 'w', encoding='utf-8') as f:
                    f.write(result.modified_content)
                logger.debug(f"修改后内容已保存: {content_path}")
                
        except Exception as e:
            logger.error(f"保存检测器结果失败: {str(e)}")
    
    def save_combined_results(self, results: Dict[str, Any], base_filename: str):
        """
        保存合并结果
        :param results: 所有检测结果
        :param base_filename: 基础文件名
        """
        try:
            combined_path = os.path.join(self.output_dir, f"{base_filename}_combined_results.json")
            
            serializable_results = {}
            for detector_name, result_info in results.items():
                if result_info['status'] == 'success' and result_info['result']:
                    result = result_info['result']
                    serializable_results[detector_name] = {
                        'status': 'success',
                        'execution_time': result_info['execution_time'],
                        'has_issues': result.has_issues,
                        'issue_count': result.issue_count,
                        'modified_content_available': bool(result.modified_content)
                    }
                else:
                    serializable_results[detector_name] = {
                        'status': 'failed',
                        'error': result_info.get('error', 'Unknown error')
                    }
            
            with open(combined_path, 'w', encoding='utf-8') as f:
                json.dump(serializable_results, f, indent=2, ensure_ascii=False)
            
            logger.info(f"合并结果已保存: {combined_path}")
            
        except Exception as e:
            logger.error(f"保存合并结果失败: {str(e)}")
