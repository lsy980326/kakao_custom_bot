"""
메시지 모델
"""

from datetime import datetime
from typing import Optional
import uuid


class Message:
    """메시지 모델"""
    
    def __init__(
        self,
        content: str,
        sender: str,
        timestamp: Optional[datetime] = None,
        message_id: Optional[str] = None
    ):
        """
        Args:
            content: 메시지 내용
            sender: 발신자
            timestamp: 메시지 시간 (기본값: 현재 시간)
            message_id: 메시지 ID (기본값: UUID 생성)
        """
        self.id = message_id or str(uuid.uuid4())
        self.content = content
        self.sender = sender
        self.timestamp = timestamp or datetime.now()
    
    def contains_keyword(self, keyword: str) -> bool:
        """메시지에 키워드가 포함되어 있는지 확인"""
        return keyword.lower() in self.content.lower()
    
    def extract_keyword(self, keywords: list[str]) -> Optional[str]:
        """메시지에서 키워드를 추출"""
        content_lower = self.content.lower()
        for keyword in keywords:
            if keyword.lower() in content_lower:
                return keyword
        return None
    
    def __str__(self) -> str:
        return f"Message(id={self.id}, sender={self.sender}, content={self.content[:50]}...)"

