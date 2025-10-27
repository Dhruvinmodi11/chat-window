"""
Business logic services for the Therapy Training Chat Application
"""

import threading
import time
from typing import Dict, Optional
from datetime import datetime

from config import logger, get_langchain_model, get_utc_isoformat
from database import (
    create_persona, get_personas_by_user, get_persona_by_id, update_persona_data, update_persona_status,
    create_session, get_active_sessions, update_session_status, get_session_by_id,
    create_assessment, get_assessment_by_session, get_email_config, update_generation_status,
    get_expert_session_by_id, get_expert_persona_by_id, get_expert_assessment_by_session,
    create_expert_assessment
)
from prompts import (
    build_persona_prompt, validate_persona_content, extract_persona_sections,
    build_chat_prompt, get_session_assessment_prompt, generate_dynamic_trigger_message,
    get_trigger_label
)
from utils import get_persona_categories, format_persona_response, format_chat_message, parse_assessment_response, extract_name_from_persona
from langchain_core.messages import SystemMessage, HumanMessage

import smtplib
from email.mime.text import MIMEText
from email.utils import formatdate


# =============================================================================
# CACHING SYSTEM
# =============================================================================

# Global cache for session data with metadata
session_data_cache: Dict[str, dict] = {}
CACHE_TTL = 3600  # 1 hour
MAX_CACHE_SIZE = 100  # Prevent memory bloat

# Notification email recipients (can be updated as needed)
EMAIL_NOTIFICATION_RECIPIENTS = ["experthiring@yourdost.com"]

def get_cached_session_data(session_id: str) -> Optional[dict]:
    """Get cached session data with TTL and size management"""
    logger.info(f"[CACHE] Checking cache for session {session_id}")
    
    if session_id not in session_data_cache:
        logger.info(f"[CACHE_MISS] Session {session_id} not in cache")
        return None
    
    cached_data = session_data_cache[session_id]
    current_time = time.time()
    
    # TTL check
    if current_time - cached_data['created_at'] > CACHE_TTL:
        del session_data_cache[session_id]
        logger.info(f"[CACHE_EXPIRED] Session {session_id} expired (TTL: {CACHE_TTL}s)")
        return None
    
    # Size management - remove oldest if cache is full
    if len(session_data_cache) > MAX_CACHE_SIZE:
        oldest_key = min(session_data_cache.keys(), 
                        key=lambda k: session_data_cache[k]['last_accessed'])
        del session_data_cache[oldest_key]
        logger.info(f"[CACHE_CLEANUP] Size limit reached - removed oldest entry: {oldest_key}")
    
    # Update access info
    cached_data['last_accessed'] = current_time
    cached_data['access_count'] += 1
    
    logger.info(f"[CACHE_HIT] Session {session_id} (access #{cached_data['access_count']}, age: {current_time - cached_data['created_at']:.1f}s)")
    return cached_data

def cache_session_data(session_id: str, session_data: dict, persona_data: dict):
    """Cache session data with comprehensive metadata"""
    cache_entry = {
        'session': session_data,
        'persona': persona_data,
        'created_at': time.time(),
        'last_accessed': time.time(),
        'access_count': 1,
        'user_id': session_data.get('user_id'),
        'persona_id': session_data.get('persona_id')
    }
    session_data_cache[session_id] = cache_entry
    
    logger.info(f"[CACHE_STORE] Cached data for session {session_id} (user: {cache_entry['user_id']}, persona: {cache_entry['persona_id']})")
    logger.info(f"[CACHE_STATS] Total cache entries: {len(session_data_cache)}")

def clear_session_cache(session_id: str):
    """Clear cache for a specific session (useful when session ends)"""
    if session_id in session_data_cache:
        del session_data_cache[session_id]
        logger.info(f"[CACHE_CLEAR] Cleared cache for session {session_id}")
        logger.info(f"[CACHE_STATS] Remaining cache entries: {len(session_data_cache)}")
    else:
        logger.info(f"[INFO] CACHE_CLEAR: No cache entry found for session {session_id}")

# =============================================================================
# PERSONA SERVICES
# =============================================================================

