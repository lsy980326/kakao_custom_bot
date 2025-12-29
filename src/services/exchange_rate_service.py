"""
환율 Service
"""

from typing import Optional
from models.exchange_rate import ExchangeRate
from models.currency import Currency
from repositories.exchange_rate_repository import ExchangeRateRepository


class ExchangeRateService:
    """환율 Service"""
    
    def __init__(self, repository: ExchangeRateRepository):
        """
        Args:
            repository: 환율 Repository
        """
        self.repository = repository
    
    def get_rate(self, currency: Currency) -> Optional[ExchangeRate]:
        """
        특정 통화의 환율을 조회합니다.
        
        Args:
            currency: 조회할 통화
            
        Returns:
            ExchangeRate 객체 또는 None (조회 실패 시)
        """
        return self.repository.get_rate(currency)
    
    def get_rate_by_keyword(self, keyword: str) -> Optional[ExchangeRate]:
        """
        키워드로 환율을 조회합니다.
        
        Args:
            keyword: 통화 키워드 (예: "!달러")
            
        Returns:
            ExchangeRate 객체 또는 None (조회 실패 시)
        """
        currency = Currency.from_keyword(keyword)
        if currency is None:
            return None
        
        return self.get_rate(currency)

