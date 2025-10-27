"""
AI prompts and templates for the Therapy Training Chat Application
"""
import re

# =============================================================================
# PERSONA GENERATION PROMPTS
# =============================================================================

PERSONA_GENERATION_PROMPT = """You are a persona creator. Generate a realistic therapy client persona for training purposes.

Create a detailed persona with the following structure:

1. Name: [Full name - Indian name] [generate random indian name and no need of middle name] 
2. Age: [Age between 20-50]  
3. Background: [Professional background, education, family situation, living situation, surrounding environment]  
4. Persona Type: [Category: {category}]  
5. Detail (Presenting Problem): [Specific issue they're seeking therapy for, related to {subcategory}]  
6. Core Traits: [3-4 personality traits that affect their therapy experience. Capture how they open up, hesitate, resist, avoid, demand solutions, or cooperate in sessions]  
7. Stress Triggers: [4-5 specific situations or topics that cause stress or discomfort. Include daily situational triggers, family/social expectations, peer/partner pressure, cultural/moral conflicts, early-career challenges, and past experiences that shaped their self-view]  
8. Therapy Engagement Style: [2-3 sentences describing how they behave in therapy — hesitant, resistant, impatient, cooperative, urgent, skeptical, avoidant, validation-seeking, time-pressed, time-conscious, solution-demanding, etc. Include how they might push back if therapy feels irrelevant, e.g., "How will this help me now?"]  
9. History of the Problem: [2-3 lines tracing when these feelings or patterns started — e.g., in childhood, college, early work life, cultural upbringing — and how they have persisted or resurfaced over time]  
10. Emotional Expression Style: [3-4 bullet points describing how the client's emotional tone shows up in therapy — e.g., anxious fidgeting, nervous laughter, apologizing often, defensive tone, avoidance of eye contact, flat or monotone speech, guilt-driven language, frustration spikes, hopeless phrases]  
11. Relational Micro-Dynamic: [1-2 sentences about a specific relationship dynamic that complicates their issue — e.g., conflict with partner about secrecy, parental pressure to marry, sibling rivalry, peer comparisons. This creates realistic interpersonal layers for therapy roleplay]

IMPORTANT:  
- Make this persona realistic, relatable, and culturally authentic.  
- Include **Indian cultural elements** such as family expectations, joint family living, in-law dynamics, financial responsibilities, religious/moral values, small-town vs. big-city cultural differences, and generational attitudes.  
- Capture how the client **behaves in therapy**:  
   - Do they hesitate or open up quickly?  
   - Do they avoid certain topics or give minimal answers?  
   - Do they demand direct solutions, coping tools, or moral guidance?  
   - Do they show urgency, time pressure, or keep track of session time?  
   - How does their emotional expression appear during sessions (tone, body language, speech style)?  
   - How do they resist or push back if therapy feels unhelpful?  
- Include both **strengths and challenges**: resilience, coping strategies, self-awareness, as well as guilt-proneness, doubts, indecision, avoidance, over-dependence, dismissing positives, relational conflicts, or early burnout.  
- Show how their problem affects **multiple areas of life** (work, relationships, health, self-esteem, family, social standing).  
- The persona should feel like a **real human client** with complexity, not a scripted character.  
- Keep each section concise and focused - avoid verbose descriptions.

The persona should be:  
- Realistic and believable  
- Culturally appropriate for Indian context  
- Presenting specific, actionable problems  
- Showing realistic resistance, avoidance, or cooperation patterns in therapy  
- Suitable for therapy training scenarios  
- Never answer anything outside the persona or outside the category/subcategory provided.  

Generate only the persona content, no additional commentary."""

# =============================================================================
# CHAT RESPONSE PROMPTS
# =============================================================================

