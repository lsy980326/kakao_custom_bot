"""
카카오톡 GUI 어댑터

카카오톡 GUI와 상호작용하는 어댑터입니다.
좌표 기반으로 동작하며 윈도우 핸들링을 지원합니다.
"""

import pyautogui
import pyperclip
import time
import keyboard
import sys
import os
import json
from typing import Optional, Tuple

# 윈도우 핸들링 (Windows 전용)
WINDOW_HANDLING_AVAILABLE = False
if sys.platform == 'win32':
    try:
        import win32gui
        import win32con
        WINDOW_HANDLING_AVAILABLE = True
    except ImportError:
        pass


class KakaoGUIAdapter:
    """카카오톡 GUI 어댑터"""
    
    def __init__(
        self,
        input_box_x: int = 364,
        input_box_y: int = 940,
        chat_log_x: int = 445,
        chat_log_y: int = 862,
        check_interval: float = 0.5,
        restore_mouse_position: bool = True,
        use_window_handling: bool = True,
        config_file: str = "bot_config.json",
        show_coordinates: bool = False
    ):
        """
        Args:
            input_box_x, input_box_y: 입력창 좌표 (기본값)
            chat_log_x, chat_log_y: 채팅 로그 좌표 (기본값)
            check_interval: 채팅 확인 간격 (초)
            restore_mouse_position: 클릭 후 마우스 위치 복원 여부
            use_window_handling: 윈도우 핸들링 사용 여부
            config_file: 설정 파일 경로
            show_coordinates: 개발 모드 - 좌표 영역 시각적 표시 여부
        """
        self.input_box_x = input_box_x
        self.input_box_y = input_box_y
        self.chat_log_x = chat_log_x
        self.chat_log_y = chat_log_y
        self.check_interval = check_interval
        self.restore_mouse_position = restore_mouse_position
        self.use_window_handling = use_window_handling and WINDOW_HANDLING_AVAILABLE
        self.config_file = config_file
        self.show_coordinates = show_coordinates
        
        # 설정 파일에서 좌표 및 이미지 경로 로드
        self.config = self._load_config()
        
        # 개발 모드: 좌표 영역 시각적 표시
        if self.show_coordinates:
            self._show_coordinate_overlay()
        
        pyautogui.FAILSAFE = True
    
    def _load_config(self) -> dict:
        """설정 파일 로드"""
        default_config = {
            "input_box_coords": [self.input_box_x, self.input_box_y],
            "chat_log_coords": [self.chat_log_x, self.chat_log_y],
            "kakao_window_title": "카카오톡"
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return {**default_config, **config}
            except Exception as e:
                print(f"설정 파일 로드 실패: {e}")
                return default_config
        
        return default_config
    
    def _get_kakao_window_region(self) -> Optional[Tuple[int, int, int, int]]:
        """카카오톡 창 영역 가져오기 (left, top, width, height)"""
        if not self.use_window_handling:
            return None
        
        try:
            def callback(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd):
                    window_title = win32gui.GetWindowText(hwnd)
                    if "카카오톡" in window_title:
                        rect = win32gui.GetWindowRect(hwnd)
                        windows.append(rect)
                return True
            
            windows = []
            win32gui.EnumWindows(callback, windows)
            
            if windows:
                left, top, right, bottom = windows[0]
                width = right - left
                height = bottom - top
                return (left, top, width, height)
        except Exception:
            pass
        
        return None
    
    def _get_input_box_position(self) -> Tuple[int, int]:
        """입력창 위치 찾기 (우선순위: 설정 파일 좌표 > 기본값)"""
        # 1. 설정 파일의 좌표 우선 사용 (사용자가 직접 설정한 좌표)
        coords = self.config.get("input_box_coords")
        if coords and len(coords) == 2:
            return (coords[0], coords[1])
        
        # 2. 기본값 사용 (폴백)
        return (self.input_box_x, self.input_box_y)
    
    def _get_chat_log_position(self) -> Tuple[int, int]:
        """채팅 로그 위치 찾기 (우선순위: 설정 파일 좌표 > 기본값)"""
        # 1. 설정 파일의 좌표 우선 사용 (사용자가 직접 설정한 좌표)
        coords = self.config.get("chat_log_coords")
        if coords and len(coords) == 2:
            return (coords[0], coords[1])
        
        # 2. 기본값 사용 (폴백)
        return (self.chat_log_x, self.chat_log_y)
    
    def _save_mouse_position(self) -> Tuple[int, int]:
        """현재 마우스 위치 저장"""
        return pyautogui.position()
    
    def _restore_mouse_position(self, x: int, y: int):
        """마우스 위치 복원"""
        if self.restore_mouse_position:
            pyautogui.moveTo(x, y, duration=0.1)
    
    def _activate_kakao_window(self) -> bool:
        """카카오톡 창 활성화 (마우스 이동 없이)"""
        if not WINDOW_HANDLING_AVAILABLE:
            return False
        
        try:
            def callback(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd):
                    window_title = win32gui.GetWindowText(hwnd)
                    if "카카오톡" in window_title:
                        windows.append(hwnd)
                return True
            
            windows = []
            win32gui.EnumWindows(callback, windows)
            
            if windows:
                hwnd = windows[0]
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                win32gui.SetForegroundWindow(hwnd)
                time.sleep(0.1)
                return True
        except Exception:
            pass
        
        return False
    
    def robust_hotkey(self, modifier: str, key: str):
        """안정적인 핫키 입력"""
        pyautogui.keyDown(modifier)
        time.sleep(0.2)
        pyautogui.press(key)
        time.sleep(0.2)
        pyautogui.keyUp(modifier)
        time.sleep(0.2)
    
    def send_message(self, message: str) -> bool:
        """
        메시지 전송 (동적 좌표 찾기 + 마우스 위치 복원)
        
        Args:
            message: 전송할 메시지
            
        Returns:
            전송 성공 여부
        """
        try:
            # 마우스 위치 저장
            original_pos = self._save_mouse_position()
            
            # 카카오톡 창 활성화 시도 (실패해도 계속 진행)
            self._activate_kakao_window()  # 실패해도 무시하고 계속
            
            # 입력창 위치 동적 찾기 (이미지 인식 또는 좌표)
            input_x, input_y = self._get_input_box_position()
            
            # 입력창 클릭 (더블 클릭으로 포커스 확실히)
            pyautogui.click(input_x, input_y)
            time.sleep(0.3)
            pyautogui.click(input_x, input_y)  # 한 번 더 클릭
            time.sleep(0.2)
            
            # 기존 텍스트 모두 선택 후 삭제
            pyautogui.hotkey('ctrl', 'a')
            time.sleep(0.1)
            pyautogui.press('delete')
            time.sleep(0.1)
            
            # 메시지 전송
            pyperclip.copy(message)
            time.sleep(0.1)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(0.2)
            
            # Enter 키로 전송 (카카오톡은 Enter 한 번이면 전송됨)
            pyautogui.press('enter')
            time.sleep(0.3)  # 전송 완료 대기
            
            # 마우스 위치 복원
            self._restore_mouse_position(original_pos.x, original_pos.y)
            
            return True
        except Exception as e:
            print(f"메시지 전송 오류: {e}")
            try:
                self._restore_mouse_position(original_pos.x, original_pos.y)
            except:
                pass
            return False
    
    def get_chat_log(self) -> Optional[str]:
        """
        채팅 로그 가져오기 (동적 좌표 찾기 + 마우스 위치 복원)
        
        Returns:
            채팅 로그 텍스트 또는 None
        """
        try:
            # 마우스 위치 저장
            original_pos = self._save_mouse_position()
            
            # 카카오톡 창 활성화 시도 (실패해도 계속 진행)
            self._activate_kakao_window()  # 실패해도 무시하고 계속
            
            # 채팅 로그 위치 동적 찾기 (이미지 인식 또는 좌표)
            chat_x, chat_y = self._get_chat_log_position()
            
            # 채팅 로그 영역 클릭
            pyautogui.click(chat_x, chat_y)
            time.sleep(0.2)
            
            # 텍스트 복사
            pyperclip.copy("")
            self.robust_hotkey('ctrl', 'a')
            self.robust_hotkey('ctrl', 'c')
            text = pyperclip.paste()
            
            # 입력창 위치 동적 찾기
            input_x, input_y = self._get_input_box_position()
            
            # 입력창으로 포커스 이동 (마우스 위치 복원 전)
            pyautogui.click(input_x, input_y)
            time.sleep(0.1)
            
            # 마우스 위치 복원
            self._restore_mouse_position(original_pos.x, original_pos.y)
            
            return text
        except Exception as e:
            print(f"채팅 로그 가져오기 오류: {e}")
            return None
    
    def _show_coordinate_overlay(self):
        """개발 모드: 좌표 영역을 시각적으로 표시"""
        try:
            import threading
            import sys
            import os
            
            # show_coordinates.py를 프로젝트 루트에서 import
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            if project_root not in sys.path:
                sys.path.insert(0, project_root)
            
            from show_coordinates import CoordinateOverlay
            
            input_coords = tuple(self.config.get("input_box_coords", [self.input_box_x, self.input_box_y]))
            chat_coords = tuple(self.config.get("chat_log_coords", [self.chat_log_x, self.chat_log_y]))
            
            overlay = CoordinateOverlay()
            
            # 별도 스레드에서 오버레이 표시 (메인 스레드 블로킹 방지)
            def show_in_thread():
                try:
                    overlay.show_overlay(input_coords, chat_coords, duration=0)
                except:
                    pass
            
            thread = threading.Thread(target=show_in_thread, daemon=True)
            thread.start()
            
            print("🔍 개발 모드: 좌표 영역이 시각적으로 표시됩니다.")
            print("   ESC 키를 눌러 오버레이를 닫을 수 있습니다.")
        except ImportError:
            print("⚠️ show_coordinates 모듈을 찾을 수 없습니다. 시각적 표시를 건너뜁니다.")
        except Exception as e:
            print(f"⚠️ 좌표 영역 표시 실패: {e}")
    
    def is_stop_key_pressed(self, stop_key: str = 'f4') -> bool:
        """
        종료 키가 눌렸는지 확인
        
        Args:
            stop_key: 종료 키
            
        Returns:
            종료 키가 눌렸는지 여부
        """
        return keyboard.is_pressed(stop_key)
    
    def is_pause_key_pressed(self, pause_key: str = 'f5') -> bool:
        """
        일시정지 키가 눌렸는지 확인
        
        Args:
            pause_key: 일시정지 키
            
        Returns:
            일시정지 키가 눌렸는지 여부
        """
        return keyboard.is_pressed(pause_key)

