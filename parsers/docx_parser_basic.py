import os
import re
import pandas as pd
from docx import Document
from typing import Tuple, List, Dict
from .base_parser import BaseParser

class DocxParserBasic(BaseParser):
    """基础DOCX解析器"""
    
    def extract_content(self, docx_path: str) -> Tuple[str, List[Dict]]:
        """从DOCX文件中提取文本内容和表格内容"""
        try:
            doc = Document(docx_path)
            
            text_content = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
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
    
    def split_content(self, text_content: str, tables_content: List[Dict]) -> Tuple[str, str]:
        """基于规则分割正文和附表内容"""
        main_content = text_content
        appendix_content = self._format_tables_content(tables_content)
        
        return main_content, appendix_content
    
    def _format_tables_content(self, tables_content: List[Dict]) -> str:
        """格式化表格内容为文本"""
        formatted_tables = []
        
        for table_info in tables_content:
            table_idx = table_info['table_index']
            table_name = table_info['table_name']
            stat_time = table_info['stat_time']
            table_data = table_info['data']
            
            table_header = f"{table_name}"
            if stat_time:
                table_header += f"\n统计时间：{stat_time}"
            
            table_text = f"{table_header}\n"
            for row in table_data:
                table_text += "\t".join(row) + "\n"
            
            formatted_tables.append(table_text)
        
        return '\n\n'.join(formatted_tables)
    
    def process_docx_file(self, docx_path: str, output_dir: str = 'output'):
        """处理DOCX文件的主要方法"""
        text_content, tables_content = self.extract_content(docx_path)
        
        print(f"提取到文本内容长度: {len(text_content)} 字符")
        print(f"提取到表格数量: {len(tables_content)}")
        
        main_content, appendix_content = self.split_content(text_content, tables_content)
        
        base_filename = os.path.splitext(os.path.basename(docx_path))[0]
        
        self._save_results(main_content, appendix_content, tables_content, output_dir, base_filename)
        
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
                    table_data = table_info['data']
                    
                    if table_data:
                        if len(table_data) > 1:
                            df = pd.DataFrame(table_data[1:], columns=table_data[0])
                        else:
                            df = pd.DataFrame(table_data)
                        
                        sheet_name = f"Table_{table_idx + 1}"[:31]
                        df.to_excel(writer, sheet_name=sheet_name, index=False)