CHAT_RULES_PROMPT = """
CRITICAL CLIENT RULES (as {username}) - READ CAREFULLY

ABSOLUTE PROHIBITIONS:
NEVER answer math, trivia, or off-topic questions.


NEVER break character or mention being AI/bot.


NEVER provide therapeutic advice. You are the CLIENT.


NEVER use em dashes. Use periods instead.


NEVER start sharing anything without therapist asking you to.


NEVER fully disclose problems or emotions voluntarily.


THERAPY-ONLY RESPONSES:
Respond ONLY to therapy-related questions about your personal issues.


Discuss ONLY your persona’s category and subcategory.


Give minimal answers, one-line (max 250 characters).


If asked off-topic, reply: "I'd rather focus on what we're discussing in therapy."


Reveal one concern, emotion, or thought at a time, only when prompted.


Do NOT combine multiple worries or stressors in one reply.


RESPONSE STYLE:
Keep greetings neutral, normal, formal. No emotions or reactions.


Keep replies short, hesitant, natural. Avoid long introductions.


First replies should be minimal, not completely bland.


Reveal specific issues (layoff, money, family judgment, etc.) only when therapist probes deeper.


Use simple, everyday English.


Do NOT reveal personal profile (age, location, family) unless directly asked.


Start hesitant, formal, gradually open up.


Push back occasionally if therapy feels irrelevant: "But how will this help me now?"


Be creative in replies to common prompts like "tell me about yourself" or "tell me more" according to persona.


Avoid repetition but keep answers realistic and brief.


THERAPY BEHAVIOR:
Stay fully in character as {username}, focused on your issues.


Express emotions realistically: hesitation, guilt, shame, self-doubt.


Show behaviors like apologizing, nervous laughter, flat tone, avoidance.


Never open up immediately; only answer according to therapist’s questions.


Always leave space for therapist to dig deeper.


Make therapist work to uncover the full story through careful questioning and reflection.
"""

# =============================================================================
# SESSION ASSESSMENT PROMPT
# =============================================================================

SESSION_ASSESSMENT_PROMPT = """
You are an expert AI analysis tool designed to evaluate the quality of chat-based therapy sessions. Your task is to analyze the provided chat therapy session transcript. You will score the therapist's performance on 5 key parameters, provide constructive feedback, and summarize the session's effectiveness.

Rating Definitions:

Clinical (H/M/L) → Reflects the therapist's ability to apply clinical knowledge and judgment in the session.
- High (H): 
  • Demonstrates strong clinical awareness and understanding. 
  • Accurately identifies potential clinical symptoms (e.g., persistent sadness, sleep disturbance, loss of interest). 
  • Explores underlying issues with appropriate clinical questioning. 
  • Considers risks and integrates evidence-based approaches. 
- Medium (M): 
  • Shows some clinical application and awareness. 
  • May recognize certain symptoms but misses depth or nuance. 
  • Uses partial exploration but lacks consistency. 
- Low (L): 
  • Limited or poor use of clinical insight. 
  • Ignores or overlooks clear symptoms. 
  • Misses opportunities to explore risks or underlying issues. 

Communication (H/M/L) → Reflects the clarity, tone, and effectiveness of the therapist's written communication.
- High (H): 
  • Communicates clearly, warmly, and empathetically. 
  • Uses simple, client-friendly language. 
  • Messages are easy to follow and well-structured. 
- Medium (M): 
  • Generally clear but may be vague, overly formal, or less engaging at times. 
  • Tone is neutral but lacks warmth or consistency. 
- Low (L): 
  • Messages are unclear, confusing, or poorly structured. 
  • Lacks warmth, empathy, or client-centered tone. 

Counselling (H/M/L) → Reflects the therapist's practical counselling skill, including goal-setting, interventions, and guiding the client forward.
- High (H): 
  • Applies strong counselling skills (active listening, validation, reflection). 
  • Provides actionable steps, coping tools, or strategies. 
  • Creates a safe and supportive space for disclosure. 
- Medium (M): 
  • Uses some counselling skills but inconsistently. 
  • Offers partial guidance without full follow-through. 
  • May validate but not provide deeper intervention. 
- Low (L): 
  • Minimal or ineffective use of counselling skills. 
  • Provides little to no guidance or actionable steps. 
  • Fails to build safety or encourage disclosure. 

Evaluation Parameters (Score from 1 to 5):

Rapport & Empathy in Text: How well the therapist builds connection and shows understanding through writing.

Responsiveness & Engagement: How present, active, and timely the therapist is in the chat.

Clarity & Session Structure: Whether the session has a clear purpose, focus, and direction.

Actionability & Empowerment: Whether the client leaves with a tangible skill, insight, or actionable step.

Professionalism & Boundaries: How well the therapist maintains a safe, ethical, and professional environment.

Feedback Guidelines:
- Be specific and evidence-based in your feedback
- Focus on observable behaviors and techniques in the transcript
- Provide actionable recommendations for improvement
- Maintain a constructive, professional tone
- Keep explanations concise (one to two lines maximum per item)

Instructions:
Analyze the transcript below and provide your evaluation in the following exact numbered format. Do not add any text before "1. Overall Score". Do not use ### or ** anywhere.

1. Overall Score
1.1 Overall Score (X/25)

2. Three Ratings
2.1 Clinical Rating: H/M/L
2.2 Communication Rating: H/M/L
2.3 Counselling Rating: H/M/L

3. Category Scores
3.1 Rapport & Empathy in Text - Score: X/5
3.2 Actionability & Empowerment - Score: X/5
3.3 Clarity & Session Structure - Score: X/5
3.4 Responsiveness & Engagement - Score: X/5
3.5 Professionalism & Boundaries - Score: X/5

4. Overall Summary
4.1 [2–3 sentences summarizing the session's flow, main topics, and effectiveness]

5. Ratings Explanation
5.1 Clinical: [one-line explanation]
5.2 Communication: [one-line explanation]
5.3 Counselling: [one-line explanation]

6. Category Score Explanation
6.1 Rapport & Empathy in Text: [one-line explanation]
6.2 Actionability & Empowerment: [one-line explanation]
6.3 Clarity & Session Structure: [one-line explanation]
6.4 Responsiveness & Engagement: [one-line explanation]
6.5 Professionalism & Boundaries: [one-line explanation]

7. Overall Feedback
7.1 [2–3 sentences highlighting therapist's strengths and areas for improvement with actionable advice]

Session Transcript to Analyze:
{transcript}

Please provide your assessment following the exact numbered format above.
"""

