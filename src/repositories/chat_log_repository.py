"""
채팅 로그 Repository

파일 기반으로 채팅 로그를 저장하고 조회합니다.
"""

import json
import os
import hashlib
from datetime import datetime, date
from typing import List, Optional, Dict, Any, Set
from pathlib import Path


class ChatLogRepository:
    """채팅 로그 Repository (파일 기반)"""
    
    def __init__(self, base_dir: str = "chat_logs", max_file_size_mb: float = 5.0):
        """
        Args:
            base_dir: 채팅 로그 저장 디렉토리 (기본값: "chat_logs")
            max_file_size_mb: 파일 최대 크기 (MB, 기본값: 5.0MB)
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        self.max_file_size_bytes = int(max_file_size_mb * 1024 * 1024)
        self.index_file = self.base_dir / "index.json"
        self._index_cache: Optional[Dict[str, Any]] = None
        self._last_content_hash: Optional[str] = None
    
    def _get_date_dir(self, target_date: date) -> Path:
        """날짜별 디렉토리 경로 반환 (YYYY-MM 형식)"""
        year_month = target_date.strftime("%Y-%m")
        return self.base_dir / year_month
    
    def _get_date_file(self, target_date: date, file_index: int = 0) -> Path:
        """날짜별 파일 경로 반환 (YYYY-MM-DD.json 또는 YYYY-MM-DD_001.json 형식)"""
        date_dir = self._get_date_dir(target_date)
        date_dir.mkdir(exist_ok=True)
        if file_index == 0:
            filename = target_date.strftime("%Y-%m-%d.json")
        else:
            filename = target_date.strftime(f"%Y-%m-%d_{file_index:03d}.json")
        return date_dir / filename
    
    def _get_content_hash(self, content: str) -> str:
        """메시지 내용의 해시값 반환"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def _load_index(self) -> Dict[str, Any]:
        """인덱스 파일 로드"""
        if self._index_cache is not None:
            return self._index_cache
        
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    self._index_cache = json.load(f)
                    return self._index_cache
            except (json.JSONDecodeError, IOError):
                pass
        
        self._index_cache = {
            "content_hashes": {},  # content_hash -> last_saved_timestamp
            "message_count": 0,
            "last_updated": None
        }
        return self._index_cache
    
    def _save_index(self, index: Dict[str, Any]):
        """인덱스 파일 저장"""
        index["last_updated"] = datetime.now().isoformat()
        temp_file = self.index_file.with_suffix('.tmp')
        try:
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(index, f, ensure_ascii=False, indent=2)
            temp_file.replace(self.index_file)
            self._index_cache = index
        except Exception as e:
            print(f"인덱스 저장 오류: {e}")
    
    def _is_duplicate(self, content_hash: str, timestamp: datetime) -> bool:
        """중복 메시지인지 확인 (최근 1분 이내 같은 내용이면 중복으로 간주)"""
        index = self._load_index()
        content_hashes = index.get("content_hashes", {})
        
        if content_hash not in content_hashes:
            return False
        
        # 마지막 저장 시간 확인
        last_saved_str = content_hashes[content_hash]
        try:
            last_saved = datetime.fromisoformat(last_saved_str)
            # 1분 이내에 같은 내용이 저장되었으면 중복으로 간주
            time_diff = (timestamp - last_saved).total_seconds()
            return time_diff < 60
        except:
            return False
    
    def _get_next_file_path(self, target_date: date) -> Path:
        """다음 저장할 파일 경로 반환 (크기 제한 고려)"""
        # 기본 파일 경로
        base_file = self._get_date_file(target_date, 0)
        
        # 파일이 없거나 크기가 작으면 기본 파일 사용
        if not base_file.exists():
            return base_file
        
        # 파일 크기 확인
        file_size = base_file.stat().st_size
        if file_size < self.max_file_size_bytes:
            return base_file
        
        # 크기가 크면 다음 인덱스 파일 찾기
        file_index = 1
        while True:
            next_file = self._get_date_file(target_date, file_index)
            if not next_file.exists():
                return next_file
            if next_file.stat().st_size < self.max_file_size_bytes:
                return next_file
            file_index += 1
            # 너무 많은 파일이 생성되는 것 방지 (최대 999개)
            if file_index > 999:
                return self._get_date_file(target_date, 999)
    
    def save_message(
        self,
        content: str,
        sender: str,
        timestamp: Optional[datetime] = None,
        chat_id: Optional[str] = None,
        message_type: str = "text"
    ) -> bool:
        """
        메시지를 저장합니다. (중복 체크 포함)
        
        Args:
            content: 메시지 내용
            sender: 발신자
            timestamp: 메시지 시간 (기본값: 현재 시간)
            chat_id: 채팅방 ID (기본값: "default")
            message_type: 메시지 타입 (기본값: "text")
            
        Returns:
            저장 성공 여부 (중복이면 False)
        """
        try:
            if timestamp is None:
                timestamp = datetime.now()
            
            # 중복 체크
            content_hash = self._get_content_hash(content)
            if self._is_duplicate(content_hash, timestamp):
                return False  # 중복 메시지
            
            target_date = timestamp.date()
            log_file = self._get_next_file_path(target_date)
            
            # 기존 메시지 로드
            messages = []
            if log_file.exists():
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        messages = data.get('messages', [])
                except (json.JSONDecodeError, IOError):
                    # 파일 손상 시 빈 리스트로 시작
                    messages = []
            
            # 새 메시지 추가
            new_message = {
                "id": f"msg_{timestamp.strftime('%Y%m%d%H%M%S%f')}",
                "sender": sender,
                "content": content,
                "timestamp": timestamp.isoformat(),
                "chat_id": chat_id or "default",
                "type": message_type,
                "content_hash": content_hash  # 중복 체크를 위한 해시 저장
            }
            
            messages.append(new_message)
            
            # 파일에 저장 (원자적 쓰기)
            temp_file = log_file.with_suffix('.tmp')
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "date": target_date.isoformat(),
                    "messages": messages
                }, f, ensure_ascii=False, indent=2)
            
            # 원자적 이동
            temp_file.replace(log_file)
            
            # 인덱스 업데이트
            index = self._load_index()
            index["content_hashes"][content_hash] = timestamp.isoformat()
            index["message_count"] = index.get("message_count", 0) + 1
            # 인덱스 크기 제한 (최근 10000개 해시만 유지)
            if len(index["content_hashes"]) > 10000:
                # 오래된 해시 제거 (가장 오래된 것부터)
                sorted_hashes = sorted(
                    index["content_hashes"].items(),
                    key=lambda x: x[1]
                )
                # 최근 5000개만 유지
                index["content_hashes"] = dict(sorted_hashes[-5000:])
            self._save_index(index)
            
            return True
        except Exception as e:
            print(f"채팅 로그 저장 오류: {e}")
            return False
    
    def get_messages(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        chat_id: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        메시지를 조회합니다.
        
        Args:
            start_date: 시작 날짜 (기본값: None - 제한 없음)
            end_date: 종료 날짜 (기본값: None - 제한 없음)
            chat_id: 채팅방 ID 필터 (기본값: None - 모든 채팅방)
            limit: 최대 조회 개수 (기본값: None - 제한 없음)
            
        Returns:
            메시지 리스트
        """
        all_messages = []
        
        try:
            # 날짜 범위 결정
            if start_date is None and end_date is None:
                # 전체 기간 조회
                date_dirs = sorted(self.base_dir.glob("*/"), reverse=True)
            else:
                # 특정 기간만 조회
                if start_date is None:
                    start_date = date.today()
                if end_date is None:
                    end_date = date.today()
                
                date_dirs = []
                current_date = start_date
                while current_date <= end_date:
                    date_dir = self._get_date_dir(current_date)
                    if date_dir.exists():
                        date_dirs.append(date_dir)
                    # 다음 달로 이동
                    if current_date.month == 12:
                        current_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
                    else:
                        current_date = current_date.replace(month=current_date.month + 1, day=1)
            
            # 각 날짜 디렉토리의 파일 읽기
            for date_dir in date_dirs:
                # 인덱스 파일 제외
                json_files = sorted(
                    [f for f in date_dir.glob("*.json") if f.name != "index.json"],
                    reverse=True
                )
                
                for json_file in json_files:
                    try:
                        with open(json_file, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            file_messages = data.get('messages', [])
                            
                            # 날짜 필터링
                            file_date_str = data.get('date', '')
                            if file_date_str:
                                file_date = datetime.fromisoformat(file_date_str).date()
                                if start_date and file_date < start_date:
                                    continue
                                if end_date and file_date > end_date:
                                    continue
                            
                            # 채팅방 필터링
                            for msg in file_messages:
                                if chat_id and msg.get('chat_id') != chat_id:
                                    continue
                                all_messages.append(msg)
                                
                                # limit 체크
                                if limit and len(all_messages) >= limit:
                                    break
                            
                            if limit and len(all_messages) >= limit:
                                break
                    except (json.JSONDecodeError, IOError) as e:
                        print(f"파일 읽기 오류 ({json_file}): {e}")
                        continue
                    
                    if limit and len(all_messages) >= limit:
                        break
                
                if limit and len(all_messages) >= limit:
                    break
            
            # 최신순 정렬
            all_messages.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            # limit 적용
            if limit:
                all_messages = all_messages[:limit]
            
            return all_messages
        except Exception as e:
            print(f"채팅 로그 조회 오류: {e}")
            return []
    
    def get_recent_messages(
        self,
        count: int = 50,
        chat_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        최근 메시지를 조회합니다. (성능 최적화: 최신 파일부터 읽기)
        
        Args:
            count: 조회할 메시지 개수 (기본값: 50)
            chat_id: 채팅방 ID 필터 (기본값: None - 모든 채팅방)
            
        Returns:
            최근 메시지 리스트
        """
        # 최근 메시지만 조회하므로 오늘부터 역순으로 파일 읽기
        today = date.today()
        return self.get_messages(
            start_date=today,
            end_date=today,
            chat_id=chat_id,
            limit=count
        )
    
    def get_messages_by_date(self, target_date: date) -> List[Dict[str, Any]]:
        """
        특정 날짜의 메시지를 조회합니다.
        
        Args:
            target_date: 조회할 날짜
            
        Returns:
            해당 날짜의 메시지 리스트
        """
        return self.get_messages(start_date=target_date, end_date=target_date)