def generate_persona(category, subcategory, user_id):
    """Generate a new persona using LangChain with Portkey AI"""
    try:
        logger.info(f"Generating persona for category: {category}, subcategory: {subcategory}")
        
        # Build the persona generation prompt
        prompt = build_persona_prompt(category, subcategory)
        
        # Get LangChain model
        model, portkey_handler = get_langchain_model("persona")
        
        # Create messages for LangChain
        messages = [
            SystemMessage(content="You are an expert interviewer and persona creator. Generate realistic candidate personas for mock interview sessions."),
            HumanMessage(content=prompt)
        ]
        
        # Generate response using LangChain
        response = model.invoke(messages)
        persona_content = response.content
        
        logger.info("Persona generated successfully")
        
        # Validate persona content
        if not validate_persona_content(persona_content):
            logger.error("Generated persona content is invalid")
            return {"success": False, "message": "Generated persona content is invalid"}
        
        # Parse persona content
        parsed_persona = extract_persona_sections(persona_content)
        logger.info(f"[DEBUG] parsed_persona type: {type(parsed_persona)}")
        logger.info(f"[DEBUG] parsed_persona content: {parsed_persona}")
        
        # Create persona data
        persona_data = {
            "user_id": user_id,
            "category": category,
            "subcategory": subcategory,
            "persona_data": {
                "content": persona_content,
                "parsed": parsed_persona,
                "session_active": False
            },
            "created_at": get_utc_isoformat()
        }
        
        # Save to database
        saved_persona = create_persona(
            user_id=user_id,
            category=category,
            subcategory=subcategory,
            persona_data=persona_data["persona_data"],
            source="upskilling"
        )
        if not saved_persona.get("success", False):
            logger.error("Failed to save persona to database")
            return {"success": False, "message": "Failed to save persona to database"}
        
        # Get the actual persona ID from the database response
        actual_persona_id = saved_persona["persona"]["id"]
        logger.info(f"Persona saved successfully with ID: {actual_persona_id}")
        
        # Prepare response
        response_persona = {
            "id": actual_persona_id,
            "persona_name": parsed_persona.get('name', 'Unknown'),
            "content": persona_content,
            "parsed": parsed_persona,
            "category": category,
            "subcategory": subcategory
        }
        
        logger.info(f"[DEBUG] Response persona structure: {response_persona}")
        
        return {
            "success": True,
            "persona": response_persona
        }
        
    except Exception as e:
        logger.error(f"Error generating persona: {str(e)}")
        return {"success": False, "message": f"Error generating persona: {str(e)}"}

def get_user_personas(user_id):
    """Get all personas for a user"""
    try:
        personas = get_personas_by_user(user_id)
        
        # Format personas for frontend
        formatted_personas = []
        for persona in personas:
            formatted_personas.append(format_persona_response(persona))
        
        return formatted_personas
        
    except Exception as e:
        logger.error(f"Error getting user personas: {str(e)}")
        return []

def get_persona_categories_list():
    """Get available persona categories and subcategories"""
    return get_persona_categories()

# =============================================================================
# SESSION SERVICES
# =============================================================================

def start_therapy_session(persona_id, user_id):
    """Start an interview session with a persona"""
    try:
        logger.info(f"Starting interview session for persona: {persona_id}")
        
        # Get persona details
        persona = get_persona_by_id(persona_id)
        if not persona:
            return {"success": False, "message": "Persona not found"}
        
        # Check if there's already an active session for this user and persona
        active_sessions = get_active_sessions()
        existing_session = next((s for s in active_sessions if s.get("user_id") == user_id and s.get("persona_id") == persona_id), None)
        if existing_session:
            # Return the existing session instead of failing
            logger.info(f"Found existing active session: {existing_session['id']}")
            return {
                "success": True,
                "session_id": existing_session["id"],
                "persona": persona["persona_data"],
                "message": "Session already active - returning existing session"
            }
        
        # Create new session
        saved_session = create_session(user_id, persona_id)
        if not saved_session.get("success", False):
            logger.error(f"Failed to create session - response: {saved_session}")
            return {"success": False, "message": f"Failed to create session: {saved_session.get('error', 'Unknown error')}"}
        
        # Get the actual session ID from the database response
        actual_session_id = saved_session["session"]["id"]
        logger.info(f"Session created successfully with ID: {actual_session_id}")
        
        # Update persona as active
        persona_data = persona["persona_data"]
        persona_data["session_active"] = True
        persona_data["session_started_at"] = get_utc_isoformat()
        persona_data["session_id"] = actual_session_id
        
        update_persona_data(persona_id, persona_data)
        
        logger.info(f"Interview session started successfully: {actual_session_id}")
        
        return {
            "success": True,
            "persona": persona_data,
            "session_id": actual_session_id
        }
        
    except Exception as e:
        logger.error(f"Error starting interview session: {str(e)}")
        return {"success": False, "message": f"Error starting session: {str(e)}"}