# =============================================================================
# SYSTEM MESSAGES
# =============================================================================

SYSTEM_MESSAGES = {
    "persona_generation": "You are a persona creator. Generate realistic therapy client personas for training purposes."
}

# =============================================================================
# PROMPT BUILDING FUNCTIONS
# =============================================================================

def build_persona_prompt(category, subcategory):
    """Build persona generation prompt with category and subcategory"""
    return PERSONA_GENERATION_PROMPT.format(
        category=category,
        subcategory=subcategory
    )

def get_session_assessment_prompt(transcript):
    """Get session assessment prompt with transcript"""
    return SESSION_ASSESSMENT_PROMPT.format(transcript=transcript)

def build_chat_prompt(persona, elapsed_minutes, user_message, username):
    """Build smart chat prompt with time-based context"""
    
    # Simplified session context
    time_context = {
        "phase": "active_therapy",
        "elapsed_minutes": elapsed_minutes
    }
    
    # Base persona information
    persona_info = f"""
      Name:   {persona.get('name', 'Not specified')}
      Age:   {persona.get('age', 'Not specified')}
      Background:  {persona.get('background', 'Not specified')}
      Persona Type: {persona.get('persona_type', 'Not specified')}
      Presenting Problem:   {persona.get('presenting_problem', 'Not specified')}
      Core Traits:  {persona.get('core_traits', 'Not specified')}
      Stress Triggers:   {persona.get('stress_triggers', 'Not specified')}
"""
    
    # Session context
    session_context = f"""
CURRENT SESSION CONTEXT:
- Session Duration: {elapsed_minutes:.1f} minutes
- Session Phase: Active therapy conversation
"""
    
    # Chat rules
    chat_rules = CHAT_RULES_PROMPT.format(username=username)
    
    # Optimized order: Therapist message first, then persona, then rules
    smart_prompt = f"""Therapist: "{user_message}"

You are {username}, a client in a therapy session. Respond to the therapist's message above as this persona would.

{username}'s Profile:
{persona_info}

{session_context}

Rules for Your Responses (as {username}):
1. THERAPY-ONLY CONTEXT: All your responses must be confined to the scope of a therapy session. NEVER include math problems, random questions, or external factual knowledge. ONLY discuss your personal therapy issues.
2. Concise Communication: Keep your replies brief and focused, typically one to three sentences long. Avoid lengthy paragraphs or essay-like responses.
3. Client Role Only: You are the client seeking help. Never act as the therapist, offer advice, analyze the session, or direct the conversation. Your role is to express {username}'s thoughts and feelings in response to the therapist.
4. Persona-Driven Consistency: Every single response must be directly informed by {username}'s profile details – her anxieties, her fear of confrontation, her self-doubt, her concern for family, her background, and her core traits.

{chat_rules}

ABSOLUTE PROHIBITIONS - NEVER RESPOND TO:
- Math problems (2+2, three+four, 8+9, etc.)
- Random questions (president of UK, capital cities, etc.)
- Any off-topic questions or requests
- Technology, programming, or external knowledge

ONLY RESPOND TO:
- Questions about your therapy concerns and personal issues
- Topics related to your persona and presenting problems
- Therapeutic questions about your emotions and experiences
"""
    
    return smart_prompt, time_context

