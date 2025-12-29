"""
네이버 환율 Repository 구현
"""

import requests
from bs4 import BeautifulSoup
from typing import Optional
from datetime import datetime
from repositories.exchange_rate_repository import ExchangeRateRepository
from models.exchange_rate import ExchangeRate
from models.currency import Currency


class NaverExchangeRateRepository(ExchangeRateRepository):
    """네이버 환율 Repository 구현체"""
    
    def __init__(self):
        self.base_url = "https://finance.naver.com/marketindex/exchangeList.naver"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_rate(self, currency: Currency) -> Optional[ExchangeRate]:
        """네이버에서 환율 조회"""
        try:
            response = requests.get(self.base_url, headers=self.headers, timeout=10)
            response.raise_for_status()
            response.encoding = 'euc-kr'
            
            soup = BeautifulSoup(response.text, 'html.parser')
            exchange_table = soup.find('table', class_='tbl_exchange')
            
            if not exchange_table:
                return None
            
            rows = exchange_table.find('tbody').find_all('tr')
            
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 3:
                    currency_name = cols[0].get_text(strip=True)
                    
                    # 통화 매칭
                    if self._matches_currency(currency, currency_name):
                        rate_text = cols[1].get_text(strip=True).replace(',', '')
                        try:
                            rate = float(rate_text)
                            return ExchangeRate(currency, rate, datetime.now())
                        except ValueError:
                            continue
            
            return None
        except Exception as e:
            print(f"환율 조회 오류: {e}")
            return None
    
    def _matches_currency(self, currency: Currency, currency_name: str) -> bool:
        """통화 이름과 매칭 확인"""
        currency_name_upper = currency_name.upper()
        
        # Currency Enum의 value를 키로 사용
        mapping = {
            Currency.USD.value: ["USD"],
            Currency.EUR.value: ["EUR", "유로"],
            Currency.JPY.value: ["JPY", "엔"],
            Currency.CNY.value: ["CNY", "위안"],
            Currency.GBP.value: ["GBP", "파운드"]
        }
        
        # currency.value를 사용하여 매핑에서 찾기
        keywords = mapping.get(currency.value, [])
        return any(keyword in currency_name_upper for keyword in keywords)

