import streamlit as st
import json
from typing import Dict, List, Optional
from llm_client import ask_llm
from prompts import get_greeting_prompt, get_question_generation_prompt, get_sentiment_analysis_prompt
from data_store import store_candidate_data, hash_sensitive_data
import re

class TalentScoutChatbot:
    def __init__(self):
        self.conversation_state = "greeting"
        self.candidate_data = {}
        self.current_field = None
        self.tech_stack = []
        self.generated_questions = {}
        
        # Define required fields and their prompts
        self.required_fields = {
            "full_name": "What's your full name?",
            "email": "What's your email address?",
            "phone": "What's your phone number?",
            "years_experience": "How many years of professional experience do you have?",
            "desired_positions": "What position(s) are you interested in? (You can mention multiple)",
            "current_location": "What's your current location (city, country)?",
            "tech_stack": "Please list your tech stack (languages, frameworks, databases, tools) separated by commas:"
        }
        
        self.field_order = list(self.required_fields.keys())
        self.current_field_index = 0

    def is_exit_command(self, user_input: str) -> bool:
        """Check if user wants to exit"""
        exit_commands = ['quit', 'exit', 'bye', 'goodbye', 'stop']
        return user_input.lower().strip() in exit_commands

    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def validate_phone(self, phone: str) -> bool:
        """Validate phone number (basic validation)"""
        # Remove common separators and spaces
        cleaned = re.sub(r'[\s\-\(\)\+]', '', phone)
        # Check if it's all digits and reasonable length
        return cleaned.isdigit() and 8 <= len(cleaned) <= 15

    def process_user_input(self, user_input: str) -> str:
        """Process user input based on current conversation state"""
        if self.is_exit_command(user_input):
            return self.handle_exit()

        if self.conversation_state == "greeting":
            return self.handle_greeting(user_input)
        elif self.conversation_state == "collecting_info":
            return self.handle_info_collection(user_input)
        elif self.conversation_state == "tech_stack_declared":
            return self.handle_tech_stack_processing()
        elif self.conversation_state == "questions_generated":
            return self.handle_completion()
        else:
            return "I'm not sure how to help with that. Could you please clarify?"

    def handle_greeting(self, user_input: str) -> str:
        """Handle initial greeting and transition to info collection"""
        greeting_response = ask_llm(get_greeting_prompt(user_input))
        self.conversation_state = "collecting_info"
        self.current_field_index = 0
        return f"{greeting_response}\n\n{self.get_next_field_prompt()}"

    def get_next_field_prompt(self) -> str:
        """Get prompt for the next required field"""
        if self.current_field_index < len(self.field_order):
            field_name = self.field_order[self.current_field_index]
            self.current_field = field_name
            return self.required_fields[field_name]
        return ""

    def handle_info_collection(self, user_input: str) -> str:
        """Handle collection of candidate information"""
        if self.current_field is None:
            return "Something went wrong. Let's start over."

        # Validate input based on field type
        validation_error = self.validate_field_input(self.current_field, user_input)
        if validation_error:
            return validation_error

        # Store the input
        self.candidate_data[self.current_field] = user_input.strip()

        # Handle tech stack specially
        if self.current_field == "tech_stack":
            self.tech_stack = [tech.strip() for tech in user_input.split(',')]
            self.conversation_state = "tech_stack_declared"
            return f"Great! I've noted your tech stack: {', '.join(self.tech_stack)}. Let me generate some technical questions for you..."

        # Move to next field
        self.current_field_index += 1
        if self.current_field_index < len(self.field_order):
            return f"Thanks! {self.get_next_field_prompt()}"
        else:
            # All fields collected
            return "Thank you for providing all the information!"

    def validate_field_input(self, field_name: str, user_input: str) -> Optional[str]:
        """Validate user input for specific fields"""
        user_input = user_input.strip()
        
        if not user_input:
            return "Please provide a valid response."

        if field_name == "email" and not self.validate_email(user_input):
            return "Please provide a valid email address."
        
        if field_name == "phone" and not self.validate_phone(user_input):
            return "Please provide a valid phone number."
        
        if field_name == "years_experience":
            try:
                years = float(user_input)
                if years < 0 or years > 50:
                    return "Please provide a reasonable number of years (0-50)."
            except ValueError:
                return "Please provide a valid number for years of experience."

        return None

    def handle_tech_stack_processing(self) -> str:
        """Process tech stack and generate questions"""
        try:
            # Generate questions for each technology
            questions_response = ask_llm(get_question_generation_prompt(self.tech_stack))
            
            # Try to parse JSON response
            try:
                self.generated_questions = json.loads(questions_response)
            except json.JSONDecodeError:
                # Fallback: create structured response
                self.generated_questions = self.create_fallback_questions()

            # Store anonymized candidate data
            anonymized_data = self.anonymize_candidate_data()
            store_candidate_data(anonymized_data)

            self.conversation_state = "questions_generated"
            return self.format_questions_response()

        except Exception as e:
            st.error(f"Error generating questions: {str(e)}")
            return "I encountered an issue generating questions. Let me try again..."

    def create_fallback_questions(self) -> Dict:
        """Create fallback questions if LLM response can't be parsed"""
        fallback_questions = {}
        for tech in self.tech_stack:
            fallback_questions[tech] = [
                f"What is {tech} and what are its main features?",
                f"Explain a common use case for {tech} in a project.",
                f"How would you architect a system using {tech} for scalability?"
            ]
        return fallback_questions

    def anonymize_candidate_data(self) -> Dict:
        """Anonymize sensitive candidate data"""
        anonymized = self.candidate_data.copy()
        
        # Convert name to initials
        if 'full_name' in anonymized:
            name_parts = anonymized['full_name'].split()
            anonymized['initials'] = ''.join([part[0].upper() + '.' for part in name_parts if part])
            del anonymized['full_name']
        
        # Hash email and phone
        for field in ['email', 'phone']:
            if field in anonymized:
                anonymized[f'{field}_hash'] = hash_sensitive_data(anonymized[field])
                del anonymized[field]
        
        # Add metadata
        anonymized['tech_stack'] = self.tech_stack
        anonymized['questions_generated'] = len(self.generated_questions)
        
        return anonymized

    def format_questions_response(self) -> str:
        """Format the generated questions for display"""
        response = "🎯 **Technical Questions Generated!**\n\n"
        response += "Here are your personalized technical questions based on your tech stack:\n\n"
        
        for tech, questions in self.generated_questions.items():
            response += f"**{tech.upper()}:**\n"
            for i, question in enumerate(questions, 1):
                response += f"{i}. {question}\n"
            response += "\n"
        
        response += "---\n"
        response += "These questions have been tailored to your experience level and cover:\n"
        response += "• Basic concepts and fundamentals\n"
        response += "• Intermediate technical skills\n"
        response += "• Real-world scenarios and architecture\n\n"
        response += "Good luck with your interview preparation! 🚀"
        
        return response

    def handle_completion(self) -> str:
        """Handle conversation completion"""
        return ("Thank you for using TalentScout! Your information has been processed and "
                "technical questions have been generated. Best of luck with your interview preparation!")

    def handle_exit(self) -> str:
        """Handle user exit"""
        return ("Thank you for using TalentScout! If you provided complete information, "
                "your data has been saved anonymously. Good luck with your job search! 👋")

