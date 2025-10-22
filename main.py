#!/usr/bin/env python3
"""
文档稽核系统主程序
"""

import os
import sys
import time
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.audit_processor import AuditProcessor
from core.result_manager import ResultManager
from parsers.docx_parser_llm import DocxParserLLM
from detectors.rule_replacer import RuleReplacerDetector
from detectors.time_detector import TimeDetector
from detectors.digit_detector import DigitDetector
from detectors.data_verifier import DataVerifier
from detectors.variable_detector import VariableDetector
from detectors.spell_checker import SpellChecker
from detectors.condition_detector import ConditionDetector
from utils.logger import get_logger

logger = get_logger(__name__)

class DocAuditSystem:
    """文档稽核系统"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        """
        初始化文档稽核系统
        :param config_path: 配置文件路径
        """
        self.config_path = config_path
        self.parser = DocxParserLLM(config_path)
        self.processor = AuditProcessor(config_path)
        self._register_detectors()
    
    def _register_detectors(self):
        """注册所有检测器"""
        # 规则替换检测器
        rule_replacer = RuleReplacerDetector('config/replacer_config.yaml')
        self.processor.register_detector(rule_replacer)
        
        # 时间检测器
        time_detector = TimeDetector(self.config_path)
        self.processor.register_detector(time_detector)
        
        # 数值检测器
        digit_detector = DigitDetector()
        self.processor.register_detector(digit_detector)
        
        # 数据验证检测器
        data_verifier = DataVerifier(self.config_path)
        self.processor.register_detector(data_verifier)
        
        # 变量检测器
        variable_detector = VariableDetector(self.config_path)
        self.processor.register_detector(variable_detector)
        
        # 错别字检测器
        spell_checker = SpellChecker(self.config_path)
        self.processor.register_detector(spell_checker)
        
        # 条件检测器
        condition_detector = ConditionDetector('config/pair_keywords_config.json')
        self.processor.register_detector(condition_detector)
    
    def process_document(self, docx_path: str) -> dict:
        """
        处理文档
        :param docx_path: DOCX文件路径
        :return: 处理结果
        """
        logger.info(f"开始处理文档: {docx_path}")
        start_time = time.time()
        
        try:
            # 确保输出目录存在
            output_dir, base_filename = self.processor.ensure_output_directory(docx_path)
            result_manager = ResultManager(output_dir)
            
            # 解析文档内容
            logger.info("步骤1: 解析文档内容")
            main_content, appendix_content = self.parser.process_docx_file(docx_path, output_dir)
            
            # 执行检测流水线
            logger.info("步骤2: 执行检测流水线")
            extra_params = {
                'appendix_content': appendix_content,
                'main_file': os.path.join(output_dir, f"{base_filename}_main.txt"),
                'appendix_file': os.path.join(output_dir, f"{base_filename}_appendix.md"),
                'report_title': base_filename
            }
            
            results = self.processor.execute_detection_pipeline(
                main_content, base_filename, **extra_params
            )
            
            # 保存结果
            logger.info("步骤3: 保存检测结果")
            for detector_name, result_info in results.items():
                if result_info['status'] == 'success' and result_info['result']:
                    result_manager.save_detector_result(
                        result_info['result'], detector_name, base_filename
                    )
            
            result_manager.save_combined_results(results, base_filename)
            
            # 生成汇总报告
            logger.info("步骤4: 生成汇总报告")
            summary_path = self.processor.generate_summary_report(results, base_filename)
            
            execution_time = time.time() - start_time
            
            final_result = {
                'status': 'success',
                'execution_time': execution_time,
                'output_directory': output_dir,
                'summary_report': summary_path,
                'detector_results': results
            }
            
            logger.info(f"文档处理完成，总耗时: {execution_time:.2f}秒")
            return final_result
            
        except Exception as e:
            logger.error(f"文档处理失败: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e),
                'execution_time': time.time() - start_time
            }

def main():
    """主函数"""
    if len(sys.argv) > 1:
        docx_file_path = sys.argv[1]
    else:
        # 默认文件路径
        docx_file_path = './test/2025年7月新版公共数据运营报告_v1_提交审核稿（稽核版）.docx'
    
    # 检查文件是否存在
    if not os.path.exists(docx_file_path):
        print(f"错误: 文件不存在 - {docx_file_path}")
        print("请提供有效的DOCX文件路径")
        sys.exit(1)
    
    # 创建稽核系统并执行
    audit_system = DocAuditSystem()
    
    try:
        results = audit_system.process_document(docx_file_path)
        
        # 输出结果
        if results['status'] == 'success':
            print("\n" + "=" * 60)
            print("稽核流程完成!")
            print("=" * 60)
            print(f"总执行时间: {results['execution_time']:.2f} 秒")
            print(f"所有结果保存在: {results['output_directory']}")
            print(f"汇总报告: {results['summary_report']}")
        else:
            print(f"\n稽核失败: {results.get('error', '未知错误')}")
            
    except Exception as e:
        print(f"处理过程中发生错误: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()