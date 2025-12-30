"""
설정된 좌표 영역을 시각적으로 표시하는 도구
개발 중에만 사용하여 좌표가 올바른지 확인합니다.
"""

import sys
import os
import json
import time
import threading

# Windows에서 UTF-8 인코딩 설정
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

try:
    import tkinter as tk
    from tkinter import messagebox
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    print("[경고] tkinter가 설치되어 있지 않습니다. 시각적 표시 기능을 사용할 수 없습니다.")

CONFIG_FILE = "bot_config.json"


class CoordinateOverlay:
    """좌표 영역을 시각적으로 표시하는 오버레이"""
    
    def __init__(self):
        self.root = None
        self.canvas = None
        self.running = False
        
    def show_overlay(self, input_coords, chat_coords, duration=10):
        """
        좌표 영역을 오버레이로 표시
        
        Args:
            input_coords: (x, y) 입력창 좌표
            chat_coords: (x, y) 채팅 로그 좌표
            duration: 표시 시간 (초), 0이면 무한
        """
        if not TKINTER_AVAILABLE:
            print("tkinter를 사용할 수 없어 시각적 표시를 할 수 없습니다.")
            return
        
        self.running = True
        
        # 루트 창 생성 (투명, 최상위, 클릭 통과)
        self.root = tk.Tk()
        self.root.title("좌표 영역 표시")
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-topmost', True)
        self.root.attributes('-alpha', 0.3)  # 반투명
        
        # Windows에서 클릭 통과 설정
        if sys.platform == 'win32':
            try:
                import win32gui
                import win32con
                hwnd = self.root.winfo_id()
                # WS_EX_LAYERED | WS_EX_TRANSPARENT
                win32gui.SetWindowLong(
                    hwnd,
                    win32con.GWL_EXSTYLE,
                    win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | 
                    win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT
                )
            except:
                pass
        
        # 캔버스 생성
        self.canvas = tk.Canvas(
            self.root,
            highlightthickness=0,
            bg='black'
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 입력창 영역 표시 (빨간색 사각형)
        input_x, input_y = input_coords
        self._draw_region(
            input_x - 50, input_y - 10,
            input_x + 50, input_y + 10,
            "red", "입력창"
        )
        
        # 채팅 로그 영역 표시 (파란색 사각형)
        chat_x, chat_y = chat_coords
        self._draw_region(
            chat_x - 50, chat_y - 10,
            chat_x + 50, chat_y + 10,
            "blue", "채팅 로그"
        )
        
        # 좌표 텍스트 표시
        self.canvas.create_text(
            input_x, input_y - 30,
            text=f"입력창 ({input_x}, {input_y})",
            fill="red",
            font=("Arial", 12, "bold"),
            anchor="center"
        )
        self.canvas.create_text(
            chat_x, chat_y - 30,
            text=f"채팅 로그 ({chat_x}, {chat_y})",
            fill="blue",
            font=("Arial", 12, "bold"),
            anchor="center"
        )
        
        # 종료 안내
        self.canvas.create_text(
            self.root.winfo_screenwidth() // 2,
            50,
            text="ESC 키를 누르면 종료됩니다",
            fill="yellow",
            font=("Arial", 14, "bold"),
            anchor="center"
        )
        
        # ESC 키 바인딩
        self.root.bind('<Escape>', lambda e: self.close())
        self.root.bind('<Key>', lambda e: self.close() if e.keysym == 'Escape' else None)
        
        # 자동 종료 타이머
        if duration > 0:
            self.root.after(duration * 1000, self.close)
        
        # 메인 루프 실행
        try:
            self.root.mainloop()
        except:
            pass
    
    def _draw_region(self, x1, y1, x2, y2, color, label):
        """영역을 사각형으로 그리기"""
        # 사각형
        self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline=color,
            width=3,
            fill=color,
            stipple="gray25"  # 반투명 패턴
        )
        
        # 중앙 점
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2
        self.canvas.create_oval(
            center_x - 5, center_y - 5,
            center_x + 5, center_y + 5,
            outline=color,
            fill=color,
            width=2
        )
    
    def close(self):
        """오버레이 닫기"""
        self.running = False
        if self.root:
            try:
                self.root.quit()
                self.root.destroy()
            except:
                pass


def load_coordinates():
    """설정 파일에서 좌표 로드"""
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ 설정 파일 '{CONFIG_FILE}'을 찾을 수 없습니다.")
        print("   먼저 'python setup_coordinates.py'를 실행하여 좌표를 설정하세요.")
        return None, None
    
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
            input_coords = tuple(config.get("input_box_coords", []))
            chat_coords = tuple(config.get("chat_log_coords", []))
            
            if len(input_coords) != 2 or len(chat_coords) != 2:
                print("[오류] 좌표 형식이 올바르지 않습니다.")
                return None, None
            
            return input_coords, chat_coords
    except Exception as e:
        print(f"[오류] 설정 파일 로드 실패: {e}")
        return None, None


def main():
    """메인 함수"""
    print("=" * 60)
    print("좌표 영역 시각화 도구")
    print("=" * 60)
    print("\n[주의사항]")
    print("1. 카카오톡 창이 보이는 상태에서 실행하세요")
    print("2. 빨간색 사각형: 입력창 영역")
    print("3. 파란색 사각형: 채팅 로그 영역")
    print("4. ESC 키를 누르면 종료됩니다")
    print("\n" + "=" * 60)
    
    # 좌표 로드
    input_coords, chat_coords = load_coordinates()
    if not input_coords or not chat_coords:
        return
    
    print(f"\n로드된 좌표:")
    print(f"  입력창: {input_coords}")
    print(f"  채팅 로그: {chat_coords}")
    
    input("\n좌표 영역을 표시하려면 Enter를 누르세요...")
    
    # 오버레이 표시
    overlay = CoordinateOverlay()
    try:
        overlay.show_overlay(input_coords, chat_coords, duration=0)  # 0 = 무한
    except KeyboardInterrupt:
        overlay.close()
    except Exception as e:
        print(f"오류 발생: {e}")
        overlay.close()


if __name__ == "__main__":
    main()

