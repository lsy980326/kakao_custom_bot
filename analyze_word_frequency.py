"""
채팅 로그 단어 빈도 분석 도구

카카오톡 채팅 로그에서 가장 많이 사용된 단어를 분석합니다.
"""

import json
import re
from collections import Counter
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime, date
import argparse


class WordFrequencyAnalyzer:
    """단어 빈도 분석기"""
    
    def __init__(self, chat_logs_dir: str = "chat_logs"):
        """
        Args:
            chat_logs_dir: 채팅 로그 디렉토리 경로
        """
        self.chat_logs_dir = Path(chat_logs_dir)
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
    
    def load_all_messages(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        chat_id: Optional[str] = None
    ) -> List[str]:
        """
        모든 채팅 로그에서 메시지 내용을 로드합니다.
        
        Args:
            start_date: 시작 날짜 (None이면 전체)
            end_date: 종료 날짜 (None이면 전체)
            chat_id: 채팅방 ID 필터 (None이면 전체)
            
        Returns:
            메시지 내용 리스트
        """
        messages = []
        
        # 날짜 디렉토리 찾기
        if not self.chat_logs_dir.exists():
            print(f"채팅 로그 디렉토리를 찾을 수 없습니다: {self.chat_logs_dir}")
            print(f"절대 경로: {self.chat_logs_dir.absolute()}")
            return messages
        
        date_dirs = sorted(
            [d for d in self.chat_logs_dir.iterdir() if d.is_dir()],
            reverse=True
        )
        
        if not date_dirs:
            print(f"날짜 디렉토리를 찾을 수 없습니다: {self.chat_logs_dir}")
            return messages
        
        print(f"총 {len(date_dirs)}개의 날짜 디렉토리를 찾았습니다.")
        
        for date_dir in date_dirs:
            # JSON 파일 찾기 (index.json 제외)
            json_files = sorted(
                [f for f in date_dir.glob("*.json") if f.name != "index.json"],
                reverse=True
            )
            
            if not json_files:
                continue
            
            for json_file in json_files:
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        file_messages = data.get('messages', [])
                        
                        if not file_messages:
                            continue
                        
                        # 날짜 필터링
                        file_date_str = data.get('date', '')
                        if file_date_str and (start_date or end_date):
                            try:
                                # 날짜 문자열 파싱 (YYYY-MM-DD 형식)
                                if 'T' in file_date_str:
                                    file_date = datetime.fromisoformat(file_date_str).date()
                                else:
                                    file_date = datetime.strptime(file_date_str, '%Y-%m-%d').date()
                                
                                if start_date and file_date < start_date:
                                    continue
                                if end_date and file_date > end_date:
                                    continue
                            except (ValueError, TypeError):
                                # 날짜 파싱 실패 시 건너뛰지 않음
                                pass
                        
                        # 메시지 내용 추출
                        for msg in file_messages:
                            # 채팅방 필터링
                            if chat_id and msg.get('chat_id') != chat_id:
                                continue
                            
                            content = msg.get('content', '')
                            if content and content.strip():
                                messages.append(content)
                
                except (json.JSONDecodeError, IOError) as e:
                    print(f"파일 읽기 오류 ({json_file}): {e}")
                    continue
        
        return messages
    
    def analyze(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        chat_id: Optional[str] = None,
        min_word_length: int = 2,
        exclude_words: Optional[List[str]] = None,
        top_n: int = 50
    ) -> List[tuple]:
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
        print("채팅 로그 로딩 중...")
        messages = self.load_all_messages(start_date, end_date, chat_id)
        print(f"총 {len(messages):,}개의 메시지를 로드했습니다.")
        
        print("단어 추출 중...")
        word_counter = Counter()
        exclude_set = set(exclude_words) if exclude_words else None
        
        # 배치 처리로 성능 향상
        batch_size = 1000
        total_batches = (len(messages) + batch_size - 1) // batch_size
        
        for batch_idx in range(total_batches):
            start_idx = batch_idx * batch_size
            end_idx = min(start_idx + batch_size, len(messages))
            batch_messages = messages[start_idx:end_idx]
            
            if (batch_idx + 1) % 10 == 0 or batch_idx == total_batches - 1:
                print(f"  처리 중... {end_idx:,}/{len(messages):,} ({((batch_idx + 1) / total_batches * 100):.1f}%)")
            
            for message in batch_messages:
                words = self.extract_words(message)
                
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
        
        print(f"총 {len(word_counter):,}개의 고유 단어를 찾았습니다.")
        
        # 상위 N개 반환
        return word_counter.most_common(top_n)
    
    def print_results(self, results: List[tuple], show_count: bool = True):
        """
        분석 결과를 출력합니다.
        
        Args:
            results: (단어, 빈도) 튜플 리스트
            show_count: 빈도 수 표시 여부
        """
        if not results:
            print("분석 결과가 없습니다.")
            return
        
        print("\n" + "=" * 60)
        print("단어 빈도 분석 결과")
        print("=" * 60)
        
        max_word_length = max(len(word) for word, _ in results)
        
        for rank, (word, count) in enumerate(results, 1):
            if show_count:
                print(f"{rank:3d}. {word:{max_word_length}} : {count:,}회")
            else:
                print(f"{rank:3d}. {word}")
        
        print("=" * 60)
        print(f"총 {len(results)}개 단어 표시")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="카카오톡 채팅 로그 단어 빈도 분석",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  # 전체 기간 분석
  python analyze_word_frequency.py
  
  # 특정 기간 분석
  python analyze_word_frequency.py --start-date 2025-12-01 --end-date 2025-12-31
  
  # 상위 100개만 표시
  python analyze_word_frequency.py --top-n 100
  
  # 최소 3글자 이상 단어만
  python analyze_word_frequency.py --min-length 3
        """
    )
    
    parser.add_argument(
        '--chat-logs-dir',
        type=str,
        default='chat_logs',
        help='채팅 로그 디렉토리 경로 (기본값: chat_logs)'
    )
    
    parser.add_argument(
        '--start-date',
        type=str,
        default=None,
        help='시작 날짜 (YYYY-MM-DD 형식)'
    )
    
    parser.add_argument(
        '--end-date',
        type=str,
        default=None,
        help='종료 날짜 (YYYY-MM-DD 형식)'
    )
    
    parser.add_argument(
        '--chat-id',
        type=str,
        default=None,
        help='채팅방 ID 필터'
    )
    
    parser.add_argument(
        '--min-length',
        type=int,
        default=2,
        help='최소 단어 길이 (기본값: 2)'
    )
    
    parser.add_argument(
        '--top-n',
        type=int,
        default=50,
        help='상위 N개 결과 표시 (기본값: 50)'
    )
    
    parser.add_argument(
        '--exclude',
        type=str,
        nargs='+',
        default=None,
        help='제외할 단어 리스트 (예: --exclude 단어1 단어2)'
    )
    
    parser.add_argument(
        '--no-count',
        action='store_true',
        help='빈도 수 표시 안 함'
    )
    
    args = parser.parse_args()
    
    # 날짜 파싱
    start_date = None
    end_date = None
    
    if args.start_date:
        try:
            start_date = datetime.strptime(args.start_date, '%Y-%m-%d').date()
        except ValueError:
            print(f"잘못된 시작 날짜 형식: {args.start_date}")
            return
    
    if args.end_date:
        try:
            end_date = datetime.strptime(args.end_date, '%Y-%m-%d').date()
        except ValueError:
            print(f"잘못된 종료 날짜 형식: {args.end_date}")
            return
    
    # 분석 실행
    analyzer = WordFrequencyAnalyzer(args.chat_logs_dir)
    
    results = analyzer.analyze(
        start_date=start_date,
        end_date=end_date,
        chat_id=args.chat_id,
        min_word_length=args.min_length,
        exclude_words=args.exclude,
        top_n=args.top_n
    )
    
    # 결과 출력
    analyzer.print_results(results, show_count=not args.no_count)


if __name__ == '__main__':
    main()

