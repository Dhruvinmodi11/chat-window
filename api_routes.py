"""
API routes for the Therapy Training Chat Application
"""
import threading
import traceback
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends, Header
from fastapi.responses import HTMLResponse, RedirectResponse

from models import (
    UserLogin, UserResponse, LoginResponse, SessionValidationResponse,
    PersonaGenerate, PersonaResponse, PersonaGenerateResponse, PersonaListResponse, 
    PersonaCategoriesResponse, ChatMessage, EndSessionRequest, SessionResponse, 
    SessionListResponse, SessionTimerResponse, ChatResponse, ChatHistoryResponse, 
    TriggerRequest, TriggerResponse, AssessmentResponse, AssessmentStatusResponse,
    AcceptRejectRequest, AcceptRejectResponse, EmailConfigRequest, EmailConfigResponse,
    DashboardResponse, SessionTranscriptResponse, SessionPersonaResponse,
    PublicSessionInfoResponse, PublicPersonaResponse, PublicSessionPersonaResponse,
    BackupRequest, BackupResponse
)
from config import validate_session, create_session as create_app_session, logger, get_utc_isoformat, supabase_client
from database import (
    get_user_by_email, create_user, authenticate_user, get_sessions_by_user, start_session_timer, 
    update_session_accept, update_session_reject, get_email_config, update_email_config, 
    create_email_config, get_dashboard_data, get_expert_dashboard_data, get_all_users_data, get_assessment_by_session, get_session_by_id, 
    create_session_backup, create_expert_persona, get_expert_persona_by_id,update_expert_persona_status,
    create_expert_session, get_expert_session_by_id,
    get_expert_sessions_by_user, update_expert_session_status, create_expert_assessment, 
    get_expert_assessment_by_session, create_or_update_expert_session_backup, get_session_with_status
)
from services import *
from services import EMAIL_NOTIFICATION_RECIPIENTS, get_session_chat_history, process_expert_chat_message, generate_assessment_manual
from utils import get_persona_categories, extract_name_from_persona

