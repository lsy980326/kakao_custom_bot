"""
단어 빈도 분석 Service

채팅 로그에서 단어 빈도를 분석합니다.
"""

import json
import re
from collections import Counter
from pathlib import Path
from typing import List, Optional, Dict, Tuple
from datetime import datetime, date
from repositories.chat_log_repository import ChatLogRepository


class WordFrequencyService:
    """단어 빈도 분석 Service"""
    
    def __init__(self, chat_log_repository: Optional[ChatLogRepository] = None):
        """
        Args:
            chat_log_repository: 채팅 로그 Repository (기본값: 새로 생성)
        """
        self.repository = chat_log_repository or ChatLogRepository()
        # 한글 단어 패턴 (2글자 이상)
        self.korean_pattern = re.compile(r'[가-힣]{2,}')
        # 영어 단어 패턴 (2글자 이상)
        self.english_pattern = re.compile(r'[a-zA-Z]{2,}')
        # 숫자 패턴 제외
        self.number_pattern = re.compile(r'^\d+$')
    
    def extract_words(self, text: str) -> List[str]:
        """
        텍스트에서 단어를 추출합니다.
        
        Args:
            text: 분석할 텍스트
            
        Returns:
            추출된 단어 리스트
        """
        words = []
        
        # 한글 단어 추출
        korean_words = self.korean_pattern.findall(text)
        words.extend(korean_words)
        
        # 영어 단어 추출 (소문자로 통일)
        english_words = self.english_pattern.findall(text)
        words.extend([w.lower() for w in english_words])
        
        return words
    
    def analyze_word_frequency(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        chat_id: Optional[str] = None,
        min_word_length: int = 2,
        exclude_words: Optional[List[str]] = None,
        top_n: int = 20
    ) -> List[Tuple[str, int]]:
        """
        단어 빈도를 분석합니다.
        
        Args:
            start_date: 시작 날짜
            end_date: 종료 날짜
            chat_id: 채팅방 ID 필터
            min_word_length: 최소 단어 길이
            exclude_words: 제외할 단어 리스트
            top_n: 상위 N개 결과 반환
            
        Returns:
            (단어, 빈도) 튜플 리스트 (빈도 내림차순)
        """
        # 채팅 로그에서 메시지 가져오기
        messages = self.repository.get_messages(
            start_date=start_date,
            end_date=end_date,
            chat_id=chat_id
        )
        
        if not messages:
            return []
        
        word_counter = Counter()
        exclude_set = set(exclude_words) if exclude_words else None
        
        # 메시지 내용에서 단어 추출
        for msg in messages:
            content = msg.get('content', '')
            if not content or not content.strip():
                continue
            
            words = self.extract_words(content)
            
            for word in words:
                # 최소 길이 체크
                if len(word) < min_word_length:
                    continue
                
                # 숫자만 있는 단어 제외
                if self.number_pattern.match(word):
                    continue
                
                # 제외 단어 체크
                if exclude_set and word in exclude_set:
                    continue
                
                word_counter[word] += 1
        
        # 상위 N개 반환
        return word_counter.most_common(top_n)
    
    def format_word_frequency_result(
        self,
        results: List[Tuple[str, int]],
        max_display: int = 20
    ) -> str:
        """
        단어 빈도 분석 결과를 포맷팅합니다.
        
        Args:
            results: (단어, 빈도) 튜플 리스트
            max_display: 최대 표시 개수
            
        Returns:
            포맷팅된 문자열
        """
        if not results:
            return "분석 결과가 없습니다."
        
        # 최대 표시 개수만큼만 표시
        display_results = results[:max_display]
        
        lines = ["단어 빈도 분석 결과"]
        lines.append("=" * 8)
        
        for rank, (word, count) in enumerate(display_results, 1):
            lines.append(f"{rank:2d}. {word:10s} : {count:,}회")
        
        if len(results) > max_display:
            lines.append(f"\n... 외 {len(results) - max_display}개")
        
        lines.append("=" * 8)
        
        return "\n".join(lines)

