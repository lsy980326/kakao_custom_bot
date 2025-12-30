"""
대화 요약 Service

대화 요약 비즈니스 로직을 담당합니다.
"""

from typing import Optional
from services.chat_log_service import ChatLogService
from output_parsers import ConversationSummary
from utils.color_logger import log_info, log_error

# conversation_summary는 src 디렉토리에서 직접 import
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conversation_summary import summarize_conversation


class ConversationSummaryService:
    """대화 요약 Service"""
    
    def __init__(self, chat_log_service: Optional[ChatLogService] = None):
        """
        Args:
            chat_log_service: ChatLogService 인스턴스 (기본값: 새로 생성)
        """
        self.chat_log_service = chat_log_service or ChatLogService()
    
    def summarize_today(self) -> ConversationSummary:
        """
        오늘 날짜의 대화를 요약합니다.
        
        Returns:
            ConversationSummary 객체
        """
        log_info("오늘 날짜의 대화 요약 시작...")
        return summarize_conversation(self.chat_log_service)
    
    def get_summary_text(self) -> str:
        """
        오늘 날짜의 대화 요약을 텍스트로 반환합니다.
        
        Returns:
            포맷팅된 요약 텍스트
        """
        try:
            summary = self.summarize_today()
            return summary.format_for_display()
        except Exception as e:
            log_error(f"대화 요약 생성 실패: {e}")
            return f"대화 요약 생성 중 오류가 발생했습니다: {str(e)}"