def end_therapy_session(session_id, user_id, transcript, duration_minutes=None):
    """End an interview session and save transcript"""
    try:
        logger.info(f"Ending interview session: {session_id}")
        
        # Update session status
        session_updated = update_session_status(session_id, "completed", transcript, duration_minutes)
        if not session_updated:
            logger.error(f"Failed to update session status for session: {session_id}")
            return {"success": False, "message": "Failed to update session status. Please check your internet connection and try again."}
        
        # Get updated session data
        updated_session = get_session_by_id(session_id)
        if not updated_session:
            logger.error(f"Failed to retrieve updated session data for session: {session_id}")
            return {"success": False, "message": "Failed to retrieve session data after update."}
        
        # Get persona ID from session
        persona_id = updated_session["persona_id"]
        
        # Update persona as inactive using is_active column
        update_persona_status(persona_id, False)
        
        # Clear session cache since session has ended
        clear_session_cache(session_id)
        
        # Start background assessment generation
        assessment_thread = threading.Thread(
            target=generate_assessment_background,
            args=(session_id, user_id)
        )
        assessment_thread.daemon = True
        assessment_thread.start()
        
        logger.info(f"Interview session ended successfully: {session_id}")
        logger.info(f"Background assessment generation started for session: {session_id}")
        
        return {
            "success": True,
            "message": "Session ended successfully. Assessment is being generated in the background.",
            "transcript": transcript
        }
        
    except Exception as e:
        logger.error(f"Error ending interview session: {str(e)}")
        return {"success": False, "message": f"Error ending session: {str(e)}"}

def generate_assessment_background(session_id, user_id):
    """Generate assessment in background thread"""
    try:
        logger.info(f"Starting background assessment generation for session: {session_id}")
        
        # ADD: Update status to pending (if not already set)
        update_generation_status(session_id, 'pending', is_expert=False)
        
        # Generate assessment
        assessment_result = generate_session_assessment(session_id, user_id)
        
        if assessment_result.get("success"):
            # Save assessment to database
            assessment_data = assessment_result.get("assessment", {})
            overall_score = assessment_data.get("overall_score", 0)
            
            create_result = create_assessment(
                session_id=session_id,
                user_id=user_id,
                overall_score=overall_score,
                assessment_data=assessment_data
            )
            
            if create_result.get("success"):
                logger.info(f"Assessment generated and saved successfully for session: {session_id}")
            else:
                # ADD: Update status to failed
                update_generation_status(session_id, 'failed', is_expert=False)
                logger.error(f"Failed to save assessment for session {session_id}: {create_result.get('error')}")
        else:
            # ADD: Update status to failed
            update_generation_status(session_id, 'failed', is_expert=False)
            logger.error(f"Failed to generate assessment for session {session_id}: {assessment_result.get('message', 'Unknown error')}")
            
    except Exception as e:
        # ADD: Update status to failed
        update_generation_status(session_id, 'failed', is_expert=False)
        logger.error(f"Error in background assessment generation for session {session_id}: {str(e)}")

