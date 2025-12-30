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
            # 통화 표시 이름 가져오기
            if isinstance(self.currency, Currency):
                currency_name = self.currency.get_display_name()
            elif hasattr(self.currency, 'get_display_name'):
                currency_name = self.currency.get_display_name()
            elif hasattr(self.currency, 'value'):
                # Currency Enum의 value 사용
                currency_value = self.currency.value
                currency_map = {
                    'USD': '달러',
                    'EUR': '유로',
                    'JPY': '엔화',
                    'CNY': '위안',
                    'GBP': '파운드'
                }
                currency_name = currency_map.get(currency_value, currency_value)
            else:
                # 폴백: Currency.USD -> USD 추출
                currency_str = str(self.currency)
                if 'USD' in currency_str:
                    currency_name = '달러'
                elif 'EUR' in currency_str:
                    currency_name = '유로'
                elif 'JPY' in currency_str:
                    currency_name = '엔화'
                elif 'CNY' in currency_str:
                    currency_name = '위안'
                elif 'GBP' in currency_str:
                    currency_name = '파운드'
                else:
                    currency_name = '달러'  # 기본값
            
            # "1달러 = 1,434원" 형식으로 표시 (소수점 제거, 정수로 표시)
            rate_int = int(self.rate)
            return f"1{currency_name} = {rate_int:,}원"
        except Exception as e:
            # 안전한 폴백
            rate_int = int(self.rate)
            return f"1달러 = {rate_int:,}원"
    
    def __str__(self) -> str:
        return self.format_for_display()

