import yaml
import requests
import logging
import time
import json
import os
from typing import Dict, List, Optional
from datetime import datetime
from utils.logger import get_logger

logger = get_logger(__name__)

class InteractionLogger:
    """交互记录管理器"""
    
    def __init__(self, log_file: str = 'logs/interaction_logs.json'):
        self.log_file = log_file
        try:
            # 确保日志目录存在
            log_dir = os.path.dirname(self.log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)
            
            with open(self.log_file, 'a+', encoding='utf-8') as f:
                f.seek(0)
                try:
                    if not f.read(1):
                        f.write('[]')
                except UnicodeDecodeError:
                    with open(self.log_file, 'w', encoding='utf-8') as new_f:
                        new_f.write('[]')
        except Exception as e:
            logger.error(f"初始化交互记录文件失败: {str(e)}")
            raise
    
    def _safe_read_json(self) -> List:
        """安全读取JSON文件"""
        for _ in range(3):
            try:
                with open(self.log_file, 'r', encoding='utf-8') as f:
                    try:
                        return json.load(f)
                    except json.JSONDecodeError:
                        with open(self.log_file, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            try:
                                return json.loads(content)
                            except json.JSONDecodeError:
                                with open(self.log_file, 'w', encoding='utf-8') as fw:
                                    fw.write('[]')
                                return []
            except UnicodeDecodeError:
                with open(self.log_file, 'rb') as f:
                    content = f.read().decode('utf-8', errors='ignore')
                    try:
                        return json.loads(content)
                    except json.JSONDecodeError:
                        with open(self.log_file, 'w', encoding='utf-8') as fw:
                            fw.write('[]')
                        return []
            except Exception as e:
                logger.error(f"读取文件失败: {str(e)}")
                time.sleep(1)
        
        return []

    def log_interaction(self, system_prompt: str, user_prompt: str, response: str,
                       timestamp: Optional[str] = None, metadata: Optional[Dict] = None):
        """记录一次交互"""
        if timestamp is None:
            timestamp = datetime.now().isoformat()
        
        record = {
            'timestamp': timestamp,
            'system_prompt': system_prompt,
            'user_prompt': user_prompt,
            'response': response,
            'metadata': metadata or {}
        }
        
        try:
            data = self._safe_read_json()
            if not isinstance(data, list):
                data = []
            
            data.append(record)
            
            for _ in range(3):
                try:
                    with open(self.log_file, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                    break
                except Exception as e:
                    logger.error(f"写入日志失败(尝试 {_ + 1}/3): {str(e)}")
                    time.sleep(1)
            else:
                try:
                    backup_file = f"{self.log_file}.bak.{datetime.now().strftime('%Y%m%d%H%M%S')}"
                    with open(backup_file, 'w', encoding='utf-8') as f:
                        json.dump(record, f, indent=2, ensure_ascii=False)
                    logger.warning(f"已备份当前记录到: {backup_file}")
                except Exception as e:
                    logger.error(f"备份也失败: {str(e)}")
                    
        except Exception as e:
            logger.error(f"记录交互失败: {str(e)}")

class LLMClient:
    """大模型API请求客户端"""
    
    def __init__(self, config_path: str = 'config/audit_config.yaml'):
        self._load_config(config_path)
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        self.interaction_logger = InteractionLogger()
    
    def _load_config(self, config_path: str):
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                config = yaml.safe_load(file)
            
            llm_config = config.get('siliconflow', {})
            self.api_key = llm_config.get('Authorization', '')
            self.api_url = llm_config.get('api_url', '')
            self.model_name = llm_config.get('model', '')
            self.timeout = llm_config.get('timeout', 30)
            self.max_input_length = llm_config.get('max_input_length', 4000)
            self.max_output_length = llm_config.get('max_output_length', 2000)
            
        except Exception as e:
            logger.error(f"加载配置文件失败: {str(e)}")
            raise
    
    def _validate_length(self, system_prompt: str, user_prompt: str, max_tokens: Optional[int] = None):
        """验证输入输出长度"""
        total_input_length = len(system_prompt) + len(user_prompt)
        if total_input_length > self.max_input_length:
            raise ValueError(f"输入总长度 {total_input_length} 超过最大限制 {self.max_input_length}")
        
        if max_tokens and max_tokens > self.max_output_length:
            raise ValueError(f"请求的输出长度 {max_tokens} 超过最大限制 {self.max_output_length}")
    
    def _construct_payload(self, messages: List[Dict[str, str]], temperature: float = 0.7,
                          max_tokens: Optional[int] = None, **kwargs) -> Dict:
        """构造请求体"""
        payload = {
            'model': self.model_name,
            'messages': messages,
            'temperature': temperature,
            **kwargs
        }
        
        if max_tokens:
            payload['max_tokens'] = max_tokens
            
        return payload
    
    def _handle_api_error(self, response: requests.Response, attempt: int, retries: int) -> bool:
        """处理API错误响应"""
        try:
            error_data = response.json()
            error_msg = f"API请求失败，状态码: {response.status_code}, 错误信息: {json.dumps(error_data, ensure_ascii=False)}"
        except ValueError:
            error_msg = f"API请求失败，状态码: {response.status_code}, 响应文本: {response.text}"
        
        if response.status_code >= 500 and attempt < retries - 1:
            wait_time = (attempt + 1) * 2
            logger.warning(f"{error_msg} - 第 {attempt + 1} 次重试，等待 {wait_time}秒...")
            time.sleep(wait_time)
            return True
        
        logger.error(error_msg)
        return False
    
    def call_llm(self, system_prompt: str, user_prompt: str, temperature: float = 0.7,
                max_tokens: Optional[int] = None, retries: int = 3, **kwargs) -> str:
        """调用大语言模型接口"""
        self._validate_length(system_prompt, user_prompt, max_tokens)
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        payload = self._construct_payload(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        
        logger.info(f"发送请求到模型 {self.model_name}，消息长度: {len(user_prompt)}")
        
        for attempt in range(retries):
            try:
                response = self.session.post(
                    self.api_url,
                    json=payload,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    data = response.json()
                    content = data['choices'][0]['message']['content']
                    usage = data.get('usage', {})
                    
                    if len(content) > self.max_output_length:
                        logger.warning(f"实际输出长度 {len(content)} 超过配置的最大输出长度 {self.max_output_length}")
                    
                    logger.info(
                        f"请求成功！使用token数: {usage.get('total_tokens', '未知')} "
                        f"(输入: {usage.get('prompt_tokens', '未知')}, "
                        f"输出: {usage.get('completion_tokens', '未知')})"
                    )
                    
                    self.interaction_logger.log_interaction(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        response=content,
                        metadata={
                            'model': self.model_name,
                            'temperature': temperature,
                            'max_tokens': max_tokens,
                            'usage': usage
                        }
                    )
                    
                    return content
                
                if self._handle_api_error(response, attempt, retries):
                    continue
                
                response.raise_for_status()
                
            except requests.exceptions.RequestException as e:
                logger.error(f"请求异常: {str(e)}")
                if attempt < retries - 1:
                    wait_time = (attempt + 1) * 2
                    logger.warning(f"第 {attempt + 1} 次重试，等待 {wait_time}秒...")
                    time.sleep(wait_time)
                    continue
                raise
        
        raise Exception(f"请求失败，已达最大重试次数 {retries}")
