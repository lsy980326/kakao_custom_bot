"""
카카오톡 창 찾기 디버깅 스크립트

모든 창 목록을 출력하여 카카오톡 창을 찾습니다.
"""

import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    
    try:
        import win32gui
        
        def callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                try:
                    window_title = win32gui.GetWindowText(hwnd)
                    class_name = win32gui.GetClassName(hwnd)
                    if window_title:  # 제목이 있는 창만
                        windows.append((hwnd, window_title, class_name))
                except:
                    pass
            return True
        
        windows = []
        win32gui.EnumWindows(callback, windows)
        
        print("=" * 80)
        print("모든 창 목록 (제목이 있는 창만)")
        print("=" * 80)
        print(f"\n총 {len(windows)}개의 창을 찾았습니다.\n")
        
        # 카카오톡 관련 창 찾기
        kakao_windows = []
        for hwnd, title, class_name in windows:
            if "카카오톡" in title or "KakaoTalk" in title or "Kakao" in class_name:
                kakao_windows.append((hwnd, title, class_name))
        
        if kakao_windows:
            print("=" * 80)
            print("카카오톡 관련 창:")
            print("=" * 80)
            for hwnd, title, class_name in kakao_windows:
                print(f"  핸들: {hwnd}")
                print(f"  제목: {title}")
                print(f"  클래스: {class_name}")
                print()
        else:
            print("=" * 80)
            print("[경고] 카카오톡 관련 창을 찾을 수 없습니다.")
            print("=" * 80)
            print("\n다음 창들을 확인해보세요:")
            print()
            for i, (hwnd, title, class_name) in enumerate(windows[:20], 1):  # 처음 20개만
                print(f"{i}. {title[:50]}... (클래스: {class_name})")
        
    except ImportError:
        print("[오류] win32gui를 import할 수 없습니다. pywin32가 설치되어 있는지 확인하세요.")
    except Exception as e:
        print(f"[오류] 오류 발생: {e}")
else:
    print("[오류] 이 스크립트는 Windows에서만 작동합니다.")

