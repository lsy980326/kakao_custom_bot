"""
채팅 로그 파서

카카오톡 채팅 로그를 개별 메시지로 파싱합니다.
"""

import re
from datetime import datetime, date
from typing import List, Dict, Optional, Tuple


class ChatParser:
    """채팅 로그 파서"""
    
    # 날짜 헤더 패턴: "2025년 12월 26일 금요일"
    DATE_PATTERN = re.compile(r'(\d{4})년\s+(\d{1,2})월\s+(\d{1,2})일\s+\w+일')
    
    # 메시지 패턴: "[발신자] [오후 8:25] 메시지 내용"
    MESSAGE_PATTERN = re.compile(r'\[([^\]]+)\]\s+\[([^\]]+)\]\s+(.+?)(?=\r\n\[|\r\n\d{4}년|$)')
    
    @staticmethod
    def parse_chat_log(chat_text: str, base_date: Optional[date] = None) -> List[Dict[str, any]]:
        """
        채팅 로그를 개별 메시지로 파싱합니다.
        
        Args:
            chat_text: 채팅 로그 텍스트
            base_date: 기준 날짜 (기본값: 오늘)
            
        Returns:
            개별 메시지 리스트
        """
        if not chat_text or not chat_text.strip():
            return []
        
        if base_date is None:
            base_date = date.today()
        
        messages = []
        lines = chat_text.split('\r\n')
        current_date = base_date
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # 날짜 헤더 확인
            date_match = ChatParser.DATE_PATTERN.match(line)
            if date_match:
                year = int(date_match.group(1))
                month = int(date_match.group(2))
                day = int(date_match.group(3))
                current_date = date(year, month, day)
                i += 1
                continue
            
            # 메시지 패턴 확인
            if line.startswith('[') and ']' in line:
                # 여러 줄에 걸친 메시지 처리
                message_text = line
                j = i + 1
                
                # 다음 메시지나 날짜 헤더가 나올 때까지 수집
                while j < len(lines):
                    next_line = lines[j].strip()
                    if not next_line:
                        j += 1
                        continue
                    
                    # 다음 메시지나 날짜 헤더 시작 확인
                    if (next_line.startswith('[') and ']' in next_line) or ChatParser.DATE_PATTERN.match(next_line):
                        break
                    
                    message_text += '\n' + next_line
                    j += 1
                
                # 메시지 파싱
                parsed = ChatParser._parse_message_line(message_text, current_date)
                if parsed:
                    messages.append(parsed)
                
                i = j
            else:
                i += 1
        
        return messages
    
    @staticmethod
    def _parse_message_line(line: str, message_date: date) -> Optional[Dict[str, any]]:
        """
        메시지 라인을 파싱합니다.
        
        Args:
            line: 메시지 라인
            message_date: 메시지 날짜
            
        Returns:
            파싱된 메시지 딕셔너리 또는 None
        """
        # 메시지 패턴 매칭
        match = ChatParser.MESSAGE_PATTERN.match(line)
        if not match:
            # 패턴이 안 맞으면 첫 번째 [발신자] [시간] 형식만 찾기
            simple_match = re.match(r'\[([^\]]+)\]\s+\[([^\]]+)\]\s+(.+)', line)
            if simple_match:
                sender = simple_match.group(1)
                time_str = simple_match.group(2)
                content = simple_match.group(3)
            else:
                return None
        else:
            sender = match.group(1)
            time_str = match.group(2)
            content = match.group(3)
        
        # 시간 파싱
        timestamp = ChatParser._parse_time(time_str, message_date)
        if timestamp is None:
            timestamp = datetime.now()
        
        return {
            "sender": sender,
            "content": content.strip(),
            "timestamp": timestamp,
            "original_line": line
        }
    
    @staticmethod
    def _parse_time(time_str: str, message_date: date) -> Optional[datetime]:
        """
        시간 문자열을 파싱합니다.
        
        Args:
            time_str: 시간 문자열 (예: "오후 8:25", "오전 3:12")
            message_date: 메시지 날짜
            
        Returns:
            datetime 객체 또는 None
        """
        try:
            # "오후 8:25" 형식 파싱
            time_match = re.match(r'(오전|오후)\s+(\d{1,2}):(\d{2})', time_str)
            if time_match:
                am_pm = time_match.group(1)
                hour = int(time_match.group(2))
                minute = int(time_match.group(3))
                
                # 12시간 형식을 24시간 형식으로 변환
                if am_pm == "오후" and hour != 12:
                    hour += 12
                elif am_pm == "오전" and hour == 12:
                    hour = 0
                
                from datetime import time as dt_time
                return datetime.combine(message_date, dt_time(hour=hour, minute=minute))
        except:
            pass
        
        return None
    
    @staticmethod
    def extract_new_messages(
        old_text: str,
        new_text: str,
        base_date: Optional[date] = None
    ) -> List[Dict[str, any]]:
        """
        새로운 메시지만 추출합니다.
        
        Args:
            old_text: 이전 채팅 로그
            new_text: 새로운 채팅 로그
            base_date: 기준 날짜
            
        Returns:
            새로운 메시지 리스트
        """
        if not old_text:
            # 이전 텍스트가 없으면 전체 파싱
            return ChatParser.parse_chat_log(new_text, base_date)
        
        # 새로운 부분만 추출 (간단한 방법: 길이 차이)
        if len(new_text) > len(old_text):
            new_part = new_text[len(old_text):].strip()
            if new_part:
                return ChatParser.parse_chat_log(new_part, base_date)
        
        return []