def generate_assessment_manual(session_id, user_id, is_expert=False):
    """Manually trigger assessment generation"""
    try:
        # Check if session exists and is completed
        if is_expert:
            session = get_expert_session_by_id(session_id)
        else:
            session = get_session_by_id(session_id)
            
        if not session:
            return {"success": False, "message": "Session not found"}
            
        if session.get("status") != "completed":
            return {"success": False, "message": "Session must be completed to generate assessment"}
            
        # Check if assessment already exists
        if is_expert:
            existing_assessment = get_expert_assessment_by_session(session_id)
        else:
            existing_assessment = get_assessment_by_session(session_id)
            
        if existing_assessment:
            return {"success": False, "message": "Assessment already exists"}
            
        # Update status to pending
        update_generation_status(session_id, 'pending', is_expert)
        
        # Generate assessment using existing functions
        if is_expert:
            assessment_result = generate_expert_session_assessment(session_id, user_id)
        else:
            assessment_result = generate_session_assessment(session_id, user_id)
            
        if assessment_result.get("success"):
            # Save assessment using existing functions
            assessment_data = assessment_result.get("assessment", {})
            overall_score = assessment_data.get("overall_score", 0)
            
            if is_expert:
                create_result = create_expert_assessment(
                    session_id=session_id,
                    overall_score=overall_score,
                    assessment_data=assessment_data
                )
            else:
                create_result = create_assessment(
                    session_id=session_id,
                    user_id=user_id,
                    overall_score=overall_score,
                    assessment_data=assessment_data
                )
                
            if create_result.get("success"):
                update_generation_status(session_id, 'completed', is_expert)
                return {"success": True, "message": "Assessment generated successfully"}
            else:
                update_generation_status(session_id, 'failed', is_expert)
                return {"success": False, "message": "Failed to save assessment"}
        else:
            update_generation_status(session_id, 'failed', is_expert)
            return {"success": False, "message": assessment_result.get("message", "Assessment generation failed")}
            
    except Exception as e:
        update_generation_status(session_id, 'failed', is_expert)
        logger.error(f"Error in manual assessment generation: {str(e)}")
        return {"success": False, "message": f"Assessment generation failed: {str(e)}"}

# =============================================================================
# CHAT SERVICES
# =============================================================================

def process_chat_message(message, session_id, user_id, minutes_remaining=None):
    """Process a chat message and generate AI response with intelligent caching"""
    start_time = time.time()
    logger.info(f"[CHAT_START] Processing message for session {session_id} (user: {user_id})")
    
    try:
        # Try to get cached session data first
        cached_data = get_cached_session_data(session_id)
        
        if cached_data:
            # Validate that session is still active
            cached_session = cached_data['session']
            if cached_session.get('status') == 'active':
                # Use cached data - no DB calls!
                session = cached_session
                persona = cached_data['persona']
                # Cache hit already logged in get_cached_session_data
            else:
                # Session status changed - refresh cache
                logger.info(f"Session {session_id} status changed - refreshing cache")
                session = get_session_by_id(session_id)
                if not session:
                    logger.error(f"Session not found for session_id: {session_id}, user_id: {user_id}")
                    return {"success": False, "message": "Session not found"}
                
                persona = get_persona_by_id(session["persona_id"])
                if not persona:
                    return {"success": False, "message": "Persona not found"}
                
                cache_session_data(session_id, session, persona)
        else:
            # Cache miss - fetch from DB and cache
            # Cache miss already logged in get_cached_session_data
            session = get_session_by_id(session_id)
            
            if not session:
                logger.error(f"Session not found for session_id: {session_id}, user_id: {user_id}")
                return {"success": False, "message": "Session not found"}
            
            persona_id = session["persona_id"]
            logger.info(f"Found session with persona_id: {persona_id}")
            
            # Get persona details
            persona = get_persona_by_id(persona_id)
            if not persona:
                return {"success": False, "message": "Persona not found"}
            
            # Cache the fetched data
            cache_session_data(session_id, session, persona)
        
        # Parse persona content
        parsed_persona = extract_persona_sections(persona["persona_data"]["content"])
        username = parsed_persona.get('name', 'Client')
        
        # Use timer-based approach instead of elapsed time calculation
        if minutes_remaining is not None:
            logger.info(f"Session timer: {minutes_remaining} minutes remaining")
        else:
            logger.warning("No minutes_remaining provided, using default elapsed time calculation")
            minutes_remaining = 35  # Default fallback
        
        # Build smart prompt with time-based context (convert to elapsed minutes for compatibility)
        elapsed_minutes = 35 - minutes_remaining
        smart_prompt, time_context = build_chat_prompt(parsed_persona, elapsed_minutes, message, username)
        
        # Log the session phase for debugging
        logger.info(f"Session phase: {time_context['phase']} at {elapsed_minutes:.1f} minutes elapsed ({minutes_remaining} remaining)")
        
        # Generate AI response
        ai_response = generate_ai_response(smart_prompt, username, time_context, session_id, user_id, minutes_remaining)
        if not ai_response:
            return {"success": False, "message": "Failed to generate AI response"}
        
        duration = time.time() - start_time
        logger.info(f"[CHAT_COMPLETE] Session {session_id} processed in {duration:.3f}s")
        
        return {
            "success": True,
            "response": ai_response,
            "session_id": session_id,
            "elapsed_minutes": elapsed_minutes,
            "minutes_remaining": minutes_remaining,
            "session_phase": time_context['phase']
        }
        
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[CHAT_ERROR] Session {session_id} failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "message": f"Error processing chat: {str(e)}"}

