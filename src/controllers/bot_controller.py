"""
봇 Controller

카카오톡 봇의 메인 컨트롤러입니다.
"""

import sys
import time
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
                    current_chat = self.gui_adapter.get_chat_log()
                except Exception as e:
                    print(f"[오류] 채팅 로그 가져오기 실패: {type(e).__name__}: {e}")
                    time.sleep(self.gui_adapter.check_interval)
                    continue
                
                if not current_chat:
                    time.sleep(self.gui_adapter.check_interval)
                    continue
                
                # 이전에 확인한 텍스트와 다르면 키워드 확인
                if current_chat != self.last_checked_text:
                    try:
                        # 채팅 로그를 파싱하여 개별 메시지 추출
                        parsed_messages = ChatParser.parse_chat_log(current_chat)
                        
                        # 봇 시작 시간 이후의 메시지만 처리
                        new_messages = []
                        if parsed_messages:
                            for msg in parsed_messages:
                                msg_timestamp = msg.get("timestamp")
                                if msg_timestamp and self.bot_start_time:
                                    # 메시지 타임스탬프가 봇 시작 시간 이후인지 확인
                                    if msg_timestamp >= self.bot_start_time:
                                        new_messages.append(msg)
                                else:
                                    # 타임스탬프가 없으면 현재 시간으로 간주하고 처리
                                    new_messages.append(msg)
                        else:
                            # 파싱 실패 시: 키워드가 있는 경우만 처리
                            exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
                            summary_keywords = ["!요약", "!summary"]
                            all_keywords = exchange_keywords + summary_keywords
                            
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
                            self.last_checked_text = current_chat
                            continue
                        
                        # 가장 최근 메시지 처리
                        latest_message = new_messages[-1]
                        message_content = latest_message.get("content", "")
                        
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
                            response = self.message_service.process_message(message)
                        except Exception as e:
                            print(f"[오류] 메시지 처리 오류: {type(e).__name__}: {e}")
                            response = None
                        
                        if response:
                            # 새로운 키워드가 나타났는지 확인 (중복 응답 방지)
                            exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
                            summary_keywords = ["!요약", "!summary"]
                            all_keywords = exchange_keywords + summary_keywords
                            
                            try:
                                keyword = message.extract_keyword(all_keywords)
                            except Exception as e:
                                print(f"[오류] 키워드 추출 오류: {type(e).__name__}: {e}")
                                keyword = None
                            
                            if keyword:
                                try:
                                    current_keyword_position = current_chat.rfind(keyword)
                                    last_position = self.last_keyword_positions.get(keyword, -1)
                                    
                                    if current_keyword_position > last_position:
                                        print(f"\n'{keyword}' 감지! 처리 중...")
                                        
                                        # 요약 키워드인 경우 처리 시간이 걸릴 수 있음을 알림
                                        if keyword in summary_keywords:
                                            print("대화 요약 생성 중... (시간이 걸릴 수 있습니다)")
                                        
                                        # 응답 전송 (예외 처리 강화)
                                        try:
                                            if self.gui_adapter.send_message(response):
                                                print(f"응답 전송 완료")
                                                self.last_keyword_positions[keyword] = current_keyword_position
                                            else:
                                                print("[오류] 메시지 전송 실패")
                                        except Exception as e:
                                            print(f"[오류] 메시지 전송 오류: {type(e).__name__}: {e}")
                                except Exception as e:
                                    print(f"[오류] 키워드 위치 확인 오류: {type(e).__name__}: {e}")
                        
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

