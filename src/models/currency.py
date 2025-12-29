"""
통화 모델
"""

from enum import Enum
from typing import Optional


class Currency(Enum):
    """통화 Enum"""
    USD = "USD"
    EUR = "EUR"
    JPY = "JPY"
    CNY = "CNY"
    GBP = "GBP"
    
    # 통화별 표시 이름
    _DISPLAY_NAMES = {
        "USD": "달러",
        "EUR": "유로",
        "JPY": "엔화",
        "CNY": "위안",
        "GBP": "파운드"
    }
    
    def get_display_name(self) -> str:
        """통화 표시 이름 반환"""
        return Currency._DISPLAY_NAMES.get(self.value, self.value)
    
    @classmethod
    def from_keyword(cls, keyword: str) -> Optional['Currency']:
        """
        키워드로 통화 찾기
        
        Args:
            keyword: 통화 키워드 (예: "!달러", "!엔화")
            
        Returns:
            Currency 또는 None
        """
        keyword_lower = keyword.lower().replace('!', '').strip()
        
        mapping = {
            '달러': cls.USD,
            'dollar': cls.USD,
            'usd': cls.USD,
            '엔화': cls.JPY,
            '엔': cls.JPY,
            'yen': cls.JPY,
            'jpy': cls.JPY,
            '유로': cls.EUR,
            'euro': cls.EUR,
            'eur': cls.EUR,
            '위안': cls.CNY,
            'yuan': cls.CNY,
            'cny': cls.CNY,
            '파운드': cls.GBP,
            'pound': cls.GBP,
            'gbp': cls.GBP
        }
        
        return mapping.get(keyword_lower)