def generate_ai_response(smart_prompt, username, time_context, session_id, user_id, minutes_remaining=None):
    """Generate AI response using LangChain with Portkey AI"""
    try:
        logger.info(f"Generating AI response for persona: {username}")
        
        # Get LangChain model
        model, portkey_handler = get_langchain_model("chat")
        
        # Create messages for LangChain - using only smart_prompt (no system message)
        messages = [
            HumanMessage(content=smart_prompt)
        ]
        
        # Generate response using LangChain
        response = model.invoke(messages)
        ai_response = response.content
        
        logger.info("AI response generated successfully")
        
        return ai_response
        
    except Exception as e:
        logger.error(f"Error generating AI response: {str(e)}")
        return None

def get_session_chat_history(session_id):
    """Get chat history for a session from JSON transcript (admin-safe)"""
    try:
        # Admin-safe: fetch session without requiring user_id
        session = get_session_by_id(session_id)
        if not session or not session.get("transcript"):
            return []
        
        transcript = session["transcript"]
        
        # Get persona name from session
        persona_name = None
        if session.get('persona_id'):
            try:
                persona = get_persona_by_id(session['persona_id'])
                if persona and persona.get('persona_data'):
                    # Extract name from persona_data.parsed.name
                    parsed_data = persona.get('persona_data', {})
                    if isinstance(parsed_data, dict):
                        parsed = parsed_data.get('parsed', {})
                        if isinstance(parsed, dict):
                            persona_name = parsed.get('name', 'Expert')
                    elif isinstance(parsed_data, str):
                        # If persona_data is a string, try to extract name using utility function
                        persona_name = extract_name_from_persona(parsed_data)
            except Exception as e:
                logger.warning(f"Could not fetch persona name for session {session_id}: {str(e)}")
        
        # Normalize to a list of message dicts
        if isinstance(transcript, dict) and "messages" in transcript and isinstance(transcript["messages"], list):
            messages = transcript["messages"]
        elif isinstance(transcript, list):
            messages = transcript
        else:
            return []
        
        # Sort by timestamp if present
        try:
            messages = sorted(messages, key=lambda m: m.get("timestamp") or "")
        except Exception:
            pass
        
        formatted_messages = []
        for idx, message in enumerate(messages):
            # Use optimized role determination with persona name
            formatted_message = format_chat_message(message, idx, persona_name)
            formatted_messages.append(formatted_message)
        
        return formatted_messages
        
    except Exception as e:
        logger.error(f"Error getting chat history: {str(e)}")
        return []

# =============================================================================
# TRIGGER MESSAGE SERVICES
# =============================================================================

def generate_trigger_message(session_id, trigger_type, minutes_remaining):
    """Generate trigger message for a session"""
    try:
        logger.info(f"Generating trigger message for session: {session_id}, type: {trigger_type}")
        
        # Get session details
        session = get_session_by_id(session_id)
        if not session:
            return {"success": False, "message": "Session not found"}
        
        # Get persona details
        persona = get_persona_by_id(session["persona_id"])
        if not persona:
            return {"success": False, "message": "Persona not found"}
        
        # Parse persona content
        parsed_persona = extract_persona_sections(persona["persona_data"]["content"])
        
        # Create session context
        session_context = {
            "elapsed_minutes": 35 - minutes_remaining,
            "total_messages": 0,  # Could be calculated from transcript if needed
            "session_phase": "active_therapy"
        }
        
        # Generate trigger message
        trigger_message = generate_dynamic_trigger_message(trigger_type, parsed_persona, session_context)
        trigger_label = get_trigger_label(trigger_type)
        
        logger.info(f"Trigger message generated successfully: {trigger_label}")
        
        return {
            "success": True,
            "trigger_message": trigger_message,
            "trigger_label": trigger_label,
            "trigger_type": trigger_type
        }
        
    except Exception as e:
        logger.error(f"Error generating trigger message: {str(e)}")
        return {"success": False, "message": f"Error generating trigger message: {str(e)}"}

