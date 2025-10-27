"""
Utility functions for the Therapy Training Chat Application
"""

import re
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# =============================================================================
# TEXT PROCESSING
# =============================================================================

def extract_name_from_persona(persona_content):
    """Extract name from persona content"""
    lines = persona_content.split('\n')
    for line in lines:
        if 'Name:' in line:
            name_part = line.split('Name:')[-1].strip()
            name_part = name_part.lstrip('0123456789. ').strip()
            return name_part
    return 'Client'
# =============================================================================
# TIME UTILITIES
# =============================================================================

def parse_iso_datetime(iso_string):
    """Parse ISO datetime string to datetime object"""
    try:
        # Handle both with and without 'Z' suffix
        if iso_string.endswith('Z'):
            iso_string = iso_string[:-1] + '+00:00'
        return datetime.fromisoformat(iso_string)
    except Exception as e:
        logger.error(f"Error parsing datetime {iso_string}: {str(e)}")
        return None

# =============================================================================
# RESPONSE FORMATTING
# =============================================================================
def format_persona_response(persona_data):
    """Format persona data for API response"""
    if not persona_data:
        return None
    
    return {
        "id": persona_data.get("id"),
        "persona_name": persona_data.get("persona_data", {}).get("parsed", {}).get("name", "Unknown"),
        "content": persona_data.get("persona_data", {}).get("content", ""),
        "parsed": persona_data.get("persona_data", {}).get("parsed", {}),
        "category": persona_data.get("category", "Unknown"),
        "subcategory": persona_data.get("subcategory", "Unknown"),
        "created_at": persona_data.get("created_at"),
        "session_active": persona_data.get("persona_data", {}).get("session_active", False)
    }
# =============================================================================
# CHAT MESSAGE PROCESSING
# =============================================================================

def determine_message_role(message, idx, persona_name=None):
    """
    Determine message role and type with proper trigger identification
    Returns: (role, message_type)
    """
    sender_raw = (message.get("sender") or "").lower()
    message_type = message.get("message_type", "regular")
    trigger_type = message.get("trigger_type")
    trigger_label = message.get("trigger_label")
    
    # Handle explicit sender roles first
    if sender_raw in ("user", "therapist"):
        # Use persona name if available, otherwise use "Expert"
        return persona_name if persona_name else "Expert", message_type
    elif sender_raw in ("ai", "client"):
        # Check if this is a trigger message
        if message_type == "trigger" and trigger_label:
            return "Client", f"trigger:{trigger_label}"
        return "Client", message_type
    
    # Handle trigger messages specifically (even if sender is unclear)
    if message_type == "trigger" and trigger_label:
        return "Client", f"trigger:{trigger_label}"
    
    # Fallback to position-based only if no other indicators
    is_therapist = (idx % 2) == 1
    role = (persona_name if persona_name else "Expert") if is_therapist else "Client"
    
    return role, message_type

def format_chat_message(message, idx, persona_name=None):
    """Format chat message for display"""
    role, message_type = determine_message_role(message, idx, persona_name)
    
    # Map role to internal types for compatibility
    msg_type = "user" if role in ("Therapist", "Expert") or (persona_name and role == persona_name) else "ai"
    
    # Add trigger information if present
    trigger_info = {}
    if message_type.startswith("trigger:"):
        trigger_info = {
            "message_type": message_type,
            "trigger_type": message.get("trigger_type"),
            "trigger_label": message.get("trigger_label")
        }
    
    return {
        "id": message.get("id"),
        "type": msg_type,
        "content": message.get("content", ""),
        "timestamp": message.get("timestamp"),
        "sender": role,
        **trigger_info
    }

# =============================================================================
# ASSESSMENT PARSING
# =============================================================================

def parse_assessment_response(assessment_text):
    """Parse the assessment response into structured data"""
    try:
        logger.info("Parsing plain text assessment format")
        return parse_plain_text_format(assessment_text)
    except Exception as e:
        logger.error(f"Error parsing assessment response: {str(e)}")
        return {
            "overall_score": 0,
            "category_scores": {},
            "sections": {},
            "raw_assessment": assessment_text,
            "parse_error": str(e)
        }

