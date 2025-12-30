"""
메시지 Service
"""

from typing import Optional
from models.message import Message
from services.exchange_rate_service import ExchangeRateService
from services.conversation_summary_service import ConversationSummaryService
from services.word_frequency_service import WordFrequencyService


class MessageService:
    """메시지 Service"""
    
    def __init__(
        self,
        exchange_rate_service: ExchangeRateService,
        conversation_summary_service: Optional[ConversationSummaryService] = None,
        word_frequency_service: Optional[WordFrequencyService] = None
    ):
        """
        Args:
            exchange_rate_service: 환율 Service
            conversation_summary_service: 대화 요약 Service (기본값: 새로 생성)
            word_frequency_service: 단어 빈도 분석 Service (기본값: 새로 생성)
        """
        self.exchange_rate_service = exchange_rate_service
        self.conversation_summary_service = conversation_summary_service or ConversationSummaryService()
        self.word_frequency_service = word_frequency_service or WordFrequencyService()
        self.exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
        self.summary_keywords = ["!요약", "!summary"]
        self.word_frequency_keywords = ["!단어빈도", "!wordfreq"]
    
    def process_message(self, message: Message) -> Optional[str]:
        """
        메시지를 처리하고 응답을 생성합니다.
        
        Args:
            message: 처리할 메시지
            
        Returns:
            응답 메시지 또는 None (처리할 키워드가 없는 경우)
        """
        # 단어 빈도 키워드 확인
        word_freq_keyword = message.extract_keyword(self.word_frequency_keywords)
        if word_freq_keyword:
            # 단어 빈도 분석 (상위 20개)
            results = self.word_frequency_service.analyze_word_frequency(top_n=20)
            return self.word_frequency_service.format_word_frequency_result(results, max_display=20)
        
        # 요약 키워드 확인
        summary_keyword = message.extract_keyword(self.summary_keywords)
        if summary_keyword:
            # 대화 요약 생성
            return self.conversation_summary_service.get_summary_text()
        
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

