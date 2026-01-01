"""
봇 Controller

카카오톡 봇의 메인 컨트롤러입니다.
"""

import sys
import time
import hashlib
from datetime import datetime
from typing import Optional

# Windows에서 UTF-8 인코딩 설정
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

from models.message import Message
from services.message_service import MessageService
from services.chat_log_service import ChatLogService
from adapters.gui_adapter import KakaoGUIAdapter
from utils.chat_parser import ChatParser


class BotController:
    """봇 Controller"""
    
    def __init__(
        self,
        message_service: MessageService,
        gui_adapter: KakaoGUIAdapter,
        chat_log_service: Optional[ChatLogService] = None,
        stop_key: str = 'f4',
        pause_key: str = 'f5'
    ):
        """
        Args:
            message_service: 메시지 Service
            gui_adapter: GUI 어댑터
            chat_log_service: 채팅 로그 Service (기본값: None - 자동 생성)
            stop_key: 종료 키
            pause_key: 일시정지/재시작 키
        """
        self.message_service = message_service
        self.gui_adapter = gui_adapter
        self.chat_log_service = chat_log_service or ChatLogService()
        self.stop_key = stop_key
        self.pause_key = pause_key
        self.last_checked_text = ""
        self.last_keyword_positions = {}
        self.is_paused = False
        self.pause_key_was_pressed = False
        self.bot_start_time = None  # 봇 시작 시간
        self.consecutive_failures = 0  # 연속 실패 횟수
        self.last_success_time = None  # 마지막 성공 시간
        self.last_processed_message_hash = None  # 마지막 처리한 메시지 해시
        self.last_sent_response_hash = None  # 마지막으로 응답을 전송한 트리거 메시지 해시
        self.use_incremental_reading = True  # 증분 읽기 사용 여부
    
    def run(self):
        """봇 실행 (무한 루프)"""
        # 봇 시작 시간 기록
        self.bot_start_time = datetime.now()
        
        print("=" * 50)
        print("[카카오톡 봇]")
        print("=" * 50)
        print(f"종료 키: [{self.stop_key.upper()}]")
        print(f"일시정지/재시작 키: [{self.pause_key.upper()}]")
        print(f"\n봇 시작 시간: {self.bot_start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("  - 이전 메시지는 무시됩니다")
        print("\n봇이 실행 중입니다...")
        print("  - 종료하려면 종료 키를 누르세요")
        print("  - 일시정지/재시작하려면 일시정지 키를 누르세요")
        time.sleep(2)
        
        # 초기 키 상태 확인 및 대기 (키가 눌려있으면 떼어질 때까지 대기)
        print("[초기화] 키 상태 확인 중...")
        try:
            max_wait = 5  # 최대 5초 대기
            wait_count = 0
            while wait_count < max_wait:
                initial_stop = self.gui_adapter.is_stop_key_pressed(self.stop_key)
                initial_pause = self.gui_adapter.is_pause_key_pressed(self.pause_key)
                if initial_stop or initial_pause:
                    if wait_count == 0:
                        print(f"[경고] 시작 시 키가 눌려있는 상태입니다. (stop: {initial_stop}, pause: {initial_pause})")
                        print("   키를 떼어주세요...")
                    time.sleep(0.5)
                    wait_count += 0.5
                else:
                    break
            if wait_count >= max_wait:
                print("[경고] 키가 계속 눌려있어 봇을 시작합니다. (키를 떼어주세요)")
        except Exception as e:
            print(f"[오류] 키 상태 확인 오류: {e}")
            print("   계속 진행합니다...")
        
        while True:
            try:
                # 종료 키 확인 (예외 처리 추가)
                try:
                    if self.gui_adapter.is_stop_key_pressed(self.stop_key):
                        print("\n\n[종료] 봇을 종료합니다.")
                        break
                except Exception as e:
                    # 키 확인 실패는 무시하고 계속 진행
                    pass
                
                # 일시정지/재시작 키 확인 (예외 처리 추가)
                try:
                    pause_key_pressed = self.gui_adapter.is_pause_key_pressed(self.pause_key)
                    if pause_key_pressed and not self.pause_key_was_pressed:
                        self.is_paused = not self.is_paused
                        if self.is_paused:
                            print("\n\n[일시정지] 봇이 일시정지되었습니다.")
                            print(f"   [{self.pause_key.upper()}] 키를 다시 누르면 재시작됩니다.")
                        else:
                            print("\n\n[재시작] 봇이 재시작되었습니다.")
                        self.pause_key_was_pressed = True
                    elif not pause_key_pressed:
                        self.pause_key_was_pressed = False
                except Exception as e:
                    # 키 확인 실패는 무시하고 계속 진행
                    pass
            except Exception as e:
                # 키 확인 중 예외 발생 시에도 봇은 계속 실행
                pass
            
            # 일시정지 상태면 메인 로직 건너뛰기
            if self.is_paused:
                time.sleep(0.1)
                continue
            
            try:
                # 채팅 로그 가져오기 (예외 처리 강화)
                try:
                    # 증분 읽기 사용 (최신 메시지만 읽기)
                    current_chat = self.gui_adapter.get_chat_log(
                        incremental=self.use_incremental_reading,
                        max_lines=100  # 최근 100줄만 읽기
                    )
                except Exception as e:
                    self.consecutive_failures += 1
                    if self.consecutive_failures >= 10:
                        print(f"\n[경고] 채팅 로그 읽기 연속 실패 ({self.consecutive_failures}회)")
                        print(f"   마지막 성공: {self.last_success_time.strftime('%H:%M:%S') if self.last_success_time else '없음'}")
                        print(f"   카카오톡 창이 활성화되어 있는지 확인하세요")
                        print(f"   좌표가 올바른지 확인하세요 (python setup_coordinates.py)")
                        self.consecutive_failures = 0  # 경고 후 카운터 리셋
                    else:
                        print(f"[오류] 채팅 로그 가져오기 실패: {type(e).__name__}: {e}")
                    time.sleep(self.gui_adapter.check_interval)
                    continue
                
                if not current_chat:
                    self.consecutive_failures += 1
                    if self.consecutive_failures >= 10:
                        print(f"\n[경고] 채팅 로그 읽기 연속 실패 ({self.consecutive_failures}회)")
                        print(f"   마지막 성공: {self.last_success_time.strftime('%H:%M:%S') if self.last_success_time else '없음'}")
                        print(f"   카카오톡 창이 활성화되어 있는지 확인하세요")
                        print(f"   좌표가 올바른지 확인하세요 (python setup_coordinates.py)")
                        print(f"   클립보드가 다른 프로그램에 의해 사용 중일 수 있습니다")
                        self.consecutive_failures = 0  # 경고 후 카운터 리셋
                    elif self.consecutive_failures % 5 == 0:
                        # 5회마다 간단한 경고
                        print(f"[경고] 채팅 로그 읽기 실패 ({self.consecutive_failures}회 연속)")
                    time.sleep(self.gui_adapter.check_interval)
                    continue
                
                # 키워드 목록 정의
                exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
                summary_keywords = ["!요약", "!summary"]
                word_freq_keywords = ["!단어빈도", "!wordfreq"]
                analysis_keywords = ["!분석"]
                all_keywords = exchange_keywords + summary_keywords + word_freq_keywords + analysis_keywords
                
                # 텍스트가 변경되지 않았지만 키워드가 있는지 확인
                text_changed = current_chat != self.last_checked_text
                should_process = text_changed
                detected_keyword = None
                
                if not text_changed and current_chat:
                    # 텍스트는 같지만 키워드가 있고 아직 처리하지 않았는지 확인
                    for kw in all_keywords:
                        if kw in current_chat:
                            keyword_pos = current_chat.rfind(kw)
                            last_pos = self.last_keyword_positions.get(kw, -1)
                            if keyword_pos > last_pos:
                                should_process = True
                                detected_keyword = kw
                                print(f"[디버그] 새로운 키워드 발견: {kw} (위치: {keyword_pos}), 처리 진행")
                                break
                    
                    if not should_process:
                        # 변경 없고 처리할 키워드도 없으면 건너뛰기
                        time.sleep(self.gui_adapter.check_interval)
                        continue
                elif text_changed:
                    # 텍스트가 변경되었을 때도 키워드 위치 확인
                    for kw in all_keywords:
                        if kw in current_chat:
                            keyword_pos = current_chat.rfind(kw)
                            last_pos = self.last_keyword_positions.get(kw, -1)
                            if keyword_pos > last_pos:
                                detected_keyword = kw
                                break
                
                # 성공 시 카운터 리셋
                if self.consecutive_failures > 0:
                    print(f"[복구] 채팅 로그 읽기 성공 (이전 실패: {self.consecutive_failures}회)")
                    self.consecutive_failures = 0
                self.last_success_time = datetime.now()
                
                # 디버깅: 텍스트 길이 확인
                text_length = len(current_chat) if current_chat else 0
                if text_length > 0 and text_length != len(self.last_checked_text) if self.last_checked_text else True:
                    # 텍스트가 변경되었거나 처음 읽는 경우
                    if not self.last_checked_text:
                        print(f"[디버그] 채팅 로그 읽기 성공 (길이: {text_length})")
                    elif current_chat != self.last_checked_text:
                        print(f"[디버그] 채팅 로그 변경 감지 (이전: {len(self.last_checked_text)}, 현재: {text_length})")
                
                # 텍스트가 변경되었거나 키워드가 있으면 처리
                if should_process:
                    try:
                        # 채팅 로그를 파싱하여 개별 메시지 추출
                        parsed_messages = ChatParser.parse_chat_log(current_chat)
                        
                        # 디버깅: 파싱 결과 확인
                        if parsed_messages:
                            print(f"[디버그] 파싱 성공: {len(parsed_messages)}개 메시지")
                        else:
                            print(f"[디버그] 파싱 실패 또는 메시지 없음, 키워드 검사 진행")
                        
                        # 성능 최적화: 마지막 N개 메시지만 처리 (증분 읽기 효과)
                        # 전체를 읽되, 파싱 후 최신 메시지만 처리하여 성능 개선
                        max_messages_to_process = 100 if self.use_incremental_reading else None
                        
                        # 봇 시작 시간 이후의 메시지만 처리 + 중복 메시지 제거
                        new_messages = []
                        if parsed_messages:
                            # 최신 메시지부터 처리 (역순으로 처리하여 최신 메시지 우선)
                            messages_to_check = list(reversed(parsed_messages))
                            if max_messages_to_process:
                                messages_to_check = messages_to_check[:max_messages_to_process]
                            
                            for msg in messages_to_check:
                                # 메시지 해시 생성 (중복 체크용)
                                msg_content = msg.get("content", "")
                                msg_sender = msg.get("sender", "")
                                msg_timestamp = msg.get("timestamp")
                                msg_hash_str = f"{msg_sender}|{msg_content}|{msg_timestamp}"
                                msg_hash = hashlib.md5(msg_hash_str.encode('utf-8')).hexdigest()
                                
                                # 이미 처리한 메시지는 건너뛰기
                                if self.last_processed_message_hash == msg_hash:
                                    continue  # 중복 메시지
                                # 부분 로그(증분) 모드에서는 날짜/시간 헤더가 잘려 파싱 시간이 과거로 나올 수 있음.
                                # 이 경우 bot_start_time 필터를 적용하면 "새 메시지"도 과거로 인식되어 영원히 스킵됨.
                                # => 증분 모드에서는 시간 필터를 끄고, 해시 기반으로만 중복 방지한다.
                                if self.use_incremental_reading:
                                    new_messages.append(msg)
                                else:
                                    # 전체 로그 모드에서만 봇 시작 시간 이후 필터 적용
                                    if msg_timestamp and self.bot_start_time:
                                        if msg_timestamp >= self.bot_start_time:
                                            new_messages.append(msg)
                                    else:
                                        new_messages.append(msg)
                            
                            # 다시 시간순으로 정렬 (최신이 마지막)
                            new_messages.reverse()
                        else:
                            # 파싱 실패 시: 키워드가 있는 경우만 처리
                            exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
                            summary_keywords = ["!요약", "!summary"]
                            word_freq_keywords = ["!단어빈도", "!wordfreq"]
                            analysis_keywords = ["!분석"]
                            all_keywords = exchange_keywords + summary_keywords + word_freq_keywords + analysis_keywords
                            
                            # 이전 텍스트와 비교하여 새로운 부분만 확인
                            if self.last_checked_text and current_chat.startswith(self.last_checked_text):
                                new_content = current_chat[len(self.last_checked_text):].strip()
                                if new_content and any(kw in new_content for kw in all_keywords):
                                    new_messages = [{
                                        "content": new_content,
                                        "sender": "카카오톡",
                                        "timestamp": datetime.now()
                                    }]
                            elif any(kw in current_chat for kw in all_keywords):
                                # 처음 실행 시 또는 키워드가 있는 경우 전체 텍스트 처리
                                new_messages = [{
                                    "content": current_chat,
                                    "sender": "카카오톡",
                                    "timestamp": datetime.now()
                                }]
                        
                        # 새로운 메시지가 없으면 건너뛰기 (이전 메시지들)
                        if not new_messages:
                            if parsed_messages:
                                if self.use_incremental_reading:
                                    print(f"[디버그] 새 메시지 없음(중복/해시 동일)으로 건너뜀")
                                else:
                                    print(f"[디버그] 봇 시작 시간 이전 메시지이므로 건너뜀")
                            # 키워드가 감지되었지만 메시지가 없으면 키워드 위치만 업데이트
                            if detected_keyword:
                                keyword_pos = current_chat.rfind(detected_keyword)
                                self.last_keyword_positions[detected_keyword] = keyword_pos
                                print(f"[디버그] 키워드 위치 업데이트: {detected_keyword} -> {keyword_pos}")
                            self.last_checked_text = current_chat
                            continue
                        
                        print(f"[디버그] 새로운 메시지 {len(new_messages)}개 처리 시작")
                        
                        # 새로운 메시지가 없으면 건너뛰기
                        if not new_messages:
                            self.last_checked_text = current_chat
                            continue
                        
                        # 가장 최근 메시지 처리
                        latest_message = new_messages[-1]
                        message_content = latest_message.get("content", "")
                        
                        # 마지막 처리한 메시지 해시 업데이트
                        latest_msg_content = latest_message.get("content", "")
                        latest_msg_sender = latest_message.get("sender", "")
                        latest_msg_timestamp = latest_message.get("timestamp")
                        latest_hash_str = f"{latest_msg_sender}|{latest_msg_content}|{latest_msg_timestamp}"
                        self.last_processed_message_hash = hashlib.md5(latest_hash_str.encode('utf-8')).hexdigest()
                        
                        # 메시지 엔티티 생성
                        message = Message(
                            content=message_content,
                            sender=latest_message.get("sender", "카카오톡"),
                            timestamp=latest_message.get("timestamp", datetime.now())
                        )
                        
                        # 채팅 로그 저장 (텍스트가 있고 변경되었을 때만 저장)
                        if current_chat and current_chat.strip():
                            try:
                                # 전체 채팅 로그를 저장
                                full_message = Message(
                                    content=current_chat,
                                    sender="카카오톡",
                                    timestamp=datetime.now()
                                )
                                success = self.chat_log_service.save_message(full_message)
                                if not success:
                                    print(f"[오류] 채팅 로그 저장 실패")
                            except Exception as e:
                                # 로그 저장 실패는 무시 (봇 동작에는 영향 없음)
                                print(f"[오류] 채팅 로그 저장 오류: {type(e).__name__}: {e}")
                        
                        # 메시지 처리 (예외 처리 강화)
                        try:
                            print(f"[디버그] 메시지 처리 중: {message_content[:50]}...")
                            response = self.message_service.process_message(message)
                            if response:
                                print(f"[디버그] 응답 생성됨 (길이: {len(response)})")
                            else:
                                print(f"[디버그] 응답 없음 (키워드 없음)")
                        except Exception as e:
                            print(f"[오류] 메시지 처리 오류: {type(e).__name__}: {e}")
                            import traceback
                            traceback.print_exc()
                            response = None
                        
                        if response:
                            # 증분(부분 로그) 모드에서는 keyword 위치(rfind) 기반 중복 방지가 깨질 수 있음.
                            # => "응답이 생성되면" 트리거 메시지 해시 기준으로 1회만 전송한다.
                            if self.use_incremental_reading:
                                trigger_hash = self.last_processed_message_hash
                                if trigger_hash and self.last_sent_response_hash == trigger_hash:
                                    print("[디버그] 이미 동일 트리거 메시지에 응답 전송함 (해시 동일) - 전송 스킵")
                                else:
                                    print("[디버그] (증분 모드) 응답 전송 시도")
                                    try:
                                        if self.gui_adapter.send_message(response):
                                            print("응답 전송 완료")
                                            self.last_sent_response_hash = trigger_hash
                                            # 봇이 보낸 응답을 다시 처리하지 않도록
                                            self.last_checked_text = current_chat
                                        else:
                                            print("[오류] 메시지 전송 실패")
                                    except Exception as e:
                                        print(f"[오류] 메시지 전송 오류: {type(e).__name__}: {e}")

                                # 증분 모드에서는 아래 keyword 위치 비교 로직은 사용하지 않음
                                self.last_checked_text = current_chat
                                continue

                            # 새로운 키워드가 나타났는지 확인 (중복 응답 방지)
                            exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
                            summary_keywords = ["!요약", "!summary"]
                            word_freq_keywords = ["!단어빈도", "!wordfreq"]
                            analysis_keywords = ["!분석"]
                            all_keywords = exchange_keywords + summary_keywords + word_freq_keywords + analysis_keywords
                            
                            try:
                                keyword = message.extract_keyword(all_keywords)
                                print(f"[디버그] 추출된 키워드: {keyword}")
                            except Exception as e:
                                print(f"[오류] 키워드 추출 오류: {type(e).__name__}: {e}")
                                keyword = None
                            
                            # 키워드가 없어도 응답이 있으면 전송 (detected_keyword 사용)
                            if not keyword and detected_keyword:
                                keyword = detected_keyword
                                print(f"[디버그] detected_keyword 사용: {keyword}")
                            
                            if keyword:
                                try:
                                    current_keyword_position = current_chat.rfind(keyword)
                                    last_position = self.last_keyword_positions.get(keyword, -1)
                                    
                                    if current_keyword_position > last_position:
                                        print(f"\n'{keyword}' 감지! 처리 중...")
                                        
                                        # 처리 시간이 걸릴 수 있는 키워드 알림
                                        if keyword in summary_keywords:
                                            print("대화 요약 생성 중... (시간이 걸릴 수 있습니다)")
                                        elif keyword in word_freq_keywords:
                                            print("단어 빈도 분석 중... (시간이 걸릴 수 있습니다)")
                                        elif keyword in analysis_keywords:
                                            print("채팅 분석 중... (시간이 걸릴 수 있습니다)")
                                        
                                        # 응답 전송 (예외 처리 강화)
                                        try:
                                            if self.gui_adapter.send_message(response):
                                                print(f"응답 전송 완료")
                                                # 키워드 위치 업데이트 (중복 응답 방지)
                                                self.last_keyword_positions[keyword] = current_keyword_position
                                                # last_checked_text도 업데이트하여 봇이 보낸 응답을 다시 처리하지 않도록
                                                self.last_checked_text = current_chat
                                            else:
                                                print("[오류] 메시지 전송 실패")
                                        except Exception as e:
                                            print(f"[오류] 메시지 전송 오류: {type(e).__name__}: {e}")
                                except Exception as e:
                                    print(f"[오류] 키워드 위치 확인 오류: {type(e).__name__}: {e}")
                            else:
                                # 키워드가 없지만 응답이 있으면 전송 (응답이 생성되었다는 것은 키워드가 있었다는 의미)
                                print(f"[디버그] 키워드 없음, 하지만 응답이 있으므로 전송 시도")
                                try:
                                    if self.gui_adapter.send_message(response):
                                        print(f"응답 전송 완료")
                                        self.last_checked_text = current_chat
                                    else:
                                        print("[오류] 메시지 전송 실패")
                                except Exception as e:
                                    print(f"[오류] 메시지 전송 오류: {type(e).__name__}: {e}")
                        
                        self.last_checked_text = current_chat
                    except Exception as e:
                        print(f"[오류] 메시지 처리 중 오류: {type(e).__name__}: {e}")
                        # 오류가 발생해도 봇은 계속 동작
                
            except KeyboardInterrupt:
                # Ctrl+C로 종료하는 경우
                print("\n\n[종료] Ctrl+C로 봇을 종료합니다.")
                break
            except Exception as e:
                import traceback
                print(f"\n[오류] 예상치 못한 오류 발생: {type(e).__name__}: {e}")
                print("[계속] 봇은 계속 실행됩니다...")
                time.sleep(2)  # 오류 발생 시 잠시 대기 후 계속
            
            time.sleep(self.gui_adapter.check_interval)