def parse_plain_text_format(assessment_text):
    """Parse plain text assessment format with numbered structure"""
    try:
        # Debug: Log first few lines of assessment text
        lines_preview = assessment_text.split('\n')[:10]
        logger.info(f"[ASSESSMENT_DEBUG] First 10 lines of assessment:")
        for i, line in enumerate(lines_preview, 1):
            logger.info(f"  {i}: {line}")
        
        # Initialize defaults
        overall_score = 0
        category_scores = {}
        ratings = {}
        sections = {
            "overall_summary": "",
            "overall_feedback": "",
            "ratings_explanation": {},
            "category_explanations": {}
        }
        
        # Categories in order (matching AI output order)
        categories = [
            "Rapport & Empathy in Text",
            "Actionability & Empowerment",
            "Clarity & Session Structure",
            "Responsiveness & Engagement",
            "Professionalism & Boundaries"
        ]
        
        # Process line by line
        lines = assessment_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Extract 1.1 Overall Score (X/25) - Enhanced pattern matching
            if line.startswith('1.1') and 'Overall Score' in line:
                # Try multiple patterns for overall score
                patterns = [
                    r'\((\d+)/25\)',  # (X/25)
                    r'(\d+)/25',      # X/25
                    r'Score:\s*(\d+)', # Score: X
                    r'(\d+)\s*out\s*of\s*25', # X out of 25
                    r'(\d+)\s*/\s*25'  # X / 25
                ]
                
                for pattern in patterns:
                    score_match = re.search(pattern, line, re.IGNORECASE)
                    if score_match:
                        overall_score = int(score_match.group(1))
                        logger.info(f"[OVERALL_SCORE] Found score {overall_score} using pattern '{pattern}' in line: {line}")
                        break
                else:
                    logger.warning(f"[WARNING] OVERALL_SCORE: Could not extract score from line: {line}")
            
            # Extract 2.1-2.3 Three Ratings
            elif line.startswith('2.1') and 'Clinical Rating:' in line:
                rating_match = re.search(r'Clinical Rating:\s*([HML])', line, re.IGNORECASE)
                if rating_match:
                    ratings["clinical"] = rating_match.group(1).upper()
                    
            elif line.startswith('2.2') and 'Communication Rating:' in line:
                rating_match = re.search(r'Communication Rating:\s*([HML])', line, re.IGNORECASE)
                if rating_match:
                    ratings["communication"] = rating_match.group(1).upper()
                    
            elif line.startswith('2.3') and 'Counselling Rating:' in line:
                rating_match = re.search(r'Counselling Rating:\s*([HML])', line, re.IGNORECASE)
                if rating_match:
                    ratings["counselling"] = rating_match.group(1).upper()
            
            # Extract 3.1-3.5 Category Scores
            elif line.startswith('3.') and 'Score:' in line:
                for i, category in enumerate(categories, 1):
                    if line.startswith(f'3.{i}') and category in line:
                        score_match = re.search(r'Score:\s*(\d+)/5', line)
                        if score_match:
                            category_scores[category] = int(score_match.group(1))
                        break
        
        # Extract 4.1 Overall Summary
        summary_match = re.search(r'4\.1\s+(.+?)(?=5\.|$)', assessment_text, re.DOTALL)
        if summary_match:
            sections["overall_summary"] = summary_match.group(1).strip()
        
        # Extract 5.1-5.3 Ratings Explanation
        clinical_explanation = re.search(r'5\.1\s+Clinical:\s+(.+?)(?=5\.2|6\.|$)', assessment_text, re.DOTALL)
        if clinical_explanation:
            sections["ratings_explanation"]["clinical"] = clinical_explanation.group(1).strip()
            
        communication_explanation = re.search(r'5\.2\s+Communication:\s+(.+?)(?=5\.3|6\.|$)', assessment_text, re.DOTALL)
        if communication_explanation:
            sections["ratings_explanation"]["communication"] = communication_explanation.group(1).strip()
            
        counselling_explanation = re.search(r'5\.3\s+Counselling:\s+(.+?)(?=6\.|$)', assessment_text, re.DOTALL)
        if counselling_explanation:
            sections["ratings_explanation"]["counselling"] = counselling_explanation.group(1).strip()
        
        # Extract 6.1-6.5 Category Score Explanations
        for i, category in enumerate(categories, 1):
            pattern = rf'6\.{i}\s+{re.escape(category)}:\s+(.+?)(?=6\.{i+1}|7\.|$)'
            match = re.search(pattern, assessment_text, re.DOTALL)
            if match:
                sections["category_explanations"][category] = match.group(1).strip()
        
        # Extract 7.1 Overall Feedback
        feedback_match = re.search(r'7\.1\s+(.+?)(?=$)', assessment_text, re.DOTALL)
        if feedback_match:
            sections["overall_feedback"] = feedback_match.group(1).strip()
        
        # Fallback: Calculate overall score from category scores if not found directly
        if overall_score == 0 and category_scores:
            # Calculate average of category scores and scale to 25
            avg_category_score = sum(category_scores.values()) / len(category_scores)
            calculated_overall = round((avg_category_score / 5) * 25)
            logger.info(f"[OVERALL_SCORE_FALLBACK] Calculated overall score {calculated_overall} from category average {avg_category_score:.2f}")
            overall_score = calculated_overall
        
        logger.info(f"[ASSESSMENT_RESULT] Overall: {overall_score}, Categories: {len(category_scores)}/5, Ratings: {len(ratings)}/3")
        
        return {
            "overall_score": overall_score,
            "category_scores": category_scores,
            "ratings": ratings,
            "sections": sections,
            "raw_assessment": assessment_text
        }
        
    except Exception as e:
        logger.error(f"Error parsing plain text format: {str(e)}")
        return {
            "overall_score": 0,
            "category_scores": {},
            "ratings": {},
            "sections": {},
            "raw_assessment": assessment_text,
            "parse_error": str(e)
        }

