"""
LLM 사용 횟수 추적 유틸리티

OpenAI 사용 횟수를 추적하고, 10번 초과 시 Ollama로 전환합니다.
"""

import json
import os
from datetime import date
from pathlib import Path
from typing import Dict, Any


class LLMUsageTracker:
    """LLM 사용 횟수 추적 클래스"""
    
    def __init__(self, config_file: str = "llm_usage.json"):
        """
        Args:
            config_file: 사용 횟수 저장 파일 경로
        """
        self.config_file = Path(config_file)
        self.max_openai_uses = 10
    
    def _load_usage(self) -> Dict[str, Any]:
        """사용 횟수 로드"""
        if not self.config_file.exists():
            return {
                "openai_count": 0,
                "last_reset_date": date.today().isoformat(),
                "total_uses": 0
            }
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # 날짜가 바뀌면 카운트 리셋
                last_reset = date.fromisoformat(data.get("last_reset_date", date.today().isoformat()))
                if last_reset < date.today():
                    return {
                        "openai_count": 0,
                        "last_reset_date": date.today().isoformat(),
                        "total_uses": data.get("total_uses", 0)
                    }
                return data
        except (json.JSONDecodeError, IOError):
            return {
                "openai_count": 0,
                "last_reset_date": date.today().isoformat(),
                "total_uses": 0
            }
    
    def _save_usage(self, usage: Dict[str, Any]):
        """사용 횟수 저장"""
        usage["last_reset_date"] = date.today().isoformat()
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(usage, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"LLM 사용 횟수 저장 오류: {e}")
    
    def increment_openai_use(self):
        """OpenAI 사용 횟수 증가"""
        usage = self._load_usage()
        usage["openai_count"] = usage.get("openai_count", 0) + 1
        usage["total_uses"] = usage.get("total_uses", 0) + 1
        self._save_usage(usage)
    
    def should_use_ollama(self) -> bool:
        """
        Ollama를 사용해야 하는지 확인
        
        Returns:
            True면 Ollama 사용, False면 OpenAI 사용
        """
        usage = self._load_usage()
        openai_count = usage.get("openai_count", 0)
        return openai_count >= self.max_openai_uses
    
    def get_openai_count(self) -> int:
        """현재 OpenAI 사용 횟수 반환"""
        usage = self._load_usage()
        return usage.get("openai_count", 0)
    
    def get_total_uses(self) -> int:
        """전체 사용 횟수 반환"""
        usage = self._load_usage()
        return usage.get("total_uses", 0)


# 전역 인스턴스
_usage_tracker = LLMUsageTracker()


def get_llm_provider() -> str:
    """
    사용할 LLM 제공자 반환
    
    Returns:
        "openai" 또는 "ollama"
    """
    if _usage_tracker.should_use_ollama():
        return "ollama"
    return "openai"


def increment_openai_use():
    """OpenAI 사용 횟수 증가"""
    _usage_tracker.increment_openai_use()


def get_openai_count() -> int:
    """현재 OpenAI 사용 횟수 반환"""
    return _usage_tracker.get_openai_count()