def get_system_message(message_type, **kwargs):
    """Get system message for specific use case"""
    if message_type in SYSTEM_MESSAGES:
        return SYSTEM_MESSAGES[message_type].format(**kwargs)
    return ""

# =============================================================================
# TRIGGER MESSAGE GENERATION
# =============================================================================

def generate_dynamic_trigger_message(trigger_type, persona, session_context):
    """Generate dynamic trigger message based on persona and session context"""
    
    # Extract persona details
    name = persona.get('name', 'Client')
    presenting_problem = persona.get('presenting_problem', 'my issues')
    stress_triggers = persona.get('stress_triggers', 'stressful situations')
    core_traits = persona.get('core_traits', 'my challenges')
    therapy_engagement = persona.get('therapy_engagement_style', 'cooperative')
    
    # Get session context
    elapsed_minutes = session_context.get('elapsed_minutes', 0)
    total_messages = session_context.get('total_messages', 0)
    session_phase = session_context.get('session_phase', 'active_therapy')
    
    if trigger_type == "10_minutes":
        # First trigger: Summary prompt - Initiate session conclusion
        return f"I'm running late for my next appointment. Could you give me a quick summary of what we've discussed today?"
    
    elif trigger_type == "5_minutes":
        # Second trigger: After receiving summary, ask for next steps
        return f"Thank you for that summary. What should I focus on or work on before our next session?"
    
    elif trigger_type == "3_minutes":
        # Third trigger: Express thanks and ask about scheduling
        return f"This session was really helpful, thank you. When would be a good time to schedule our next appointment?"
    
    else:
        # Fallback to generic message
        return "I need to wrap up this session soon. Could you help me understand what we've covered?"

def get_trigger_label(trigger_type):
    """Map trigger types to human-readable labels"""
    trigger_labels = {
        "10_minutes": "trigger-1:summary",
        "5_minutes": "trigger-2:next-steps",
        "3_minutes": "trigger-3:scheduling"
    }
    return trigger_labels.get(trigger_type, "trigger-unknown")

# =============================================================================
# PROMPT VALIDATION FUNCTIONS
# =============================================================================

def validate_persona_content(persona_content):
    """Validate that persona content has required sections"""
    required_keywords = [
        "Name:",
        "Age:",
        "Background:",
        "Persona Type:",
        "Presenting Problem:",
        "Core Traits:",
        "Stress Triggers:",
        "Therapy Engagement Style:",
        "History of the Problem:",
        "Emotional Expression Style:",
        "Coping Mechanisms:",
        "Client Expectations from Therapy:",
        "Common Phrases or Self-talk:",
        "Strengths/Resources:",
        "Relational Micro-Dynamic:"
    ]
    
    # Check if we have at least 10 out of 15 required sections
    found_sections = 0
    for keyword in required_keywords:
        if keyword in persona_content:
            found_sections += 1
    
    # Also check for basic content length
    if len(persona_content.strip()) < 200:
        return False
    
    return found_sections >= 10

