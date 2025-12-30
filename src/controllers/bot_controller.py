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
    
    def run(self):
        """봇 실행 (무한 루프)"""
        print("=" * 50)
        print("[카카오톡 봇]")
        print("=" * 50)
        print(f"종료 키: [{self.stop_key.upper()}]")
        print(f"일시정지/재시작 키: [{self.pause_key.upper()}]")
        print("\n봇이 실행 중입니다...")
        print("  - 종료하려면 종료 키를 누르세요")
        print("  - 일시정지/재시작하려면 일시정지 키를 누르세요")
        time.sleep(2)
        
        while True:
            # 종료 키 확인
            if self.gui_adapter.is_stop_key_pressed(self.stop_key):
                print("\n\n봇을 종료합니다.")
                break
            
            # 일시정지/재시작 키 확인
            pause_key_pressed = self.gui_adapter.is_pause_key_pressed(self.pause_key)
            if pause_key_pressed and not self.pause_key_was_pressed:
                self.is_paused = not self.is_paused
                if self.is_paused:
                    print("\n\n⏸️  봇이 일시정지되었습니다.")
                    print(f"   [{self.pause_key.upper()}] 키를 다시 누르면 재시작됩니다.")
                else:
                    print("\n\n▶️  봇이 재시작되었습니다.")
                self.pause_key_was_pressed = True
            elif not pause_key_pressed:
                self.pause_key_was_pressed = False
            
            # 일시정지 상태면 메인 로직 건너뛰기
            if self.is_paused:
                time.sleep(0.1)
                continue
            
            try:
                # 채팅 로그 가져오기
                current_chat = self.gui_adapter.get_chat_log()
                
                if not current_chat:
                    time.sleep(self.gui_adapter.check_interval)
                    continue
                
                # 이전에 확인한 텍스트와 다르면 키워드 확인
                if current_chat != self.last_checked_text:
                    # 메시지 엔티티 생성
                    message = Message(
                        content=current_chat,
                        sender="카카오톡",
                        timestamp=datetime.now()
                    )
                    
                    # 채팅 로그 저장 (텍스트가 있고 변경되었을 때만 저장)
                    if current_chat and current_chat.strip():
                        try:
                            success = self.chat_log_service.save_message(message)
                            if success:
                                # 성공 시에만 간단히 로그 (너무 많이 출력되지 않도록)
                                pass
                            else:
                                print(f"⚠️ 채팅 로그 저장 실패")
                        except Exception as e:
                            # 로그 저장 실패는 무시 (봇 동작에는 영향 없음)
                            print(f"⚠️ 채팅 로그 저장 오류: {type(e).__name__}: {e}")
                    
                    # 메시지 처리
                    response = self.message_service.process_message(message)
                    
                    if response:
                        # 새로운 키워드가 나타났는지 확인 (중복 응답 방지)
                        exchange_keywords = ["!달러", "!엔화", "!엔", "!유로", "!위안", "!파운드"]
                        summary_keywords = ["!요약", "!summary"]
                        all_keywords = exchange_keywords + summary_keywords
                        
                        keyword = message.extract_keyword(all_keywords)
                        
                        if keyword:
                            current_keyword_position = current_chat.rfind(keyword)
                            
                            if current_keyword_position > self.last_keyword_positions.get(keyword, -1):
                                print(f"\n'{keyword}' 감지! 처리 중...")
                                
                                # 요약 키워드인 경우 처리 시간이 걸릴 수 있음을 알림
                                if keyword in summary_keywords:
                                    print("대화 요약 생성 중... (시간이 걸릴 수 있습니다)")
                                
                                # 응답 전송
                                if self.gui_adapter.send_message(response):
                                    print(f"응답 전송 완료")
                                    self.last_keyword_positions[keyword] = current_keyword_position
                                else:
                                    print("⚠️ 메시지 전송 실패")
                    
                    self.last_checked_text = current_chat
                
            except Exception as e:
                import traceback
                print(f"\n오류 발생: {type(e).__name__}: {e}")
                print(f"오류 위치: {traceback.format_exc()}")
                time.sleep(1)
            
            time.sleep(self.gui_adapter.check_interval)

