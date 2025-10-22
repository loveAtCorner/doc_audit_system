import json
import re
from typing import List, Dict, Tuple
from dataclasses import dataclass
from core.base_detector import BaseDetector
from models.audit_result import AuditResult

@dataclass
class Rule:
    """稽核规则数据类"""
    name: str
    keyword_a: str
    keyword_b: List[str]
    range: int

class ConditionDetector(BaseDetector):
    """条件检测器"""
    
    def _load_config(self) -> List[Rule]:
        """加载条件检测配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            rules = []
            for rule_config in config.get('rules', []):
                keyword_b = rule_config['keyword_b']
                if isinstance(keyword_b, str):
                    keyword_b = [keyword_b]
                
                rule = Rule(
                    name=rule_config.get('name', '未命名规则'),
                    keyword_a=rule_config['keyword_a'],
                    keyword_b=keyword_b,
                    range=rule_config['range']
                )
                rules.append(rule)
                
            return rules
            
        except Exception as e:
            raise Exception(f"加载配置文件失败: {str(e)}")
    
    def detect(self, content: str, **kwargs) -> AuditResult:
        """执行条件检测"""
        errors = self._audit_text(content)
        
        return AuditResult(
            has_issues=len(errors) > 0,
            issue_count=len(errors),
            report=self._format_error_output(errors),
            original_content=content,
            detailed_results={'errors': errors}
        )
    
    def _audit_text(self, text: str) -> List[Dict]:
        """稽核文本"""
        all_errors = []
        
        for rule in self.config:
            errors = self._check_rule(text, rule)
            all_errors.extend(errors)
        
        return all_errors
    
    def _check_rule(self, text: str, rule: Rule) -> List[Dict]:
        """检查单条规则"""
        errors = []
        
        # 查找所有A关键词的位置
        a_positions = self._find_keyword_positions(text, rule.keyword_a)
        
        for a_start, a_end in a_positions:
            # 计算检查范围
            range_start = max(0, a_start - rule.range)
            range_end = min(len(text), a_end + rule.range)
            
            # 提取检查范围内的文本
            check_text = text[range_start:range_end]
            
            # 在检查范围内查找任意B关键词
            b_positions = self._find_any_keyword_positions(check_text, rule.keyword_b)
            
            if not b_positions:
                # 没有找到任何B关键词，记录错误
                sentence_info = self._extract_sentence_containing_position(text, a_start)
                
                keyword_b_options = "、".join(rule.keyword_b)
                error_info = {
                    'rule_name': rule.name,
                    'error_type': '缺失必要关键词',
                    'position': (a_start, a_end),
                    'keyword_a': rule.keyword_a,
                    'keyword_b': rule.keyword_b,
                    'keyword_b_display': keyword_b_options,
                    'expected_range': rule.range,
                    'message': f"在'{rule.keyword_a}'前后{rule.range}字符范围内未找到任何关键词: {keyword_b_options}",
                    'sentence': sentence_info['sentence'],
                    'sentence_position': (sentence_info['sentence_start'], sentence_info['sentence_end']),
                    'keyword_in_sentence_offset': sentence_info['keyword_in_sentence']
                }
                errors.append(error_info)
        
        return errors
    
    def _find_keyword_positions(self, text: str, keyword: str) -> List[Tuple[int, int]]:
        """查找关键词在文本中的所有位置"""
        positions = []
        start = 0
        
        while True:
            match = re.search(re.escape(keyword), text[start:], re.IGNORECASE)
            if not match:
                break
                
            start_pos = start + match.start()
            end_pos = start + match.end()
            positions.append((start_pos, end_pos))
            start = end_pos
        
        return positions
    
    def _find_any_keyword_positions(self, text: str, keywords: List[str]) -> List[Tuple[int, int, str]]:
        """查找任意关键词在文本中的位置"""
        all_positions = []
        
        for keyword in keywords:
            positions = self._find_keyword_positions(text, keyword)
            for start, end in positions:
                all_positions.append((start, end, keyword))
        
        all_positions.sort(key=lambda x: x[0])
        return all_positions
    
    def _extract_sentence_containing_position(self, text: str, position: int) -> Dict:
        """提取包含指定位置的完整句子"""
        sentence_delimiters = r'[。！？!?;；\n]'
        
        # 向前查找句子开始
        start_pos = 0
        prev_delimiters = list(re.finditer(sentence_delimiters, text[:position]))
        if prev_delimiters:
            start_pos = prev_delimiters[-1].end()
        
        # 向后查找句子结束
        end_pos = len(text)
        next_delimiters = list(re.finditer(sentence_delimiters, text[position:]))
        if next_delimiters:
            end_pos = position + next_delimiters[0].end()
        
        sentence = text[start_pos:end_pos].strip()
        
        return {
            'sentence': sentence,
            'sentence_start': start_pos,
            'sentence_end': end_pos,
            'keyword_in_sentence': position - start_pos
        }
    
    def _format_error_output(self, errors: List[Dict]) -> str:
        """格式化错误输出"""
        if not errors:
            return "稽核通过，未发现错误"
        
        output = []
        output.append(f"发现 {len(errors)} 个错误：")
        output.append("=" * 60)
        
        for i, error in enumerate(errors, 1):
            output.append(f"错误 {i}:")
            output.append(f"  规则名称: {error['rule_name']}")
            output.append(f"  错误类型: {error['error_type']}")
            output.append(f"  字符位置: 第{error['position'][0]}到{error['position'][1]}字符")
            output.append(f"  关键词A: '{error['keyword_a']}'")
            output.append(f"  关键词B: {error['keyword_b_display']}")
            output.append(f"  检查范围: 前后{error['expected_range']}字符")
            output.append(f"  所在句子: {error['sentence']}")
            output.append(f"  错误信息: {error['message']}")
            output.append("-" * 50)
        
        return "\n".join(output)
