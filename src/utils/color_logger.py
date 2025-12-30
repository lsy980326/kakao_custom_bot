"""
컬러 로깅을 위한 유틸리티 모듈
"""
import os
from colorama import init, Fore, Back, Style

# colorama 초기화 (Windows 지원)
init(autoreset=True)

class ColorLogger:
    """터미널에 색상이 있는 로그를 출력하는 클래스"""
    
    @staticmethod
    def success(message):
        """성공 메시지 (초록색)"""
        print(f"{Fore.GREEN}[성공] {message}{Style.RESET_ALL}")
    
    @staticmethod
    def info(message):
        """정보 메시지 (파란색)"""
        print(f"{Fore.CYAN}[정보] {message}{Style.RESET_ALL}")
    
    @staticmethod
    def warning(message):
        """경고 메시지 (노란색)"""
        print(f"{Fore.YELLOW}[경고] {message}{Style.RESET_ALL}")
    
    @staticmethod
    def error(message):
        """에러 메시지 (빨간색)"""
        print(f"{Fore.RED}[오류] {message}{Style.RESET_ALL}")
    
    @staticmethod
    def debug(message):
        """디버그 메시지 (회색)"""
        print(f"{Fore.LIGHTBLACK_EX}[디버그] {message}{Style.RESET_ALL}")
    
    @staticmethod
    def highlight(message):
        """강조 메시지 (마젠타색)"""
        print(f"{Fore.MAGENTA}[강조] {message}{Style.RESET_ALL}")
    
    @staticmethod
    def process(message):
        """처리 중 메시지 (노란색 배경)"""
        print(f"{Back.YELLOW}{Fore.BLACK}[처리중] {message}{Style.RESET_ALL}")

# 편의를 위한 전역 함수들
def log_success(message):
    ColorLogger.success(message)

def log_info(message):
    ColorLogger.info(message)

def log_warning(message):
    ColorLogger.warning(message)

def log_error(message):
    ColorLogger.error(message)

def log_debug(message):
    ColorLogger.debug(message)

def log_highlight(message):
    ColorLogger.highlight(message)

def log_process(message):
    ColorLogger.process(message)

