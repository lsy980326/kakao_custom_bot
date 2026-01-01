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
WIN32API_AVAILABLE = False
UIAUTOMATION_AVAILABLE = False
if sys.platform == 'win32':
    try:
        import win32gui
        import win32con
        import win32api
        WINDOW_HANDLING_AVAILABLE = True
        WIN32API_AVAILABLE = True
    except ImportError:
        pass
    
    try:
        import uiautomation as auto
        UIAUTOMATION_AVAILABLE = True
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
        restore_mouse_position: bool = False,
        use_window_handling: bool = True,
        use_background_click: bool = True,
        config_file: str = "bot_config.json",
        show_coordinates: bool = False
    ):
        """
        Args:
            input_box_x, input_box_y: 입력창 좌표 (기본값)
            chat_log_x, chat_log_y: 채팅 로그 좌표 (기본값)
            check_interval: 채팅 확인 간격 (초)
            restore_mouse_position: 클릭 후 마우스 위치 복원 여부 (기본값: False - 좌표 기반 클릭만 사용)
            use_window_handling: 윈도우 핸들링 사용 여부
            use_background_click: 마우스 커서를 움직이지 않고 클릭 (기본값: True - SendMessage 사용)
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
        self.use_background_click = use_background_click and WINDOW_HANDLING_AVAILABLE
        self.config_file = config_file
        self.show_coordinates = show_coordinates
        self._kakao_hwnd = None  # 카카오톡 창 핸들 캐시
        self._kakao_window_title_filter = None  # 특정 채팅방 제목 필터
        self._kakao_window_title_filter = None  # 특정 채팅방 제목 필터
        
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
            "kakao_window_title": None  # None이면 첫 번째 카카오톡 창 사용
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    merged_config = {**default_config, **config}
                    # 채팅방 제목 필터 설정
                    if merged_config.get("kakao_window_title"):
                        self._kakao_window_title_filter = merged_config["kakao_window_title"]
                    return merged_config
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
    
    def _get_kakao_window_handle(self):
        """
        카카오톡 창 핸들 가져오기 (캐시 사용)
        
        카카오톡 채팅방 창은 클래스명이 "EVA_Window_Dblclk"입니다.
        설정 파일에 "kakao_window_title"이 지정되어 있으면 해당 제목을 포함한 창을 찾습니다.
        """
        if self._kakao_hwnd is not None:
            # 캐시된 핸들이 유효한지 확인
            try:
                if win32gui.IsWindow(self._kakao_hwnd) and win32gui.IsWindowVisible(self._kakao_hwnd):
                    # 필터가 있고 캐시된 창이 필터와 맞지 않으면 재검색
                    if self._kakao_window_title_filter:
                        cached_title = win32gui.GetWindowText(self._kakao_hwnd)
                        if self._kakao_window_title_filter not in cached_title:
                            self._kakao_hwnd = None
                        else:
                            return self._kakao_hwnd
                    else:
                        return self._kakao_hwnd
            except:
                pass
            self._kakao_hwnd = None
        
        if not WINDOW_HANDLING_AVAILABLE:
            return None
        
        try:
            def callback(hwnd, windows):
                try:
                    if win32gui.IsWindowVisible(hwnd):
                        window_title = win32gui.GetWindowText(hwnd)
                        class_name = win32gui.GetClassName(hwnd)
                        
                        # 카카오톡 창 찾기: 클래스명이 EVA_Window_Dblclk인 경우 (카카오톡 채팅방 창의 특징)
                        if class_name == "EVA_Window_Dblclk":
                            windows.append((hwnd, window_title, class_name))
                        # 또는 제목에 "카카오톡"이 포함된 경우 (메인 창 등)
                        elif window_title and ("카카오톡" in window_title or "KakaoTalk" in window_title):
                            windows.append((hwnd, window_title, class_name))
                except:
                    pass
                return True
            
            windows = []
            win32gui.EnumWindows(callback, windows)
            
            if windows:
                # 필터가 있으면 해당 제목을 포함한 창 찾기
                if self._kakao_window_title_filter:
                    for hwnd, title, class_name in windows:
                        if title and self._kakao_window_title_filter in title:
                            self._kakao_hwnd = hwnd
                            return self._kakao_hwnd
                    print(f"[경고] 설정된 채팅방 '{self._kakao_window_title_filter}'을 찾을 수 없습니다.")
                    print(f"   사용 가능한 카카오톡 창:")
                    for hwnd, title, class_name in windows:
                        print(f"     - {title}")
                
                # 필터가 없거나 필터에 맞는 창이 없으면 첫 번째 창 사용
                self._kakao_hwnd = windows[0][0]
                return self._kakao_hwnd
        except Exception as e:
            print(f"[오류] 카카오톡 창 찾기 오류: {e}")
        
        return None
    
    def _activate_kakao_window(self) -> bool:
        """카카오톡 창 활성화 (마우스 이동 없이, 창 크기 변경 없이)"""
        hwnd = self._get_kakao_window_handle()
        if hwnd:
            try:
                # 창이 최소화되어 있으면 복원 (SW_RESTORE는 최소화된 창만 복원)
                if win32gui.IsIconic(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                    time.sleep(0.1)
                
                # 포그라운드로 가져오기 (여러 방법 시도)
                try:
                    # 방법 1: SetForegroundWindow
                    win32gui.SetForegroundWindow(hwnd)
                    time.sleep(0.05)
                except:
                    try:
                        # 방법 2: ShowWindow로 활성화
                        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
                        win32gui.SetForegroundWindow(hwnd)
                        time.sleep(0.05)
                    except:
                        pass
                
                # 창이 실제로 포그라운드에 있는지 확인
                try:
                    foreground_hwnd = win32gui.GetForegroundWindow()
                    if foreground_hwnd == hwnd:
                        return True
                except:
                    pass
                
                return True
            except Exception:
                pass
        
        return False
    
    def _click_at_position(self, x: int, y: int):
        """
        특정 좌표를 클릭
        
        Args:
            x, y: 클릭할 좌표 (화면 좌표)
        """
        # 1. 마우스 커서를 움직이지 않는 방식 (SendMessage 사용)
        if self.use_background_click and WINDOW_HANDLING_AVAILABLE:
            hwnd = self._get_kakao_window_handle()
            if hwnd:
                try:
                    # 창의 클라이언트 영역 크기 확인
                    rect = win32gui.GetClientRect(hwnd)
                    client_width = rect[2] - rect[0]
                    client_height = rect[3] - rect[1]
                    
                    # 화면 좌표를 창의 클라이언트 좌표로 변환
                    # ScreenToClient를 사용하여 정확한 변환
                    client_point = win32gui.ScreenToClient(hwnd, (x, y))
                    client_x, client_y = client_point
                    
                    # 좌표가 유효한지 확인 (클라이언트 영역 내에 있어야 함)
                    if client_x < 0 or client_y < 0 or client_x >= client_width or client_y >= client_height:
                        raise ValueError(
                            f"클라이언트 좌표가 창 영역 밖: ({client_x}, {client_y}), "
                            f"창 크기: {client_width}x{client_height}"
                        )
                    
                    # MAKELONG: 하위 16비트는 x, 상위 16비트는 y
                    client_point_long = win32api.MAKELONG(client_x, client_y)
                    
                    # 마우스 커서를 움직이지 않고 클릭 메시지 전송
                    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, client_point_long)
                    time.sleep(0.01)
                    win32gui.SendMessage(hwnd, win32con.WM_LBUTTONUP, 0, client_point_long)
                    return
                except Exception as e:
                    # 백그라운드 클릭이 실패하면 에러 출력
                    print(f"[경고] 백그라운드 클릭 실패: {e}")
                    print(f"   화면 좌표: ({x}, {y})")
                    if 'client_point' in locals():
                        print(f"   클라이언트 좌표: {client_point}")
                    if 'rect' in locals():
                        print(f"   창 클라이언트 영역: {rect}")
                    print(f"   일반 클릭으로 폴백합니다 (마우스가 움직일 수 있습니다)")
                    # 폴백: 일반 클릭으로 진행
        
        # 2. 마우스 커서를 이동시키는 방식 (기존 방식)
        if WIN32API_AVAILABLE:
            try:
                # Windows API를 사용하여 빠르게 클릭
                win32api.SetCursorPos((x, y))
                time.sleep(0.005)  # 매우 짧은 대기
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                time.sleep(0.005)
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                return
            except Exception:
                pass  # 실패 시 pyautogui로 폴백
        
        # 3. pyautogui 사용 (최종 폴백)
        pyautogui.click(x, y, duration=0)
    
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
        메시지 전송 (좌표 기반 클릭)
        
        Args:
            message: 전송할 메시지
            
        Returns:
            전송 성공 여부
        """
        try:
            # 마우스 위치 저장 (복원 옵션이 활성화된 경우만)
            original_pos = None
            if self.restore_mouse_position:
                original_pos = self._save_mouse_position()
            
            # 카카오톡 창 활성화 시도 (실패해도 계속 진행)
            self._activate_kakao_window()  # 실패해도 무시하고 계속
            
            # 입력창 위치 동적 찾기 (이미지 인식 또는 좌표)
            input_x, input_y = self._get_input_box_position()
            
            # 입력창 클릭 (좌표 기반, 즉시 클릭)
            self._click_at_position(input_x, input_y)
            time.sleep(0.3)
            self._click_at_position(input_x, input_y)  # 한 번 더 클릭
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
            
            # 마우스 위치 복원 (옵션)
            if self.restore_mouse_position and original_pos:
                self._restore_mouse_position(original_pos.x, original_pos.y)
            
            return True
        except Exception as e:
            print(f"메시지 전송 오류: {e}")
            # 에러 발생 시에도 마우스 위치 복원 시도
            if self.restore_mouse_position and original_pos:
                try:
                    self._restore_mouse_position(original_pos.x, original_pos.y)
                except:
                    pass
            return False
    
    def _get_chat_log_ui_automation(self, max_messages: int = 10) -> Optional[str]:
        """
        UI Automation을 사용하여 마지막 N개 말풍선 추출
        
        Args:
            max_messages: 가져올 최대 메시지 수 (기본값: 10)
        
        Returns:
            마지막 N개 말풍선의 텍스트 (줄바꿈으로 구분) 또는 None
        """
        if not UIAUTOMATION_AVAILABLE:
            return None
        
        try:
            # 카카오톡 창 찾기
            hwnd = self._get_kakao_window_handle()
            if not hwnd:
                return None
            
            # UI Automation으로 창 찾기
            window = auto.WindowControl(Handle=hwnd)
            if not window.Exists(0, 0):
                return None
            
            # 채팅 리스트 컨트롤 찾기 (여러 방법 시도)
            chat_list = None
            
            # 방법 1: 좌표 기반으로 요소 찾기 (채팅 로그 좌표 사용)
            chat_x, chat_y = self._get_chat_log_position()
            try:
                # 좌표에서 요소 찾기
                element_at_point = auto.ControlFromPoint(chat_x, chat_y)
                if element_at_point:
                    print(f"[디버그] UI Automation: 좌표 ({chat_x}, {chat_y})에서 요소 발견: {element_at_point.ControlTypeName}")
                    # 이 요소의 부모나 형제 중 리스트 찾기
                    parent = element_at_point.GetParentControl()
                    if parent:
                        # 부모의 자식들 중 리스트 형태 찾기
                        siblings = parent.GetChildren()
                        for sibling in siblings:
                            if sibling.ControlTypeName in ['ListControl', 'DataGridControl', 'TableControl', 'ScrollViewerControl']:
                                sub_children = sibling.GetChildren()
                                if len(sub_children) > 0:
                                    chat_list = sibling
                                    print(f"[디버그] UI Automation: 좌표 기반으로 리스트 컨트롤 발견")
                                    break
            except Exception as e:
                print(f"[디버그] UI Automation: 좌표 기반 탐색 실패: {e}")
            
            # 방법 2: 모든 자식 요소 탐색하여 리스트 형태 찾기 (더 적극적으로)
            if not chat_list:
                def find_list_control(parent, depth=0, max_depth=10, found_controls=None):
                    """재귀적으로 리스트 컨트롤 찾기 (더 깊이 탐색)"""
                    if found_controls is None:
                        found_controls = []
                    
                    if depth > max_depth:
                        return None
                    
                    try:
                        children = parent.GetChildren()
                        for child in children:
                            try:
                                control_type = child.ControlTypeName
                                
                                # 리스트 형태의 컨트롤 찾기
                                if control_type in ['ListControl', 'DataGridControl', 'TableControl', 'ScrollViewerControl', 'CustomControl']:
                                    sub_children = child.GetChildren()
                                    if len(sub_children) > 2:  # 최소 3개 이상의 자식이 있어야 실제 리스트
                                        found_controls.append((child, control_type, len(sub_children), depth))
                                
                                # 재귀적으로 하위 요소 탐색
                                result = find_list_control(child, depth + 1, max_depth, found_controls)
                                if result:
                                    return result
                            except Exception as e:
                                continue
                    except:
                        pass
                    
                    # 최상위 레벨에서 찾은 컨트롤 중 가장 많은 자식을 가진 것 선택
                    if depth == 0 and found_controls:
                        # 자식이 많고 깊이가 얕은 것 우선
                        found_controls.sort(key=lambda x: (x[2], -x[3]), reverse=True)
                        if found_controls:
                            print(f"[디버그] UI Automation: 후보 컨트롤 {len(found_controls)}개 발견")
                            for ctrl, ctrl_type, child_count, dep in found_controls[:3]:
                                print(f"  - {ctrl_type}: 자식 {child_count}개, 깊이 {dep}")
                            return found_controls[0][0]
                    
                    return None
                
                chat_list = find_list_control(window, max_depth=10)
            
            # 방법 3: 모든 컨트롤 타입 출력 (디버깅용)
            if not chat_list:
                def print_all_controls(parent, depth=0, max_depth=3, indent=""):
                    """모든 컨트롤 타입 출력 (디버깅)"""
                    if depth > max_depth:
                        return
                    try:
                        children = parent.GetChildren()
                        for child in children:
                            try:
                                ctrl_type = child.ControlTypeName
                                name = child.Name or ""
                                child_count = len(child.GetChildren())
                                print(f"{indent}[{depth}] {ctrl_type}: {name[:30]} (자식 {child_count}개)")
                                if depth < max_depth:
                                    print_all_controls(child, depth + 1, max_depth, indent + "  ")
                            except:
                                continue
                    except:
                        pass
                
                print(f"[디버그] UI Automation: 창 구조 탐색 시작...")
                print_all_controls(window, max_depth=4)
            
            if not chat_list:
                print(f"[디버그] UI Automation: 채팅 리스트 컨트롤을 찾을 수 없습니다")
                return None
            
            print(f"[디버그] UI Automation: 채팅 리스트 컨트롤 발견 (타입: {chat_list.ControlTypeName})")
            
            # 마지막 N개 자식 요소 찾기
            children = chat_list.GetChildren()
            if not children:
                print(f"[디버그] UI Automation: 채팅 리스트에 자식 요소가 없습니다")
                return None
            
            print(f"[디버그] UI Automation: 채팅 리스트 자식 요소 {len(children)}개 발견")
            
            # 마지막부터 역순으로 텍스트가 있는 요소 찾기
            messages = []
            found_count = 0
            
            def extract_text_from_element(element, depth=0, max_depth=3):
                """요소에서 텍스트 추출 (재귀적)"""
                if depth > max_depth:
                    return None
                
                texts = []
                
                # 방법 1: 직접 Name 속성
                try:
                    name = element.Name
                    if name and name.strip() and len(name) > 3:  # 너무 짧은 텍스트 제외
                        texts.append(name)
                except:
                    pass
                
                # 방법 2: LegacyIAccessiblePattern
                try:
                    pattern = element.GetLegacyIAccessiblePattern()
                    if pattern:
                        accessible_name = pattern.CurrentName
                        if accessible_name and accessible_name.strip() and len(accessible_name) > 3:
                            texts.append(accessible_name)
                except:
                    pass
                
                # 방법 3: TextPattern (텍스트 컨트롤)
                try:
                    text_pattern = element.GetTextPattern()
                    if text_pattern:
                        text_range = text_pattern.DocumentRange
                        text = text_range.GetText(-1)
                        if text and text.strip() and len(text) > 3:
                            texts.append(text)
                except:
                    pass
                
                # 방법 4: 하위 요소에서 재귀적으로 찾기
                try:
                    sub_children = element.GetChildren()
                    for sub_child in sub_children:
                        sub_text = extract_text_from_element(sub_child, depth + 1, max_depth)
                        if sub_text:
                            texts.append(sub_text)
                except:
                    pass
                
                # 가장 긴 텍스트 반환
                if texts:
                    return max(texts, key=len)
                return None
            
            for i in range(len(children) - 1, -1, -1):
                if found_count >= max_messages:
                    break
                
                child = children[i]
                text = extract_text_from_element(child)
                
                if text and text.strip() and len(text) > 3:  # 최소 길이 체크
                    messages.insert(0, text)  # 시간순 정렬을 위해 앞에 삽입
                    found_count += 1
                    print(f"[디버그] UI Automation: 메시지 {found_count} 추출 (길이: {len(text)})")
            
            if not messages:
                print(f"[디버그] UI Automation: 추출된 메시지가 없습니다")
                return None
            
            # 여러 메시지를 줄바꿈으로 연결
            result = '\n'.join(messages)
            print(f"[디버그] UI Automation: 총 {len(messages)}개 메시지 추출 완료 (전체 길이: {len(result)})")
            return result
            
        except Exception as e:
            print(f"[디버그] UI Automation 오류: {e}")
            return None
    
    def get_chat_log(self, incremental: bool = True, max_lines: int = 100, use_ui_automation: bool = True, last_text: Optional[str] = None) -> Optional[str]:
        """
        채팅 로그 가져오기
        
        Args:
            incremental: 증분 읽기 사용 여부 (기본값: True)
                        참고: 카카오톡에서는 부분 선택이 불안정하므로 항상 전체를 읽고,
                        파싱 후 마지막 N개 메시지만 처리하는 방식으로 최적화됩니다.
            max_lines: 증분 읽기 시 처리할 최대 메시지 수 (기본값: 100)
            use_ui_automation: UI Automation 사용 시도 여부 (기본값: True)
                              True: UI Automation으로 마지막 말풍선만 추출 시도
                              False: 기존 방식 사용
            last_text: 이전에 읽은 텍스트 (증분 추출용, 기본값: None)
        
        Returns:
            채팅 로그 텍스트 또는 None
        """
        # UI Automation 방식은 카카오톡 구조상 접근이 어려워 비활성화
        # 대신 마우스 드래그 방식으로 마지막 말풍선만 선택하는 방식 사용
        # if use_ui_automation and UIAUTOMATION_AVAILABLE:
        #     ui_text = self._get_chat_log_ui_automation(max_messages=max_lines)
        #     if ui_text and len(ui_text) > 10:
        #         print(f"[디버그] UI Automation으로 마지막 말풍선 추출 성공 (길이: {len(ui_text)})")
        #         return ui_text
        
        # 기존 방식 (전체 선택)
        original_pos = None
        max_retries = 3  # 최대 재시도 횟수
        
        for attempt in range(max_retries):
            try:
                # 마우스 위치 저장 (복원 옵션이 활성화된 경우만)
                if self.restore_mouse_position:
                    try:
                        original_pos = self._save_mouse_position()
                    except Exception:
                        pass
                
                # 카카오톡 창 활성화 시도 (재시도 로직 포함)
                window_activated = False
                for activate_attempt in range(2):
                    try:
                        if self._activate_kakao_window():
                            window_activated = True
                            time.sleep(0.1)  # 창 활성화 후 안정화 대기
                            break
                    except Exception as e:
                        if activate_attempt == 1:
                            print(f"[경고] 창 활성화 실패 (시도 {activate_attempt + 1}/2): {e}")
                        time.sleep(0.1)
                
                # 채팅 로그 위치 동적 찾기 (이미지 인식 또는 좌표)
                try:
                    chat_x, chat_y = self._get_chat_log_position()
                except Exception as e:
                    if attempt == max_retries - 1:
                        print(f"[오류] 채팅 로그 위치 찾기 실패: {e}")
                    return None
                
                # 채팅 로그 영역 클릭 (좌표 기반, 즉시 클릭)
                try:
                    self._click_at_position(chat_x, chat_y)
                    time.sleep(0.3)  # 클릭 후 텍스트 선택을 위한 대기 시간 증가
                except Exception as e:
                    if attempt == max_retries - 1:
                        print(f"[오류] 채팅 로그 영역 클릭 실패: {e}")
                    continue  # 재시도
                
                # 텍스트 복사 (재시도 로직 포함)
                text = None
                for copy_attempt in range(2):
                    try:
                        # 클립보드 초기화
                        pyperclip.copy("")
                        time.sleep(0.1)
                        
                        # 마지막 말풍선만 선택하는 방식
                        if incremental:
                            # 마우스 드래그로 마지막 말풍선 선택
                            # 중요: 먼저 채팅 로그 영역을 클릭해 포커스를 맞춘 뒤 End를 눌러야 실제로 맨 아래로 이동함
                            chat_x, chat_y = self._get_chat_log_position()
                            
                            # 채팅 로그 영역 클릭하여 포커스 맞추기
                            self._click_at_position(chat_x, chat_y)
                            time.sleep(0.2)

                            # 맨 아래로 스크롤 (2회로 안정화)
                            pyautogui.press('end')
                            time.sleep(0.15)
                            pyautogui.press('end')
                            time.sleep(0.3)  # 스크롤 완료 대기 시간 증가
                            
                            # 마지막 말풍선은 보통 채팅 로그 좌표보다 약간 위에 있음
                            # 카카오톡 말풍선 높이를 고려하여 드래그
                            # max_lines에 따라 드래그 범위 조정 (한 줄당 약 50픽셀 가정)
                            drag_height = min(max_lines * 50, 300)  # 최대 300픽셀
                            
                            # 마지막 말풍선 위치 계산
                            # 채팅 로그 좌표는 입력창 근처이므로, 실제 마지막 메시지는 그보다 위
                            # 드래그 시작: 마지막 메시지 끝 부분
                            start_y = chat_y - 50  # 마지막 메시지 끝 부분
                            # 드래그 끝: 위로 드래그 (약 3-5개 메시지 선택)
                            end_y = chat_y - drag_height - 50  # 추가 여유 공간
                            
                            print(f"[디버그] 마우스 드래그: ({chat_x}, {start_y}) -> ({chat_x}, {end_y}), 높이: {drag_height + 50}px")
                            
                            # 마우스를 시작 위치로 이동 (부드럽게)
                            pyautogui.moveTo(chat_x, start_y, duration=0.15)
                            time.sleep(0.1)
                            
                            # 드래그 시작 (마우스 왼쪽 버튼 누르기)
                            pyautogui.mouseDown(button='left')
                            time.sleep(0.2)  # 드래그 시작 안정화
                            
                            # 위로 드래그 (더 천천히, 부드럽게)
                            pyautogui.moveTo(chat_x, end_y, duration=0.6)
                            time.sleep(0.2)  # 드래그 완료 대기
                            
                            # 드래그 종료 (마우스 왼쪽 버튼 떼기)
                            pyautogui.mouseUp(button='left')
                            time.sleep(0.4)  # 선택 완료 대기 시간 증가 (카카오톡 반응 시간 고려)
                            
                            # 복사
                            self.robust_hotkey('ctrl', 'c')
                            time.sleep(0.3)  # 복사 대기 시간 증가
                            
                            # 클립보드에서 텍스트 가져오기
                            text = pyperclip.paste()
                            
                            # 드래그로 선택한 텍스트가 비어있으면 전체 선택으로 폴백
                            if not text or not text.strip() or len(text) < 10:
                                print(f"[디버그] 드래그 선택 실패 (길이: {len(text) if text else 0}), 전체 선택으로 폴백")
                                # 전체 선택으로 폴백
                                self.robust_hotkey('ctrl', 'a')
                                time.sleep(0.2)
                                self.robust_hotkey('ctrl', 'c')
                                time.sleep(0.3)
                                text = pyperclip.paste()
                        else:
                            # 전체 선택 (기존 방식)
                            self.robust_hotkey('ctrl', 'a')
                            time.sleep(0.2)  # 선택 대기
                            
                            # 복사
                            self.robust_hotkey('ctrl', 'c')
                            time.sleep(0.3)  # 복사 대기 시간 증가
                            
                            # 클립보드에서 텍스트 가져오기
                            text = pyperclip.paste()
                        
                        # 디버깅: 텍스트 읽기 상태 확인
                        if text is None:
                            if copy_attempt == 1:
                                print(f"[디버그] 클립보드가 None입니다 (시도 {copy_attempt + 1}/2)")
                        elif not text.strip():
                            if copy_attempt == 1:
                                print(f"[디버그] 클립보드가 비어있습니다 (길이: {len(text)})")
                        else:
                            # 성공적으로 텍스트를 읽었음
                            print(f"[디버그] 텍스트 복사 성공 (길이: {len(text)})")
                            if copy_attempt == 0:
                                break  # 첫 시도 성공
                        
                        # 텍스트가 실제로 복사되었는지 확인
                        if text and text.strip():
                            break  # 성공
                        elif copy_attempt == 0:
                            # 첫 시도 실패 시 창 다시 활성화 후 재시도
                            if not window_activated:
                                try:
                                    self._activate_kakao_window()
                                    time.sleep(0.2)
                                except:
                                    pass
                            # 키보드 입력이 제대로 전달되도록 창 포커스 확인
                            try:
                                hwnd = self._get_kakao_window_handle()
                                if hwnd:
                                    win32gui.SetForegroundWindow(hwnd)
                                    time.sleep(0.2)
                            except:
                                pass
                            continue
                    except Exception as e:
                        if copy_attempt == 1:
                            print(f"[오류] 텍스트 복사 실패 (시도 {copy_attempt + 1}/2): {e}")
                        time.sleep(0.1)
                        continue
                
                # 텍스트가 없으면 재시도
                if not text or not text.strip():
                    if attempt < max_retries - 1:
                        time.sleep(0.5)  # 재시도 전 대기
                        continue
                    else:
                        print(f"[경고] 채팅 로그를 읽을 수 없습니다 (빈 텍스트, 시도 {max_retries}회)")
                        print(f"   - 클립보드 상태: {type(text).__name__}, 길이: {len(text) if text else 0}")
                        print(f"   - 창 활성화: {window_activated}")
                        print(f"   - 해결 방법:")
                        print(f"     1. 카카오톡 창이 최상위에 있는지 확인")
                        print(f"     2. 다른 프로그램이 클립보드를 사용 중인지 확인")
                        print(f"     3. 좌표가 올바른지 확인 (python setup_coordinates.py)")
                        return None
                
                # 입력창 위치 동적 찾기
                try:
                    input_x, input_y = self._get_input_box_position()
                except Exception as e:
                    # 입력창 위치를 찾지 못해도 텍스트는 반환
                    pass
                
                # 입력창으로 포커스 이동 (좌표 기반, 즉시 클릭)
                try:
                    if 'input_x' in locals() and 'input_y' in locals():
                        self._click_at_position(input_x, input_y)
                        time.sleep(0.1)
                except Exception as e:
                    # 입력창 클릭 실패는 무시
                    pass
                
                # 마우스 위치 복원 (옵션)
                if self.restore_mouse_position and original_pos:
                    try:
                        self._restore_mouse_position(original_pos.x, original_pos.y)
                    except Exception:
                        pass
                
                return text
                
            except Exception as e:
                if attempt == max_retries - 1:
                    print(f"[오류] 채팅 로그 가져오기 오류 (시도 {attempt + 1}/{max_retries}): {type(e).__name__}: {e}")
                else:
                    time.sleep(0.5)  # 재시도 전 대기
                    continue
        
        # 모든 재시도 실패
        # 에러 발생 시에도 마우스 위치 복원 시도
        if self.restore_mouse_position and original_pos:
            try:
                self._restore_mouse_position(original_pos.x, original_pos.y)
            except Exception:
                pass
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
            
            print("[개발 모드] 좌표 영역이 시각적으로 표시됩니다.")
            print("   ESC 키를 눌러 오버레이를 닫을 수 있습니다.")
        except ImportError:
            print("[경고] show_coordinates 모듈을 찾을 수 없습니다. 시각적 표시를 건너뜁니다.")
        except Exception as e:
            print(f"[오류] 좌표 영역 표시 실패: {e}")
    
    def is_stop_key_pressed(self, stop_key: str = 'f4') -> bool:
        """
        종료 키가 눌렸는지 확인
        
        Args:
            stop_key: 종료 키
            
        Returns:
            종료 키가 눌렸는지 여부
        """
        try:
            return keyboard.is_pressed(stop_key)
        except Exception:
            # 키 감지 실패 시 False 반환 (봇이 계속 실행되도록)
            return False
    
    def is_pause_key_pressed(self, pause_key: str = 'f5') -> bool:
        """
        일시정지 키가 눌렸는지 확인
        
        Args:
            pause_key: 일시정지 키
            
        Returns:
            일시정지 키가 눌렸는지 여부
        """
        try:
            return keyboard.is_pressed(pause_key)
        except Exception:
            # 키 감지 실패 시 False 반환 (봇이 계속 실행되도록)
            return False

