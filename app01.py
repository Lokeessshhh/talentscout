import streamlit as st
import json
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Optional
from llm_client import ask_llm
from prompts import get_greeting_prompt, get_question_generation_prompt, get_sentiment_analysis_prompt
from data_store import store_candidate_data, hash_sensitive_data, get_candidate_statistics
import re

st.set_page_config(
    page_title="TalentScout",
    page_icon="🕵️",
    layout="wide",
)

# Import bonus features
try:
    from bonus_features import SentimentAnalyzer, MultilingualSupport, EnhancedChatbot
    BONUS_FEATURES_AVAILABLE = True
except ImportError:
    BONUS_FEATURES_AVAILABLE = False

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
        cleaned = re.sub(r'[\s\-\(\)\+]', '', phone)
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
        try:
            greeting_response = ask_llm(get_greeting_prompt(user_input))
        except:
            greeting_response = "Hello! I'm TalentScout, your AI hiring assistant."
        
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

        validation_error = self.validate_field_input(self.current_field, user_input)
        if validation_error:
            return validation_error

        self.candidate_data[self.current_field] = user_input.strip()

        if self.current_field == "tech_stack":
            self.tech_stack = [tech.strip() for tech in user_input.split(',')]
            self.conversation_state = "tech_stack_declared"
            return f"Great! I've noted your tech stack: {', '.join(self.tech_stack)}. Let me generate some technical questions for you..."

        self.current_field_index += 1
        if self.current_field_index < len(self.field_order):
            return f"Thanks! {self.get_next_field_prompt()}"
        else:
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
            questions_response = ask_llm(get_question_generation_prompt(self.tech_stack))
            
            try:
                self.generated_questions = json.loads(questions_response)
            except json.JSONDecodeError:
                self.generated_questions = self.create_fallback_questions()

            anonymized_data = self.anonymize_candidate_data()
            store_candidate_data(anonymized_data)

            self.conversation_state = "questions_generated"
            return self.format_questions_response()

        except Exception as e:
            return "I encountered an issue generating questions. Let me create some standard questions for you based on your tech stack."

    def create_fallback_questions(self) -> Dict:
        """Create fallback questions if LLM response can't be parsed"""
        fallback_questions = {}
        for tech in self.tech_stack[:5]:  # Limit to 5 technologies
            fallback_questions[tech] = [
                f"What is {tech} and what are its main features?",
                f"Explain a common use case for {tech} in a project.",
                f"How would you troubleshoot performance issues with {tech}?"
            ]
        return fallback_questions

    def anonymize_candidate_data(self) -> Dict:
        """Anonymize sensitive candidate data"""
        anonymized = self.candidate_data.copy()
        
        if 'full_name' in anonymized:
            name_parts = anonymized['full_name'].split()
            anonymized['initials'] = ''.join([part[0].upper() + '.' for part in name_parts if part])
            del anonymized['full_name']
        
        for field in ['email', 'phone']:
            if field in anonymized:
                anonymized[f'{field}_hash'] = hash_sensitive_data(anonymized[field])
                del anonymized[field]
        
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

def create_analytics_dashboard():
    """Create an analytics dashboard for candidate data"""
    try:
        stats = get_candidate_statistics()
    except:
        stats = {"total_candidates": 0, "tech_stack_distribution": {}, "experience_levels": {}}
    
    if stats["total_candidates"] == 0:
        st.info("📊 No candidate data available yet. Start interviewing candidates to see analytics!")
        return
    
    st.subheader("📊 Candidate Analytics Dashboard")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Candidates", stats["total_candidates"])
    with col2:
        st.metric("Recent (24h)", stats.get("recent_submissions", 0))
    with col3:
        if stats["tech_stack_distribution"]:
            most_popular_tech = max(stats["tech_stack_distribution"].items(), key=lambda x: x[1])
            st.metric("Top Technology", f"{most_popular_tech[0]} ({most_popular_tech[1]})")
        else:
            st.metric("Top Technology", "N/A")
    with col4:
        total_experience = sum(int(k.split('-')[0]) * v for k, v in stats["experience_levels"].items() if k != "10+")
        if stats["total_candidates"] > 0:
            avg_exp = total_experience / stats["total_candidates"]
            st.metric("Avg Experience", f"{avg_exp:.1f} years")
        else:
            st.metric("Avg Experience", "N/A")

