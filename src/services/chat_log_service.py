"""
채팅 로그 Service

실시간 채팅 로그 저장 및 조회 비즈니스 로직을 담당합니다.
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from repositories.chat_log_repository import ChatLogRepository
from models.message import Message
from utils.chat_parser import ChatParser


class ChatLogService:
    """채팅 로그 Service"""
    
    def __init__(self, repository: Optional[ChatLogRepository] = None):
        """
        Args:
            repository: ChatLogRepository 인스턴스 (기본값: 새로 생성)
        """
        self.repository = repository or ChatLogRepository()
    
    def save_message(
        self,
        message: Message,
        chat_id: Optional[str] = None
    ) -> bool:
        """
        메시지를 저장합니다. (전체 채팅 로그를 개별 메시지로 파싱하여 저장)
        
        Args:
            message: 저장할 메시지 (전체 채팅 로그)
            chat_id: 채팅방 ID (기본값: None)
            
        Returns:
            저장 성공 여부
        """
        # 채팅 로그를 개별 메시지로 파싱
        parsed_messages = ChatParser.parse_chat_log(message.content)
        
        if not parsed_messages:
            # 파싱 실패 시 원본 메시지 저장
            return self.repository.save_message(
                content=message.content,
                sender=message.sender,
                timestamp=message.timestamp,
                chat_id=chat_id,
                message_type="text"
            )
        
        # 개별 메시지 저장
        saved_count = 0
        for parsed_msg in parsed_messages:
            success = self.repository.save_message(
                content=parsed_msg["content"],
                sender=parsed_msg["sender"],
                timestamp=parsed_msg["timestamp"],
                chat_id=chat_id,
                message_type="text"
            )
            if success:
                saved_count += 1
        
        return saved_count > 0
    
    def save_chat_message(
        self,
        content: str,
        sender: str,
        timestamp: Optional[datetime] = None,
        chat_id: Optional[str] = None
    ) -> bool:
        """
        채팅 메시지를 직접 저장합니다.
        
        Args:
            content: 메시지 내용
            sender: 발신자
            timestamp: 메시지 시간 (기본값: 현재 시간)
            chat_id: 채팅방 ID (기본값: None)
            
        Returns:
            저장 성공 여부
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        return self.repository.save_message(
            content=content,
            sender=sender,
            timestamp=timestamp,
            chat_id=chat_id,
            message_type="text"
        )
    
    def get_recent_messages(
        self,
        count: int = 50,
        chat_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        최근 메시지를 조회합니다.
        
        Args:
            count: 조회할 메시지 개수 (기본값: 50)
            chat_id: 채팅방 ID 필터 (기본값: None - 모든 채팅방)
            
        Returns:
            최근 메시지 리스트
        """
        return self.repository.get_recent_messages(count=count, chat_id=chat_id)
    
    def get_messages_by_date(
        self,
        target_date: date
    ) -> List[Dict[str, Any]]:
        """
        특정 날짜의 메시지를 조회합니다.
        
        Args:
            target_date: 조회할 날짜
            
        Returns:
            해당 날짜의 메시지 리스트
        """
        return self.repository.get_messages_by_date(target_date)
    
    def get_messages_by_range(
        self,
        start_date: date,
        end_date: date,
        chat_id: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        날짜 범위의 메시지를 조회합니다.
        
        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜
            chat_id: 채팅방 ID 필터 (기본값: None - 모든 채팅방)
            limit: 최대 조회 개수 (기본값: None - 제한 없음)
            
        Returns:
            메시지 리스트
        """
        return self.repository.get_messages(
            start_date=start_date,
            end_date=end_date,
            chat_id=chat_id,
            limit=limit
        )
    
    def format_messages_for_summary(
        self,
        messages: List[Dict[str, Any]]
    ) -> str:
        """
        메시지 리스트를 요약용 텍스트로 포맷팅합니다.
        
        Args:
            messages: 메시지 리스트
            
        Returns:
            포맷팅된 텍스트
        """
        if not messages:
            return "대화 내용이 없습니다."
        
        # 시간순 정렬 (오래된 것부터)
        sorted_messages = sorted(messages, key=lambda x: x.get('timestamp', ''))
        
        formatted_lines = []
        for msg in sorted_messages:
            timestamp_str = msg.get('timestamp', '')
            sender = msg.get('sender', 'Unknown')
            content = msg.get('content', '')
            
            # 타임스탬프 파싱 및 포맷팅
            try:
                dt = datetime.fromisoformat(timestamp_str)
                time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                time_str = timestamp_str
            
            formatted_lines.append(f"[{time_str}] {sender}: {content}")
        
        return "\n".join(formatted_lines)

