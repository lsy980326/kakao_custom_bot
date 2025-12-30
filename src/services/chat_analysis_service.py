"""
채팅 분석 Service

채팅방 전체 및 개인 분석 기능을 제공합니다.
"""

import os
import re
from datetime import date, datetime
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter
from dotenv import load_dotenv
from services.chat_log_service import ChatLogService
from services.word_frequency_service import WordFrequencyService
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from utils.color_logger import log_process, log_error, log_success
from utils.llm_usage_tracker import get_llm_provider, increment_openai_use, get_openai_count

# .env 파일 로드
load_dotenv()


class ChatAnalysisService:
    """채팅 분석 Service"""
    
    def __init__(
        self,
        chat_log_service: Optional[ChatLogService] = None,
        word_frequency_service: Optional[WordFrequencyService] = None
    ):
        """
        Args:
            chat_log_service: ChatLogService 인스턴스 (기본값: 새로 생성)
            word_frequency_service: WordFrequencyService 인스턴스 (기본값: 새로 생성)
        """
        self.chat_log_service = chat_log_service or ChatLogService()
        self.word_frequency_service = word_frequency_service or WordFrequencyService()
        # 한글 단어 패턴 (2글자 이상)
        self.korean_pattern = re.compile(r'[가-힣]{2,}')
        # 제외할 단어 목록 (일반적인 단어들)
        self.exclude_words = ['그래서', '그리고', '그런데', '그럼', '그러면', '그때', '이것', '저것', '그것', 
                            '이렇게', '저렇게', '그렇게', '여기', '저기', '거기', '지금', '오늘', '내일', 
                            '어제', '때문', '동안', '때문에', '하지만', '그렇지만', '그런', '이런', '저런']
    
    def _extract_keywords(self, text: str, top_n: int = 10) -> List[Tuple[str, int]]:
        """
        텍스트에서 주요 키워드를 추출합니다.
        
        Args:
            text: 분석할 텍스트
            top_n: 상위 N개 키워드
            
        Returns:
            (키워드, 빈도) 튜플 리스트
        """
        words = self.korean_pattern.findall(text)
        exclude_set = set(self.exclude_words)
        word_counter = Counter()
        
        for word in words:
            if len(word) >= 2 and word not in exclude_set:
                word_counter[word] += 1
        
        return word_counter.most_common(top_n)
    
    def _calculate_statistics(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        메시지 리스트로부터 통계 데이터를 계산합니다.
        
        Args:
            messages: 메시지 리스트
            
        Returns:
            통계 데이터 딕셔너리
        """
        if not messages:
            return {
                'total_messages': 0,
                'senders': {},
                'keywords': []
            }
        
        # 발신자별 메시지 수 집계
        sender_counter = Counter()
        all_content = []
        
        for msg in messages:
            sender = msg.get('sender', 'Unknown')
            content = msg.get('content', '').strip()
            
            if sender and sender != 'Unknown':
                sender_counter[sender] += 1
                if content:
                    all_content.append(content)
        
        # 전체 텍스트로부터 키워드 추출
        all_text = ' '.join(all_content)
        keywords = self._extract_keywords(all_text, top_n=10)
        
        return {
            'total_messages': len(messages),
            'senders': dict(sender_counter),
            'keywords': keywords
        }
    
    def _calculate_room_temperature(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        방 온도 및 화력 지수를 계산합니다.
        
        Args:
            messages: 메시지 리스트
            
        Returns:
            방 온도 정보 딕셔너리
        """
        if not messages or len(messages) < 2:
            return {
                'messages_per_minute': 0,
                'avg_response_time_seconds': 0,
                'temperature': 0,
                'status': '냉동고',
                'last_message_hours_ago': 0,
                'needs_cpr': False
            }
        
        # 시간순 정렬
        sorted_messages = sorted(messages, key=lambda x: x.get('timestamp', ''))
        
        # 타임스탬프 파싱
        timestamps = []
        for msg in sorted_messages:
            timestamp_str = msg.get('timestamp', '')
            try:
                if isinstance(timestamp_str, str):
                    dt = datetime.fromisoformat(timestamp_str)
                else:
                    dt = timestamp_str
                timestamps.append((dt, msg.get('sender', '')))
            except:
                continue
        
        if len(timestamps) < 2:
            return {
                'messages_per_minute': 0,
                'avg_response_time_seconds': 0,
                'temperature': 0,
                'status': '냉동고',
                'last_message_hours_ago': 0,
                'needs_cpr': False
            }
        
        # 첫 메시지와 마지막 메시지 시간 차이
        first_time = timestamps[0][0]
        last_time = timestamps[-1][0]
        total_minutes = (last_time - first_time).total_seconds() / 60
        if total_minutes < 1:
            total_minutes = 1  # 최소 1분으로 설정
        
        # 분당 메시지 수
        messages_per_minute = len(timestamps) / total_minutes
        
        # 평균 답장 시간 계산 (다른 사람이 답장한 경우만)
        response_times = []
        for i in range(1, len(timestamps)):
            prev_time, prev_sender = timestamps[i-1]
            curr_time, curr_sender = timestamps[i]
            if prev_sender != curr_sender:  # 다른 사람이 답장한 경우
                response_time = (curr_time - prev_time).total_seconds()
                if response_time < 3600:  # 1시간 이내만 카운트
                    response_times.append(response_time)
        
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0
        
        # 연속 메시지 체크 (심폐소생술 필요 여부)
        needs_cpr = False
        consecutive_count = 1
        for i in range(1, len(timestamps)):
            prev_sender = timestamps[i-1][1]
            curr_sender = timestamps[i][1]
            if prev_sender == curr_sender:
                consecutive_count += 1
                if consecutive_count >= 3:
                    # 3번 연속인데 다음에 다른 사람이 답장 안 했는지 확인
                    if i + 1 < len(timestamps):
                        next_sender = timestamps[i+1][1]
                        if next_sender == curr_sender:
                            needs_cpr = True
                    else:
                        needs_cpr = True
            else:
                consecutive_count = 1
        
        # 마지막 메시지로부터 경과 시간
        now = datetime.now()
        last_message_hours_ago = (now - last_time).total_seconds() / 3600
        
        # 온도 계산 (0~100)
        # 분당 메시지 수가 높을수록, 답장 시간이 짧을수록 온도 높음
        temperature = min(100, messages_per_minute * 5 + max(0, 50 - avg_response_time / 2))
        
        # 상태 결정
        if messages_per_minute >= 1:  # 1분에 1개 이상
            status = '용광로'
        elif last_message_hours_ago >= 3:
            status = '냉동고'
        elif needs_cpr:
            status = '심폐소생술 필요'
        elif messages_per_minute >= 0.5:
            status = '활발'
        elif messages_per_minute >= 0.1:
            status = '보통'
        else:
            status = '조용'
        
        return {
            'messages_per_minute': messages_per_minute,
            'avg_response_time_seconds': avg_response_time,
            'temperature': int(temperature),
            'status': status,
            'last_message_hours_ago': last_message_hours_ago,
            'needs_cpr': needs_cpr
        }
    
    def _calculate_dominance(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        단톡방 점유율을 계산합니다 (글자 수 기준).
        
        Args:
            messages: 메시지 리스트
            
        Returns:
            점유율 정보 딕셔너리
        """
        if not messages:
            return {
                'dominance': {},
                'tmt_list': [],
                'spectator_list': []
            }
        
        # 발신자별 글자 수 집계
        sender_char_count = Counter()
        total_chars = 0
        
        for msg in messages:
            sender = msg.get('sender', '').strip()
            content = msg.get('content', '').strip()
            if sender and content:
                char_count = len(content)
                sender_char_count[sender] += char_count
                total_chars += char_count
        
        if total_chars == 0:
            return {
                'dominance': {},
                'tmt_list': [],
                'spectator_list': []
            }
        
        # 점유율 계산
        dominance = {}
        tmt_list = []  # Too Much Talker (50% 이상)
        spectator_list = []  # 방관자 (1% 미만)
        
        for sender, char_count in sender_char_count.items():
            percentage = (char_count / total_chars * 100) if total_chars > 0 else 0
            dominance[sender] = {
                'char_count': char_count,
                'percentage': percentage
            }
            
            if percentage >= 50:
                tmt_list.append((sender, percentage))
            elif percentage < 1:
                spectator_list.append((sender, percentage))
        
        # TMT와 방관자 리스트 정렬
        tmt_list.sort(key=lambda x: x[1], reverse=True)
        spectator_list.sort(key=lambda x: x[1])
        
        return {
            'dominance': dominance,
            'tmt_list': tmt_list,
            'spectator_list': spectator_list
        }
    
    def _find_best_couple(self, messages: List[Dict[str, Any]]) -> Optional[Tuple[str, str, int]]:
        """
        베스트 커플을 찾습니다 (서로 주고받은 메시지 수).
        
        Args:
            messages: 메시지 리스트
            
        Returns:
            (이름1, 이름2, 교환 횟수) 튜플 또는 None
        """
        if not messages or len(messages) < 2:
            return None
        
        # 시간순 정렬
        sorted_messages = sorted(messages, key=lambda x: x.get('timestamp', ''))
        
        # 사람 간 교환 횟수 집계
        exchange_count = Counter()
        
        for i in range(1, len(sorted_messages)):
            prev_sender = sorted_messages[i-1].get('sender', '').strip()
            curr_sender = sorted_messages[i].get('sender', '').strip()
            
            if prev_sender and curr_sender and prev_sender != curr_sender:
                # 양방향 교환으로 카운트 (순서 무관)
                pair = tuple(sorted([prev_sender, curr_sender]))
                exchange_count[pair] += 1
        
        if not exchange_count:
            return None
        
        # 가장 많이 교환한 커플 찾기
        best_couple = exchange_count.most_common(1)[0]
        person1, person2 = best_couple[0]
        count = best_couple[1]
        
        return (person1, person2, count)
    
    def analyze_all(self, target_date: Optional[date] = None) -> str:
        """
        채팅방 전체를 분석합니다 (전처리 + LLM 요약).
        
        Args:
            target_date: 분석할 날짜 (기본값: 오늘)
            
        Returns:
            분석 결과 텍스트
        """
        if target_date is None:
            target_date = date.today()
        
        log_process(f"{target_date} 날짜의 채팅 분석 시작...")
        
        # 메시지 조회
        messages = self.chat_log_service.get_messages_by_date(target_date)
        
        if not messages:
            return f"[통계 데이터]\n- {target_date} 날짜의 메시지가 없습니다."
        
        # 전처리: 기본 통계 계산
        stats = self._calculate_statistics(messages)
        
        # 전처리: 방 온도 계산
        temperature_info = self._calculate_room_temperature(messages)
        
        # 전처리: 점유율 계산
        dominance_info = self._calculate_dominance(messages)
        
        # 전처리: 베스트 커플 찾기
        best_couple = self._find_best_couple(messages)
        
        # 전처리된 데이터를 텍스트로 정리
        stats_text = self._format_preprocessed_stats(
            target_date, stats, temperature_info, dominance_info, best_couple
        )
        
        # LLM으로 재미있는 요약 생성
        try:
            analysis = self._generate_all_analysis(stats_text, messages[:50])  # 최근 50개 메시지만 전달
            log_success("전체 분석 완료")
            return analysis
        except Exception as e:
            log_error(f"전체 분석 생성 실패: {e}")
            # LLM 실패 시 전처리된 데이터만 반환
            return stats_text
    
    def _format_preprocessed_stats(
        self,
        target_date: date,
        stats: Dict[str, Any],
        temperature_info: Dict[str, Any],
        dominance_info: Dict[str, Any],
        best_couple: Optional[Tuple[str, str, int]]
    ) -> str:
        """
        전처리된 통계 데이터를 텍스트로 포맷팅합니다.
        """
        lines = []
        lines.append(f"[{target_date} 단톡방 실태 보고서]")
        lines.append("")
        
        # 현재 온도
        temp = temperature_info['temperature']
        status = temperature_info['status']
        lines.append(f"현재 온도: {temp}°C ({status})")
        lines.append("")
        
        # 오늘의 지배자
        dominance = dominance_info.get('dominance', {})
        if dominance:
            sorted_dominance = sorted(dominance.items(), key=lambda x: x[1]['percentage'], reverse=True)
            top_person = sorted_dominance[0]
            lines.append(f"오늘의 지배자: {top_person[0]} (점유율 {top_person[1]['percentage']:.1f}%)")
            lines.append("")
        
        # 베스트 커플
        if best_couple:
            person1, person2, count = best_couple
            lines.append(f"베스트 커플: {person1} {person2} (교환 {count}회)")
            lines.append("")
        
        # 총 메시지
        lines.append(f"총 메시지: {stats['total_messages']:,}개")
        lines.append("")
        
        # 주요 키워드
        if stats.get('keywords'):
            keyword_list = [word for word, _ in stats['keywords'][:5]]
            lines.append(f"주요 키워드: {', '.join(keyword_list)}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _generate_all_analysis(self, stats_text: str, sample_messages: List[Dict[str, Any]]) -> str:
        """
        LLM을 사용하여 전체 분석을 재미있게 생성합니다.
        
        Args:
            stats_text: 전처리된 통계 데이터 텍스트
            sample_messages: 샘플 메시지 리스트 (최근 50개)
            
        Returns:
            분석 결과 텍스트
        """
        # LLM 제공자 결정
        use_openai = os.getenv("USE_OPENAI", "").lower() in ("true", "1", "yes")
        provider = "ollama"  # 기본값: Ollama
        
        if use_openai:
            provider = get_llm_provider()
            openai_count = get_openai_count()
            
            if provider == "openai":
                log_process(f"OpenAI 사용 (현재 사용 횟수: {openai_count}/10)")
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    log_process("OpenAI API 키가 없습니다. Ollama로 전환합니다.")
                    provider = "ollama"
                else:
                    llm = ChatOpenAI(
                        temperature=0.7,
                        model="gpt-3.5-turbo",
                        api_key=api_key
                    )
        
        # Ollama 사용
        if provider == "ollama":
            log_process("Ollama 사용 (전체 분석)")
            llm = ChatOllama(
                model="llama3",
                temperature=0.7
            )
        
        # 샘플 메시지 포맷팅 (최근 대화 내용)
        sample_text = ""
        if sample_messages:
            recent_messages = sample_messages[-20:]  # 최근 20개만
            sample_lines = []
            for msg in recent_messages:
                sender = msg.get('sender', 'Unknown')
                content = msg.get('content', '').strip()
                if content:
                    sample_lines.append(f"{sender}: {content}")
            sample_text = "\n".join(sample_lines)
        
        # 페르소나 주입된 프롬프트
        prompt = ChatPromptTemplate.from_messages([
            ("system", "너는 단톡방의 분위기를 파악하는 팩트폭격기 분석가야. 통계 데이터를 바탕으로 유머러스하고 통찰력 있는 한 줄 평을 작성해줘. 독설가이자 무당 같은 컨셉으로 재미있게 한 문장으로 작성해줘. 반드시 한국어로만 답변해줘."),
            ("human", "통계 데이터:\n{stats}\n\n최근 대화 샘플:\n{chats}\n\n위 통계 데이터를 바탕으로 재미있고 통찰력 있는 한 줄 평을 작성해줘. 한 문장으로만 작성하고, 독설가/무당 컨셉으로 재미있게 작성해줘. 반드시 한국어로만 답변해줘.")
        ])
        
        # 체인 실행
        chain = prompt | llm
        
        log_process("LLM으로 전체 분석 생성 중...")
        try:
            result = chain.invoke({
                "stats": stats_text,
                "chats": sample_text if sample_text else "대화 내용 없음"
            })
            
            # OpenAI 사용 시 카운트 증가
            if provider == "openai":
                increment_openai_use()
                log_success(f"OpenAI 사용 횟수: {get_openai_count()}/10")
            
            analysis_text = result.content if hasattr(result, 'content') else str(result)
            
            # 전처리된 통계와 한 줄 평 결합
            return f"{stats_text}\n한 줄 평: {analysis_text.strip()}"
            
        except Exception as e:
            log_error(f"LLM 분석 오류: {e}")
            error_message = str(e)
            if "10061" in error_message or "연결" in error_message:
                error_message = "Ollama 서버에 연결할 수 없습니다. Ollama가 실행 중인지 확인하세요."
            # 오류 발생 시 전처리된 데이터만 반환
            return f"{stats_text}\n\n[분석 실패] LLM 분석 중 오류: {error_message}"
    
    def analyze_person(
        self, 
        person_name: str, 
        target_date: Optional[date] = None
    ) -> str:
        """
        특정 사람의 채팅을 분석합니다.
        
        Args:
            person_name: 분석할 사람 이름
            target_date: 분석할 날짜 (기본값: 오늘)
            
        Returns:
            분석 결과 텍스트 (유머러스한 독설가/무당 스타일)
        """
        if target_date is None:
            target_date = date.today()
        
        log_process(f"{target_date} 날짜의 {person_name} 분석 시작...")
        
        # 전체 메시지 조회
        all_messages = self.chat_log_service.get_messages_by_date(target_date)
        
        if not all_messages:
            return f"{person_name}님의 {target_date} 날짜 메시지가 없습니다."
        
        # 실제 sender 이름 목록 수집 (고유한 이름만)
        all_senders = set()
        for msg in all_messages:
            sender = msg.get('sender', '').strip()
            if sender:
                all_senders.add(sender)
        
        # 이름 매칭 (정확히 일치하는 이름 찾기)
        matched_sender = None
        person_name_clean = person_name.strip()
        
        # 1단계: 정확히 일치하는 이름 찾기
        for sender in all_senders:
            if sender == person_name_clean:
                matched_sender = sender
                break
        
        # 2단계: 정확히 일치하지 않으면 부분 일치 찾기 (이름이 sender에 포함되는 경우)
        if not matched_sender:
            for sender in all_senders:
                if person_name_clean in sender or sender in person_name_clean:
                    matched_sender = sender
                    break
        
        # 3단계: 여전히 못 찾았으면 sender의 마지막 한글 이름 부분만 비교 (예: "『알빠메일』이민재" -> "이민재")
        if not matched_sender:
            for sender in all_senders:
                # sender에서 한글 이름 부분 추출 (마지막 한글 연속 부분, 최소 2글자)
                korean_name_match = re.search(r'[가-힣]{2,}$', sender)
                if korean_name_match:
                    sender_name_part = korean_name_match.group(0)
                    # 정확히 일치하거나 person_name이 sender_name_part에 포함되는 경우
                    if sender_name_part == person_name_clean or person_name_clean in sender_name_part:
                        matched_sender = sender
                        break
        
        if not matched_sender:
            # 찾을 수 없을 때 사용 가능한 이름 목록 제공
            sender_list = sorted(list(all_senders))[:10]  # 최대 10개만 표시
            return f"{person_name}님의 {target_date} 날짜 메시지를 찾을 수 없습니다.\n\n사용 가능한 이름 목록: {', '.join(sender_list)}"
        
        # 매칭된 sender 이름으로 메시지 필터링
        person_messages = [msg for msg in all_messages if msg.get('sender', '').strip() == matched_sender]
        
        # 통계 계산 (전처리)
        stats = self._calculate_statistics(person_messages)
        all_stats = self._calculate_statistics(all_messages)
        
        # 해당 사람의 메시지 내용 수집 (최근 100개로 제한)
        recent_messages = person_messages[-100:]
        person_content = '\n'.join([
            msg.get('content', '').strip()
            for msg in recent_messages
            if msg.get('content', '').strip()
        ])
        
        # 통계 요약 텍스트 생성
        total_messages = stats['total_messages']
        total_all = all_stats['total_messages']
        percentage = (total_messages / total_all * 100) if total_all > 0 else 0
        
        # 매칭된 실제 이름 사용
        actual_name = matched_sender
        
        stats_text = f"""통계 데이터:
- 전체 메시지 중 {actual_name}님 메시지: {total_messages}개 ({percentage:.1f}%)
- 주요 키워드: {', '.join([word for word, _ in stats['keywords'][:5]]) if stats['keywords'] else '없음'}
"""
        
        # LLM으로 요약 생성 (3단계: 전처리 → LLM 요약 → 페르소나 주입)
        try:
            analysis = self._generate_person_analysis(stats_text, person_content, actual_name)
            return analysis
        except Exception as e:
            log_error(f"개인 분석 생성 실패: {e}")
            # LLM 실패 시 기본 분석 결과 반환
            return f"{stats_text}\n[분석 실패] LLM 분석 중 오류가 발생했습니다: {str(e)}"
    
    def _generate_person_analysis(
        self, 
        stats_text: str, 
        person_content: str, 
        person_name: str
    ) -> str:
        """
        LLM을 사용하여 개인 분석을 생성합니다.
        
        Args:
            stats_text: 통계 데이터 텍스트
            person_content: 해당 사람의 메시지 내용
            person_name: 분석 대상 이름
            
        Returns:
            분석 결과 텍스트
        """
        # LLM 제공자 결정
        use_openai = os.getenv("USE_OPENAI", "").lower() in ("true", "1", "yes")
        provider = "ollama"  # 기본값: Ollama
        
        if use_openai:
            provider = get_llm_provider()
            openai_count = get_openai_count()
            
            if provider == "openai":
                log_process(f"OpenAI 사용 (현재 사용 횟수: {openai_count}/10)")
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    log_process("OpenAI API 키가 없습니다. Ollama로 전환합니다.")
                    provider = "ollama"
                else:
                    llm = ChatOpenAI(
                        temperature=1.0,  # 창의성 최대화 (욕/독설 허용)
                        model="gpt-3.5-turbo",
                        api_key=api_key
                    )
        
        # Ollama 사용
        if provider == "ollama":
            log_process("Ollama 사용 (개인 분석)")
            llm = ChatOllama(
                model="llama3",
                temperature=1.0  # 창의성 최대화 (욕/독설 허용)
            )
        
        # 페르소나 주입된 프롬프트 (짧고 빡센 독설)
        prompt = ChatPromptTemplate.from_messages([
            ("system", "너는 빡센 독설가야. 단톡방 사람들을 무자비하게 까는게 직업이야. 통계와 대화 내용을 보고 바로 빡세게 독설해줘. 욕 해도 됨. 짧고 임팩트 있게, 최대 3-4문장 정도로만 작성해줘. 말 많은 건 싫어해. 반드시 한국어로만 답변해줘."),
            ("human", "통계 데이터:\n{stats}\n\n최근 대화 내용:\n{chats}\n\n위 데이터를 보고 {person_name}에 대해 빡세게 독설해줘. 짧고 임팩트 있게, 최대 3-4문장만. 욕 해도 됨. 반드시 한국어로만 답변해줘.")
        ])
        
        # 체인 실행
        chain = prompt | llm
        
        log_process("LLM으로 개인 분석 생성 중...")
        try:
            # 메시지 내용이 너무 길면 자르기 (토큰 절약)
            max_content_length = 2000
            if len(person_content) > max_content_length:
                person_content = person_content[-max_content_length:]
            
            result = chain.invoke({
                "stats": stats_text,
                "chats": person_content,
                "person_name": person_name
            })
            
            # OpenAI 사용 시 카운트 증가
            if provider == "openai":
                increment_openai_use()
                log_success(f"OpenAI 사용 횟수: {get_openai_count()}/10")
            
            analysis_text = result.content if hasattr(result, 'content') else str(result)
            log_success("개인 분석 완료")
            
            # 분석 텍스트 정리 (너무 길면 자르기)
            analysis_cleaned = analysis_text.strip()
            # 여러 줄을 하나로 합치고, 길이가 너무 길면 자르기
            if len(analysis_cleaned) > 300:
                # 문장 단위로 자르기
                sentences = analysis_cleaned.split('.')
                analysis_cleaned = '. '.join(sentences[:3])  # 최대 3문장
                if not analysis_cleaned.endswith('.'):
                    analysis_cleaned += '.'
            
            return f"[{person_name}님 분석]\n\n{analysis_cleaned}"
            
        except Exception as e:
            log_error(f"LLM 분석 오류: {e}")
            error_message = str(e)
            if "10061" in error_message or "연결" in error_message:
                error_message = "Ollama 서버에 연결할 수 없습니다. Ollama가 실행 중인지 확인하세요."
            raise Exception(f"분석 생성 실패: {error_message}")