# =============================================================================
# PERSONA CATEGORIES
# =============================================================================

def get_persona_categories():
    """Get available persona categories and subcategories"""
    return {
        "Abuse & Discrimination": [
            "Physical abuse",
            "Sexual abuse",
            "Emotional abuse",
            "Gender-based trauma and discrimination",
            "Caste-based trauma and discrimination"
        ],
        "Student Life": [
            "Study skills",
            "Exam-related stress",
            "Low academic performance",
            "Adjustment issues"
        ],
        "Work & Careers": [
            "Career shifts",
            "Career confusion",
            "Work-related stress",
            "Interview preparation",
            "Entrepreneurship",
            "Job loss",
            "Work-life balance",
            "Workplace conflicts",
            "Financial or pay-related concerns"
        ],
        "LGBTQIA+ Journeys": [
            "Identity or orientation confusion",
            "Discrimination",
            "Coming out"
        ],
        "Love & Relationships": [
            "Relationship issues",
            "Premarital concerns",
            "Marital adjustment issues",
            "Extramarital relationships",
            "Divorce or separation",
            "Parental relationships",
            "Friendships",
            "Sibling or extended family issues",
            "Grief and bereavement",
            "Parenting and children"
        ],
        "Mental Health": [
            "Depression and bipolar disorder",
            "Eating disorders",
            "Substance use disorders",
            "Trauma and PTSD",
            "Personality disorders",
            "Schizophrenia spectrum disorders",
            "ADHD",
            "Gaming or internet dependence",
            "Anxiety, OCD, panic, phobias, or generalized anxiety"
        ],
        "Self & Growth": [
            "Time management",
            "Loneliness",
            "Overthinking",
            "Focus and concentration",
            "Self-esteem",
            "Confidence",
            "Anger",
            "Decision-making",
            "Procrastination"
        ],
        "Sexuality & Desire": [
            "Porn",
            "Masturbation",
            "Sexual curiosity"
        ]
    }
