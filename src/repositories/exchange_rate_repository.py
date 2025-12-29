"""
환율 Repository 인터페이스
"""

from abc import ABC, abstractmethod
from typing import Optional
from models.exchange_rate import ExchangeRate
from models.currency import Currency


class ExchangeRateRepository(ABC):
    """환율 Repository 인터페이스"""
    
    @abstractmethod
    def get_rate(self, currency: Currency) -> Optional[ExchangeRate]:
        """
        특정 통화의 환율을 조회합니다.
        
        Args:
            currency: 조회할 통화
            
        Returns:
            ExchangeRate 객체 또는 None (조회 실패 시)
        """
        pass