# =============================================================================
# ASSESSMENT SERVICES
# =============================================================================

def generate_expert_session_assessment(session_id, user_id):
    """Generate AI-powered assessment for an expert therapy session"""
    try:
        # Get expert session details with transcript
        session = get_expert_session_by_id(session_id)
        
        if not session:
            logger.error(f"Expert session not found: {session_id}")
            return {"success": False, "message": "Expert session not found"}
        
        # Get transcript from expert session
        transcript_data = session.get("transcript")
        if not transcript_data:
            logger.error(f"No transcript found for expert session: {session_id}")
            return {"success": False, "message": "No transcript found for expert session"}
        
        # Format transcript for assessment
        transcript = format_json_transcript(transcript_data, session_id)
        
        # Generate assessment using OpenAI
        assessment_result = call_openai_assessment(transcript, session_id, user_id)
        
        if not assessment_result["success"]:
            return assessment_result
        
        # Parse assessment results
        parsed_assessment = parse_assessment_response(assessment_result["response"])
        
        # Add metadata
        parsed_assessment["session_id"] = session_id
        parsed_assessment["user_id"] = user_id
        parsed_assessment["assessed_at"] = get_utc_isoformat()
        parsed_assessment["transcript_length"] = len(transcript)
        
        # Calculate message count correctly
        if isinstance(transcript_data, dict) and "messages" in transcript_data:
            parsed_assessment["message_count"] = len(transcript_data["messages"])
        elif isinstance(transcript_data, list):
            parsed_assessment["message_count"] = len(transcript_data)
        else:
            parsed_assessment["message_count"] = 0
        
        return {
            "success": True,
            "assessment": {
                "overall_score": parsed_assessment["overall_score"],
                "assessment_data": parsed_assessment,  # Use the entire parsed assessment as assessment_data
                "session_id": session_id,
                "user_id": user_id,
                "generated_at": get_utc_isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Error generating expert session assessment: {str(e)}")
        return {"success": False, "message": f"Assessment generation failed: {str(e)}"}

def generate_session_assessment(session_id, user_id):
    """Generate AI-powered assessment for a therapy session"""
    try:
        # Get session details with transcript
        session = get_session_by_id(session_id)
        
        if not session:
            logger.error(f"Session not found: {session_id}")
            return {"success": False, "message": "Session not found"}
        
        # Get transcript from session
        transcript_data = session.get("transcript")
        if not transcript_data:
            logger.error(f"No transcript found for session: {session_id}")
            return {"success": False, "message": "No transcript found for session"}
        
        # Format transcript for assessment
        transcript = format_json_transcript(transcript_data, session_id)
        
        # Generate assessment using OpenAI
        assessment_result = call_openai_assessment(transcript, session_id, user_id)
        
        if not assessment_result["success"]:
            return assessment_result
        
        # Parse assessment results
        
        parsed_assessment = parse_assessment_response(assessment_result["response"])
        
        # Add metadata
        parsed_assessment["session_id"] = session_id
        parsed_assessment["user_id"] = user_id
        parsed_assessment["assessed_at"] = get_utc_isoformat()
        parsed_assessment["transcript_length"] = len(transcript)
        
        # Calculate message count correctly
        if isinstance(transcript_data, dict) and "messages" in transcript_data:
            parsed_assessment["message_count"] = len(transcript_data["messages"])
        elif isinstance(transcript_data, list):
            parsed_assessment["message_count"] = len(transcript_data)
        else:
            parsed_assessment["message_count"] = 0
        
        return {
            "success": True,
            "assessment": parsed_assessment
        }
        
    except Exception as e:
        logger.error(f"Error generating session assessment: {str(e)}")
        return {"success": False, "message": f"Error generating assessment: {str(e)}"}

def format_json_transcript(transcript_data, session_id=None):
    """Format JSON transcript into a readable transcript for assessment"""
    transcript_lines = []
    
    # Handle different transcript formats
    if isinstance(transcript_data, list):
        messages = transcript_data
    elif isinstance(transcript_data, dict) and "messages" in transcript_data:
        messages = transcript_data["messages"]
    else:
        return "No valid transcript data found"
    
    # Get persona name from session if available
    persona_name = "Client"  # Default fallback
    if session_id:
        try:
            session = get_session_by_id(session_id)
            if session and session.get('persona_id'):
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
    
    for i, message in enumerate(messages):
        timestamp = message.get("timestamp", "")
        sender_raw = message.get("sender", message.get("sender_name", "Unknown"))
        content = message.get("content", "")
        
        # Map sender to proper labels
        if sender_raw == 'user':
            sender_display = 'Expert'
        elif sender_raw == 'ai':
            sender_display = f'user({persona_name})'  # Use actual persona name with user() prefix
        else:
            sender_display = sender_raw  # Fallback to original sender
        
        # Format timestamp if available
        if timestamp:
            try:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                time_str = dt.strftime("%H:%M:%S")
            except:
                time_str = ""
        else:
            time_str = ""
        
        if time_str:
            transcript_lines.append(f"[{time_str}] {sender_display}: {content}")
        else:
            transcript_lines.append(f"{sender_display}: {content}")
    
    return "\n".join(transcript_lines)

def call_openai_assessment(transcript, session_id, user_id):
    """Call LangChain with Portkey AI to generate session assessment"""
    try:
        # Get assessment prompt
        assessment_prompt = get_session_assessment_prompt(transcript)
        
        # Get LangChain model
        model, portkey_handler = get_langchain_model("assessment")
        
        # Create messages for LangChain
        messages = [
            SystemMessage(content="You are an expert therapy session evaluator. Provide detailed, constructive feedback on therapist performance."),
            HumanMessage(content=assessment_prompt)
        ]
        
        # Generate response using LangChain
        logger.info("Invoking LangChain model...")
        response = model.invoke(messages)
        assessment_text = response.content
        logger.info(f"Assessment generated successfully, length: {len(assessment_text)}")
        
        return {
            "success": True,
            "response": assessment_text
        }
        
    except Exception as e:
        logger.error(f"OpenAI API error in assessment: {str(e)}")
        return {"success": False, "message": f"OpenAI API error: {str(e)}"}

def get_session_assessment(session_id):
    """Get assessment for a session"""
    try:
        assessment = get_assessment_by_session(session_id)
        if assessment:
            return {
                "success": True,
                "has_assessment": True,
                "assessment": assessment
            }
        else:
            return {
                "success": True,
                "has_assessment": False,
                "assessment": None
            }
    except Exception as e:
        logger.error(f"Error getting session assessment: {str(e)}")
        return {"success": False, "message": f"Error getting assessment: {str(e)}"}

# =============================================================================
# EMAIL SERVICES
# =============================================================================

def send_acceptance_email(candidate_name, candidate_email):
    """Send acceptance email to internal hiring team"""
    try:
       

        # Fetch SMTP configuration from database
        config = get_email_config()
        if not config or not config.get("smtp_username") or not config.get("smtp_password"):
            logger.warning("[EMAIL] SMTP configuration missing; cannot send acceptance email")
            return {"success": False, "error": "SMTP configuration missing"}

        smtp_username = config["smtp_username"]
        smtp_password = config["smtp_password"]

        # Compose email
        subject = "Candidate Accepted"
        body = (
            f"Candidate has been accepted.\n\n"
            f"Name: {candidate_name}\n"
            f"Email: {candidate_email}\n"
        )

        msg = MIMEText(body, _charset="utf-8")
        msg["Subject"] = subject
        msg["From"] = smtp_username
        # Send to configured notification recipients
        msg["To"] = ", ".join(EMAIL_NOTIFICATION_RECIPIENTS)
        msg["Date"] = formatdate(localtime=True)

        # Send email via SMTP (TLS on port 587)
        logger.info("[EMAIL] Sending acceptance email via SMTP")
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_username, smtp_password)
            server.sendmail(smtp_username, EMAIL_NOTIFICATION_RECIPIENTS, msg.as_string())

        logger.info("[EMAIL_SUCCESS] Acceptance email sent")
        return {"success": True, "message": "Acceptance email sent"}
    except Exception as e:
        logger.error(f"Error sending acceptance email: {str(e)}")
        return {"success": False, "error": str(e)}

def send_rejection_email(candidate_name, candidate_email):
    """Send rejection email to internal hiring team"""
    try:
        
        config = get_email_config()
        if not config or not config.get("smtp_username") or not config.get("smtp_password"):
            logger.warning("[EMAIL] SMTP configuration missing; cannot send rejection email")
            return {"success": False, "error": "SMTP configuration missing"}

        smtp_username = config["smtp_username"]
        smtp_password = config["smtp_password"]

        subject = "Candidate Rejected"
        body = (
            f"Candidate has been rejected.\n\n"
            f"Name: {candidate_name}\n"
            f"Email: {candidate_email}\n"
        )

        msg = MIMEText(body, _charset="utf-8")
        msg["Subject"] = subject
        msg["From"] = smtp_username
        msg["To"] = ", ".join(EMAIL_NOTIFICATION_RECIPIENTS)
        msg["Date"] = formatdate(localtime=True)

        logger.info("[EMAIL] Sending rejection email via SMTP")
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_username, smtp_password)
            server.sendmail(smtp_username, EMAIL_NOTIFICATION_RECIPIENTS, msg.as_string())

        logger.info("[EMAIL_SUCCESS] Rejection email sent")
        return {"success": True, "message": "Rejection email sent"}
    except Exception as e:
        logger.error(f"Error sending rejection email: {str(e)}")
        return {"success": False, "error": str(e)}

