"""
Database operations for the Therapy Training Chat Application
All database queries and operations using simple SQL

REFACTORED VERSION - Uses utility functions to reduce code duplication
"""

import logging
import time
import uuid

from config import supabase_client, get_utc_now, get_utc_isoformat
from database_utils import escape_sql_string, parse_iso_timestamp

logger = logging.getLogger(__name__)

# =============================================================================
# USER OPERATIONS
# =============================================================================

def create_user(email, first_name, last_name, role, password, user_id=None):
    """Create a new user"""
    start_time = time.time()
    # # logger.info(f"[DB_OP] create_user(email={email}, role={role})")

    try:
        # Use Supabase's direct table insertion
        user_data = {
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
            "role": role,
            "password": password
        }
        
        if user_id:
            user_data["id"] = user_id

        response = supabase_client.table("users").insert(user_data).execute()

        duration = time.time() - start_time
        if response.data:
            # # logger.info(f"[SUCCESS] DB_OP: create_user completed in {duration:.3f}s - User created: {response.data[0]['id']}")
            return {"success": True, "user": response.data[0]}
        logger.warning(f"[WARNING] DB_OP: create_user completed in {duration:.3f}s - No data returned")
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: create_user failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}

def get_user_by_email(email):
    """Get user by email"""
    start_time = time.time()
    # # logger.info(f"🔍 DB_OP: get_user_by_email(email={email})")

    try:
        escaped_email = escape_sql_string(email)
        query = f"SELECT * FROM users WHERE email = '{escaped_email}'"
        # logger.info(f"[SQL] {query}")

        response = supabase_client.rpc("execute_sql", {
            "query": query
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # # logger.info(f"[SUCCESS] DB_OP: get_user_by_email completed in {duration:.3f}s - User found: {response.data[0]['id']}")
            return response.data[0]
        else:
            # # logger.info(f"[INFO] DB_OP: get_user_by_email completed in {duration:.3f}s - No user found")
            return None
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_user_by_email failed in {duration:.3f}s - Error: {str(e)}")
        return None

def get_user_by_id(user_id):
    """Get user by ID"""
    try:
        escaped_user_id = escape_sql_string(user_id)
        response = supabase_client.rpc("execute_sql", {
            "query": f"SELECT * FROM users WHERE id = '{escaped_user_id}'"
        }).execute()
        return response.data[0] if response.data else None
    except Exception as e:
        logger.error(f"Error getting user by ID: {str(e)}")
        return None

def get_all_users():
    """Get all users"""
    try:
        response = supabase_client.rpc("execute_sql", {
            "query": "SELECT * FROM users ORDER BY created_at DESC"
        }).execute()
        return response.data if response.data else []
    except Exception as e:
        logger.error(f"Error getting all users: {str(e)}")
        return []

def authenticate_user(email, password):
    """Authenticate user with email and password"""
    try:
        escaped_email = escape_sql_string(email)
        escaped_password = escape_sql_string(password)
        
        response = supabase_client.rpc("execute_sql", {
            "query": f"SELECT * FROM users WHERE email = '{escaped_email}' AND password = '{escaped_password}'"
        }).execute()
        
        if response.data and len(response.data) > 0:
            return response.data[0]
        return None
    except Exception as e:
        logger.error(f"Error authenticating user: {str(e)}")
        return None

def get_user_role(email):
    """Get user role by email"""
    try:
        escaped_email = escape_sql_string(email)
        response = supabase_client.rpc("execute_sql", {
            "query": f"SELECT role FROM users WHERE email = '{escaped_email}'"
        }).execute()
        
        if response.data and len(response.data) > 0:
            return response.data[0]["role"]
        return None
    except Exception as e:
        logger.error(f"Error getting user role: {str(e)}")
        return None

# =============================================================================
# PERSONA OPERATIONS
# =============================================================================

def create_persona(user_id, category, subcategory, persona_data, source):
    """Create a new persona"""
    try:
        # DEBUG: Log the input data
        # logger.info(f"[DEBUG] user_id: {user_id}")
        # logger.info(f"[DEBUG] category: {category}")
        # logger.info(f"[DEBUG] subcategory: {subcategory}")
        # logger.info(f"[DEBUG] source: {source}")
        # logger.info(f"[DEBUG] persona_data type: {type(persona_data)}")
        # logger.info(f"[DEBUG] persona_data preview: {str(persona_data)[:100]}...")

        # Use Supabase's direct table insertion for proper JSON handling
        response = supabase_client.table("personas").insert({
            "user_id": user_id,
            "category": category,
            "subcategory": subcategory,
            "persona_data": persona_data,  # Let Supabase handle JSON conversion
            "source": source,
            "is_active": True
        }).execute()

        if response.data and len(response.data) > 0:
            logger.info(f"[SUCCESS] Persona created with ID: {response.data[0]['id']}")
            return {"success": True, "persona": response.data[0]}
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        logger.error(f"Error creating persona: {str(e)}")
        return {"success": False, "error": str(e)}

def get_persona_by_id(persona_id):
    """Get persona by ID"""
    start_time = time.time()
    # # logger.info(f"🔍 DB_OP: get_persona_by_id(persona_id={persona_id})")

    try:
        escaped_persona_id = escape_sql_string(persona_id)
        query = f"SELECT * FROM personas WHERE id = '{escaped_persona_id}'"
        # logger.info(f"[SQL] {query}")

        response = supabase_client.rpc("execute_sql", {
            "query": query
        }).execute()

        duration = time.time() - start_time
        if response.data:
        # # logger.info(f"[SUCCESS] DB_OP: get_persona_by_id completed in {duration:.3f}s - Persona found: {response.data[0]['category']}")
            return response.data[0]
        else:
            # logger.info(f"[INFO] DB_OP: get_persona_by_id completed in {duration:.3f}s - No persona found")
            return None
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_persona_by_id failed in {duration:.3f}s - Error: {str(e)}")
        return None

def get_personas_by_user(user_id):
    """Get personas by user ID"""
    try:
        escaped_user_id = escape_sql_string(user_id)
        response = supabase_client.rpc("execute_sql", {
            "query": f"SELECT * FROM personas WHERE user_id = '{escaped_user_id}' AND is_active = true ORDER BY created_at DESC"
        }).execute()
        return response.data if response.data else []
    except Exception as e:
        logger.error(f"Error getting personas by user: {str(e)}")
        return []

def update_persona_data(persona_id, persona_data):
    """Update persona data for normal personas"""
    try:
        response = supabase_client.table("personas").update({
            "persona_data": persona_data,
            "updated_at": get_utc_isoformat()
        }).eq("id", persona_id).execute()
        return bool(response.data)
    except Exception as e:
        logger.error(f"Error updating persona data: {str(e)}")
        return False

def update_persona_status(persona_id, is_active):
    """Update persona is_active status"""
    try:
        response = supabase_client.table("personas").update({
            "is_active": is_active,
            "updated_at": get_utc_isoformat()
        }).eq("id", persona_id).execute()
        return bool(response.data)
    except Exception as e:
        logger.error(f"Error updating persona status: {str(e)}")
        return False

# =============================================================================
# SESSION OPERATIONS
# =============================================================================

def create_session(user_id, persona_id):
    """Create a new therapy session"""
    try:
        # Generate UUID for session ID
        session_id = str(uuid.uuid4())
        
        logger.info(f"[DEBUG] Creating session with ID: {session_id}")
        logger.info(f"[DEBUG] user_id: {user_id}")
        logger.info(f"[DEBUG] persona_id: {persona_id}")

        # Use Supabase's direct table insertion
        response = supabase_client.table("therapy_sessions").insert({
            "id": session_id,
            "user_id": user_id,
            "persona_id": persona_id,
            "status": "active"
        }).execute()

        if response.data and len(response.data) > 0:
            logger.info(f"[SUCCESS] Session created successfully: {response.data[0]}")
            return {"success": True, "session": response.data[0]}
        logger.error(f"[ERROR] No data returned from session creation")
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        logger.error(f"Error creating session: {str(e)}")
        return {"success": False, "error": str(e)}

def get_session_by_id(session_id):
    """Get session by ID"""
    start_time = time.time()
    # logger.info(f"🔍 DB_OP: get_session_by_id(session_id={session_id})")

    try:
        escaped_session_id = escape_sql_string(session_id)
        query = f"SELECT * FROM therapy_sessions WHERE id = '{escaped_session_id}'"
        # logger.info(f"[SQL] {query}")

        response = supabase_client.rpc("execute_sql", {
            "query": query
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: get_session_by_id completed in {duration:.3f}s - Session found: {response.data[0]['status']}")
            return response.data[0]
        else:
            # logger.info(f"[INFO] DB_OP: get_session_by_id completed in {duration:.3f}s - No session found")
            return None
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_session_by_id failed in {duration:.3f}s - Error: {str(e)}")
        return None

def get_sessions_by_user(user_id):
    """Get sessions by user ID"""
    try:
        escaped_user_id = escape_sql_string(user_id)
        response = supabase_client.rpc("execute_sql", {
            "query": f"SELECT * FROM therapy_sessions WHERE user_id = '{escaped_user_id}' ORDER BY created_at DESC"
        }).execute()
        return response.data if response.data else []
    except Exception as e:
        logger.error(f"Error getting sessions by user: {str(e)}")
        return []

def get_all_sessions():
    """Get all sessions"""
    try:
        response = supabase_client.rpc("execute_sql", {
            "query": """
                SELECT
                    ts.*,
                    u.email,
                    u.first_name,
                    u.last_name
                FROM therapy_sessions ts
                LEFT JOIN users u ON ts.user_id = u.id
                ORDER BY ts.created_at DESC
            """
        }).execute()
        return response.data if response.data else []
    except Exception as e:
        logger.error(f"Error getting all sessions: {str(e)}")
        return []

def update_session_status(session_id, status, transcript=None, duration_minutes=None):
    """Update session status"""
    try:
        session = get_session_by_id(session_id)
        if not session:
            logger.error(f"Session {session_id} not found in database")
            return False

        # Use provided duration or calculate if session is being ended
        if duration_minutes is None and status != "active":
            # Fallback: calculate duration from timestamps
            start_time_field = session.get('started_at') or session.get('created_at')
            if start_time_field:
                try:
                    # Use utility function for timestamp parsing
                    start_time = parse_iso_timestamp(start_time_field)
                    end_time = get_utc_now()
                    duration_minutes = int((end_time - start_time).total_seconds() / 60)
                except Exception as e:
                    logger.error(f"Error calculating duration for session {session_id}: {str(e)}")
                    duration_minutes = None

        # Build update data
        update_data = {
            "status": status,
            "updated_at": get_utc_isoformat()
        }

        # ADD: Set generation_status based on status
        if status == 'completed':
            update_data["generation_status"] = 'pending'  # Assessment will be generated
        elif status == 'active':
            update_data["generation_status"] = None  # No assessment needed for active sessions

        if transcript:
            update_data["transcript"] = transcript

        if status != "active":
            if duration_minutes:
                update_data["duration_minutes"] = duration_minutes
            update_data["ended_at"] = get_utc_isoformat()

        # Use Supabase's direct table update
        response = supabase_client.table("therapy_sessions").update(update_data).eq("id", session_id).execute()

        if response.data:
            logger.info(f"[SUCCESS] Session {session_id} updated successfully")
            return True
        else:
            logger.error(f"Failed to update session {session_id} - no data returned from Supabase")
            return False
    except Exception as e:
        logger.error(f"Error updating session status: {str(e)}")
        return False

def start_session_timer(session_id):
    """Start session timer by setting started_at timestamp"""
    try:
        session = get_session_by_id(session_id)
        if not session:
            logger.error(f"Session {session_id} not found in database")
            return False

        if session.get('started_at'):
            return True

        response = supabase_client.table("therapy_sessions").update({
            "started_at": get_utc_isoformat(),
            "updated_at": get_utc_isoformat()
        }).eq("id", session_id).execute()

        if response.data:
            return True
        else:
            logger.error(f"Failed to start timer for session {session_id} - no data returned from Supabase")
            return False
    except Exception as e:
        logger.error(f"Error starting session timer: {str(e)}")
        return False

def get_active_sessions():
    """Get all active sessions"""
    try:
        response = supabase_client.rpc("execute_sql", {
            "query": "SELECT * FROM therapy_sessions WHERE status = 'active'"
        }).execute()
        return response.data if response.data else []
    except Exception as e:
        logger.error(f"Error getting active sessions: {str(e)}")
        return []

# =============================================================================
# ASSESSMENT OPERATIONS
# =============================================================================

def create_assessment(session_id, user_id, overall_score, assessment_data):
    """Create a new session assessment"""
    try:
        # Use Supabase's direct table upsert
        response = supabase_client.table("session_assessments").upsert({
            "session_id": session_id,
            "user_id": user_id,
            "overall_score": overall_score,
            "assessment_data": assessment_data
        }).execute()

        if response.data:
            # ADD: Update generation_status to completed
            update_generation_status(session_id, 'completed', is_expert=False)
            logger.info(f"[SUCCESS] Assessment created/updated for session {session_id}")
            return {"success": True, "assessment": response.data[0], "assessment_id": response.data[0].get("id")}
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        # ADD: Update generation_status to failed
        update_generation_status(session_id, 'failed', is_expert=False)
        logger.error(f"Error creating assessment: {str(e)}")
        return {"success": False, "error": str(e)}

def get_assessment_by_session(session_id):
    """Get assessment by session ID"""
    try:
        escaped_session_id = escape_sql_string(session_id)
        response = supabase_client.rpc("execute_sql", {
            "query": f"SELECT * FROM session_assessments WHERE session_id = '{escaped_session_id}'"
        }).execute()
        if response.data and len(response.data) > 0:
            return response.data[0]
        else:
            logger.info(f"No assessment found for session {session_id}")
            return None
    except Exception as e:
        logger.error(f"Error getting assessment by session {session_id}: {str(e)}")
        return None

# =============================================================================
# DASHBOARD OPERATIONS
# =============================================================================

def get_dashboard_data():
    """Get comprehensive dashboard data"""
    try:
        sessions_response = supabase_client.rpc("execute_sql", {
            "query": """
                SELECT
                    ts.*,
                    CONCAT(u.first_name, ' ', u.last_name) as user_name,
                    u.email as user_email,
                    p.category,
                    p.subcategory,
                    p.source,
                    sa.overall_score
                FROM therapy_sessions ts
                LEFT JOIN users u ON ts.user_id = u.id
                LEFT JOIN personas p ON ts.persona_id = p.id
                LEFT JOIN session_assessments sa ON ts.id = sa.session_id
                ORDER BY ts.created_at DESC
            """
        }).execute()

        sessions = sessions_response.data if sessions_response.data else []

        # Process sessions data
        processed_sessions = []
        for session in sessions:
            user_name = session.get('user_name', 'Unknown')
            user_email = session.get('user_email', 'Unknown')
            category = session.get('category', 'Unknown')
            subcategory = session.get('subcategory', 'Unknown')
            source = session.get('source', 'Unknown')
            overall_score = session.get('overall_score')
            has_assessment = overall_score is not None

            # Use database duration_minutes directly (don't calculate from timestamps)
            duration_minutes = session.get('duration_minutes')

            processed_session = {
                "id": session['id'],
                "user_name": user_name,
                "user_email": user_email,
                "category": category,
                "subcategory": subcategory,
                "source": source,
                "status": session['status'],
                "duration_minutes": duration_minutes,
                "has_assessment": has_assessment,
                "overall_score": overall_score,
                "created_at": session['created_at'],
                "ended_at": session.get('ended_at'),
                "transcript": session.get('transcript', []),
                "accept": session.get('accept', 0),
                "reject": session.get('reject', 0),
                "notification_email": session.get('notification_email', ''),
                "decision_date": session.get('decision_date', '')
            }
            processed_sessions.append(processed_session)

        return {
            "success": True,
            "sessions": processed_sessions,
            "total_sessions": len(processed_sessions),
            "completed_sessions": len([s for s in processed_sessions if s['status'] == 'completed']),
            "active_sessions": len([s for s in processed_sessions if s['status'] == 'active']),
            "assessed_sessions": len([s for s in processed_sessions if s['has_assessment']])
        }

    except Exception as e:
        logger.error(f"Error getting dashboard data: {str(e)}")
        return {"success": False, "error": str(e)}

def get_expert_dashboard_data():
    """Get expert sessions data for admin view"""
    try:
        # Get all expert sessions with user and persona information
        response = supabase_client.rpc("execute_sql", {
            "query": """
                SELECT
                    ets.*,
                    CONCAT(u.first_name, ' ', u.last_name) as user_name,
                    u.email as user_email,
                    ep.name as persona_name,
                    ep.category,
                    ep.subcategory,
                    esa.overall_score
                FROM expert_therapy_sessions ets
                LEFT JOIN users u ON ets.user_id = u.id
                LEFT JOIN expert_personas ep ON ets.persona_id = ep.id
                LEFT JOIN expert_session_assessments esa ON ets.id = esa.session_id
                ORDER BY ets.started_at DESC
            """
        }).execute()

        sessions = response.data if response.data else []

        # Process expert sessions data
        processed_sessions = []
        for session in sessions:
            user_name = session.get('user_name', 'Unknown')
            user_email = session.get('user_email', 'Unknown')
            persona_name = session.get('persona_name', 'Unknown Persona')
            category = session.get('category', 'Unknown')
            subcategory = session.get('subcategory', 'Unknown')
            overall_score = session.get('overall_score')
            has_assessment = overall_score is not None

            # Use database duration_minutes directly (don't calculate from timestamps)
            duration_minutes = session.get('duration_minutes')

            processed_session = {
                "id": session['id'],
                "user_id": session['user_id'],  # Add user_id for filtering
                "user_name": user_name,
                "user_email": user_email,
                "persona_name": persona_name,
                "category": category,
                "subcategory": subcategory,
                "status": session['status'],
                "duration_minutes": duration_minutes,
                "has_assessment": has_assessment,
                "overall_score": overall_score,
                "created_at": session.get('started_at'),  # Use started_at as created_at for display
                "started_at": session.get('started_at'),
                "ended_at": session.get('ended_at'),
                "transcript": session.get('transcript', [])
            }
            processed_sessions.append(processed_session)

        return {
            "success": True,
            "sessions": processed_sessions,
            "total_sessions": len(processed_sessions),
            "completed_sessions": len([s for s in processed_sessions if s['status'] == 'completed']),
            "active_sessions": len([s for s in processed_sessions if s['status'] == 'active']),
            "assessed_sessions": len([s for s in processed_sessions if s['has_assessment']])
        }

    except Exception as e:
        logger.error(f"Error getting expert dashboard data: {str(e)}")
        return {"success": False, "error": str(e)}

def get_all_users_data():
    """Get all users data for admin filtering"""
    try:
        # Get only expert users
        response = supabase_client.rpc("execute_sql", {
            "query": """
                SELECT 
                    id,
                    email,
                    first_name,
                    last_name,
                    role,
                    created_at
                FROM users
                WHERE role = 'expert'
                ORDER BY first_name, last_name
            """
        }).execute()

        users = response.data if response.data else []

        # Process users data
        processed_users = []
        for user in users:
            processed_user = {
                "id": user['id'],
                "email": user['email'],
                "first_name": user.get('first_name', ''),
                "last_name": user.get('last_name', ''),
                "full_name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() or 'Unknown User',
                "role": user['role'],
                "created_at": user['created_at']
            }
            processed_users.append(processed_user)

        return {
            "success": True,
            "users": processed_users
        }

    except Exception as e:
        logger.error(f"Error getting all users data: {str(e)}")
        return {"success": False, "error": str(e)}

def get_session_with_assessment(session_id):
    """Get session with assessment data for admin dashboard"""
    try:
        escaped_session_id = escape_sql_string(session_id)
        response = supabase_client.rpc("execute_sql", {
            "query": f"""
                SELECT
                    ts.*,
                    CONCAT(u.first_name, ' ', u.last_name) as user_name,
                    u.email as user_email,
                    p.category,
                    p.subcategory,
                    p.source,
                    sa.overall_score
                FROM therapy_sessions ts
                LEFT JOIN users u ON ts.user_id = u.id
                LEFT JOIN personas p ON ts.persona_id = p.id
                LEFT JOIN session_assessments sa ON ts.id = sa.session_id
                WHERE ts.id = '{escaped_session_id}'
            """
        }).execute()

        if not response.data:
            return None

        session = response.data[0]

        user_name = session.get('user_name', 'Unknown')
        user_email = session.get('user_email', 'Unknown')
        category = session.get('category', 'Unknown')
        subcategory = session.get('subcategory', 'Unknown')
        source = session.get('source', 'Unknown')
        overall_score = session.get('overall_score')
        has_assessment = overall_score is not None

        # Use database duration_minutes directly (don't calculate from timestamps)
        duration_minutes = session.get('duration_minutes')

        return {
            "id": session['id'],
            "user_name": user_name,
            "user_email": user_email,
            "category": category,
            "subcategory": subcategory,
            "source": source,
            "status": session['status'],
            "duration_minutes": duration_minutes,
            "has_assessment": has_assessment,
            "overall_score": overall_score,
            "created_at": session['created_at'],
            "ended_at": session.get('ended_at'),
            "transcript": session.get('transcript', [])
        }

    except Exception as e:
        logger.error(f"Error getting session with assessment: {str(e)}")
        return None

# =============================================================================
# EMAIL CONFIG OPERATIONS
# =============================================================================

def get_email_config():
    """Get active email configuration"""
    try:
        response = supabase_client.rpc("execute_sql", {
            "query": "SELECT * FROM email_config WHERE is_active = true LIMIT 1"
        }).execute()
        return response.data[0] if response.data else None
    except Exception as e:
        logger.error(f"Error getting email config: {str(e)}")
        return None

def update_email_config(smtp_username, smtp_password):
    """Update email configuration"""
    try:
        # Escape single quotes to avoid SQL syntax errors
        safe_username = escape_sql_string(smtp_username)
        safe_password = escape_sql_string(smtp_password)

        ist_now = get_utc_isoformat()

        # Append-only flow: deactivate existing active row, insert new active row, return the inserted row
        query = f"""
            BEGIN;
            UPDATE email_config
            SET is_active = false, updated_at = '{ist_now}'
            WHERE is_active = true;
            INSERT INTO email_config (
                smtp_server, smtp_port, smtp_username, smtp_password, from_name, is_active, created_at, updated_at
            ) VALUES (
                'smtp.gmail.com', 587, '{safe_username}', '{safe_password}', 'Clinical Team', true, '{ist_now}', '{ist_now}'
            )
            RETURNING *;
            COMMIT;
        """

        response = supabase_client.rpc("execute_sql", {"query": query}).execute()
        if response.data:
            # The INSERT .. RETURNING result should be present as the final statement result
            return {"success": True, "config": response.data[0]}
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        logger.error(f"Error updating email config: {str(e)}")
        return {"success": False, "error": str(e)}

def create_email_config(smtp_username, smtp_password):
    """Create new email configuration"""
    try:
        safe_username = escape_sql_string(smtp_username)
        safe_password = escape_sql_string(smtp_password)

        response = supabase_client.rpc("execute_sql", {
            "query": f"INSERT INTO email_config (smtp_server, smtp_port, smtp_username, smtp_password, from_name, is_active) VALUES ('smtp.gmail.com', 587, '{safe_username}', '{safe_password}', 'Clinical Team', true)"
        }).execute()
        if response.data:
            return {"success": True, "config": response.data[0]}
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        logger.error(f"Error creating email config: {str(e)}")
        return {"success": False, "error": str(e)}

# =============================================================================
# SESSION ACCEPT/REJECT OPERATIONS
# =============================================================================

def update_session_accept(session_id, notification_email):
    """Update session as accepted"""
    try:
        logger.info(f"[UPDATE_ACCEPT_DEBUG] Starting update for session {session_id}")

        escaped_session_id = escape_sql_string(session_id)
        escaped_email = escape_sql_string(notification_email)

        update_data = {
            "accept": 1,
            "reject": 0,
            "notification_email": notification_email,
            "decision_date": get_utc_isoformat(),
            "updated_at": get_utc_isoformat()
        }
        logger.info(f"[UPDATE_ACCEPT_DEBUG] Update data: {update_data}")

        response = supabase_client.rpc("execute_sql", {
            "query": f"UPDATE therapy_sessions SET accept = 1, reject = 0, notification_email = '{escaped_email}', decision_date = '{get_utc_isoformat()}', updated_at = '{get_utc_isoformat()}' WHERE id = '{escaped_session_id}'"
        }).execute()
        logger.info(f"[UPDATE_ACCEPT_DEBUG] Supabase response: {response}")

        if response.data:
            logger.info(f"[UPDATE_ACCEPT_DEBUG] Success: updated session")
            return {"success": True, "session": response.data[0]}
        logger.warning(f"[UPDATE_ACCEPT_DEBUG] No data returned from update")
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        logger.error(f"[UPDATE_ACCEPT_DEBUG] Exception in update_session_accept: {str(e)}")
        return {"success": False, "error": str(e)}

def update_session_reject(session_id, notification_email):
    """Update session as rejected"""
    try:
        escaped_session_id = escape_sql_string(session_id)
        escaped_email = escape_sql_string(notification_email)

        response = supabase_client.rpc("execute_sql", {
            "query": f"UPDATE therapy_sessions SET accept = 0, reject = 1, notification_email = '{escaped_email}', decision_date = '{get_utc_isoformat()}', updated_at = '{get_utc_isoformat()}' WHERE id = '{escaped_session_id}'"
        }).execute()
        if response.data:
            return {"success": True, "session": response.data[0]}
        return {"success": False, "error": "No data returned"}
    except Exception as e:
        logger.error(f"Error updating session reject: {str(e)}")
        return {"success": False, "error": str(e)}

# =============================================================================
# BACKUP OPERATIONS
# =============================================================================

def create_session_backup(session_id, transcript, message_count, backup_timestamp):
    """Create a session backup in the database"""
    start_time = time.time()
    # logger.info(f"[DB_OP] create_session_backup(session_id={session_id}, message_count={message_count})")

    try:
        # First, check if session exists and is active
        escaped_session_id = escape_sql_string(session_id)
        session_check_query = f"SELECT id, status FROM therapy_sessions WHERE id = '{escaped_session_id}'"
        logger.info(f"[SQL] {session_check_query}")
        session_response = supabase_client.rpc("execute_sql", {"query": session_check_query}).execute()

        if not session_response.data:
            logger.warning(f"[WARNING] DB_OP: create_session_backup - Session {session_id} not found")
            return {"success": False, "error": "Session not found"}

        session_status = session_response.data[0].get('status')
        if session_status != 'active':
            logger.warning(f"[WARNING] DB_OP: create_session_backup - Session {session_id} is not active (status: {session_status})")
            return {"success": False, "error": f"Session is not active (status: {session_status})"}

        # Create backup record
        backup_id = str(uuid.uuid4())
        
        logger.info(f"[SQL] UPSERT session_backups for session {session_id}")

        # Use Supabase's direct table upsert
        response = supabase_client.table("session_backups").upsert({
            "id": backup_id,
            "session_id": session_id,
            "backup_transcript": transcript,
            "message_count": message_count,
            "backup_timestamp": backup_timestamp
        }).execute()

        duration = time.time() - start_time
        if response.data:
            backup_id = response.data[0]['id'] if 'id' in response.data[0] else 'upserted'
            # logger.info(f"[SUCCESS] DB_OP: create_session_backup completed in {duration:.3f}s - Backup created/updated: {backup_id}")
            return {"success": True, "backup_id": backup_id, "message": "Backup created successfully"}

        logger.warning(f"[WARNING] DB_OP: create_session_backup completed in {duration:.3f}s - No data returned")
        return {"success": False, "error": "No data returned"}

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: create_session_backup failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}



# =============================================================================
# ASSESSMENT STATUS TRACKING FUNCTIONS
# =============================================================================

def update_generation_status(session_id, status, is_expert=False):
    """Update generation_status for a session"""
    try:
        table_name = "expert_therapy_sessions" if is_expert else "therapy_sessions"
        
        if is_expert:
            response = supabase_client.table("expert_therapy_sessions").update({
                "generation_status": status
            }).eq("id", session_id).execute()
        else:
            response = supabase_client.table("therapy_sessions").update({
                "generation_status": status
            }).eq("id", session_id).execute()
        
        logger.info(f"Updated generation_status to '{status}' for session {session_id}")
        return {"success": True}
        
    except Exception as e:
        logger.error(f"Error updating generation_status: {str(e)}")
        return {"success": False, "error": str(e)}

def get_session_with_status(session_id, is_expert=False):
    """Get session with generation_status"""
    try:
        table_name = "expert_therapy_sessions" if is_expert else "therapy_sessions"
        escaped_session_id = escape_sql_string(session_id)
        
        query = f"SELECT *, generation_status FROM {table_name} WHERE id = '{escaped_session_id}'"
        response = supabase_client.rpc("execute_sql", {"query": query}).execute()
        
        if response.data:
            return response.data[0]
        return None
        
    except Exception as e:
        logger.error(f"Error getting session with status: {str(e)}")
        return None

# =============================================================================
# EXPERT DATABASE OPERATIONS
# =============================================================================

def create_expert_persona(user_id, name, category, subcategory, content):
    """Create a new expert persona"""
    start_time = time.time()
    # logger.info(f"[DB_OP] create_expert_persona(user_id={user_id}, category={category})")

    try:
        persona_id = str(uuid.uuid4())

        # Use Supabase's direct table insertion
        response = supabase_client.table("expert_personas").insert({
            "id": persona_id,
            "user_id": user_id,
            "name": name,
            "category": category,
            "subcategory": subcategory,
            "content": content,
            "is_active": True
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: create_expert_persona completed in {duration:.3f}s - Persona created: {response.data[0]['id']}")
            return {"success": True, "persona": response.data[0]}
        logger.warning(f"[WARNING] DB_OP: create_expert_persona completed in {duration:.3f}s - No data returned")
        return {"success": False, "error": "No data returned"}

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: create_expert_persona failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}

def get_expert_persona_by_id(persona_id):
    """Get expert persona by ID"""
    start_time = time.time()
    # logger.info(f"[DB_OP] get_expert_persona_by_id(persona_id={persona_id})")

    try:
        escaped_persona_id = escape_sql_string(persona_id)
        sql_operation = f"SELECT * FROM expert_personas WHERE id = '{escaped_persona_id}'"
        logger.info(f"[SQL] {sql_operation}")

        response = supabase_client.rpc("execute_sql", {
            "query": sql_operation
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: get_expert_persona_by_id completed in {duration:.3f}s - Persona found")
            return response.data[0]
        # logger.info(f"[INFO] DB_OP: get_expert_persona_by_id completed in {duration:.3f}s - No persona found")
        return None

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_expert_persona_by_id failed in {duration:.3f}s - Error: {str(e)}")
        return None

def update_expert_persona_content(persona_id, content):
    """Update expert persona content (JSONB)"""
    start_time = time.time()
    # logger.info(f"[DB_OP] update_expert_persona_content(persona_id={persona_id})")

    try:
        response = supabase_client.table("expert_personas").update({
            "content": content,
            "updated_at": get_utc_isoformat()
        }).eq("id", persona_id).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: update_expert_persona_content completed in {duration:.3f}s - Persona updated: {persona_id}")
            return {"success": True, "persona": response.data[0]}
        else:
            logger.warning(f"[WARNING] DB_OP: update_expert_persona_content completed in {duration:.3f}s - No data returned")
            return {"success": False, "error": "No data returned"}
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: update_expert_persona_content failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}

def update_expert_persona_status(persona_id, is_active):
    """Update expert persona is_active status"""
    start_time = time.time()
    # logger.info(f"[DB_OP] update_expert_persona_status(persona_id={persona_id}, is_active={is_active})")

    try:
        response = supabase_client.table("expert_personas").update({
            "is_active": is_active,
            "updated_at": get_utc_isoformat()
        }).eq("id", persona_id).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: update_expert_persona_status completed in {duration:.3f}s - Persona status updated: {persona_id}")
            return {"success": True, "persona": response.data[0]}
        else:
            logger.warning(f"[WARNING] DB_OP: update_expert_persona_status completed in {duration:.3f}s - No data returned")
            return {"success": False, "error": "No data returned"}
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: update_expert_persona_status failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}

def get_expert_personas_by_user(user_id):
    """Get all expert personas for a user"""
    start_time = time.time()
    # logger.info(f"[DB_OP] get_expert_personas_by_user(user_id={user_id})")

    try:
        escaped_user_id = escape_sql_string(user_id)
        sql_operation = f"SELECT * FROM expert_personas WHERE user_id = '{escaped_user_id}' ORDER BY updated_at DESC"
        logger.info(f"[SQL] {sql_operation}")

        response = supabase_client.rpc("execute_sql", {
            "query": sql_operation
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: get_expert_personas_by_user completed in {duration:.3f}s - Found {len(response.data)} personas")
            return response.data
        # logger.info(f"[INFO] DB_OP: get_expert_personas_by_user completed in {duration:.3f}s - No personas found")
        return []

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_expert_personas_by_user failed in {duration:.3f}s - Error: {str(e)}")
        return []

def create_expert_session(user_id, persona_id):
    """Create a new expert therapy session"""
    start_time = time.time()
    # logger.info(f"[DB_OP] create_expert_session(user_id={user_id}, persona_id={persona_id})")

    try:
        session_id = str(uuid.uuid4())

        # Use Supabase's direct table insertion
        response = supabase_client.table("expert_therapy_sessions").insert({
            "id": session_id,
            "user_id": user_id,
            "persona_id": persona_id,
            "status": "active"
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: create_expert_session completed in {duration:.3f}s - Session created: {response.data[0]['id']}")
            return {"success": True, "session": response.data[0]}
        logger.warning(f"[WARNING] DB_OP: create_expert_session completed in {duration:.3f}s - No data returned")
        return {"success": False, "error": "No data returned"}

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: create_expert_session failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}

def get_expert_session_by_id(session_id):
    """Get expert session by ID"""
    start_time = time.time()
    # logger.info(f"[DB_OP] get_expert_session_by_id(session_id={session_id})")

    try:
        escaped_session_id = escape_sql_string(session_id)
        sql_operation = f"SELECT * FROM expert_therapy_sessions WHERE id = '{escaped_session_id}'"
        logger.info(f"[SQL] {sql_operation}")

        response = supabase_client.rpc("execute_sql", {
            "query": sql_operation
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: get_expert_session_by_id completed in {duration:.3f}s - Session found")
            return response.data[0]
        # logger.info(f"[INFO] DB_OP: get_expert_session_by_id completed in {duration:.3f}s - No session found")
        return None

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_expert_session_by_id failed in {duration:.3f}s - Error: {str(e)}")
        return None

def get_expert_sessions_by_user(user_id):
    """Get all expert sessions for a user"""
    start_time = time.time()
    # logger.info(f"[DB_OP] get_expert_sessions_by_user(user_id={user_id})")

    try:
        escaped_user_id = escape_sql_string(user_id)
        sql_operation = f"SELECT * FROM expert_therapy_sessions WHERE user_id = '{escaped_user_id}' ORDER BY started_at DESC"
        logger.info(f"[SQL] {sql_operation}")

        response = supabase_client.rpc("execute_sql", {
            "query": sql_operation
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: get_expert_sessions_by_user completed in {duration:.3f}s - Found {len(response.data)} sessions")
            return response.data
        # logger.info(f"[INFO] DB_OP: get_expert_sessions_by_user completed in {duration:.3f}s - No sessions found")
        return []

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_expert_sessions_by_user failed in {duration:.3f}s - Error: {str(e)}")
        return []

def update_expert_session_status(session_id, status, duration_minutes=None, transcript=None):
    """Update expert session status and optionally transcript"""
    start_time = time.time()
    # logger.info(f"[DB_OP] update_expert_session_status(session_id={session_id}, status={status}, duration_minutes={duration_minutes})")

    try:
        # Build update data
        update_data = {
            "status": status,
            "updated_at": get_utc_isoformat()
        }

        # ADD: Set generation_status based on status
        if status == 'completed':
            update_data["generation_status"] = 'pending'  # Assessment will be generated
        elif status == 'active':
            update_data["generation_status"] = None  # No assessment needed for active sessions

        if duration_minutes is not None:
            update_data["duration_minutes"] = duration_minutes

        if transcript is not None:
            update_data["transcript"] = transcript

        if status == "completed":
            update_data["ended_at"] = get_utc_isoformat()

        # Use Supabase's direct table update
        response = supabase_client.table("expert_therapy_sessions").update(update_data).eq("id", session_id).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: update_expert_session_status completed in {duration:.3f}s - Session updated: {response.data[0]}")
            return {"success": True, "session": response.data[0]}
        logger.warning(f"[WARNING] DB_OP: update_expert_session_status completed in {duration:.3f}s - No data returned")
        return {"success": False, "error": "No data returned"}

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: update_expert_session_status failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}

def get_expert_session_transcript(session_id):
    """Get the current transcript from an expert session backup table"""
    start_time = time.time()
    # logger.info(f"[DB_OP] get_expert_session_transcript(session_id={session_id})")

    try:
        escaped_session_id = escape_sql_string(session_id)

        # Get transcript from expert session backup table (most recent backup)
        sql_operation = f"SELECT backup_transcript FROM expert_session_backups WHERE session_id = '{escaped_session_id}' ORDER BY backup_timestamp DESC LIMIT 1"
        logger.info(f"[SQL] {sql_operation}")

        response = supabase_client.rpc("execute_sql", {
            "query": sql_operation
        }).execute()

        duration = time.time() - start_time
        if response.data and len(response.data) > 0:
            transcript = response.data[0].get("backup_transcript", [])
            # logger.info(f"[SUCCESS] DB_OP: get_expert_session_transcript completed in {duration:.3f}s - Transcript retrieved from backup table with {len(transcript)} messages")
            return transcript
        logger.warning(f"[WARNING] DB_OP: get_expert_session_transcript completed in {duration:.3f}s - No transcript found in backup table, returning empty array")
        return []

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_expert_session_transcript failed in {duration:.3f}s - Error: {str(e)}")
        return []

def create_expert_assessment(session_id, overall_score, assessment_data):
    """Create expert session assessment"""
    start_time = time.time()
    # logger.info(f"[DB_OP] create_expert_assessment(session_id={session_id}, score={overall_score})")

    try:
        assessment_id = str(uuid.uuid4())

        # Use Supabase's direct table insertion
        response = supabase_client.table("expert_session_assessments").insert({
            "id": assessment_id,
            "session_id": session_id,
            "overall_score": overall_score,
            "assessment_data": assessment_data
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # ADD: Update generation_status to completed
            update_generation_status(session_id, 'completed', is_expert=True)
            # logger.info(f"[SUCCESS] DB_OP: create_expert_assessment completed in {duration:.3f}s - Assessment created: {response.data[0]['id']}")
            return {"success": True, "assessment": response.data[0]}
        logger.warning(f"[WARNING] DB_OP: create_expert_assessment completed in {duration:.3f}s - No data returned")
        return {"success": False, "error": "No data returned"}

    except Exception as e:
        duration = time.time() - start_time
        # ADD: Update generation_status to failed
        update_generation_status(session_id, 'failed', is_expert=True)
        logger.error(f"[ERROR] DB_OP: create_expert_assessment failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}

def get_expert_assessment_by_session(session_id):
    """Get expert assessment by session ID"""
    start_time = time.time()
    # logger.info(f"[DB_OP] get_expert_assessment_by_session(session_id={session_id})")

    try:
        escaped_session_id = escape_sql_string(session_id)
        sql_operation = f"SELECT * FROM expert_session_assessments WHERE session_id = '{escaped_session_id}'"
        logger.info(f"[SQL] {sql_operation}")

        response = supabase_client.rpc("execute_sql", {
            "query": sql_operation
        }).execute()

        duration = time.time() - start_time
        if response.data:
            # logger.info(f"[SUCCESS] DB_OP: get_expert_assessment_by_session completed in {duration:.3f}s - Assessment found")
            return response.data[0]
        # logger.info(f"[INFO] DB_OP: get_expert_assessment_by_session completed in {duration:.3f}s - No assessment found")
        return None

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: get_expert_assessment_by_session failed in {duration:.3f}s - Error: {str(e)}")
        return None

def create_or_update_expert_session_backup(session_id, transcript, message_count, backup_timestamp):
    """Create or update a backup of expert session data"""
    start_time = time.time()
    # logger.info(f"[DB_OP] create_or_update_expert_session_backup(session_id={session_id}, message_count={message_count})")

    try:
        # First, check if a backup already exists for this session
        existing_backup = supabase_client.table("expert_session_backups").select("*").eq("session_id", session_id).execute()

        if existing_backup.data and len(existing_backup.data) > 0:
            # Update existing backup
            backup_id = existing_backup.data[0]["id"]
            
            response = supabase_client.table("expert_session_backups").update({
                "backup_transcript": transcript,
                "message_count": message_count,
                "backup_timestamp": backup_timestamp,
                "updated_at": get_utc_isoformat()
            }).eq("id", backup_id).execute()

            duration = time.time() - start_time
            if response.data:
                # logger.info(f"[SUCCESS] DB_OP: create_or_update_expert_session_backup completed in {duration:.3f}s - Backup updated: {backup_id}")
                return {"success": True, "backup_id": backup_id, "message": "Expert session backup updated successfully", "action": "updated"}
            logger.warning(f"[WARNING] DB_OP: create_or_update_expert_session_backup completed in {duration:.3f}s - No data returned for update")
            return {"success": False, "error": "No data returned for update"}
        else:
            # Create new backup
            backup_id = str(uuid.uuid4())
            
            response = supabase_client.table("expert_session_backups").insert({
                "id": backup_id,
                "session_id": session_id,
                "backup_transcript": transcript,
                "message_count": message_count,
                "backup_timestamp": backup_timestamp
            }).execute()

            duration = time.time() - start_time
            if response.data:
                # logger.info(f"[SUCCESS] DB_OP: create_or_update_expert_session_backup completed in {duration:.3f}s - Backup created: {response.data[0]['id']}")
                return {"success": True, "backup_id": response.data[0]['id'], "message": "Expert session backup created successfully", "action": "created"}
            logger.warning(f"[WARNING] DB_OP: create_or_update_expert_session_backup completed in {duration:.3f}s - No data returned for create")
            return {"success": False, "error": "No data returned for create"}

    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"[ERROR] DB_OP: create_or_update_expert_session_backup failed in {duration:.3f}s - Error: {str(e)}")
        return {"success": False, "error": str(e)}
