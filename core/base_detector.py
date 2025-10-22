from abc import ABC, abstractmethod
from typing import Dict, Any, List
from models.audit_result import AuditResult

class BaseDetector(ABC):
    """检测器抽象基类"""
    
    def __init__(self, config_path: str = None):
        """
        初始化检测器
        :param config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config = self._load_config() if config_path else {}
    
    def _load_config(self) -> Dict:
        """加载配置文件"""
        # 由子类实现具体配置加载逻辑
        return {}
    
    @abstractmethod
    def detect(self, content: str, **kwargs) -> AuditResult:
        """
        执行检测操作
        :param content: 待检测内容
        :param kwargs: 其他参数
        :return: 检测结果
        """
        pass
    
    def get_name(self) -> str:
        """获取检测器名称"""
        return self.__class__.__name__
