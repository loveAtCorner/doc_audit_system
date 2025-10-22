import yaml
import json
from typing import Dict, Any
from pathlib import Path

class ConfigManager:
    """配置管理器"""
    
    @staticmethod
    def load_yaml_config(config_path: str) -> Dict[str, Any]:
        """加载YAML配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except Exception as e:
            raise Exception(f"加载YAML配置文件失败: {str(e)}")
    
    @staticmethod
    def load_json_config(config_path: str) -> Dict[str, Any]:
        """加载JSON配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return json.load(file)
        except Exception as e:
            raise Exception(f"加载JSON配置文件失败: {str(e)}")
    
    @staticmethod
    def save_config(config: Dict[str, Any], config_path: str):
        """保存配置到文件"""
        try:
            Path(config_path).parent.mkdir(parents=True, exist_ok=True)
            
            if config_path.endswith('.yaml') or config_path.endswith('.yml'):
                with open(config_path, 'w', encoding='utf-8') as file:
                    yaml.dump(config, file, allow_unicode=True, indent=2)
            elif config_path.endswith('.json'):
                with open(config_path, 'w', encoding='utf-8') as file:
                    json.dump(config, file, indent=2, ensure_ascii=False)
            else:
                raise ValueError("不支持的配置文件格式")
                
        except Exception as e:
            raise Exception(f"保存配置文件失败: {str(e)}")