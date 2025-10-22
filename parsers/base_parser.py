from abc import ABC, abstractmethod
from typing import Tuple, List, Dict

class BaseParser(ABC):
    """文档解析器抽象基类"""
    
    @abstractmethod
    def extract_content(self, file_path: str) -> Tuple[str, List[Dict]]:
        """
        从文档中提取内容
        :param file_path: 文件路径
        :return: (文本内容, 表格内容列表)
        """
        pass
    
    @abstractmethod
    def split_content(self, text_content: str, tables_content: List[Dict]) -> Tuple[str, str]:
        """
        分割正文和附表内容
        :param text_content: 文本内容
        :param tables_content: 表格内容
        :return: (正文内容, 附表内容)
        """
        pass