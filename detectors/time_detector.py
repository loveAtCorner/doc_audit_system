import re
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any
from core.base_detector import BaseDetector
from models.audit_result import AuditResult
from llm.llm_client import LLMClient
from llm.prompt_templates import PromptTemplates

class TimeDetector(BaseDetector):
    """时间检测器"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        super().__init__(config_path)
        self.llm_client = LLMClient(config_path)
        self.extracted_times = []
    
    def detect(self, content: str, **kwargs) -> AuditResult:
        """执行时间检测"""
        report_title = kwargs.get('report_title', '')
        
        # 提取时间点
        time_points = self._extract_time_points(content, report_title)
        
        # 查找超时时间点
        overdue_points = self._find_overdue_time_points(time_points)
        
        # 计算稽核时间范围
        audit_range = self._calculate_audit_time_range()
        
        # 生成报告
        report = self._generate_report(time_points, overdue_points, audit_range)
        
        return AuditResult(
            has_issues=len(overdue_points) > 0,
            issue_count=len(overdue_points),
            report=report,
            original_content=content,
            detailed_results={
                'all_time_points': time_points,
                'overdue_time_points': overdue_points,
                'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'audit_time_range': audit_range
            }
        )
    
    def _extract_time_points(self, report_text: str, report_title: str = "") -> List[Dict]:
        """从报告文本中提取时间点信息"""
        system_prompt = PromptTemplates.TIME_EXTRACTION

        user_prompt = f"""请分析以下报告文本，提取所有时间点信息：

报告标题：{report_title}

报告内容：
{report_text[:8000]}

请严格按照要求的JSON格式输出结果。"""

        try:
            response = self.llm_client.call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.1,
                max_tokens=16384
            )
            
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                self.extracted_times = result.get('time_points', [])
                return self.extracted_times
            else:
                return self._parse_response_manually(response)
                
        except Exception as e:
            raise Exception(f"时间点提取失败: {str(e)}")
    
    def _parse_response_manually(self, response: str) -> List[Dict]:
        """手动解析LLM响应"""
        time_points = []
        lines = response.split('\n')
        
        current_point = {}
        for line in lines:
            if 'original_text' in line.lower():
                if current_point:
                    time_points.append(current_point)
                    current_point = {}
                match = re.search(r'["\'](.*?)["\']', line)
                if match:
                    current_point['original_text'] = match.group(1)
            elif 'timestamp' in line.lower():
                match = re.search(r'["\'](.*?)["\']', line)
                if match and current_point:
                    current_point['timestamp'] = match.group(1)
            elif 'time_type' in line.lower():
                match = re.search(r'["\'](.*?)["\']', line)
                if match and current_point:
                    current_point['time_type'] = match.group(1)
            elif 'context' in line.lower():
                match = re.search(r'["\'](.*?)["\']', line)
                if match and current_point:
                    current_point['context'] = match.group(1)
            elif 'section' in line.lower():
                match = re.search(r'["\'](.*?)["\']', line)
                if match and current_point:
                    current_point['section'] = match.group(1)
        
        if current_point:
            time_points.append(current_point)
        
        self.extracted_times = time_points
        return time_points
    
    def _find_overdue_time_points(self, time_points: List[Dict]) -> List[Dict]:
        """找出不在当前时间前一个月完整时间范围内的时间点"""
        overdue_points = []
        current_time = datetime.now()
        
        # 计算前一个月的第一天和最后一天
        first_day_of_current_month = current_time.replace(day=1)
        last_day_of_previous_month = first_day_of_current_month - timedelta(days=1)
        first_day_of_previous_month = last_day_of_previous_month.replace(day=1)
        
        audit_start = first_day_of_previous_month.replace(hour=0, minute=0, second=0, microsecond=0)
        audit_end = last_day_of_previous_month.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        for time_point in time_points:
            try:
                timestamp_str = time_point.get('timestamp', '')
                if not timestamp_str:
                    continue
                
                time_format = '%Y-%m-%d %H:%M:%S'
                if len(timestamp_str) == 10:
                    time_format = '%Y-%m-%d'
                
                point_time = datetime.strptime(timestamp_str, time_format)
                
                if point_time < audit_start or point_time > audit_end:
                    overdue_points.append({
                        **time_point,
                        'parsed_timestamp': point_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'is_overdue': True
                    })
                    
            except ValueError:
                continue
        
        return overdue_points
    
    def _calculate_audit_time_range(self) -> Dict:
        """计算稽核时间范围"""
        current_time = datetime.now()
        first_day_of_current_month = current_time.replace(day=1)
        last_day_of_previous_month = first_day_of_current_month - timedelta(days=1)
        first_day_of_previous_month = last_day_of_previous_month.replace(day=1)
        
        audit_start = first_day_of_previous_month.replace(hour=0, minute=0, second=0, microsecond=0)
        audit_end = last_day_of_previous_month.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        return {
            'start': audit_start.strftime('%Y-%m-%d %H:%M:%S'),
            'end': audit_end.strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _generate_report(self, time_points: List[Dict], overdue_points: List[Dict], 
                        audit_range: Dict) -> str:
        """生成时间检测报告"""
        report_lines = []
        report_lines.append("时间检查稽核报告")
        report_lines.append("=" * 80)
        report_lines.append(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"稽核时间范围: {audit_range['start']} 至 {audit_range['end']}")
        report_lines.append(f"总共识别到 {len(time_points)} 个时间点")
        report_lines.append(f"发现 {len(overdue_points)} 个不在稽核时间范围内的时间点")
        
        if overdue_points:
            report_lines.append("\n不在稽核时间范围内的时间点详情:")
            report_lines.append("-" * 80)
            for i, point in enumerate(overdue_points, 1):
                report_lines.append(f"{i}. 原始文本: {point.get('original_text', 'N/A')}")
                report_lines.append(f"   时间戳: {point.get('timestamp', 'N/A')}")
                report_lines.append(f"   时间类型: {point.get('time_type', 'N/A')}")
                report_lines.append(f"   所在章节: {point.get('section', 'N/A')}")
                report_lines.append(f"   上下文: {point.get('context', 'N/A')}")
                report_lines.append("")
        
        return "\n".join(report_lines)
