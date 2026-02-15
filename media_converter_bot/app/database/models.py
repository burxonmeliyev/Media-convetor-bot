from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class User:
    user_id: int
    username: Optional[str] = None
    full_name: str = ""
    language: str = "uz"
    is_blocked: bool = False
    is_premium: bool = False
    created_at: str = ""
    last_active: str = ""


@dataclass
class ConversionLog:
    id: int = 0
    user_id: int = 0
    source_format: str = ""
    target_format: str = ""
    file_size: int = 0
    conversion_type: str = ""
    created_at: str = ""
