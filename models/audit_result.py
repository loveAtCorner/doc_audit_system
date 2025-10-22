from dataclasses import dataclass
from typing import Dict, Any, Optional

@dataclass
class AuditResult:
    """稽核结果数据类"""
    has_issues: bool
    issue_count: int
    report: str
    original_content: str
    modified_content: Optional[str] = None
    detailed_results: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'has_issues': self.has_issues,
            'issue_count': self.issue_count,
            'report': self.report,
            'original_content': self.original_content,
            'modified_content': self.modified_content,
            'detailed_results': self.detailed_results
        }