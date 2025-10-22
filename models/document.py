from dataclasses import dataclass
from typing import List, Dict, Optional
from datetime import datetime

@dataclass
class TableInfo:
    """表格信息"""
    table_index: int
    table_name: str
    data: List[List[str]]
    stat_time: str = ""
    subtitle: str = ""
    description: str = ""
    notes: List[str] = None
    
    def __post_init__(self):
        if self.notes is None:
            self.notes = []

@dataclass
class DocumentContent:
    """文档内容"""
    main_content: str
    appendix_content: str
    tables: List[TableInfo]
    extracted_time: datetime
    source_file: str
    
    def get_table_by_name(self, table_name: str) -> Optional[TableInfo]:
        """根据表格名称获取表格信息"""
        for table in self.tables:
            if table.table_name == table_name:
                return table
        return None