# Create API router
router = APIRouter()

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_current_user_from_header(x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get current user from session header"""
    # logger.info(f"[AUTH] Attempting authentication with session_id: {x_session_id}")
    
    if not x_session_id:
        logger.warning("[AUTH] No session ID provided in header")
        raise HTTPException(status_code=401, detail="Session ID required")
    
    try:
        session_info = validate_session(x_session_id)
        # logger.info(f"[AUTH] Session validated for user: {session_info['user_id']}")
        
        user = get_user_by_email(session_info["user_id"])
        if not user:
            logger.error(f"[AUTH] User not found for email: {session_info['user_id']}")
            raise HTTPException(status_code=401, detail="User not found")
        
        # logger.info(f"[AUTH] User authenticated successfully: {user['id']} (role: {user.get('role', 'unknown')})")
        return user
    except ValueError as e:
        logger.error(f"[AUTH] Session validation failed: {str(e)}")
        raise HTTPException(status_code=401, detail=str(e))

# =============================================================================
# AUTHENTICATION ROUTES
# =============================================================================

@router.post("/api/auth/login", response_model=LoginResponse)
def login(user_credentials: UserLogin):
    """Login endpoint with database authentication"""
    try:
        # Authenticate user against database
        user = authenticate_user(user_credentials.email, user_credentials.password)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        user_role = user["role"]
        
        # Create in-memory app session (avoid DB create_session name collision)
        session_id = create_app_session(user_credentials.email, user_role)
        
        return LoginResponse(
            session_id=session_id,
            user_role=user_role,
            user_email=user_credentials.email,
            expires_in=7200,  # 2 hours in seconds
            user=UserResponse(
                id=user["id"],
                email=user["email"],
                first_name=user["first_name"],
                last_name=user["last_name"],
                role=user["role"]
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Login error: {str(e)}")

@router.get("/api/auth/validate-session/{session_id}", response_model=SessionValidationResponse)
def validate_session_endpoint(session_id: str):
    """Validate session endpoint"""
    try:
        session_info = validate_session(session_id)
        return SessionValidationResponse(
            valid=True,
            user_role=session_info["role"],
            user_email=session_info["user_id"],
            expires_at=session_info["expires_at"].isoformat()
        )
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Session validation error: {str(e)}")

@router.get("/api/auth/me", response_model=UserResponse)
def get_current_user_info(current_user: dict = Depends(get_current_user_from_header)):
    """Get current user information"""
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        first_name=current_user["first_name"],
        last_name=current_user["last_name"],
        role=current_user["role"]
    )

# =============================================================================
# PERSONA ROUTES
# =============================================================================

@router.post("/api/generate-persona", response_model=PersonaGenerateResponse)
def generate_persona_endpoint(persona_request: PersonaGenerate, current_user: dict = Depends(get_current_user_from_header)):
    """Generate a new persona"""
    try:
        result = generate_persona(
            category=persona_request.category,
            subcategory=persona_request.subcategory,
            user_id=current_user["id"]
        )
        
        # DEBUG: Log the normal persona data for comparison
        if result["success"]:
            logger.info(f"[NORMAL_PERSONA_DEBUG] Persona content type: {type(result['persona']['content'])}")
            logger.info(f"[NORMAL_PERSONA_DEBUG] Persona content length: {len(str(result['persona']['content']))}")
            logger.info(f"[NORMAL_PERSONA_DEBUG] Persona content preview: {str(result['persona']['content'])[:100]}...")
            logger.info(f"[NORMAL_PERSONA_DEBUG] Persona name: {result['persona']['persona_name']}")
            logger.info(f"[NORMAL_PERSONA_DEBUG] Persona category: {result['persona']['category']}")
            logger.info(f"[NORMAL_PERSONA_DEBUG] Persona subcategory: {result['persona']['subcategory']}")
        
        if result["success"]:
            return PersonaGenerateResponse(
                success=True,
                persona=PersonaResponse(**result["persona"])
            )
        else:
            return PersonaGenerateResponse(
                success=False,
                message=result["message"]
            )
            
    except Exception as e:
        logger.error(f"Error in generate_persona_endpoint: {str(e)}")
        logger.error(f"Exception type: {type(e)}")
        
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error generating persona: {str(e)}")

@router.get("/api/personas", response_model=PersonaListResponse)
def get_personas(current_user: dict = Depends(get_current_user_from_header)):
    """Get all personas for current user"""
    try:
        personas = get_user_personas(current_user["id"])
        formatted_personas = [PersonaResponse(**p) for p in personas]
        return PersonaListResponse(success=True, personas=formatted_personas)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting personas: {str(e)}")

@router.get("/api/persona-categories", response_model=PersonaCategoriesResponse)
def get_persona_categories_endpoint():
    """Get available persona categories and subcategories"""
    try:
        categories = get_persona_categories()
        return PersonaCategoriesResponse(success=True, categories=categories)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting categories: {str(e)}")

# =============================================================================
# SESSION ROUTES
# =============================================================================

@router.post("/api/public/start-session-timer/{session_id}", response_model=SessionTimerResponse)
def public_start_session_timer_endpoint(session_id: str):
    """Public endpoint to start session timer (no authentication required)"""
    try:
        success = start_session_timer(session_id)
        if success:
            return SessionTimerResponse(success=True, message="Session timer started")
        else:
            return SessionTimerResponse(success=False, message="Failed to start session timer")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error starting timer: {str(e)}")


@router.post("/api/public/end-session", response_model=SessionResponse)
def public_end_session_endpoint(request: EndSessionRequest):
    """Public endpoint to end session (no authentication required)"""
    try:
        # For public sessions, we need to get the actual user_id from the session
        session = get_session_by_id(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        user_id = session["user_id"]
        result = end_therapy_session(request.session_id, user_id, request.transcript, request.duration_minutes)
        return SessionResponse(
            success=result["success"],
            message=result["message"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error ending session: {str(e)}")

@router.get("/api/sessions", response_model=SessionListResponse)
def get_user_sessions(current_user: dict = Depends(get_current_user_from_header)):
    """Get all sessions for current user"""
    try:
        sessions = get_sessions_by_user(current_user["id"])
        return SessionListResponse(success=True, sessions=sessions)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting sessions: {str(e)}")

# =============================================================================
# CHAT ROUTES
# =============================================================================


@router.get("/api/chat-history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get chat history for a session"""
    try:
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        # Validate session
        session_info = validate_session(x_session_id)
        user = get_user_by_email(session_info["user_id"])
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        messages = get_session_chat_history(session_id)
        return ChatHistoryResponse(success=True, messages=messages)
        
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting chat history: {str(e)}")


# =============================================================================
# PUBLIC ROUTES (No Authentication Required)
# =============================================================================

@router.post("/api/public/start-session/{persona_id}", response_model=SessionResponse)
def public_start_session_endpoint(persona_id: str):
    """Public endpoint to start an interview session (no authentication required)"""
    try:
        # Create or get a public user for public sessions
        public_user_email = "public@interview.com"
        public_user = get_user_by_email(public_user_email)
        
        if not public_user:
            # Create public user if doesn't exist
            user_result = create_user(
                email=public_user_email,
                first_name="Interview",
                last_name="Candidate",
                role="user",
                password="public123"  # Default password for public users
            )
            if not user_result.get("success"):
                raise HTTPException(status_code=500, detail="Failed to create public user")
            public_user = user_result["user"]
        
        result = start_therapy_session(persona_id, public_user["id"])
        
        if result["success"]:
            return SessionResponse(
                success=True,
                session_id=result["session_id"],
                persona=result["persona"],
                message=result.get("message", "Session started successfully")
            )
        else:
            return SessionResponse(
                success=False,
                message=result["message"]
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error starting session: {str(e)}")

@router.post("/api/public/chat", response_model=ChatResponse)
def public_chat_endpoint(message: ChatMessage):
    """Public endpoint to process chat message (no authentication required)"""
    try:
        # Get the user_id from the session
        session = get_session_by_id(message.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        user_id = session["user_id"]
        result = process_chat_message(
            message=message.message,
            session_id=message.session_id,
            user_id=user_id,
            minutes_remaining=message.minutes_remaining
        )
        
        return ChatResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@router.get("/api/public/session/{session_id}", response_model=PublicSessionInfoResponse)
def get_public_session_info(session_id: str):
    """Get public session information"""
    try:
        session = get_session_by_id(session_id)
        if not session:
            return PublicSessionInfoResponse(
                success=False,
                message="Session not found"
            )
        
        return PublicSessionInfoResponse(
            success=True,
            session=session
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting session info: {str(e)}")

@router.get("/api/public/persona/{persona_id}", response_model=PublicPersonaResponse)
def get_public_persona_details(persona_id: str):
    """Get public persona details"""
    try:
        persona = get_persona_by_id(persona_id)
        if not persona:
            return PublicPersonaResponse(
                success=False,
                message="Persona not found"
            )
        
        return PublicPersonaResponse(
            success=True,
            persona=persona
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting persona details: {str(e)}")

@router.get("/api/public/session-persona/{session_id}", response_model=PublicSessionPersonaResponse)
def get_public_session_persona(session_id: str):
    """Get persona details for a public session"""
    try:
        session = get_session_by_id(session_id)
        if not session:
            return PublicSessionPersonaResponse(
                success=False,
                message="Session not found"
            )
        
        persona = get_persona_by_id(session["persona_id"])
        if not persona:
            return PublicSessionPersonaResponse(
                success=False,
                message="Persona not found"
            )
        
        # Format persona data for frontend
        formatted_persona = {
            "id": persona["id"],
            "persona_name": persona.get("persona_data", {}).get("parsed", {}).get("name", "Client"),
            "content": persona.get("persona_data", {}).get("content", ""),
            "parsed": persona.get("persona_data", {}).get("parsed", {}),
            "category": persona.get("category", "Unknown"),
            "subcategory": persona.get("subcategory", "Unknown")
        }
        
        return PublicSessionPersonaResponse(
            success=True,
            persona=formatted_persona
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting session persona: {str(e)}")

@router.post("/api/public/trigger-message", response_model=TriggerResponse)
def generate_public_trigger_message_endpoint(request: TriggerRequest):
    """Public endpoint to generate trigger message"""
    try:
        result = generate_trigger_message(
            session_id=request.session_id,
            trigger_type=request.trigger_type,
            minutes_remaining=request.minutes_remaining
        )
        
        return TriggerResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating trigger message: {str(e)}")

@router.post("/api/public/backup-session", response_model=BackupResponse)
def backup_session_endpoint(request: BackupRequest):
    """Public endpoint to backup session data"""
    try:
        # Debug logging
        print(f"[BACKUP_DEBUG] Received backup request:")
        print(f"[BACKUP_DEBUG] session_id: {request.session_id}")
        print(f"[BACKUP_DEBUG] message_count: {request.message_count}")
        print(f"[BACKUP_DEBUG] backup_timestamp: {request.backup_timestamp}")
        print(f"[BACKUP_DEBUG] transcript type: {type(request.transcript)}")
        print(f"[BACKUP_DEBUG] transcript length: {len(request.transcript) if request.transcript else 'None'}")
        
        result = create_session_backup(
            session_id=request.session_id,
            transcript=request.transcript,
            message_count=request.message_count,
            backup_timestamp=request.backup_timestamp
        )
        
        if result["success"]:
            return BackupResponse(
                success=True,
                message=result["message"],
                backup_id=result.get("backup_id")
            )
        else:
            raise HTTPException(status_code=400, detail=result["error"])
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error backing up session: {str(e)}")

# =============================================================================
# EXPERT API ROUTES
# =============================================================================

@router.get("/api/expert/sessions")
def get_expert_sessions(current_user: dict = Depends(get_current_user_from_header)):
    """Get all sessions for expert user"""
    try:
        logger.info(f"[EXPERT_SESSIONS] Getting sessions for expert user {current_user['id']}")
        
        # Get sessions for the current expert user
        sessions = get_expert_sessions_by_user(current_user["id"])
        
        logger.info(f"[EXPERT_SESSIONS] Found {len(sessions)} sessions for user {current_user['id']}")
        
        # Format sessions for expert view
        formatted_sessions = []
        for session in sessions:
            logger.info(f"[EXPERT_SESSIONS] Processing session: {session.get('id')} with keys: {list(session.keys())}")
            # Get persona data for each session
            persona = get_expert_persona_by_id(session["persona_id"]) if session.get("persona_id") else None
            
            formatted_sessions.append({
                "id": session["id"],
                "category": persona.get("category", "Unknown") if persona else "Unknown",
                "subcategory": persona.get("subcategory", "Unknown") if persona else "Unknown",
                "status": session["status"],
                "duration_minutes": session.get("duration_minutes"),
                "created_at": session.get("started_at"),
                "assessment_score": None,  # Will be populated from expert assessments
                "assessment_data": None
            })
        
        logger.info(f"[EXPERT_SESSIONS] Formatted {len(formatted_sessions)} sessions for expert user")
        
        return {"sessions": formatted_sessions}
    except Exception as e:
        logger.error(f"[EXPERT_SESSIONS] Error getting expert sessions for user {current_user['id']}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get expert sessions: {str(e)}")

@router.get("/api/expert/session/{session_id}")
def get_expert_session(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get session data for expert"""
    try:
        # Authenticate user
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        session_info = validate_session(x_session_id)
        current_user = get_user_by_email(session_info["user_id"])
        if not current_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        session = get_expert_session_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Verify session belongs to current user
        if session["user_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get persona data
        persona = get_expert_persona_by_id(session["persona_id"]) if session.get("persona_id") else None
        
        return {
            "session": session,
            "persona": persona
        }
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get session: {str(e)}")

@router.post("/api/expert/generate-persona")
def generate_expert_persona(persona_request: PersonaGenerate, current_user: dict = Depends(get_current_user_from_header)):
    """Generate persona for expert"""
    try:
        logger.info(f"[EXPERT_PERSONA] Generating persona for user {current_user['id']} (role: {current_user.get('role', 'unknown')}), category: {persona_request.category}, subcategory: {persona_request.subcategory}")
        
        # Generate persona using existing service (same as normal flow)
        result = generate_persona(persona_request.category, persona_request.subcategory, current_user["id"])
        
        if not result["success"]:
            logger.error(f"[EXPERT_PERSONA] Persona generation failed: {result.get('error', 'Unknown error')}")
            raise HTTPException(status_code=400, detail=result["error"])
        
        logger.info(f"[EXPERT_PERSONA] Persona generated successfully, creating expert persona record")
        
        # DEBUG: Log the persona data to see what's being generated
        logger.info(f"[EXPERT_PERSONA_DEBUG] Persona data type: {type(result['persona']['content'])}")
        logger.info(f"[EXPERT_PERSONA_DEBUG] Persona data length: {len(str(result['persona']['content']))}")
        logger.info(f"[EXPERT_PERSONA_DEBUG] Persona data content: {result['persona']['content']}")
        logger.info(f"[EXPERT_PERSONA_DEBUG] Persona name: {result['persona']['persona_name']}")
        logger.info(f"[EXPERT_PERSONA_DEBUG] Persona category: {result['persona']['category']}")
        logger.info(f"[EXPERT_PERSONA_DEBUG] Persona subcategory: {result['persona']['subcategory']}")
        
        # Create expert persona in expert table using the same structure as normal personas
        expert_persona_result = create_expert_persona(
            user_id=current_user["id"],
            name=result["persona"]["persona_name"],
            category=result["persona"]["category"],
            subcategory=result["persona"]["subcategory"],
            content=result["persona"]["content"]  # Use content instead of persona_data
        )
        
        if not expert_persona_result["success"]:
            logger.error(f"[EXPERT_PERSONA] Failed to save expert persona: {expert_persona_result.get('error', 'Unknown error')}")
            raise HTTPException(status_code=500, detail="Failed to save expert persona")
        
        logger.info(f"[EXPERT_PERSONA] Expert persona created successfully with ID: {expert_persona_result['persona']['id']}")
        
        return {
            "success": True,
            "persona": expert_persona_result["persona"]
        }
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"[EXPERT_PERSONA] Error in expert_generate_persona: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate expert persona: {str(e)}")

@router.post("/api/expert/start-session/{persona_id}")
def start_expert_session(persona_id: str, current_user: dict = Depends(get_current_user_from_header)):
    """Start a new expert session"""
    try:
        logger.info(f"[EXPERT_SESSION] Starting session for user {current_user['id']} with persona {persona_id}")
        
        # Verify persona belongs to current user
        persona = get_expert_persona_by_id(persona_id)
        if not persona or persona["user_id"] != current_user["id"]:
            logger.warning(f"[EXPERT_SESSION] Persona {persona_id} not found or access denied for user {current_user['id']}")
            raise HTTPException(status_code=404, detail="Persona not found")
        
        logger.info(f"[EXPERT_SESSION] Persona verified, creating expert session")
        
        # Create expert session
        session_result = create_expert_session(current_user["id"], persona_id)
        
        if not session_result["success"]:
            logger.error(f"[EXPERT_SESSION] Failed to create expert session: {session_result.get('error', 'Unknown error')}")
            raise HTTPException(status_code=500, detail="Failed to create expert session")
        
        logger.info(f"[EXPERT_SESSION] Expert session created successfully with ID: {session_result['session']['id']}")
        
        return {
            "success": True,
            "session": session_result["session"],
            "message": "Expert session started successfully"
        }
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"[EXPERT_SESSION] Error starting expert session: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start expert session: {str(e)}")

@router.get("/api/expert/chat-history/{session_id}")
def get_expert_chat_history(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get chat history for expert session"""
    try:
        # Authenticate user
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        session_info = validate_session(x_session_id)
        current_user = get_user_by_email(session_info["user_id"])
        if not current_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Get session to verify ownership
        session = get_expert_session_by_id(session_id)
        if not session or session["user_id"] != current_user["id"]:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get chat history from main system (reuse existing chat table)
        messages = get_session_chat_history(session_id)
        
        return {"messages": messages}
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chat history: {str(e)}")

@router.post("/api/expert/chat")
def expert_chat(chat_request: ChatMessage, current_user: dict = Depends(get_current_user_from_header)):
    """Process chat message for expert session"""
    try:
        logger.info(f"[EXPERT_CHAT] Processing chat message for session {chat_request.session_id} by user {current_user['id']}")
        
        # Get session to verify ownership
        session = get_expert_session_by_id(chat_request.session_id)
        if not session or session["user_id"] != current_user["id"]:
            logger.warning(f"[EXPERT_CHAT] Session {chat_request.session_id} not found or access denied for user {current_user['id']}")
            raise HTTPException(status_code=404, detail="Session not found")
        
        logger.info(f"[EXPERT_CHAT] Session verified, processing message: {chat_request.message[:50]}...")
        
        # Process chat message using expert-specific logic
        response = process_expert_chat_message(chat_request.message, chat_request.session_id, current_user["id"])
        
        logger.info(f"[EXPERT_CHAT] Chat response generated successfully for session {chat_request.session_id}")
        
        # Get persona name for the response
        session = get_expert_session_by_id(chat_request.session_id)
        persona_name = "Client"  # Default fallback
        if session and session.get('persona_id'):
            try:
                persona = get_expert_persona_by_id(session['persona_id'])
                if persona and persona.get('content'):
                    # Extract name from persona content
                    persona_name = extract_name_from_persona(persona['content'])
            except Exception as e:
                logger.warning(f"Could not fetch expert persona name for session {chat_request.session_id}: {str(e)}")
        
        return {
            "success": True,
            "response": {
                "content": response.get("response", ""),
                "sender": f"user({persona_name})",  # Use persona name with user() prefix
                "timestamp": get_utc_isoformat()
            }
        }
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"[EXPERT_CHAT] Error processing chat message for session {chat_request.session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process chat message: {str(e)}")

@router.post("/api/expert/end-session")
def end_expert_session(end_request: EndSessionRequest, current_user: dict = Depends(get_current_user_from_header)):
    """End expert session"""
    try:
        logger.info(f"[EXPERT_END] Ending session {end_request.session_id} for user {current_user['id']}")
        logger.info(f"[EXPERT_END] Authentication successful, proceeding with session end")
        
        # Get session to verify ownership
        session = get_expert_session_by_id(end_request.session_id)
        if not session or session["user_id"] != current_user["id"]:
            logger.warning(f"[EXPERT_END] Session {end_request.session_id} not found or access denied for user {current_user['id']}")
            raise HTTPException(status_code=404, detail="Session not found")
        
        logger.info(f"[EXPERT_END] Session verified, calculating duration and saving transcript")
        
        # Use duration from request if provided, otherwise calculate it
        if end_request.duration_minutes is not None:
            duration_minutes = end_request.duration_minutes
            logger.info(f"[EXPERT_END] Using duration from request: {duration_minutes} minutes")
        else:
            # Fallback: calculate duration from timestamps
            session_start = session.get("started_at")
            if session_start:
                # Handle timezone-naive datetime from database
                if session_start.endswith('Z'):
                    start_time = datetime.fromisoformat(session_start.replace('Z', '+00:00'))
                else:
                    # If no timezone info, assume UTC
                    start_time = datetime.fromisoformat(session_start).replace(tzinfo=timezone.utc)
                
                end_time = datetime.now(timezone.utc)
                duration_minutes = round((end_time - start_time).total_seconds() / 60)
                logger.info(f"[EXPERT_END] Session duration calculated: {duration_minutes} minutes (ended_at - started_at)")
            else:
                duration_minutes = 0
                logger.warning(f"[EXPERT_END] Could not calculate duration - no started_at found")
        
        # Use transcript from request body (sent by frontend)
        transcript = end_request.transcript or []
        logger.info(f"[EXPERT_END] Using transcript from request with {len(transcript)} messages")
        
        # Update session status with duration (transcript will be saved to backup table)
        logger.info(f"[EXPERT_END] Updating session status to 'completed' with duration {duration_minutes} minutes")
        result = update_expert_session_status(
            end_request.session_id, 
            "completed", 
            duration_minutes=duration_minutes,
            transcript=transcript
        )
        
        logger.info(f"[EXPERT_END] Update result: {result}")
        
        if not result["success"]:
            logger.error(f"[EXPERT_END] Failed to update session status: {result.get('error', 'Unknown error')}")
            raise HTTPException(status_code=500, detail="Failed to end expert session")
        
        logger.info(f"[EXPERT_END] Session status updated successfully to 'completed'")
        
        # Update persona as inactive using is_active column (same as normal flow)
        persona_id = session["persona_id"]
        logger.info(f"[EXPERT_END] Updating expert persona {persona_id} to inactive")
        
        # Update the persona is_active status directly
        update_result = update_expert_persona_status(persona_id, False)
        if update_result["success"]:
            logger.info(f"[EXPERT_END] Expert persona {persona_id} marked as inactive")
        else:
            logger.warning(f"[EXPERT_END] Failed to update expert persona status: {update_result.get('error', 'Unknown error')}")
        
        # Save transcript to backup table
        if transcript:
            backup_result = create_or_update_expert_session_backup(
                end_request.session_id,
                transcript,
                len(transcript),
                get_utc_isoformat()
            )
            if backup_result.get("success"):
                logger.info(f"[EXPERT_END] Transcript saved to backup table successfully")
            else:
                logger.warning(f"[EXPERT_END] Failed to save transcript to backup: {backup_result.get('error')}")
        
        # Generate assessment in background using expert session transcript
        def generate_expert_assessment():
            try:
                logger.info(f"[EXPERT_ASSESSMENT] Starting background assessment generation for session {end_request.session_id}")
                logger.info(f"[EXPERT_ASSESSMENT] User ID: {current_user['id']}")
                assessment_result = generate_expert_session_assessment(end_request.session_id, current_user["id"])
                logger.info(f"[EXPERT_ASSESSMENT] Assessment generation result: {assessment_result}")
                if assessment_result["success"]:
                    logger.info(f"[EXPERT_ASSESSMENT] Assessment generated successfully, saving to expert table")
                    # Save to expert assessment table
                    create_expert_assessment(
                        session_id=end_request.session_id,
                        overall_score=assessment_result["assessment"]["overall_score"],
                        assessment_data=assessment_result["assessment"]["assessment_data"]
                    )
                    logger.info(f"[EXPERT_ASSESSMENT] Expert assessment saved successfully")
                else:
                    logger.error(f"[EXPERT_ASSESSMENT] Assessment generation failed: {assessment_result.get('message', 'Unknown error')}")
            except Exception as e:
                logger.error(f"[EXPERT_ASSESSMENT] Error generating expert assessment: {str(e)}")
                logger.error(f"[EXPERT_ASSESSMENT] Traceback: {traceback.format_exc()}")
        
        # Start assessment generation in background
        logger.info(f"[EXPERT_END] Starting background assessment generation thread")
        assessment_thread = threading.Thread(target=generate_expert_assessment)
        assessment_thread.daemon = True
        assessment_thread.start()
        
        logger.info(f"[EXPERT_END] Expert session ended successfully for session {end_request.session_id}")
        
        return {
            "success": True,
            "message": "Expert session ended successfully",
            "session": result["session"],
            "duration_minutes": duration_minutes,
            "transcript_saved": len(transcript)
        }
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"[EXPERT_END] Error ending expert session: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to end expert session: {str(e)}")

@router.get("/api/expert/session-transcript/{session_id}")
def get_expert_session_transcript(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get session transcript for expert"""
    try:
        # Authenticate user
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        session_info = validate_session(x_session_id)
        current_user = get_user_by_email(session_info["user_id"])
        if not current_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Get session to verify ownership (admin can view any session)
        session = get_expert_session_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if user is admin or session owner
        if current_user["role"] != "admin" and session["user_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get transcript from expert session backup table
        # First try to get from backup table (most recent backup)
        try:
            backup_response = supabase_client.table("expert_session_backups").select("*").eq("session_id", session_id).order("backup_timestamp", desc=True).limit(1).execute()
            if backup_response.data and len(backup_response.data) > 0:
                transcript = backup_response.data[0].get("backup_transcript", [])
                logger.info(f"[EXPERT_TRANSCRIPT] Retrieved transcript from backup table with {len(transcript)} messages")
            else:
                # Fallback to session table if no backup found
                transcript = session.get("transcript", [])
                logger.info(f"[EXPERT_TRANSCRIPT] No backup found, using session transcript with {len(transcript)} messages")
        except Exception as e:
            logger.error(f"[EXPERT_TRANSCRIPT] Error retrieving transcript: {str(e)}")
            transcript = []
        
        # Format transcript with proper sender names
        formatted_transcript = []
        for message in transcript:
            # Get persona name from session
            persona_name = "Client"  # Default fallback
            if session.get('persona_id'):
                try:
                    persona = get_expert_persona_by_id(session['persona_id'])
                    if persona and persona.get('content'):
                        # Extract name from persona content
                        persona_name = extract_name_from_persona(persona['content'])
                except Exception as e:
                    logger.warning(f"Could not fetch expert persona name for session {session_id}: {str(e)}")
            
            # Format sender name - handle different role/sender values
            sender_raw = message.get("sender", message.get("sender_name", message.get("role", "Unknown")))
            if sender_raw in ('user', 'therapist'):
                sender_display = 'Expert'
            elif sender_raw in ('ai', 'assistant', 'client'):
                sender_display = f'user({persona_name})'  # Use actual persona name with user() prefix
            else:
                sender_display = sender_raw  # Fallback to original sender
            
            # Create formatted message
            formatted_message = {
                "sender": sender_display,
                "original_sender": sender_raw,
                "content": message.get("content", ""),
                "timestamp": message.get("timestamp", "")
            }
            formatted_transcript.append(formatted_message)
        
        return {"transcript": formatted_transcript}
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get session transcript: {str(e)}")

@router.get("/api/expert/session-persona/{session_id}")
def get_expert_session_persona(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get session persona for expert"""
    try:
        # Authenticate user
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        session_info = validate_session(x_session_id)
        current_user = get_user_by_email(session_info["user_id"])
        if not current_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Get session to verify ownership
        session = get_expert_session_by_id(session_id)
        if not session or session["user_id"] != current_user["id"]:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get persona data from expert table
        persona = get_expert_persona_by_id(session["persona_id"]) if session.get("persona_id") else None
        
        if not persona:
            raise HTTPException(status_code=404, detail="Persona not found")
        
        return {"persona": persona}
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get session persona: {str(e)}")

@router.get("/api/expert/session-assessment/{session_id}")
def get_expert_session_assessment(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get session assessment for expert"""
    try:
        # Authenticate user
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        session_info = validate_session(x_session_id)
        current_user = get_user_by_email(session_info["user_id"])
        if not current_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Get session to verify ownership (admin can view any session)
        session = get_expert_session_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if user is admin or session owner
        if current_user["role"] != "admin" and session["user_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get assessment data from expert table
        assessment = get_expert_assessment_by_session(session_id)
        
        # ADD: Get session with generation_status
        session_with_status = get_session_with_status(session_id, is_expert=True)
        generation_status = session_with_status.get("generation_status", "pending") if session_with_status else "pending"
        
        if not assessment:
            # ENHANCED: Return status-based response
            if generation_status == "failed":
                return {
                    "assessment": {
                        "overall_score": None,
                        "assessment_data": None,
                        "status": "failed",
                        "message": "Assessment generation failed. You can try generating it again.",
                        "can_generate": True
                    }
                }
            elif generation_status == "pending":
                return {
                    "assessment": {
                        "overall_score": None,
                        "assessment_data": None,
                        "status": "pending",
                        "message": "Assessment is being generated. Please wait a few minutes.",
                        "can_generate": False
                    }
                }
            else:
                return {
                    "assessment": {
                        "overall_score": None,
                        "assessment_data": None,
                        "status": "not_started",
                        "message": "No assessment available for this session.",
                        "can_generate": True
                    }
                }
        
        return {"assessment": assessment}
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get session assessment: {str(e)}")

@router.post("/api/expert/backup-session")
def expert_backup_session(backup_request: BackupRequest, current_user: dict = Depends(get_current_user_from_header)):
    """Backup expert session data"""
    try:
        logger.info(f"[EXPERT_BACKUP] Starting backup for session {backup_request.session_id} by user {current_user['id']}")
        # Get session to verify ownership
        session = get_expert_session_by_id(backup_request.session_id)
        if not session or session["user_id"] != current_user["id"]:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Create or update expert session backup using expert-specific function
        result = create_or_update_expert_session_backup(
            backup_request.session_id, 
            backup_request.transcript, 
            backup_request.message_count, 
            backup_request.backup_timestamp
        )
        
        if not result.get("success"):
            raise HTTPException(status_code=500, detail=f"Failed to create backup: {result.get('error', 'Unknown error')}")
        
        action = result.get("action", "unknown")
        logger.info(f"[EXPERT_BACKUP] Backup {action} successfully for session {backup_request.session_id}")
        return {
            "success": True, 
            "message": f"Session backup {action} successfully",
            "action": action,
            "backup_id": result.get("backup_id")
        }
    except Exception as e:
        logger.error(f"[EXPERT_BACKUP] Failed to backup session {backup_request.session_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to backup session: {str(e)}")

@router.post("/api/generate-assessment/{session_id}")
def generate_assessment_manual(session_id: str, current_user: dict = Depends(get_current_user_from_header)):
    """Manually generate assessment for normal session"""
    try:
        result = generate_assessment_manual(session_id, current_user["id"], is_expert=False)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating assessment: {str(e)}")

@router.post("/api/expert/generate-assessment/{session_id}")
def generate_expert_assessment_manual(session_id: str, current_user: dict = Depends(get_current_user_from_header)):
    """Manually generate assessment for expert session"""
    try:
        result = generate_assessment_manual(session_id, current_user["id"], is_expert=True)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating assessment: {str(e)}")

# =============================================================================
# HTML ROUTES
# =============================================================================

@router.get("/", response_class=HTMLResponse)
def read_root():
    """Root endpoint - redirect to login"""
    return RedirectResponse(url="/mk/login")

@router.get("/login", response_class=HTMLResponse)
def read_login():
    """Login page"""
    with open("static/login.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/admin", response_class=HTMLResponse)
def read_admin_dashboard():
    """Admin dashboard page"""
    with open("static/admin.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/thank-you", response_class=HTMLResponse)
def read_thank_you_page():
    """Thank you page"""
    with open("static/thank_you.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/create-session", response_class=HTMLResponse)
def read_create_session():
    """Create session page"""
    with open("static/create_session.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/view-sessions", response_class=HTMLResponse)
def read_view_sessions():
    """View sessions page"""
    with open("static/view_sessions.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@router.get("/chat/{session_id}", response_class=HTMLResponse)
def read_chat_session(session_id: str):
    """Chat session page"""
    with open("static/chat.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

# Expert HTML routes
@router.get("/expert/dashboard", response_class=HTMLResponse)
def expert_dashboard():
    """Expert dashboard page"""
    with open("static/expert_dashboard.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/expert/create-session", response_class=HTMLResponse)
def expert_create_session():
    """Expert create session page"""
    with open("static/expert_create_session.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/expert/chat/{session_id}", response_class=HTMLResponse)
def expert_chat_page(session_id: str):
    """Expert chat page for a specific session"""
    with open("static/expert_chat.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/expert/results/{session_id}", response_class=HTMLResponse)
def expert_results_page(session_id: str):
    """Expert results page for a specific session"""
    with open("static/expert_results.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/expert-sessions", response_class=HTMLResponse)
def expert_sessions_page():
    """Expert sessions admin page"""
    with open("static/expert_sessions.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@router.get("/expert/assessment-waiting/{session_id}", response_class=HTMLResponse)
def expert_assessment_waiting(session_id: str):
    """Assessment waiting page for expert sessions"""
    with open("static/assessment_waiting.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

# =============================================================================
# ADMIN ROUTES
# =============================================================================

@router.get("/api/admin/sessions", response_model=DashboardResponse)
def get_admin_dashboard_sessions():
    """Get all sessions for admin dashboard"""
    try:
        dashboard_data = get_dashboard_data()
        if dashboard_data["success"]:
            return DashboardResponse(**dashboard_data)
        else:
            raise HTTPException(status_code=500, detail=dashboard_data.get("error", "Unknown error"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting dashboard data: {str(e)}")

@router.get("/api/admin/expert-sessions")
def get_admin_expert_sessions():
    """Get all expert sessions for admin dashboard"""
    try:
        # Get all expert sessions with user and persona information
        expert_sessions_data = get_expert_dashboard_data()
        if expert_sessions_data.get("success"):
            return {
                "success": True,
                "sessions": expert_sessions_data["sessions"],
                "total_sessions": expert_sessions_data["total_sessions"],
                "completed_sessions": expert_sessions_data["completed_sessions"],
                "active_sessions": expert_sessions_data["active_sessions"],
                "assessed_sessions": expert_sessions_data["assessed_sessions"]
            }
        else:
            raise HTTPException(status_code=500, detail=expert_sessions_data.get("error", "Unknown error"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting expert sessions data: {str(e)}")

@router.get("/api/expert/session-assessment/{session_id}")
def get_expert_session_assessment(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Get expert session assessment for admin view"""
    try:
        # Authenticate user
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        session_info = validate_session(x_session_id)
        current_user = get_user_by_email(session_info["user_id"])
        if not current_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Check if user is admin
        if current_user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Get expert session assessment
        assessment = get_expert_assessment_by_session(session_id)
        if not assessment:
            raise HTTPException(status_code=404, detail="Assessment not found")
        
        return {
            "success": True,
            "assessment": assessment
        }
        
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get expert session assessment: {str(e)}")

@router.get("/api/expert/assessment-status/{session_id}")
def get_expert_assessment_status(session_id: str, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Check if expert session assessment is ready"""
    try:
        # Authenticate user
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        session_info = validate_session(x_session_id)
        current_user = get_user_by_email(session_info["user_id"])
        if not current_user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Get session to verify ownership (admin or session owner can check)
        session = get_expert_session_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if user is admin or session owner
        if current_user["role"] != "admin" and session["user_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Check if assessment exists
        assessment = get_expert_assessment_by_session(session_id)
        is_ready = assessment is not None
        
        return {
            "success": True,
            "is_ready": is_ready,
            "assessment": assessment if is_ready else None
        }
        
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to check assessment status: {str(e)}")

@router.get("/api/admin/users")
def get_all_users(current_user: dict = Depends(get_current_user_from_header)):
    """Get all users for admin filtering"""
    try:
        # Check if user is admin
        if current_user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Get all users
        users_data = get_all_users_data()
        if users_data.get("success"):
            return {
                "success": True,
                "users": users_data["users"]
            }
        else:
            raise HTTPException(status_code=500, detail=users_data.get("error", "Unknown error"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting users data: {str(e)}")

@router.get("/api/session-transcript-data/{session_id}", response_model=SessionTranscriptResponse)
def get_session_transcript(session_id: str):
    """Get session transcript data"""
    try:
        session = get_session_by_id(session_id)
        if not session:
            return SessionTranscriptResponse(
                success=False,
                transcript=[]
            )
        
        transcript = session.get("transcript", [])
        
        # Format transcript with proper sender names
        formatted_transcript = []
        for message in transcript:
            # Get persona name from session
            persona_name = "Client"  # Default fallback
            if session.get('persona_id'):
                try:
                    persona = get_persona_by_id(session['persona_id'])
                    if persona and persona.get('persona_data'):
                        # Extract name from persona_data.parsed.name
                        parsed_data = persona.get('persona_data', {})
                        if isinstance(parsed_data, dict):
                            parsed = parsed_data.get('parsed', {})
                            if isinstance(parsed, dict):
                                persona_name = parsed.get('name', 'Client')
                        elif isinstance(parsed_data, str):
                            # If persona_data is a string, try to extract name using utility function
                            persona_name = extract_name_from_persona(parsed_data)
                except Exception as e:
                    logger.warning(f"Could not fetch persona name for session {session_id}: {str(e)}")
            
            # Format sender name
            sender_raw = message.get("sender", message.get("sender_name", "Unknown"))
            if sender_raw == 'user':
                sender_display = 'Expert'
            elif sender_raw == 'ai':
                sender_display = f'user({persona_name})'  # Use actual persona name with user() prefix
            else:
                sender_display = sender_raw  # Fallback to original sender
            
            # Create formatted message
            formatted_message = {
                "sender": sender_display,
                "original_sender": sender_raw,
                "content": message.get("content", ""),
                "timestamp": message.get("timestamp", "")
            }
            formatted_transcript.append(formatted_message)
        
        return SessionTranscriptResponse(
            success=True,
            transcript=formatted_transcript
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting transcript: {str(e)}")

@router.get("/api/session-persona-data/{session_id}", response_model=SessionPersonaResponse)
def get_session_persona(session_id: str):
    """Get session persona data"""
    try:
        session = get_session_by_id(session_id)
        if not session:
            return SessionPersonaResponse(
                success=False,
                persona={}
            )
        
        persona = get_persona_by_id(session["persona_id"])
        if not persona:
            return SessionPersonaResponse(
                success=False,
                persona={}
            )
        
        # Format persona data for frontend
        formatted_persona = {
            "id": persona["id"],
            "persona_name": persona.get("persona_data", {}).get("parsed", {}).get("name", "Client"),
            "content": persona.get("persona_data", {}).get("content", ""),
            "parsed": persona.get("persona_data", {}).get("parsed", {}),
            "category": persona.get("category", "Unknown"),
            "subcategory": persona.get("subcategory", "Unknown"),
            "created_at": persona.get("created_at"),
            "session_active": persona.get("persona_data", {}).get("session_active", False)
        }
        
        return SessionPersonaResponse(
            success=True,
            persona=formatted_persona
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting persona: {str(e)}")

@router.get("/api/session-assessment-data/{session_id}", response_model=AssessmentResponse)
def get_session_assessment_endpoint(session_id: str):
    """Get session assessment data with generation status"""
    try:
        # EXISTING: Get assessment data
        assessment = get_assessment_by_session(session_id)
        
        # ADD: Get session with generation_status
        session = get_session_with_status(session_id, is_expert=False)
        generation_status = session.get("generation_status", "pending") if session else "pending"
        
        if assessment:
            # EXISTING: Return assessment data
            return AssessmentResponse(
                success=True,
                message="Assessment retrieved successfully",
                assessment=assessment
            )
        else:
            # ENHANCED: Return status-based response
            if generation_status == "failed":
                return AssessmentResponse(
                    success=False,
                    message="Assessment generation failed. You can try generating it again.",
                    assessment=None
                )
            elif generation_status == "pending":
                return AssessmentResponse(
                    success=False,
                    message="Assessment is being generated. Please wait a few minutes.",
                    assessment=None
                )
            else:
                # EXISTING: No assessment found
                return AssessmentResponse(
                    success=False,
                    message="No assessment found for this session",
                    assessment=None
                )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting assessment: {str(e)}")

@router.get("/api/session-assessment-status/{session_id}", response_model=AssessmentStatusResponse)
def check_session_assessment_status(session_id: str):
    """Check if session has assessment"""
    try:
        assessment = get_assessment_by_session(session_id)
        if assessment:
            return AssessmentStatusResponse(success=True, has_assessment=True, message="Assessment found")
        else:
            return AssessmentStatusResponse(success=True, has_assessment=False, message="No assessment found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking assessment status: {str(e)}")

@router.post("/api/accept-session/{session_id}", response_model=AcceptRejectResponse)
def accept_session_endpoint(session_id: str, request: AcceptRejectRequest, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Accept a session"""
    try:
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        # Validate session
        logger.info(f"[ACCEPT_DEBUG] Validating session: {x_session_id}")
        session_info = validate_session(x_session_id)
        logger.info(f"[ACCEPT_DEBUG] Session validated, user_id: {session_info.get('user_id')}")
        
        user = get_user_by_email(session_info["user_id"])
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        logger.info(f"[ACCEPT_DEBUG] User found: {user.get('id')}")
        
        # Update session as accepted
        logger.info(f"[ACCEPT_DEBUG] Updating session {session_id} as accepted")
        result = update_session_accept(session_id, ", ".join(EMAIL_NOTIFICATION_RECIPIENTS))
        logger.info(f"[ACCEPT_DEBUG] Update result: {result}")
        if result["success"]:
            # Send acceptance email
            email_result = send_acceptance_email(request.candidate_name, request.candidate_email)
            if email_result["success"]:
                return AcceptRejectResponse(
                    success=True,
                    message="Session accepted and email sent successfully"
                )
            else:
                return AcceptRejectResponse(
                    success=True,
                    message="Session accepted but email failed to send"
                )
        else:
            return AcceptRejectResponse(
                success=False,
                message="Failed to accept session"
            )
            
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error accepting session: {str(e)}")

@router.post("/api/reject-session/{session_id}", response_model=AcceptRejectResponse)
def reject_session_endpoint(session_id: str, request: AcceptRejectRequest, x_session_id: str = Header(None, alias="X-Session-ID")):
    """Reject a session"""
    try:
        if not x_session_id:
            raise HTTPException(status_code=401, detail="Session ID required")
        
        # Validate session
        session_info = validate_session(x_session_id)
        user = get_user_by_email(session_info["user_id"])
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Update session as rejected
        result = update_session_reject(session_id, ", ".join(EMAIL_NOTIFICATION_RECIPIENTS))
        if result["success"]:
            # Send rejection email
            email_result = send_rejection_email(request.candidate_name, request.candidate_email)
            if email_result["success"]:
                return AcceptRejectResponse(
                    success=True,
                    message="Session rejected and email sent successfully"
                )
            else:
                return AcceptRejectResponse(
                    success=True,
                    message="Session rejected but email failed to send"
                )
        else:
            return AcceptRejectResponse(
                success=False,
                message="Failed to reject session"
            )
            
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error rejecting session: {str(e)}")

@router.post("/api/admin/update-email-config", response_model=EmailConfigResponse)
def update_email_config_endpoint(request: EmailConfigRequest, current_user: dict = Depends(get_current_user_from_header)):
    """Update email configuration"""
    try:
        # Check if config exists
        existing_config = get_email_config()
        if existing_config:
            result = update_email_config(request.smtp_username, request.smtp_password)
        else:
            result = create_email_config(request.smtp_username, request.smtp_password)
        
        if result["success"]:
            return EmailConfigResponse(
                success=True,
                message="Email configuration updated successfully",
                config=result["config"]
            )
        else:
            return EmailConfigResponse(
                success=False,
                message=result.get("error", "Failed to update email configuration")
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating email config: {str(e)}")

@router.get("/api/admin/email-config", response_model=EmailConfigResponse)
def get_email_config_endpoint(current_user: dict = Depends(get_current_user_from_header)):
    """Get email configuration"""
    try:
        config = get_email_config()
        if config:
            return EmailConfigResponse(
                success=True,
                config=config
            )
        else:
            return EmailConfigResponse(
                success=False,
                message="No email configuration found"
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting email config: {str(e)}")
'''

'''