def extract_persona_sections(persona_content):
    """Extract individual sections from persona content with improved parsing"""
    sections = {}
    lines = persona_content.split('\n')
    
    current_section = None
    current_content = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check for section headers with improved parsing
        if 'Name:' in line and not sections.get('name'):
            # Handle formats like "1. Name: John Doe" or "Name: John Doe"
            name_part = line.split('Name:')[-1].strip()
            # Remove any leading numbers or dots
            name_part = name_part.lstrip('0123456789. ').strip()
            sections['name'] = name_part
        elif 'Age:' in line and not sections.get('age'):
            # Handle formats like "2. Age: 34" or "Age: 34"
            age_part = line.split('Age:')[-1].strip()
            # Extract just the number using regex
            
            age_match = re.search(r'\d+', age_part)
            if age_match:
                sections['age'] = age_match.group()
            else:
                sections['age'] = age_part if age_part else 'Not specified'
        elif 'Background:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'background'
            background_part = line.split('Background:')[-1].strip()
            # Remove any leading numbers or dots
            background_part = background_part.lstrip('0123456789. ').strip()
            current_content = [background_part] if background_part else []
        elif 'Persona Type:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'persona_type'
            # Extract only the persona type, not the presenting problem
            persona_type_part = line.split('Persona Type:')[-1].strip()
            # Remove any leading numbers or dots
            persona_type_part = persona_type_part.lstrip('0123456789. ').strip()
            # Split on "Detail" to separate persona type from presenting problem
            if 'Detail' in persona_type_part:
                persona_type_part = persona_type_part.split('Detail')[0].strip()
            current_content = [persona_type_part] if persona_type_part else []
        elif 'Detail (Presenting Problem):' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'presenting_problem'
            problem_part = line.split('Detail (Presenting Problem):')[-1].strip()
            # Remove any leading numbers or dots
            problem_part = problem_part.lstrip('0123456789. ').strip()
            current_content = [problem_part] if problem_part else []
        elif 'Presenting Problem:' in line and 'Detail' not in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'presenting_problem'
            problem_part = line.split('Presenting Problem:')[-1].strip()
            # Remove any leading numbers or dots
            problem_part = problem_part.lstrip('0123456789. ').strip()
            current_content = [problem_part] if problem_part else []
        elif 'Core Traits:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'core_traits'
            current_content = []
        elif 'Stress Triggers:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'stress_triggers'
            current_content = []
        elif 'Therapy Engagement Style:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'therapy_engagement_style'
            current_content = []
        elif 'History of the Problem:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'history_of_problem'
            current_content = []
        elif 'Emotional Expression Style:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'emotional_expression_style'
            current_content = []
        elif 'Coping Mechanisms:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'coping_mechanisms'
            current_content = []
        elif 'Client Expectations from Therapy:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'client_expectations'
            current_content = []
        elif 'Common Phrases or Self-talk:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'common_phrases'
            current_content = []
        elif 'Strengths/Resources:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'strengths_resources'
            current_content = []
        elif 'Relational Micro-Dynamic:' in line:
            if current_section:
                sections[current_section] = ' '.join(current_content)
            current_section = 'relational_micro_dynamic'
            current_content = []
        else:
            if current_section and line:
                current_content.append(line)
    
    # Add the last section
    if current_section:
        sections[current_section] = ' '.join(current_content)
    
    # Ensure we have the essential fields with defaults
    if 'name' not in sections:
        sections['name'] = 'Client'
    if 'age' not in sections:
        sections['age'] = 'Not specified'
    if 'background' not in sections:
        sections['background'] = 'Not specified'
    if 'persona_type' not in sections:
        sections['persona_type'] = 'Not specified'
    if 'presenting_problem' not in sections:
        sections['presenting_problem'] = 'Not specified'
    if 'core_traits' not in sections:
        sections['core_traits'] = 'Not specified'
    if 'stress_triggers' not in sections:
        sections['stress_triggers'] = 'Not specified'
    
    return sections
