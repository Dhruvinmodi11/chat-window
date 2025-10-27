"""
Pydantic models for the Therapy Training Chat Application
"""

from pydantic import BaseModel
from typing import List, Dict, Any, Optional

# =============================================================================
# AUTHENTICATION MODELS
# =============================================================================

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    role: str

class LoginResponse(BaseModel):
    session_id: str
    user_role: str
    user_email: str
    expires_in: int
    user: UserResponse

class SessionValidationResponse(BaseModel):
    valid: bool
    user_role: str
    user_email: str
    expires_at: str

# =============================================================================
# PERSONA MODELS
# =============================================================================

class PersonaGenerate(BaseModel):
    category: str
    subcategory: str

class PersonaResponse(BaseModel):
    id: str
    persona_name: str
    content: str
    parsed: Dict[str, Any]
    category: str
    subcategory: str

class PersonaGenerateResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    persona: Optional[PersonaResponse] = None

class PersonaListResponse(BaseModel):
    success: bool
    personas: List[PersonaResponse]

class PersonaCategoriesResponse(BaseModel):
    success: bool
    categories: Dict[str, List[str]]

# =============================================================================
# SESSION MODELS
# =============================================================================

class ChatMessage(BaseModel):
    session_id: str
    message: str
    minutes_remaining: Optional[int] = None

class EndSessionRequest(BaseModel):
    session_id: str
    transcript: List[Dict[str, Any]]
    duration_minutes: Optional[int] = None

class SessionResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    session_id: Optional[str] = None
    persona: Optional[Dict[str, Any]] = None

class SessionListResponse(BaseModel):
    success: bool
    sessions: List[Dict[str, Any]]

class SessionTimerResponse(BaseModel):
    success: bool
    message: Optional[str] = None

# =============================================================================
# CHAT MODELS
# =============================================================================

class ChatResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    response: Optional[str] = None
    session_id: Optional[str] = None
    elapsed_minutes: Optional[float] = None
    minutes_remaining: Optional[int] = None
    session_phase: Optional[str] = None

class ChatHistoryResponse(BaseModel):
    success: bool
    messages: List[Dict[str, Any]]

class TriggerRequest(BaseModel):
    session_id: str
    trigger_type: str  # "10_minutes", "5_minutes", "3_minutes"
    minutes_remaining: int

class TriggerResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    trigger_message: Optional[str] = None
    trigger_label: Optional[str] = None

# =============================================================================
# ASSESSMENT MODELS
# =============================================================================

class AssessmentResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    assessment: Optional[Dict[str, Any]] = None

class AssessmentStatusResponse(BaseModel):
    success: bool
    has_assessment: bool
    assessment: Optional[Dict[str, Any]] = None

# =============================================================================
# ADMIN MODELS
# =============================================================================

class AcceptRejectRequest(BaseModel):
    candidate_name: str
    candidate_email: str

class AcceptRejectResponse(BaseModel):
    success: bool
    message: str

class EmailConfigRequest(BaseModel):
    smtp_username: str
    smtp_password: str

class EmailConfigResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    config: Optional[Dict[str, Any]] = None

class DashboardResponse(BaseModel):
    success: bool
    sessions: List[Dict[str, Any]]
    total_sessions: int
    completed_sessions: int
    active_sessions: int
    assessed_sessions: int

class SessionTranscriptResponse(BaseModel):
    success: bool
    transcript: List[Dict[str, Any]]

class SessionPersonaResponse(BaseModel):
    success: bool
    persona: Dict[str, Any]

# =============================================================================
# PUBLIC API MODELS
# =============================================================================

class PublicSessionInfoResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    session: Optional[Dict[str, Any]] = None

class PublicPersonaResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    persona: Optional[Dict[str, Any]] = None

class PublicSessionPersonaResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    persona: Optional[Dict[str, Any]] = None

# =============================================================================
# ERROR MODELS
# =============================================================================

class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    error: Optional[str] = None

class ValidationErrorResponse(BaseModel):
    success: bool = False
    message: str
    errors: List[str]

# =============================================================================
# BACKUP MODELS
# =============================================================================

class BackupRequest(BaseModel):
    session_id: str
    transcript: List[Dict[str, Any]]
    message_count: int
    backup_timestamp: str

class BackupResponse(BaseModel):
    success: bool
    message: str
    backup_id: Optional[str] = None
