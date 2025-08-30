"""
Prompt templates for the TalentScout hiring assistant.
This module contains all the prompts used for different conversation flows.
"""

from typing import List, Dict

def get_greeting_prompt(user_input: str) -> str:
    """
    Generate a greeting prompt based on user input.
    
    Args:
        user_input: The user's initial message
        
    Returns:
        str: Formatted greeting prompt for the LLM
    """
    return f"""
You are TalentScout, an AI hiring assistant designed to help candidates prepare for technical interviews. 
You are friendly, professional, and encouraging.

The user just said: "{user_input}"

Provide a warm, professional greeting response that:
1. Welcomes them to TalentScout
2. Briefly explains that you'll help them prepare for technical interviews
3. Mentions you'll collect their information and generate personalized questions
4. Shows enthusiasm about helping them succeed
5. Keeps it concise (2-3 sentences max)

Respond in a conversational, encouraging tone.
"""

def get_question_generation_prompt(tech_stack: List[str]) -> str:
    """
    Generate a prompt for creating technical questions based on tech stack.
    
    Args:
        tech_stack: List of technologies the candidate knows
        
    Returns:
        str: Formatted prompt for question generation
    """
    tech_list = ", ".join(tech_stack)
    
    return f"""
You are a technical interview expert. Generate 3-5 technical questions for each of the following technologies: {tech_list}

For each technology, create questions that include:
1. One basic/fundamental question (easy level)
2. One intermediate practical question 
3. One scenario-based or architecture question (advanced level)
4. Optionally, 1-2 additional questions covering best practices or real-world applications

Requirements:
- Questions should be appropriate for a professional interview
- Cover different difficulty levels as specified
- Focus on practical knowledge and real-world application
- Avoid overly theoretical or academic questions
- Make questions specific to each technology

Format your response as a valid JSON object with this structure:
{{
    "technology_name": [
        "question 1",
        "question 2", 
        "question 3",
        "question 4 (optional)",
        "question 5 (optional)"
    ],
    "another_technology": [
        "question 1",
        "question 2",
        "question 3"
    ]
}}

Only return the JSON, no additional text or formatting.
"""

def get_sentiment_analysis_prompt(candidate_response: str) -> str:
    """
    Generate a prompt for analyzing candidate sentiment.
    
    Args:
        candidate_response: The candidate's response to analyze
        
    Returns:
        str: Formatted prompt for sentiment analysis
    """
    return f"""
Analyze the sentiment and confidence level of this candidate's response during an interview context:

"{candidate_response}"

Provide analysis in the following format:
1. Overall Sentiment: [Positive/Neutral/Negative]
2. Confidence Level: [High/Medium/Low]
3. Key Indicators: [Brief explanation of what led to this assessment]
4. Suggestions: [Brief advice for improvement if needed]

Keep the analysis professional and constructive.
"""

def get_multilingual_greeting_prompt(user_input: str, language: str = "English") -> str:
    """
    Generate a multilingual greeting prompt.
    
    Args:
        user_input: The user's initial message
        language: Target language for the response
        
    Returns:
        str: Formatted multilingual greeting prompt
    """
    return f"""
You are TalentScout, an AI hiring assistant. The user prefers communication in {language}.

The user just said: "{user_input}"

Provide a greeting in {language} that:
1. Welcomes them to TalentScout
2. Explains you'll help with interview preparation
3. Mentions collecting information and generating questions
4. Is encouraging and professional
5. Is concise (2-3 sentences)

If {language} is not English, also provide the English translation in parentheses.
"""

def get_followup_prompt(context: Dict, user_response: str) -> str:
    """
    Generate a follow-up prompt based on conversation context.
    
    Args:
        context: Dictionary containing conversation context
        user_response: User's latest response
        
    Returns:
        str: Formatted follow-up prompt
    """
    return f"""
You are TalentScout, continuing a conversation with a candidate.

Context: {context}
User's latest response: "{user_response}"

Generate an appropriate follow-up response that:
1. Acknowledges their input
2. Keeps the conversation flowing naturally
3. Stays focused on the hiring/interview preparation context
4. Is encouraging and professional
5. Provides clear next steps if needed

Keep the response conversational and helpful.
"""

def get_error_handling_prompt(error_context: str) -> str:
    """
    Generate a prompt for handling errors gracefully.
    
    Args:
        error_context: Context about what went wrong
        
    Returns:
        str: Formatted error handling prompt
    """
    return f"""
You are TalentScout, an AI hiring assistant. Something didn't go as expected: {error_context}

Provide a professional, reassuring response that:
1. Acknowledges there was a minor issue
2. Doesn't alarm the user
3. Offers to try again or continue
4. Maintains a positive, helpful tone
5. Keeps it brief and solution-focused

Do not mention technical details or blame anything.
"""

def get_exit_prompt(conversation_state: str, data_collected: bool) -> str:
    """
    Generate a prompt for graceful conversation exit.
    
    Args:
        conversation_state: Current state of the conversation
        data_collected: Whether candidate data was successfully collected
        
    Returns:
        str: Formatted exit prompt
    """
    data_status = "Your information has been saved" if data_collected else "No worries about the incomplete information"
    
    return f"""
Generate a warm, professional goodbye message for TalentScout.

Context: The user is ending the conversation. Current state: {conversation_state}. 
{data_status}.

The message should:
1. Thank them for using TalentScout
2. Wish them luck with their job search/interviews
3. Be encouraging and positive
4. Keep it brief and warm
5. End on an uplifting note

Use an appropriate emoji to make it friendly.
"""

# Prompt templates for specific scenarios
VALIDATION_PROMPTS = {
    "email_invalid": "Please provide a valid email address (e.g., yourname@example.com).",
    "phone_invalid": "Please provide a valid phone number with area code.",
    "experience_invalid": "Please enter a valid number for years of experience (0-50).",
    "empty_response": "I didn't receive your response. Could you please try again?",
    "unclear_response": "I'm not sure I understood that. Could you please clarify?"
}

ENCOURAGEMENT_PROMPTS = [
    "You're doing great! Let's continue.",
    "Excellent! Moving on to the next step.",
    "Perfect! I've got that noted down.",
    "Great information! Let's keep going.",
    "Thanks for that! One more step."
]

def get_validation_message(validation_type: str) -> str:
    """Get a validation message for specific input errors."""
    return VALIDATION_PROMPTS.get(validation_type, VALIDATION_PROMPTS["unclear_response"])

def get_encouragement_message(index: int = 0) -> str:
    """Get an encouraging message to keep the conversation positive."""
    return ENCOURAGEMENT_PROMPTS[index % len(ENCOURAGEMENT_PROMPTS)]