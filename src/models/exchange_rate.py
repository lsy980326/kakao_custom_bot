"""
환율 모델
"""

from datetime import datetime
from typing import Optional
from models.currency import Currency


class ExchangeRate:
    """환율 모델"""
    
    def __init__(
        self,
        currency: Currency,
        rate: float,
        timestamp: Optional[datetime] = None
    ):
        """
        Args:
            currency: 통화
            rate: 환율 (1 통화 = rate 원)
            timestamp: 조회 시간 (기본값: 현재 시간)
        """
        if rate <= 0:
            raise ValueError("환율은 0보다 커야 합니다.")
        
        self.currency = currency
        self.rate = rate
        self.timestamp = timestamp or datetime.now()
    
    def convert_to_krw(self, amount: float) -> float:
        """통화를 원화로 변환"""
        if amount < 0:
            raise ValueError("금액은 0 이상이어야 합니다.")
        return self.rate * amount
    
    def format_for_display(self) -> str:
        """화면 표시용 포맷팅"""
        try:
            if hasattr(self.currency, 'get_display_name'):
                currency_name = self.currency.get_display_name()
            elif hasattr(self.currency, 'value'):
                currency_name = self.currency.value
            else:
                currency_name = str(self.currency)
            return f"1 {currency_name} = {self.rate:,.2f}원"
        except Exception as e:
            # 안전한 폴백
            return f"1 {self.currency} = {self.rate:,.2f}원"
    
    def __str__(self) -> str:
        return self.format_for_display()

