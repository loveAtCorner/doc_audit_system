import os
import re
import pandas as pd
from docx import Document
from typing import Tuple, List, Dict
import json
from parsers.base_parser import BaseParser
from llm.llm_client import LLMClient
from llm.prompt_templates import PromptTemplates

class DocxParserLLM(BaseParser):
    """LLM增强的DOCX解析器"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        """
        初始化DOCX内容分割器
        :param config_path: 大模型配置文件路径
        """
        self.llm_client = LLMClient(config_path)
    
    def extract_content(self, docx_path: str) -> Tuple[str, List[Dict]]:
        """从DOCX文件中提取文本内容和表格内容"""
        try:
            doc = Document(docx_path)
            
            # 提取文本内容
            text_content = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # 提取表格内容
            tables_content = []
            for table_idx, table in enumerate(doc.tables):
                table_data = []
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    table_data.append(row_data)
                
                table_name = f"表格{table_idx + 1}"
                table_info = {
                    'table_index': table_idx,
                    'table_name': table_name,
                    'data': table_data,
                    'stat_time': self._extract_stat_time(table_data)
                }
                tables_content.append(table_info)
            
            return '\n'.join(text_content), tables_content
            
        except Exception as e:
            raise Exception(f"提取DOCX内容失败: {str(e)}")
    
    def _extract_stat_time(self, table_data: List[List[str]]) -> str:
        """从表格数据中提取统计时间信息"""
        stat_time_patterns = [
            r'统计时间[：:]\s*(.+)',
            r'时间[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日至\d{4}年\d{1,2}月\d{1,2}日)',
            r'时间[：:]\s*(\d{4}年\d{1,2}月)',
            r'时间[：:]\s*(\d{4}-\d{2}-\d{2}至\d{4}-\d{2}-\d{2})'
        ]
        
        for row in table_data:
            for cell in row:
                for pattern in stat_time_patterns:
                    match = re.search(pattern, cell)
                    if match:
                        return match.group(1)
        return ""
    
    def enrich_tables_with_llm(self, text_content: str, tables_content: List[Dict]) -> List[Dict]:
        """使用大模型丰富表格说明信息"""
        enriched_tables = []
        
        for table_info in tables_content:
            table_idx = table_info['table_index']
            table_data = table_info['data']
            
            enriched_info = self._analyze_table_with_llm(text_content, table_data, table_idx)
            
            enriched_table = {
                'table_index': table_idx,
                'table_name': enriched_info.get('table_name', f"表格{table_idx + 1}"),
                'subtitle': enriched_info.get('subtitle', ''),
                'stat_time': enriched_info.get('stat_time', table_info.get('stat_time', '')),
                'description': enriched_info.get('description', ''),
                'data': table_data,
                'notes': enriched_info.get('notes', [])
            }
            
            enriched_tables.append(enriched_table)
        
        return enriched_tables
    
    def _analyze_table_with_llm(self, full_text: str, table_data: List[List[str]], table_index: int) -> Dict:
        """使用大模型分析表格内容，提取丰富信息"""
        table_text = "\n".join(["\t".join(row) for row in table_data])
        
        system_prompt = PromptTemplates.TABLE_ANALYSIS

        user_prompt = f"""请分析以下表格数据（表格索引：{table_index + 1}）：

表格数据：
{table_text}

请提取表格的名称、副标题、统计时间、描述和备注信息。"""

        try:
            response = self.llm_client.call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.3,
                max_tokens=1000
            )
            
            try:
                json_start = response.find('{')
                json_end = response.rfind('}') + 1
                if json_start != -1 and json_end != -1:
                    json_str = response[json_start:json_end]
                    return json.loads(json_str)
            except json.JSONDecodeError:
                pass
            
            return {
                'table_name': f"表格{table_index + 1}",
                'subtitle': '',
                'stat_time': self._extract_stat_time(table_data),
                'description': f"第{table_index + 1}个表格",
                'notes': []
            }
            
        except Exception as e:
            return {
                'table_name': f"表格{table_index + 1}",
                'subtitle': '',
                'stat_time': self._extract_stat_time(table_data),
                'description': f"第{table_index + 1}个表格",
                'notes': []
            }
    
    def split_content(self, text_content: str, tables_content: List[Dict]) -> Tuple[str, str]:
        """基于规则分割正文和附表内容"""
        main_content = text_content
        appendix_content = self._format_enriched_tables_content(tables_content)
        
        return main_content, appendix_content
    
    def _format_enriched_tables_content(self, tables_content: List[Dict]) -> str:
        """格式化丰富后的表格内容为文本"""
        formatted_tables = []
        
        for table_info in tables_content:
            table_name = table_info['table_name']
            subtitle = table_info['subtitle']
            stat_time = table_info['stat_time']
            description = table_info['description']
            table_data = table_info['data']
            notes = table_info['notes']
            
            table_header = f"{table_name}"
            if subtitle:
                table_header += f"\n{subtitle}"
            if stat_time:
                table_header += f"\n统计时间：{stat_time}"
            if description:
                table_header += f"\n{description}"
            
            table_text = f"{table_header}\n"
            for row in table_data:
                table_text += "\t".join(row) + "\n"
            
            if notes:
                table_text += "\n注："
                for i, note in enumerate(notes, 1):
                    table_text += f"\n{i}.{note}"
            
            formatted_tables.append(table_text)
        
        return '\n\n'.join(formatted_tables)
    
    def process_docx_file(self, docx_path: str, output_dir: str = 'output'):
        """处理DOCX文件的主要方法"""
        text_content, tables_content = self.extract_content(docx_path)
        
        print(f"提取到文本内容长度: {len(text_content)} 字符")
        print(f"提取到表格数量: {len(tables_content)}")
        
        print("使用大模型丰富表格信息...")
        enriched_tables = self.enrich_tables_with_llm(text_content, tables_content)
        
        main_content, appendix_content = self.split_content(text_content, enriched_tables)
        
        base_filename = os.path.splitext(os.path.basename(docx_path))[0]
        
        self._save_results(main_content, appendix_content, enriched_tables, output_dir, base_filename)
        
        return main_content, appendix_content
    
    def _save_results(self, main_content: str, appendix_content: str, 
                     tables_content: List[Dict], output_dir: str, base_filename: str):
        """保存解析结果"""
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存正文
        txt_path = os.path.join(output_dir, f"{base_filename}_main.txt")
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(main_content)
        
        md_path = os.path.join(output_dir, f"{base_filename}_main.md")
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"# 正文内容\n\n{main_content}")
        
        # 保存附表
        md_path = os.path.join(output_dir, f"{base_filename}_appendix.md")
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"# 附表内容\n\n{appendix_content}")
        
        if tables_content:
            excel_path = os.path.join(output_dir, f"{base_filename}_appendix.xlsx")
            with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                for table_info in tables_content:
                    table_idx = table_info['table_index']
                    table_name = table_info['table_name']
                    table_data = table_info['data']
                    
                    if table_data:
                        if len(table_data) > 1:
                            df = pd.DataFrame(table_data[1:], columns=table_data[0])
                        else:
                            df = pd.DataFrame(table_data)
                        
                        sheet_name = f"Table_{table_idx + 1}"[:31]
                        df.to_excel(writer, sheet_name=sheet_name, index=False)
