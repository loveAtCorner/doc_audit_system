import os
import shutil
from pathlib import Path
from typing import List

class FileUtils:
    """文件工具类"""
    
    @staticmethod
    def ensure_directory(directory: str) -> str:
        """确保目录存在"""
        Path(directory).mkdir(parents=True, exist_ok=True)
        return directory
    
    @staticmethod
    def get_files_by_extension(directory: str, extension: str) -> List[str]:
        """获取指定扩展名的文件列表"""
        return [f for f in os.listdir(directory) if f.endswith(extension)]
    
    @staticmethod
    def safe_write(content: str, file_path: str, encoding: str = 'utf-8'):
        """安全写入文件"""
        FileUtils.ensure_directory(os.path.dirname(file_path))
        with open(file_path, 'w', encoding=encoding) as f:
            f.write(content)
    
    @staticmethod
    def safe_read(file_path: str, encoding: str = 'utf-8') -> str:
        """安全读取文件"""
        with open(file_path, 'r', encoding=encoding) as f:
            return f.read()
    
    @staticmethod
    def copy_file(source: str, destination: str):
        """复制文件"""
        FileUtils.ensure_directory(os.path.dirname(destination))
        shutil.copy2(source, destination)