def main():
    # Custom CSS for better styling and no flickering
    st.markdown("""
    <style>
    .main {
        padding-top: 1rem;
    }
    
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        min-height: 100vh;
    }
    
    .main-container {
        background: white;
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }
    
    .chat-container {
        max-height: 500px;
        overflow-y: auto;
        padding: 1rem;
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        background: #fafafa;
        margin-bottom: 1rem;
    }
    
    .message {
        margin: 0.5rem 0;
        padding: 0.8rem;
        border-radius: 10px;
        max-width: 85%;
        word-wrap: break-word;
    }
    
    .user-message {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        margin-left: auto;
        text-align: right;
    }
    
    .bot-message {
        background: #f5f5f5;
        border-left: 4px solid #667eea;
        margin-right: auto;
    }
    
    .sidebar .stSelectbox label {
        color: #333 !important;
        font-weight: 500;
    }
    
    .stTextInput > div > div > input {
        border-radius: 25px;
        border: 2px solid #667eea;
        padding: 0.5rem 1rem;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 0.5rem 2rem;
        font-weight: 500;
        transition: all 0.3s;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        text-align: center;
    }
    
    /* Hide Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .element-container iframe {
        background: transparent;
    }
    </style>
    """, unsafe_allow_html=True)

    # Main container
    st.markdown('<div class="main-container">', unsafe_allow_html=True)
    
    # Title
    st.markdown("""
    <div style="text-align: center; margin-bottom: 2rem;">
        <h1 style="color: #667eea; font-size: 2.5rem; margin-bottom: 0.5rem;">
            🎯 TalentScout
        </h1>
        <h3 style="color: #666; font-weight: 300; margin-top: 0;">
            Enhanced AI Hiring Assistant
        </h3>
        <p style="color: #888; font-size: 1.1rem;">
            Your intelligent companion for interview preparation with advanced analytics
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Initialize session state
    if 'chatbot' not in st.session_state:
        st.session_state.chatbot = TalentScoutChatbot()
        st.session_state.chat_history = []
        st.session_state.show_welcome = True

    # Sidebar
    with st.sidebar:
        st.markdown("### ℹ️ About TalentScout")
        
        st.info("""
        **What I do:**
        • Collect your professional information
        • Generate personalized technical questions
        • Help you prepare for interviews
        
        **Privacy:**
        • Your data is anonymized before storage
        • Email & phone are hashed
        • Name reduced to initials
        
        **Commands:**
        Type 'quit', 'exit', or 'bye' to end
        """)

        # Show current state
        st.markdown("### 🔄 Current State")
        state_colors = {
            "greeting": "🟢",
            "collecting_info": "🟡",
            "tech_stack_declared": "🟠",
            "questions_generated": "🔵"
        }
        current_state = st.session_state.chatbot.conversation_state
        st.write(f"{state_colors.get(current_state, '⚪')} **{current_state.replace('_', ' ').title()}**")
        
        # Show progress
        if st.session_state.chatbot.candidate_data:
            st.markdown("### 📋 Progress")
            progress = len(st.session_state.chatbot.candidate_data) / len(st.session_state.chatbot.required_fields)
            st.progress(progress)
            
            st.markdown("**Info Collected:**")
            for field, value in st.session_state.chatbot.candidate_data.items():
                if field not in ['email', 'phone']:
                    display_value = value if len(str(value)) <= 30 else str(value)[:30] + "..."
                    st.write(f"✅ **{field.replace('_', ' ').title()}**")

        # Reset button
        if st.button("🔄 Start Over", help="Reset the conversation"):
            st.session_state.chatbot = TalentScoutChatbot()
            st.session_state.chat_history = []
            st.session_state.show_welcome = True
            st.rerun()

    # Main chat area
    col1, col2, col3 = st.columns([1, 8, 1])
    
    with col2:
        # Chat container
        chat_container = st.container()
        
        with chat_container:
            # Display welcome message
            if st.session_state.show_welcome and not st.session_state.chat_history:
                welcome_msg = (
                    "Hello! I'm TalentScout, your AI hiring assistant. I'm here to help you prepare for "
                    "technical interviews by generating personalized questions based on your skills and experience. "
                    "Let's get started! How can I help you today?"
                )
                
                st.markdown(f"""
                <div class="message bot-message">
                    <strong>🤖 TalentScout:</strong><br>{welcome_msg}
                </div>
                """, unsafe_allow_html=True)

            # Display chat history
            for i, message in enumerate(st.session_state.chat_history):
                if message['role'] == 'user':
                    st.markdown(f"""
                    <div class="message user-message">
                        <strong>👤 You:</strong><br>{message['content']}
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    # Format bot messages with proper line breaks
                    formatted_content = message['content'].replace('\n', '<br>')
                    st.markdown(f"""
                    <div class="message bot-message">
                        <strong>🤖 TalentScout:</strong><br>{formatted_content}
                    </div>
                    """, unsafe_allow_html=True)

        # Input area
        st.markdown("---")
        
        # Create input form to prevent page refresh
        with st.form(key="chat_form", clear_on_submit=True):
            col_input, col_button = st.columns([4, 1])
            
            with col_input:
                user_input = st.text_input(
                    "Your message:",
                    placeholder="Type your message here...",
                    label_visibility="collapsed"
                )
            
            with col_button:
                send_button = st.form_submit_button("Send 📤")

        # Process input
        if send_button and user_input:
            # Add user message to history
            st.session_state.chat_history.append({"role": "user", "content": user_input})
            st.session_state.show_welcome = False

            # Process input and get response
            try:
                with st.spinner("TalentScout is thinking..."):
                    response = st.session_state.chatbot.process_user_input(user_input)
                    st.session_state.chat_history.append({"role": "assistant", "content": response})
            except Exception as e:
                error_response = f"I apologize, but I encountered an error. Please try again or contact support if the issue persists."
                st.session_state.chat_history.append({"role": "assistant", "content": error_response})

            # Rerun to update the display
            st.rerun()

    # Analytics section (only show if we have completed conversations)
    if st.session_state.chatbot.conversation_state == "questions_generated":
        st.markdown("---")
        with st.expander("📊 View Analytics Dashboard", expanded=False):
            create_analytics_dashboard()

    # Close main container
    st.markdown('</div>', unsafe_allow_html=True)

    # Footer
    st.markdown("""
    <div style="text-align: center; margin-top: 2rem; padding: 1rem; color: #888;">
        <p>TalentScout v2.0 - Enhanced AI Interview Assistant</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()