def main():
    st.set_page_config(
        page_title="TalentScout - Hiring Assistant",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    # Custom CSS for better UI
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    .chat-message {
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 10px;
        max-width: 80%;
    }
    .user-message {
        background-color: #e3f2fd;
        margin-left: auto;
        text-align: right;
    }
    .bot-message {
        background-color: #f5f5f5;
        margin-right: auto;
    }
    .sidebar-info {
        background-color: #f0f8ff;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    </style>
    """, unsafe_allow_html=True)

    # Header
    st.markdown("<h1 class='main-header'>🎯 TalentScout - AI Hiring Assistant</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>Your intelligent companion for interview preparation</p>", unsafe_allow_html=True)

    # Initialize session state
    if 'chatbot' not in st.session_state:
        st.session_state.chatbot = TalentScoutChatbot()
        st.session_state.chat_history = []

    # Sidebar with information
    with st.sidebar:
        st.header("ℹ️ About TalentScout")
        st.markdown("""
        <div class='sidebar-info'>
        <strong>What I do:</strong><br>
        • Collect your professional information<br>
        • Generate personalized technical questions<br>
        • Help you prepare for interviews<br><br>
        
        <strong>Privacy:</strong><br>
        • Your data is anonymized before storage<br>
        • Email & phone are hashed<br>
        • Name reduced to initials<br><br>
        
        <strong>Commands:</strong><br>
        Type 'quit', 'exit', or 'bye' to end the conversation.
        </div>
        """, unsafe_allow_html=True)

        # Show current state
        st.subheader("🔄 Current State")
        st.write(f"**Status:** {st.session_state.chatbot.conversation_state}")
        
        if st.session_state.chatbot.candidate_data:
            st.subheader("📋 Info Collected")
            for field, value in st.session_state.chatbot.candidate_data.items():
                if field not in ['email', 'phone']:  # Don't show sensitive data
                    st.write(f"**{field.replace('_', ' ').title()}:** {value}")

    # Main chat interface
    col1, col2, col3 = st.columns([1, 6, 1])
    
    with col2:
        # Display chat history
        for message in st.session_state.chat_history:
            if message['role'] == 'user':
                st.markdown(f"""
                <div class='chat-message user-message'>
                    <strong>You:</strong> {message['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class='chat-message bot-message'>
                    <strong>TalentScout:</strong> {message['content']}
                </div>
                """, unsafe_allow_html=True)

        # Initial greeting if no history
        if not st.session_state.chat_history:
            initial_message = ("Hello! I'm TalentScout, your AI hiring assistant. I'm here to help you prepare for "
                             "technical interviews by generating personalized questions based on your skills and experience. "
                             "Let's get started! How can I help you today?")
            st.markdown(f"""
            <div class='chat-message bot-message'>
                <strong>TalentScout:</strong> {initial_message}
            </div>
            """, unsafe_allow_html=True)

        # User input
        user_input = st.chat_input("Type your message here...")

        if user_input:
            # Add user message to history
            st.session_state.chat_history.append({"role": "user", "content": user_input})

            # Process input and get response
            with st.spinner("TalentScout is thinking..."):
                try:
                    response = st.session_state.chatbot.process_user_input(user_input)
                    st.session_state.chat_history.append({"role": "assistant", "content": response})
                except Exception as e:
                    error_response = f"I apologize, but I encountered an error: {str(e)}. Please try again."
                    st.session_state.chat_history.append({"role": "assistant", "content": error_response})

            # Rerun to update the display
            st.rerun()

    # Footer
    st.markdown("---")
    st.markdown("<p style='text-align: center; color: #888;'>TalentScout v1.0 - Powered by NVIDIA Nemotron-9B</p>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()