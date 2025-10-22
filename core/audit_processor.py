import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
from core.base_detector import BaseDetector
from models.audit_result import AuditResult
from utils.logger import get_logger

logger = get_logger(__name__)

class AuditProcessor:
    """稽核处理引擎"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        """
        初始化稽核处理器
        :param config_path: 配置文件路径
        """
        self.config_path = config_path
        self.detectors: List[BaseDetector] = []
        self.audit_results = {}
        self.output_directory = "output"
        
    def register_detector(self, detector: BaseDetector):
        """注册检测器"""
        self.detectors.append(detector)
        logger.info(f"注册检测器: {detector.get_name()}")
    
    def ensure_output_directory(self, docx_path: str):
        """确保输出目录存在"""
        base_filename = Path(docx_path).stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_directory = f"audit_output/{base_filename}_{timestamp}"
        os.makedirs(self.output_directory, exist_ok=True)
        return self.output_directory, base_filename
    
    def execute_detection_pipeline(self, content: str, base_filename: str, **kwargs) -> Dict[str, Any]:
        """
        执行检测流水线
        :param content: 待检测内容
        :param base_filename: 基础文件名
        :param kwargs: 额外参数
        :return: 检测结果字典
        """
        results = {}
        current_content = content
        
        for detector in self.detectors:
            detector_name = detector.get_name()
            logger.info(f"开始执行检测器: {detector_name}")
            
            try:
                start_time = time.time()
                
                # 执行检测
                result = detector.detect(current_content, base_filename=base_filename, 
                                       output_dir=self.output_directory, **kwargs)
                execution_time = time.time() - start_time
                
                # 更新当前内容（某些检测器可能会修改内容）
                if hasattr(result, 'modified_content') and result.modified_content:
                    current_content = result.modified_content
                
                results[detector_name] = {
                    'result': result,
                    'execution_time': execution_time,
                    'status': 'success'
                }
                
                logger.info(f"检测器 {detector_name} 执行成功，耗时: {execution_time:.2f}s")
                
            except Exception as e:
                logger.error(f"检测器 {detector_name} 执行失败: {str(e)}")
                results[detector_name] = {
                    'result': None,
                    'error': str(e),
                    'status': 'failed'
                }
        
        return results
    
    def generate_summary_report(self, results: Dict[str, Any], base_filename: str) -> str:
        """生成汇总报告"""
        summary_path = os.path.join(self.output_directory, f"{base_filename}_summary_report.txt")
        
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write("稽核流程汇总报告\n")
            f.write("=" * 50 + "\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"输出目录: {self.output_directory}\n")
            f.write(f"检测器数量: {len(self.detectors)}\n\n")
            
            f.write("各检测器执行结果:\n")
            f.write("-" * 30 + "\n")
            
            success_count = 0
            for detector_name, result_info in results.items():
                if result_info['status'] == 'success':
                    success_count += 1
                    exec_time = result_info['execution_time']
                    f.write(f"✓ {detector_name}: 成功 ({exec_time:.2f}s)\n")
                else:
                    f.write(f"✗ {detector_name}: 失败 - {result_info['error']}\n")
            
            f.write(f"\n成功率: {success_count}/{len(self.detectors)} ({success_count/len(self.detectors)*100:.1f}%)\n")
        
        logger.info(f"汇总报告已生成: {summary_path}")
        return summary_path
