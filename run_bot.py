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
    print("\n⚠️  주의사항:")
    print("1. 카카오톡이 열려있어야 합니다")
    print("2. 카카오톡 창을 화면 왼쪽 상단(0,0 근처)에 고정해주세요")
    print("3. 좌표가 설정되지 않았다면 'python setup_coordinates.py'를 먼저 실행하세요")
    print("4. F4 키를 누르면 종료됩니다")
    print("5. F5 키를 누르면 일시정지/재시작됩니다")
    print("6. 마우스 커서가 움직일 수 있습니다 (작업 후 원래 위치로 복귀)")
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
        show_coordinates=dev_mode      # 개발 모드에서만 좌표 표시
    )
    
    # 설정된 좌표 확인
    input_x, input_y = gui_adapter._get_input_box_position()
    chat_x, chat_y = gui_adapter._get_chat_log_position()
    
    print(f"\n사용할 좌표:")
    print(f"  입력창: ({input_x}, {input_y})")
    print(f"  채팅 로그: ({chat_x}, {chat_y})")
    
    # 설정 파일 확인
    config_file = "bot_config.json"
    if os.path.exists(config_file):
        print(f"\n✅ 설정 파일 '{config_file}'에서 좌표를 불러왔습니다.")
    else:
        print(f"\n⚠️  설정 파일 '{config_file}'이 없습니다.")
        print("   'python setup_coordinates.py'를 실행하여 좌표를 설정하세요.")
    
    # Controller 초기화 및 실행
    print("\n" + "=" * 60)
    print("봇 시작 중...")
    print("=" * 60)
    
    controller = BotController(message_service, gui_adapter)
    controller.run()


if __name__ == "__main__":
    main()