def process_expert_chat_message(message, session_id, user_id, minutes_remaining=None):
    """Process a chat message for expert sessions using expert-specific logic"""
    start_time = time.time()
    logger.info(f"[EXPERT_CHAT_PROCESS] Processing expert message for session {session_id} (user: {user_id})")
    
    try:
        
        session = get_expert_session_by_id(session_id)
        if not session:
            logger.error(f"Expert session not found for session_id: {session_id}, user_id: {user_id}")
            return {"success": False, "message": "Expert session not found"}
        
        # Verify session belongs to user
        if session["user_id"] != user_id:
            logger.error(f"Expert session access denied for session_id: {session_id}, user_id: {user_id}")
            return {"success": False, "message": "Access denied"}
        
        # Get expert persona data
        persona = get_expert_persona_by_id(session["persona_id"])
        if not persona:
            logger.error(f"Expert persona not found for session_id: {session_id}")
            return {"success": False, "message": "Expert persona not found"}
        
        logger.info(f"[EXPERT_CHAT_PROCESS] Expert session and persona verified for session {session_id}")
        
        # Get existing chat history from session transcript
        existing_transcript = session.get("transcript", [])
        if not isinstance(existing_transcript, list):
            existing_transcript = []
        
        # Add user message to transcript
        user_message = {
            "role": "user",
            "content": message,
            "timestamp": get_utc_isoformat()
        }
        existing_transcript.append(user_message)
        
        # Parse expert persona content to match expected format
        parsed_persona = extract_persona_sections(persona["content"])
        
        # Calculate elapsed minutes (default to 5 minutes for expert sessions)
        elapsed_minutes = 5.0
        
        # Extract username from parsed persona
        username = parsed_persona.get('name', 'Client')
        
        # Build chat prompt using correct parameters
        smart_prompt, time_context = build_chat_prompt(
            parsed_persona, 
            elapsed_minutes, 
            message, 
            username
        )
        
        # Get LangChain model for chat
        model, portkey_handler = get_langchain_model("chat")
        
        # Create messages for LangChain (using smart_prompt from build_chat_prompt)
        messages = [
            HumanMessage(content=smart_prompt)
        ]
        
        # Generate AI response
        logger.info(f"[EXPERT_CHAT_PROCESS] Generating AI response for expert session {session_id}")
        response = model.invoke(messages)
        ai_response = response.content
        
        # Add AI response to transcript (for local tracking only)
        ai_message = {
            "role": "assistant", 
            "content": ai_response,
            "timestamp": get_utc_isoformat()
        }
        existing_transcript.append(ai_message)
        
        # Note: Transcript will be saved when session ends, not in real-time
        # No need to update session transcript during chat
        
        duration = time.time() - start_time
        logger.info(f"[EXPERT_CHAT_PROCESS] Expert chat processing completed in {duration:.3f}s for session {session_id}")
        
        return {
            "success": True,
            "response": ai_response,
            "session_id": session_id,
            "elapsed_minutes": elapsed_minutes,
            "minutes_remaining": minutes_remaining,
            "session_phase": time_context.get('phase', 'active')
        }
        
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[EXPERT_CHAT_PROCESS] Error processing expert chat message in {duration:.3f}s: {str(e)}")
        return {"success": False, "message": f"Error processing message: {str(e)}"}
