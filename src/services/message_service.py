"""
메시지 Service
"""

from typing import Optional
from models.message import Message
from services.exchange_rate_service import ExchangeRateService


class MessageService:
    """메시지 Service"""
    
    def __init__(self, exchange_rate_service: ExchangeRateService):
        """
        Args:
            exchange_rate_service: 환율 Service
        """
        self.exchange_rate_service = exchange_rate_service
        self.exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
    
    def process_message(self, message: Message) -> Optional[str]:
        """
        메시지를 처리하고 응답을 생성합니다.
        
        Args:
            message: 처리할 메시지
            
        Returns:
            응답 메시지 또는 None (처리할 키워드가 없는 경우)
        """
        # 환율 키워드 확인
        keyword = message.extract_keyword(self.exchange_keywords)
        
        if keyword:
            # 환율 조회
            exchange_rate = self.exchange_rate_service.get_rate_by_keyword(keyword)
            if exchange_rate:
                return exchange_rate.format_for_display()
            else:
                return "환율 정보를 가져올 수 없습니다."
        
        return None

