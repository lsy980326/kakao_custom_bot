"""
대화 요약 출력 파서

LangChain의 PydanticOutputParser를 사용하여 구조화된 요약 결과를 파싱합니다.
"""

from typing import List
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field


class TimeBasedTopic(BaseModel):
    """시간대별 주제 모델"""
    
    time_range: str = Field(description="시간대 (예: 오전 9시-10시, 오후 2시-3시)")
    topic: str = Field(description="해당 시간대의 주요 주제")
    summary: str = Field(description="해당 시간대의 대화 내용 요약 (2-3문장)")


class ConversationSummary(BaseModel):
    """대화 요약 결과 모델 (시간별 주제 구조)"""
    
    time_based_topics: List[TimeBasedTopic] = Field(description="시간대별 주제와 요약 목록")
    overall_summary: str = Field(description="전체 대화의 종합 요약 (1-2문장)")
    participants: List[str] = Field(description="대화에 참여한 사람들의 이름 목록")
    
    def to_dict(self) -> dict:
        """딕셔너리로 변환"""
        return {
            "time_based_topics": [topic.model_dump() for topic in self.time_based_topics],
            "overall_summary": self.overall_summary,
            "participants": self.participants
        }
    
    def format_for_display(self) -> str:
        """카카오톡 전송용 포맷팅 (이모지 제거, 시간별 주제로 구성)"""
        lines = []
        
        # 전체 요약
        lines.append("대화 요약")
        lines.append("")
        lines.append(f"전체 요약: {self.overall_summary}")
        lines.append("")
        
        # 시간별 주제
        if self.time_based_topics:
            lines.append("시간별 주제:")
            lines.append("")
            for topic in self.time_based_topics:
                lines.append(f"[{topic.time_range}]")
                lines.append(f"주제: {topic.topic}")
                lines.append(f"내용: {topic.summary}")
                lines.append("")
        
        # 참여자
        if self.participants:
            lines.append(f"참여자: {', '.join(self.participants)}")
        
        return "\n".join(lines)


# PydanticOutputParser 인스턴스 생성
conversation_summary_parser = PydanticOutputParser(pydantic_object=ConversationSummary)

