"""
대화 요약 모듈

LangChain을 사용하여 채팅 로그를 요약합니다.
IceBreaker 패턴을 따릅니다.
"""

import os
from dotenv import load_dotenv
from datetime import date
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from services.chat_log_service import ChatLogService
from tools.chat_log_tools import ChatLogTools, init_chat_log_tools
from output_parsers import conversation_summary_parser, ConversationSummary
from utils.color_logger import log_info, log_success, log_warning, log_process, log_error
from utils.llm_usage_tracker import get_llm_provider, increment_openai_use, get_openai_count

# .env 파일 로드
load_dotenv()


def summarize_conversation(chat_log_service: ChatLogService = None) -> ConversationSummary:
    """
    오늘 날짜의 대화를 요약합니다.
    
    Args:
        chat_log_service: ChatLogService 인스턴스 (기본값: 새로 생성)
        
    Returns:
        ConversationSummary 객체
    """
    # ChatLogService 초기화
    if chat_log_service is None:
        chat_log_service = ChatLogService()
    
    # ChatLogTools 초기화
    chat_log_tools = ChatLogTools(chat_log_service)
    init_chat_log_tools(chat_log_service)
    
    # 오늘 날짜의 메시지 조회
    today = date.today()
    log_process(f"오늘({today}) 날짜의 대화 로그 조회 중...")
    messages = chat_log_service.get_messages_by_date(today)
    
    if not messages:
        log_warning("오늘 대화 내용이 없습니다.")
        # 빈 요약 반환
        return ConversationSummary(
            summary="오늘 대화 내용이 없습니다.",
            key_topics=[],
            participants=[],
            sentiment="없음"
        )
    
    # 메시지를 요약용 텍스트로 포맷팅
    formatted_messages = chat_log_service.format_messages_for_summary(messages)
    log_success(f"총 {len(messages)}개의 메시지를 조회했습니다.")
    
    # LLM 제공자 결정 (기본값: Ollama로 변경)
    # OpenAI를 사용하려면 환경 변수 USE_OPENAI=true로 설정
    use_openai = os.getenv("USE_OPENAI", "").lower() in ("true", "1", "yes")
    provider = "ollama"  # 기본값: Ollama
    
    if use_openai:
        provider = get_llm_provider()
        openai_count = get_openai_count()
        
        if provider == "openai":
            log_process(f"OpenAI 사용 (현재 사용 횟수: {openai_count}/10)")
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                log_warning("OpenAI API 키가 설정되지 않았습니다. Ollama로 전환합니다.")
                provider = "ollama"
            else:
                # 비용 최소화: gpt-3.5-turbo 사용 (gpt-4o-mini보다 저렴)
                llm = ChatOpenAI(
                    temperature=0,
                    model="gpt-3.5-turbo",  # 최저 비용 모델
                    api_key=api_key
                )
    
    # Ollama 사용 (기본값 또는 OpenAI 사용 불가 시)
    if provider == "ollama":
        if use_openai:
            log_process("Ollama 사용 (OpenAI 사용 횟수 초과 또는 API 키 없음)")
        else:
            log_process("Ollama 사용 (기본 모델)")
        llm = ChatOllama(
            model="llama3",  # Ollama에서 사용할 모델
            temperature=0
        )
    
    # 프롬프트 템플릿 정의 (한국어, 시간별 주제 구조)
    summary_template = """
다음은 오늘 날짜의 카카오톡 대화 내용입니다. 이 대화를 시간대별로 분석하여 요약해주세요.

대화 내용:
{messages}

다음 형식으로 한국어로 답변해주세요:
1. time_based_topics: 시간대별로 주제와 요약을 나눠서 작성
   - 각 시간대(예: 오전 9시-10시, 오후 2시-3시)별로 주요 주제와 해당 시간대의 대화 내용 요약 (2-3문장)
   - 시간대는 대화 내용을 보고 자연스럽게 구분 (예: 오전, 오후, 저녁 등)
   - 최소 2개 이상의 시간대별 주제를 작성
2. overall_summary: 전체 대화의 종합 요약 (1-2문장)
3. participants: 대화에 참여한 사람들의 이름 목록 (중복 제거)

중요:
- 시간대별로 명확하게 구분하여 작성
- 각 시간대의 주제와 요약을 명확하게 작성
- 반드시 한국어로만 답변해주세요
- 간결하고 명확하게 작성

{format_instructions}
"""
    
    # 프롬프트 템플릿 생성
    summary_prompt_template = PromptTemplate(
        input_variables=["messages"],
        template=summary_template,
        partial_variables={"format_instructions": conversation_summary_parser.get_format_instructions()}
    )
    
    # LangChain 체인 구성
    chain = summary_prompt_template | llm | conversation_summary_parser
    
    # 체인 실행
    log_process("AI 모델로 대화 요약 생성 중...")
    try:
        result: ConversationSummary = chain.invoke(input={"messages": formatted_messages})
        
        # OpenAI 사용 시 카운트 증가
        if provider == "openai":
            increment_openai_use()
            log_success(f"OpenAI 사용 횟수: {get_openai_count()}/10")
        
        log_success("대화 요약 완료!")
        log_info("요약 결과:")
        print(result.format_for_display())
        
        return result
    except Exception as e:
        log_error(f"대화 요약 중 오류 발생: {e}")
        # 오류 발생 시 기본 요약 반환 (필수 필드 포함)
        from output_parsers import TimeBasedTopic
        error_message = str(e)
        if "10061" in error_message or "연결" in error_message:
            error_message = "Ollama 서버에 연결할 수 없습니다. Ollama가 실행 중인지 확인하세요."
        return ConversationSummary(
            time_based_topics=[],
            overall_summary=f"요약 생성 중 오류가 발생했습니다: {error_message}",
            participants=[]
        )


if __name__ == "__main__":
    # 테스트 실행
    log_success("대화 요약 모듈 테스트 시작")
    result = summarize_conversation()
    print("\n=== 최종 결과 ===")
    print(result.format_for_display())

