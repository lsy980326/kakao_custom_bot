"""
카카오톡 봇 실행 스크립트

실제 카카오톡에서 동작하는 봇을 실행합니다.
"""

import sys
import os

# src 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Windows에서 UTF-8 인코딩 설정
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

from controllers.bot_controller import BotController
from services.message_service import MessageService
from services.exchange_rate_service import ExchangeRateService
from repositories.naver_exchange_rate_repository import NaverExchangeRateRepository
from adapters.gui_adapter import KakaoGUIAdapter


def main():
    """메인 함수"""
    print("=" * 60)
    print("카카오톡 봇 실행")
    print("=" * 60)
    print("\n[주의사항]")
    print("1. 카카오톡이 열려있어야 합니다")
    print("2. 카카오톡 창을 화면 왼쪽 상단(0,0 근처)에 고정해주세요")
    print("3. 좌표가 설정되지 않았다면 'python setup_coordinates.py'를 먼저 실행하세요")
    print("4. F4 키를 누르면 종료됩니다")
    print("5. F5 키를 누르면 일시정지/재시작됩니다")
    print("6. 마우스 커서를 움직이지 않고 클릭합니다 (SendMessage 방식)")
    print("\n" + "=" * 60)
    
    # 개발 모드 확인 (환경 변수 또는 명령줄 인자)
    dev_mode = os.getenv("DEV_MODE", "").lower() in ("1", "true", "yes")
    if len(sys.argv) > 1 and sys.argv[1] in ("--dev", "-d"):
        dev_mode = True
    
    # Repository 초기화
    exchange_rate_repository = NaverExchangeRateRepository()
    
    # Service 초기화
    exchange_rate_service = ExchangeRateService(exchange_rate_repository)
    message_service = MessageService(exchange_rate_service)
    
    # GUI 어댑터 초기화
    gui_adapter = KakaoGUIAdapter(
        use_window_handling=True,      # 윈도우 핸들링 사용
        use_background_click=True,     # 마우스 커서를 움직이지 않고 클릭 (SendMessage 사용)
        show_coordinates=dev_mode      # 개발 모드에서만 좌표 표시
    )
    
    # 설정된 좌표 확인
    input_x, input_y = gui_adapter._get_input_box_position()
    chat_x, chat_y = gui_adapter._get_chat_log_position()
    
    print(f"\n사용할 좌표:")
    print(f"  입력창: ({input_x}, {input_y})")
    print(f"  채팅 로그: ({chat_x}, {chat_y})")
    
    # 클릭 방식 확인
    if gui_adapter.use_background_click:
        print(f"\n[활성화] 백그라운드 클릭 모드 활성화 (마우스 커서 이동 없음)")
        hwnd = gui_adapter._get_kakao_window_handle()
        if hwnd:
            try:
                import win32gui
                window_title = win32gui.GetWindowText(hwnd)
                print(f"   [확인] 카카오톡 창 핸들: {hwnd}")
                print(f"   창 제목: {window_title}")
                if gui_adapter._kakao_window_title_filter:
                    print(f"   필터: '{gui_adapter._kakao_window_title_filter}'")
            except:
                print(f"   [확인] 카카오톡 창 핸들: {hwnd}")
        else:
            print(f"   [경고] 카카오톡 창 핸들을 찾을 수 없습니다.")
            print(f"   [해결 방법]")
            print(f"      1. 카카오톡이 실행 중인지 확인하세요")
            print(f"      2. 카카오톡 창이 최소화되지 않았는지 확인하세요")
            print(f"      3. bot_config.json에 'kakao_window_title'을 설정하여 특정 채팅방을 지정할 수 있습니다")
            print(f"      4. 일반 클릭으로 폴백됩니다 (마우스가 움직일 수 있습니다)")
    else:
        print(f"\n[경고] 일반 클릭 모드 (마우스 커서 이동)")
    
    # 설정 파일 확인
    config_file = "bot_config.json"
    if os.path.exists(config_file):
        print(f"\n[완료] 설정 파일 '{config_file}'에서 좌표를 불러왔습니다.")
    else:
        print(f"\n[경고] 설정 파일 '{config_file}'이 없습니다.")
        print("   'python setup_coordinates.py'를 실행하여 좌표를 설정하세요.")
    
    # Controller 초기화 및 실행
    print("\n" + "=" * 60)
    print("봇 시작 중...")
    print("=" * 60)
    
    controller = BotController(message_service, gui_adapter)
    controller.run()


if __name__ == "__main__":
    main()
