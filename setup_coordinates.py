"""
카카오톡 봇 좌표 설정 유틸리티

카카오톡 창을 0,0 위치에 고정한 후,
입력창과 채팅 로그 영역을 클릭하여 좌표를 설정합니다.
"""

import sys
import os
import json
import time
import pyautogui
import keyboard

# Windows에서 UTF-8 인코딩 설정
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# pyautogui 안전 설정
pyautogui.FAILSAFE = True


def get_click_position(prompt: str) -> tuple:
    """
    사용자가 클릭한 위치의 좌표를 반환
    
    Args:
        prompt: 사용자에게 보여줄 메시지
        
    Returns:
        (x, y) 좌표 튜플
    """
    print(f"\n{prompt}")
    print("클릭할 위치에서 마우스를 올리고 스페이스바를 누르세요...")
    print("(ESC를 누르면 취소)")
    
    clicked = False
    position = None
    
    def on_space():
        nonlocal clicked, position
        if not clicked:
            clicked = True
            position = pyautogui.position()
            print(f"좌표 저장: ({position.x}, {position.y})")
    
    def on_esc():
        nonlocal clicked
        clicked = True
    
    keyboard.on_press_key('space', lambda _: on_space())
    keyboard.on_press_key('esc', lambda _: on_esc())
    
    try:
        while not clicked:
            current_pos = pyautogui.position()
            # 커서 위치를 실시간으로 표시 (갱신)
            print(f"\r현재 위치: ({current_pos.x}, {current_pos.y}) - 스페이스바로 저장, ESC로 취소", end='', flush=True)
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        keyboard.unhook_all()
    
    print()  # 줄바꿈
    return position


def main():
    """메인 함수"""
    print("=" * 60)
    print("카카오톡 봇 좌표 설정")
    print("=" * 60)
    print("\n⚠️  준비사항:")
    print("1. 카카오톡 창을 화면 왼쪽 상단(0,0 근처)에 위치시켜주세요")
    print("2. 카카오톡 창 크기를 고정해주세요")
    print("3. 입력창과 채팅 로그 영역을 클릭하여 좌표를 설정합니다")
    print("\n" + "=" * 60)
    
    input("\n준비가 되셨으면 Enter를 누르세요...")
    
    config = {}
    
    # 입력창 좌표 설정
    print("\n" + "=" * 60)
    input_pos = get_click_position("📝 입력창 좌표 설정")
    if input_pos:
        config["input_box_coords"] = [input_pos.x, input_pos.y]
        print(f"✅ 입력창 좌표: ({input_pos.x}, {input_pos.y})")
    else:
        print("❌ 입력창 좌표 설정이 취소되었습니다.")
        return
    
    # 채팅 로그 좌표 설정
    print("\n" + "=" * 60)
    chat_pos = get_click_position("💬 채팅 로그 영역 좌표 설정")
    if chat_pos:
        config["chat_log_coords"] = [chat_pos.x, chat_pos.y]
        print(f"✅ 채팅 로그 좌표: ({chat_pos.x}, {chat_pos.y})")
    else:
        print("❌ 채팅 로그 좌표 설정이 취소되었습니다.")
        return
    
    # 설정 파일 저장
    config_file = "bot_config.json"
    try:
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        print(f"\n✅ 설정이 '{config_file}'에 저장되었습니다!")
        print("\n저장된 좌표:")
        print(f"  입력창: {config['input_box_coords']}")
        print(f"  채팅 로그: {config['chat_log_coords']}")
    except Exception as e:
        print(f"\n❌ 설정 파일 저장 실패: {e}")
        return
    
    print("\n" + "=" * 60)
    print("좌표 설정 완료!")
    print("=" * 60)
    print("\n이제 'python run_bot.py'를 실행하여 봇을 시작하세요.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n프로그램을 종료합니다.")
        keyboard.unhook_all()
        sys.exit(0)
