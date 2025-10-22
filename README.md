**策略模式 + 模板方法模式 + 外观模式**的架构设计

## 🏗️ 目录结构设计

```
doc_audit_system/
├── core/                           # 核心框架
│   ├── __init__.py
│   ├── base_detector.py           # 抽象基类
│   ├── audit_processor.py         # 处理引擎
│   └── result_manager.py          # 结果管理器
├── detectors/                     # 检测器实现
│   ├── __init__.py
│   ├── rule_replacer.py          # 规则替换（基于replacer.py）
│   ├── time_detector.py          # 时间检查（基于time_detector.py）
│   ├── digit_detector.py         # 数值检测（基于digit_detector.py）
│   ├── data_verifier.py          # 数据验证（基于data_detector.py）
│   ├── variable_detector.py      # 变量检测（基于variable_detector.py）
│   ├── spell_checker.py          # 错别字检测（基于error_character_detector.py）
│   └── condition_detector.py     # 条件检测（基于pair_keywords_detector.py）
├── parsers/                       # 文档解析器
│   ├── __init__.py
│   ├── base_parser.py
│   ├── docx_parser_llm.py        # LLM增强解析器（基于docx_parser_with_llm.py）
│   └── docx_parser_basic.py      # 基础解析器（基于docx_parser_with_python_plugin.py）
├── llm/                           # LLM服务层
│   ├── __init__.py
│   ├── llm_client.py             # LLM客户端（基于llm_api.py）
│   └── prompt_templates.py       # 提示词模板
├── config/                        # 配置管理
│   ├── __init__.py
│   ├── config_manager.py
│   ├── audit_config.yaml         # 主配置
│   ├── pair_keywords_config.json # 条件检测配置
│   └── replacer_config.yaml      # 替换规则配置
├── models/                        # 数据模型
│   ├── __init__.py
│   ├── audit_result.py
│   └── document.py
├── utils/                         # 工具类
│   ├── __init__.py
│   ├── file_utils.py
│   └── logger.py
├── main.py                       # 程序入口（基于main_audit_runner.py）
└── requirements.txt
```

## 📋 各模块功能对应关系

| 原文件 | 新模块 | 主要功能 |
|--------|--------|----------|
| `replacer.py` | `detectors/rule_replacer.py` | 基于配置规则的文本替换 |
| `time_detector.py` | `detectors/time_detector.py` | 时间点提取和超时检测 |
| `digit_detector.py` | `detectors/digit_detector.py` | 数值格式化和检测 |
| `data_detector.py` | `detectors/data_verifier.py` | 正文与附表数据一致性验证 |
| `variable_detector.py` | `detectors/variable_detector.py` | 下划线变量名检测 |
| `error_character_detector.py` | `detectors/spell_checker.py` | 错别字检测和修正 |
| `pair_keywords_detector.py` | `detectors/condition_detector.py` | 条件关键词配对检测 |
| `llm_api.py` | `llm/llm_client.py` | LLM API调用和交互管理 |
| `docx_parser_with_llm.py` | `parsers/docx_parser_llm.py` | LLM增强的文档解析 |
| `docx_parser_with_python_plugin.py` | `parsers/docx_parser_basic.py` | 基础文档解析 |
| `main_audit_runner.py` | `main.py` + `core/audit_processor.py` | 流程控制和串行执行 |

## 🎯 架构优势

1. **高内聚低耦合**：每个检测器独立实现，易于维护和扩展
2. **配置驱动**：通过配置文件控制检测行为，无需修改代码
3. **统一接口**：所有检测器遵循相同的接口规范
4. **灵活扩展**：新增检测器只需继承BaseDetector并实现detect方法
5. **错误隔离**：单个检测器失败不影响其他检测器执行
6. **结果统一**：所有检测结果采用统一格式，便于后续处理
