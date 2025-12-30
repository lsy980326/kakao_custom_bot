"""
채팅 로그 조회 도구

LangChain 에이전트나 체인에서 사용할 수 있는 채팅 로그 조회 도구입니다.
"""

from datetime import date, datetime
from typing import List, Dict, Any
from services.chat_log_service import ChatLogService


class ChatLogTools:
    """채팅 로그 조회 도구 클래스"""
    
    def __init__(self, chat_log_service: ChatLogService):
        """
        Args:
            chat_log_service: ChatLogService 인스턴스
        """
        self.chat_log_service = chat_log_service
    
    def get_today_messages(self) -> str:
        """
        오늘 날짜의 모든 메시지를 조회합니다.
        
        Returns:
            포맷팅된 메시지 텍스트
        """
        today = date.today()
        messages = self.chat_log_service.get_messages_by_date(today)
        
        if not messages:
            return "오늘 대화 내용이 없습니다."
        
        return self.chat_log_service.format_messages_for_summary(messages)
    
    def get_recent_messages(self, count: int = 50) -> str:
        """
        최근 N개 메시지를 조회합니다.
        
        Args:
            count: 조회할 메시지 개수 (기본값: 50)
            
        Returns:
            포맷팅된 메시지 텍스트
        """
        messages = self.chat_log_service.get_recent_messages(count=count)
        
        if not messages:
            return "최근 대화 내용이 없습니다."
        
        return self.chat_log_service.format_messages_for_summary(messages)
    
    def get_messages_by_date_str(self, date_str: str) -> str:
        """
        특정 날짜의 메시지를 조회합니다.
        
        Args:
            date_str: 날짜 문자열 (YYYY-MM-DD 형식)
            
        Returns:
            포맷팅된 메시지 텍스트
        """
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            messages = self.chat_log_service.get_messages_by_date(target_date)
            
            if not messages:
                return f"{date_str} 날짜의 대화 내용이 없습니다."
            
            return self.chat_log_service.format_messages_for_summary(messages)
        except ValueError:
            return f"날짜 형식이 올바르지 않습니다. YYYY-MM-DD 형식을 사용해주세요. 입력: {date_str}"


# 전역 인스턴스 (나중에 초기화)
_chat_log_tools_instance: ChatLogTools = None


def init_chat_log_tools(chat_log_service: ChatLogService):
    """ChatLogTools 전역 인스턴스 초기화"""
    global _chat_log_tools_instance
    _chat_log_tools_instance = ChatLogTools(chat_log_service)


def get_today_messages() -> str:
    """오늘 날짜의 모든 메시지 조회 (LangChain 도구용)"""
    if _chat_log_tools_instance is None:
        from services.chat_log_service import ChatLogService
        init_chat_log_tools(ChatLogService())
    return _chat_log_tools_instance.get_today_messages()

