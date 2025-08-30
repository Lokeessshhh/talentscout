import streamlit as st
import json
import re
from typing import Dict, List, Optional
from datetime import datetime
import pandas as pd

# Import custom modules
from llm_client import ask_llm, test_connection
from data_store import (
    anonymize_candidate_data, store_candidate_data,
    load_candidate_data, get_candidate_statistics,
    search_candidates, export_data, validate_data_integrity
)
from prompts import (
    get_greeting_prompt, get_question_generation_prompt,
    get_validation_message, get_encouragement_message
)
from bonus_features import SentimentAnalyzer, MultilingualSupport, EnhancedChatbot

class TalentScoutApp:
    """Main TalentScout Streamlit Application"""

    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
        self.multilingual = MultilingualSupport()
        self.init_session_state()

    def init_session_state(self):
        """Initialize session state variables"""
        if 'stage' not in st.session_state:
            st.session_state.stage = 'greeting'
        if 'candidate_data' not in st.session_state:
            st.session_state.candidate_data = {}
        if 'generated_questions' not in st.session_state:
            st.session_state.generated_questions = {}
        if 'conversation_history' not in st.session_state:
            st.session_state.conversation_history = []
        if 'current_language' not in st.session_state:
            st.session_state.current_language = 'en'
        if 'sentiment_history' not in st.session_state:
            st.session_state.sentiment_history = []
        if 'chat_messages' not in st.session_state:
            st.session_state.chat_messages = []
        if 'current_question' not in st.session_state:
            st.session_state.current_question = 'name'
        if 'awaiting_response' not in st.session_state:
            st.session_state.awaiting_response = False
        if 'data_collection_started' not in st.session_state:
            st.session_state.data_collection_started = False
        if 'greeting_done' not in st.session_state:
            st.session_state.greeting_done = False

    def analyze_sentiment(self, text: str) -> Dict:
        """Analyze sentiment of user input and store it"""
        try:
            sentiment_result = self.sentiment_analyzer.analyze_sentiment(text)
            
            # Ensure the result has required keys with default values
            if not isinstance(sentiment_result, dict):
                sentiment_result = {'label': 'neutral', 'score': 0.5}
            
            # Ensure 'label' exists
            if 'label' not in sentiment_result:
                sentiment_result['label'] = 'neutral'
            
            # Ensure 'score' exists
            if 'score' not in sentiment_result:
                sentiment_result['score'] = 0.5
            
            # Validate score is a number
            try:
                sentiment_result['score'] = float(sentiment_result['score'])
            except (ValueError, TypeError):
                sentiment_result['score'] = 0.5
            
            # Ensure score is between 0 and 1
            sentiment_result['score'] = max(0.0, min(1.0, sentiment_result['score']))
            
            # Add timestamp and store in history
            sentiment_entry = {
                'text': text,
                'sentiment': sentiment_result,
                'timestamp': datetime.now().isoformat()
            }
            st.session_state.sentiment_history.append(sentiment_entry)
            
            return sentiment_result
            
        except Exception as e:
            # Fallback sentiment analysis
            default_sentiment = {'label': 'neutral', 'score': 0.5}
            sentiment_entry = {
                'text': text,
                'sentiment': default_sentiment,
                'timestamp': datetime.now().isoformat()
            }
            st.session_state.sentiment_history.append(sentiment_entry)
            
            # Only show error in development/debug mode
            # st.error(f"Sentiment analysis error: {str(e)}")
            return default_sentiment

    def get_sentiment_response(self, sentiment: Dict) -> str:
        """Generate appropriate response based on sentiment"""
        try:
            sentiment_label = sentiment.get('label', 'neutral').lower()
            score = sentiment.get('score', 0.5)
            
            if sentiment_label == 'positive' and score > 0.7:
                return "I can sense your enthusiasm! That's great energy for interview prep! 🌟"
            elif sentiment_label == 'negative' and score > 0.7:
                return "I understand this might feel overwhelming, but don't worry - I'm here to help you succeed! 💪"
            elif sentiment_label in ['fear', 'anxiety']:
                return "It's completely normal to feel nervous about interviews. Let's work together to build your confidence! 🤗"
            elif sentiment_label in ['joy', 'excitement']:
                return "I love your positive attitude! This energy will serve you well in interviews! 🚀"
            else:
                return ""
        except Exception:
            return ""

    def is_greeting_message(self, text: str) -> bool:
        """Check if the message is a greeting rather than actual data"""
        greetings = [
            'hi', 'hello', 'hey', 'good morning', 'good afternoon', 'good evening',
            'greetings', 'howdy', 'sup', 'yo', 'hola', 'bonjour', 'namaste'
        ]
        
        text_lower = text.lower().strip()
        
        # Check if it's just a greeting
        if text_lower in greetings:
            return True
            
        # Check if it starts with greeting but has more content
        words = text_lower.split()
        if len(words) == 1 and words[0] in greetings:
            return True
            
        return False

    def is_valid_name(self, name: str) -> bool:
        """Validate if the input is a proper name"""
        name = name.strip()
        
        # Check minimum length
        if len(name) < 2:
            return False
            
        # Check if it's just a greeting
        if self.is_greeting_message(name):
            return False
            
        # Check if it contains at least one letter
        if not any(c.isalpha() for c in name):
            return False
            
        # Check if it's not just numbers or special characters
        if name.isdigit() or not any(c.isalnum() for c in name):
            return False
            
        return True

    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def validate_phone(self, phone: str) -> bool:
        """Validate phone number format"""
        # Remove common formatting characters
        cleaned = re.sub(r'[\s\-$$\+]', '', phone)
        # Check if it's mostly digits and reasonable length
        return cleaned.isdigit() and 7 <= len(cleaned) <= 15

    def validate_experience(self, experience: str) -> bool:
        """Validate years of experience"""
        try:
            years = float(experience)
            return 0 <= years <= 50
        except ValueError:
            return False

    def parse_tech_stack(self, tech_input: str) -> List[str]:
        """Parse tech stack from user input"""
        if not tech_input.strip():
            return []
        
        # Split by common separators and clean up
        separators = [',', ';', '\n', '|', ' and ', ' & ']
        tech_list = [tech_input]
        
        for sep in separators:
            new_list = []
            for item in tech_list:
                new_list.extend(item.split(sep))
            tech_list = new_list
        
        # Clean and filter
        clean_list = []
        for tech in tech_list:
            tech = tech.strip()
            if tech and len(tech) > 1:
                clean_list.append(tech.title())
        
        return clean_list

    def get_next_question(self) -> Optional[str]:
        """Get the next question to ask based on current progress"""
        questions_flow = {
            'name': "Hi! I'm TalentScout, your AI interview preparation assistant. What's your full name?",
            'email': "Great to meet you! What's your email address?",
            'phone': "Could you share your phone number?",
            'experience': "How many years of professional experience do you have?",
            'position': "What position(s) are you interested in? (You can mention multiple roles)",
            'location': "Where are you currently located?",
            'tech_stack': "What technologies, programming languages, frameworks, or tools do you work with? Feel free to list as many as you'd like!",
            'confirmation': "Perfect! Let me generate some personalized interview questions for you based on your background."
        }
        
        # Check what information we still need
        data = st.session_state.candidate_data
        
        if not data.get('full_name'):
            return questions_flow['name']
        elif not data.get('email'):
            return questions_flow['email']
        elif not data.get('phone'):
            return questions_flow['phone']
        elif not data.get('years_experience'):
            return questions_flow['experience']
        elif not data.get('desired_positions'):
            return questions_flow['position']
        elif not data.get('current_location'):
            return questions_flow['location']
        elif not data.get('tech_stack'):
            return questions_flow['tech_stack']
        else:
            return questions_flow['confirmation']

    def process_user_response(self, user_input: str) -> str:
        """Process user response and update candidate data"""
        data = st.session_state.candidate_data
        
        # Determine what information we're collecting
        if not data.get('full_name'):
            if not self.is_valid_name(user_input):
                if self.is_greeting_message(user_input):
                    return "Hello! Nice to meet you! 😊 To get started with your interview preparation, could you please tell me your full name?"
                else:
                    return "Please provide your full name (at least 2 characters and not just a greeting)."
            data['full_name'] = user_input.strip()
            return f"Nice to meet you, {user_input}! 😊"
            
        elif not data.get('email'):
            if not self.validate_email(user_input):
                return "Please provide a valid email address (e.g., john@example.com)."
            data['email'] = user_input.strip()
            return "Thanks! Email saved. 📧"
            
        elif not data.get('phone'):
            if not self.validate_phone(user_input):
                return "Please provide a valid phone number."
            data['phone'] = user_input.strip()
            return "Got it! Phone number saved. 📱"
            
        elif not data.get('years_experience'):
            if not self.validate_experience(user_input):
                return "Please provide a valid number of years (0-50)."
            data['years_experience'] = user_input.strip()
            years = float(user_input)
            if years == 0:
                return "Great! Starting your career journey. 🚀"
            elif years < 2:
                return "Awesome! You're building your experience. 💪"
            elif years < 5:
                return "Nice! You have solid experience. 👍"
            else:
                return "Excellent! You bring valuable senior experience. 🌟"
                
        elif not data.get('desired_positions'):
            if len(user_input.strip()) < 3:
                return "Please tell me about the position(s) you're interested in."
            data['desired_positions'] = user_input.strip()
            return "Perfect! I'll tailor questions for those roles. 🎯"
            
        elif not data.get('current_location'):
            if len(user_input.strip()) < 2:
                return "Please provide your current location."
            data['current_location'] = user_input.strip()
            return "Thanks! Location noted. 📍"
            
        elif not data.get('tech_stack'):
            if len(user_input.strip()) < 2:
                return "Please list at least one technology you work with."
            tech_list = self.parse_tech_stack(user_input)
            if not tech_list:
                return "I couldn't parse any technologies. Could you list them separated by commas?"
            data['tech_stack'] = tech_list
            return f"Excellent! I found {len(tech_list)} technologies: {', '.join(tech_list[:5])}{'...' if len(tech_list) > 5 else ''} 💻"
        
        return "Thank you!"

    def add_message(self, role: str, content: str):
        """Add a message to the chat history"""
        st.session_state.chat_messages.append({
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat()
        })

    def get_safe_sentiment_data(self, sentiment_entry: Dict) -> Dict:
        """Safely extract sentiment data with fallbacks"""
        try:
            sentiment = sentiment_entry.get('sentiment', {})
            return {
                'label': sentiment.get('label', 'neutral'),
                'score': float(sentiment.get('score', 0.5))
            }
        except (ValueError, TypeError):
            return {'label': 'neutral', 'score': 0.5}

    def render_sidebar(self):
        """Render sidebar with navigation and settings"""
        with st.sidebar:
            st.title("TalentScout")
            st.markdown("---")
            
            # Language selector
            st.subheader("Language / Idioma")
            languages = self.multilingual.get_language_selector_options()
            selected_lang = st.selectbox(
                "Select Language",
                options=list(languages.keys()),
                format_func=lambda x: languages[x],
                index=0 if st.session_state.current_language == 'en' else list(languages.keys()).index(st.session_state.current_language)
            )
            
            if selected_lang != st.session_state.current_language:
                st.session_state.current_language = selected_lang
                self.multilingual.set_language(selected_lang)
                st.rerun()
            
            # Navigation
            st.markdown("---")
            st.subheader("Navigation")
            
            page = st.radio(
                "Go to:",
                ["Interview Prep", "Analytics Dashboard", "Data Management"],
                index=0
            )
            
            # Progress indicator for chat
            if page == "Interview Prep":
                st.markdown("---")
                st.subheader("Progress")
                data = st.session_state.candidate_data
                progress_items = [
                    ("Name", bool(data.get('full_name'))),
                    ("Email", bool(data.get('email'))),
                    ("Phone", bool(data.get('phone'))),
                    ("Experience", bool(data.get('years_experience'))),
                    ("Position", bool(data.get('desired_positions'))),
                    ("Location", bool(data.get('current_location'))),
                    ("Tech Stack", bool(data.get('tech_stack')))
                ]
                
                for item, completed in progress_items:
                    status = "✅" if completed else "⏳"
                    st.write(f"{status} {item}")
                
                progress_value = sum(1 for _, completed in progress_items if completed) / len(progress_items)
                st.progress(progress_value)
                
                # Sentiment Analysis Display
                if st.session_state.sentiment_history:
                    st.markdown("---")
                    st.subheader("Sentiment Analysis")
                    
                    try:
                        # Get latest sentiment safely
                        latest_entry = st.session_state.sentiment_history[-1]
                        latest_sentiment = self.get_safe_sentiment_data(latest_entry)
                        
                        sentiment_label = latest_sentiment['label'].title()
                        sentiment_score = latest_sentiment['score']
                        
                        # Display sentiment with color coding
                        if sentiment_label.lower() == 'positive':
                            st.success(f"😊 {sentiment_label} ({sentiment_score:.2f})")
                        elif sentiment_label.lower() == 'negative':
                            st.error(f"😔 {sentiment_label} ({sentiment_score:.2f})")
                        else:
                            st.info(f"😐 {sentiment_label} ({sentiment_score:.2f})")
                        
                        # Show sentiment trend
                        if len(st.session_state.sentiment_history) >= 3:
                            try:
                                recent_sentiments = []
                                for entry in st.session_state.sentiment_history[-3:]:
                                    safe_data = self.get_safe_sentiment_data(entry)
                                    recent_sentiments.append(safe_data['score'])
                                
                                if recent_sentiments:
                                    avg_sentiment = sum(recent_sentiments) / len(recent_sentiments)
                                    
                                    if avg_sentiment > 0.6:
                                        st.success("📈 Positive trend!")
                                    elif avg_sentiment < 0.4:
                                        st.warning("📉 Let's boost your mood!")
                                    else:
                                        st.info("📊 Stable sentiment")
                            except Exception:
                                st.info("📊 Analyzing sentiment trend...")
                    
                    except Exception:
                        st.info("😐 Neutral (analyzing...)")
            
            # Connection status
            st.markdown("---")
            st.subheader("Connection Status")
            if st.button("Test LLM Connection"):
                with st.spinner("Testing..."):
                    if test_connection():
                        st.success("Connected to NVIDIA API!")
                    else:
                        st.error("Connection failed. Check API key.")
            
            # Reset chat button
            if page == "Interview Prep" and st.session_state.chat_messages:
                st.markdown("---")
                if st.button("🔄 Start New Chat", type="secondary"):
                    self.reset_chat()
            
            return page

    def render_chat_interface(self):
        """Render the main chat interface"""
        st.title("🎯 TalentScout Chat")
        st.markdown("*Your AI-powered technical interview preparation assistant*")
        
        # Initialize chat if empty
        if not st.session_state.chat_messages:
            welcome_msg = "Hi there! 👋 I'm TalentScout, your AI interview preparation assistant."
            self.add_message("assistant", welcome_msg)
            
            # Ask for the name explicitly
            next_question = self.get_next_question()
            if next_question:
                self.add_message("assistant", next_question)
        
        # Chat container
        chat_container = st.container()
        
        with chat_container:
            # Display chat messages
            for message in st.session_state.chat_messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
                    
                    # Add timestamp for assistant messages
                    if message["role"] == "assistant":
                        timestamp = datetime.fromisoformat(message["timestamp"]).strftime("%H:%M")
                        st.caption(f"🕒 {timestamp}")
        
        # Chat input
        if prompt := st.chat_input("Type your message here..."):
            # Add user message
            self.add_message("user", prompt)
            
            # Display user message immediately
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Process response
            self.handle_user_input(prompt)

    def handle_user_input(self, user_input: str):
        """Handle user input and generate appropriate response"""
        try:
            # Analyze sentiment of user input
            sentiment = self.analyze_sentiment(user_input)
            sentiment_response = self.get_sentiment_response(sentiment)
            
            # Check if we're still collecting basic info
            if not self.is_data_collection_complete():
                # Process the response and get feedback
                feedback = self.process_user_response(user_input)
                
                # Combine feedback with sentiment response if available
                if sentiment_response:
                    feedback = f"{feedback}\n\n{sentiment_response}"
                
                # Add feedback message
                with st.chat_message("assistant"):
                    st.markdown(feedback)
                self.add_message("assistant", feedback)
                
                # Get next question
                next_question = self.get_next_question()
                if next_question and not self.is_data_collection_complete():
                    with st.chat_message("assistant"):
                        st.markdown(next_question)
                    self.add_message("assistant", next_question)
                elif self.is_data_collection_complete():
                    # Generate questions
                    self.generate_interview_questions()
            
            else:
                # Data collection is complete, handle general conversation
                self.handle_general_conversation(user_input, sentiment_response)
                
        except Exception as e:
            error_msg = f"I apologize, but I encountered an error: {str(e)}. Could you please try again?"
            with st.chat_message("assistant"):
                st.markdown(error_msg)
            self.add_message("assistant", error_msg)

    def is_data_collection_complete(self) -> bool:
        """Check if all required data has been collected"""
        required_fields = ['full_name', 'email', 'phone', 'years_experience', 
                          'desired_positions', 'current_location', 'tech_stack']
        data = st.session_state.candidate_data
        return all(data.get(field) for field in required_fields)

    def generate_interview_questions(self):
        """Generate interview questions based on collected data"""
        try:
            with st.spinner("🤖 Generating your personalized interview questions..."):
                # Store candidate data
                anonymized_data = anonymize_candidate_data(st.session_state.candidate_data)
                store_candidate_data(anonymized_data)
                
                # Generate questions
                tech_stack = st.session_state.candidate_data['tech_stack']
                questions_prompt = get_question_generation_prompt(tech_stack)
                
                response = ask_llm(questions_prompt, max_tokens=2000)
                questions_json = json.loads(response)
                st.session_state.generated_questions = questions_json
                
                # Success message
                success_msg = f"🎉 Perfect! I've generated {sum(len(q) for q in questions_json.values())} personalized interview questions across {len(questions_json)} technology areas. You can now practice with these questions!"
                
                with st.chat_message("assistant"):
                    st.markdown(success_msg)
                    
                    # Show questions summary
                    st.markdown("**Here's what I've prepared for you:**")
                    for tech, questions in questions_json.items():
                        st.markdown(f"• **{tech}**: {len(questions)} questions")
                    
                    st.markdown("You can now ask me to show you questions for any specific technology, or type 'show all questions' to see everything!")
                
                self.add_message("assistant", success_msg)
                
                # Change stage
                st.session_state.stage = 'questions_ready'
                
        except Exception as e:
            error_msg = f"I had trouble generating questions: {str(e)}. Let me try again or you can ask me to retry."
            with st.chat_message("assistant"):
                st.markdown(error_msg)
            self.add_message("assistant", error_msg)

    def handle_general_conversation(self, user_input: str, sentiment_response: str = ""):
        """Handle conversation after data collection is complete"""
        user_input_lower = user_input.lower()
        
        try:
            # Check for specific commands
            if any(phrase in user_input_lower for phrase in ['show questions', 'see questions', 'view questions', 'questions for']):
                self.show_questions_response(user_input)
            elif any(phrase in user_input_lower for phrase in ['practice', 'help me practice', 'let\'s practice']):
                self.start_practice_session()
            elif 'generate new' in user_input_lower or 'new questions' in user_input_lower:
                self.generate_interview_questions()
            elif any(phrase in user_input_lower for phrase in ['summary', 'my info', 'my profile']):
                self.show_profile_summary()
            else:
                # Use LLM for general conversation
                self.handle_llm_conversation(user_input, sentiment_response)
                
        except Exception as e:
            error_msg = f"I encountered an error: {str(e)}. How else can I help you?"
            with st.chat_message("assistant"):
                st.markdown(error_msg)
            self.add_message("assistant", error_msg)

    def show_questions_response(self, user_input: str):
        """Show questions based on user request"""
        if not st.session_state.generated_questions:
            msg = "I haven't generated questions yet. Let me do that now!"
            with st.chat_message("assistant"):
                st.markdown(msg)
            self.add_message("assistant", msg)
            self.generate_interview_questions()
            return
        
        questions = st.session_state.generated_questions
        user_input_lower = user_input.lower()
        
        # Check if user asked for specific technology
        requested_tech = None
        for tech in questions.keys():
            if tech.lower() in user_input_lower:
                requested_tech = tech
                break
        
        with st.chat_message("assistant"):
            if requested_tech:
                st.markdown(f"**{requested_tech} Questions:**")
                for i, question in enumerate(questions[requested_tech], 1):
                    st.markdown(f"{i}. {question}")
                msg = f"Here are your {requested_tech} questions! Would you like to practice answering any of these?"
            else:
                st.markdown("**All Your Interview Questions:**")
                for tech, tech_questions in questions.items():
                    st.markdown(f"**{tech}:**")
                    for i, question in enumerate(tech_questions, 1):
                        st.markdown(f"  {i}. {question}")
                    st.markdown("")
                msg = "Here are all your questions! Which technology would you like to practice with?"
            
            st.markdown(msg)
        
        self.add_message("assistant", f"Showed questions. {msg}")

    def start_practice_session(self):
        """Start a practice session"""
        msg = "Great! Let's start practicing. Which technology would you like to focus on? Or would you like me to pick a random question for you?"
        with st.chat_message("assistant"):
            st.markdown(msg)
        self.add_message("assistant", msg)

    def show_profile_summary(self):
        """Show user's profile summary"""
        data = st.session_state.candidate_data
        
        with st.chat_message("assistant"):
            st.markdown("**Your Profile Summary:**")
            st.markdown(f"• **Name:** {data.get('full_name', 'N/A')}")
            st.markdown(f"• **Experience:** {data.get('years_experience', 'N/A')} years")
            st.markdown(f"• **Interested in:** {data.get('desired_positions', 'N/A')}")
            st.markdown(f"• **Location:** {data.get('current_location', 'N/A')}")
            st.markdown(f"• **Technologies:** {', '.join(data.get('tech_stack', []))}")
            
            if st.session_state.generated_questions:
                total_questions = sum(len(q) for q in st.session_state.generated_questions.values())
                st.markdown(f"• **Questions Generated:** {total_questions}")
            
            # Show sentiment summary
            if st.session_state.sentiment_history:
                try:
                    recent_sentiments = []
                    for entry in st.session_state.sentiment_history[-5:]:  # Last 5 interactions
                        safe_data = self.get_safe_sentiment_data(entry)
                        recent_sentiments.append(safe_data['score'])
                    
                    if recent_sentiments:
                        avg_sentiment = sum(recent_sentiments) / len(recent_sentiments)
                        sentiment_trend = "Positive" if avg_sentiment > 0.6 else "Negative" if avg_sentiment < 0.4 else "Neutral"
                        st.markdown(f"• **Recent Sentiment:** {sentiment_trend} (avg: {avg_sentiment:.2f})")
                except Exception:
                    st.markdown("• **Recent Sentiment:** Analyzing...")
            
            st.markdown("Is there anything you'd like to update?")
        
        self.add_message("assistant", "Showed profile summary")

    def handle_llm_conversation(self, user_input: str, sentiment_response: str = ""):
        """Handle general conversation using LLM"""
        try:
            # Create context-aware prompt
            context = f"""
            You are TalentScout, an AI interview preparation assistant. The user has already provided their information:
            - Name: {st.session_state.candidate_data.get('full_name', 'Unknown')}
            - Experience: {st.session_state.candidate_data.get('years_experience', 'Unknown')} years
            - Technologies: {', '.join(st.session_state.candidate_data.get('tech_stack', []))}
            - Interested in: {st.session_state.candidate_data.get('desired_positions', 'Unknown')}
            
            You have already generated interview questions for them. Be helpful, encouraging, and focus on interview preparation.
            Keep responses concise and actionable.
            
            User message: {user_input}
            """
            
            response = ask_llm(context, max_tokens=500)
            
            # Combine with sentiment response if available
            if sentiment_response:
                response = f"{response}\n\n{sentiment_response}"
            
            with st.chat_message("assistant"):
                st.markdown(response)
            
            self.add_message("assistant", response)
            
        except Exception as e:
            fallback_msg = "I'm here to help you prepare for interviews! You can ask me to show your questions, help you practice, or ask any interview-related questions."
            if sentiment_response:
                fallback_msg = f"{fallback_msg}\n\n{sentiment_response}"
                
            with st.chat_message("assistant"):
                st.markdown(fallback_msg)
            self.add_message("assistant", fallback_msg)

    def reset_chat(self):
        """Reset the chat and start over"""
        keys_to_reset = ['chat_messages', 'candidate_data', 'generated_questions', 
                        'current_question', 'awaiting_response', 'stage', 
                        'data_collection_started', 'greeting_done', 'sentiment_history']
        for key in keys_to_reset:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

    def render_analytics_dashboard(self):
        """Render analytics dashboard"""
        st.title("📊 Analytics Dashboard")
        
        # Candidate statistics
        try:
            stats = get_candidate_statistics()
        
        # Key metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Candidates", stats.get('total_candidates', 0))
            with col2:
                st.metric("Recent Submissions", stats.get('recent_submissions', 0))
            with col3:
                sentiment_count = len(st.session_state.sentiment_history)
                st.metric("Responses Analyzed", sentiment_count)
            with col4:
                languages = len(self.multilingual.SUPPORTED_LANGUAGES)
                st.metric("Supported Languages", languages)
            
            # Sentiment Analysis Dashboard
            if st.session_state.sentiment_history:
                st.subheader("🎭 Sentiment Analysis Dashboard")
                
                try:
                    # Create sentiment dataframe with safe data extraction
                    sentiment_data = []
                    for entry in st.session_state.sentiment_history:
                        safe_sentiment = self.get_safe_sentiment_data(entry)
                        sentiment_data.append({
                            'timestamp': entry.get('timestamp', datetime.now().isoformat()),
                            'text': entry.get('text', '')[:50] + "..." if len(entry.get('text', '')) > 50 else entry.get('text', ''),
                            'sentiment': safe_sentiment['label'],
                            'score': safe_sentiment['score']
                        })
                    
                    if sentiment_data:
                        df_sentiment = pd.DataFrame(sentiment_data)
                        
                        # Sentiment distribution
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.subheader("Sentiment Distribution")
                            sentiment_counts = df_sentiment['sentiment'].value_counts()
                            st.bar_chart(sentiment_counts)
                        
                        with col2:
                            st.subheader("Sentiment Over Time")
                            df_sentiment['timestamp'] = pd.to_datetime(df_sentiment['timestamp'])
                            df_sentiment = df_sentiment.sort_values('timestamp')
                            st.line_chart(df_sentiment.set_index('timestamp')['score'])
                        
                        # Detailed sentiment table
                        st.subheader("Detailed Sentiment Analysis")
                        st.dataframe(df_sentiment, use_container_width=True)
                        
                        # Sentiment insights
                        st.subheader("Sentiment Insights")
                        avg_sentiment = df_sentiment['score'].mean()
                        most_common_sentiment = df_sentiment['sentiment'].mode()[0] if not df_sentiment.empty else 'neutral'
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Average Sentiment Score", f"{avg_sentiment:.2f}")
                        with col2:
                            st.metric("Most Common Sentiment", most_common_sentiment.title())
                        with col3:
                            if len(df_sentiment) > 1:
                                sentiment_trend = "📈 Improving" if df_sentiment['score'].iloc[-1] > df_sentiment['score'].iloc[0] else "📉 Declining" if df_sentiment['score'].iloc[-1] < df_sentiment['score'].iloc[0] else "➡️ Stable"
                            else:
                                sentiment_trend = "➡️ Stable"
                            st.metric("Trend", sentiment_trend)
                    else:
                        st.info("No sentiment data available for analysis")
                        
                except Exception as e:
                    st.error(f"Error processing sentiment data: {str(e)}")
                    st.info("Sentiment analysis data may be corrupted. Try resetting the chat.")
            
            # Current session stats
            if st.session_state.chat_messages:
                st.subheader("Current Session Stats")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Messages Exchanged", len(st.session_state.chat_messages))
                with col2:
                    questions_generated = sum(len(q) for q in st.session_state.generated_questions.values()) if st.session_state.generated_questions else 0
                    st.metric("Questions Generated", questions_generated)
                with col3:
                    completion = "100%" if self.is_data_collection_complete() else "In Progress"
                    st.metric("Profile Completion", completion)
            
            # Charts
            if stats.get('total_candidates', 0) > 0:
                # Experience distribution
                st.subheader("Experience Level Distribution")
                exp_data = stats.get('experience_levels', {})
                if exp_data:
                    df_exp = pd.DataFrame(list(exp_data.items()), columns=['Experience', 'Count'])
                    st.bar_chart(df_exp.set_index('Experience'))
                
                # Tech stack popularity
                st.subheader("Popular Technologies")
                tech_data = stats.get('tech_stack_distribution', {})
                if tech_data:
                    # Show top 10
                    sorted_tech = sorted(tech_data.items(), key=lambda x: x[1], reverse=True)[:10]
                    df_tech = pd.DataFrame(sorted_tech, columns=['Technology', 'Count'])
                    st.bar_chart(df_tech.set_index('Technology'))
        
        except Exception as e:
            st.error(f"Error loading analytics: {str(e)}")
        
        # Chat history analysis
        if st.session_state.chat_messages:
            st.subheader("Chat History")
            with st.expander("View Conversation", expanded=False):
                for msg in st.session_state.chat_messages:
                    role_icon = "🤖" if msg["role"] == "assistant" else "👤"
                    timestamp = datetime.fromisoformat(msg["timestamp"]).strftime("%H:%M:%S")
                    st.write(f"{role_icon} **{msg['role'].title()}** ({timestamp}): {msg['content']}")

    def render_data_management(self):
        """Render data management interface"""
        st.title("🗄️ Data Management")
        
        tabs = st.tabs(["View Data", "Search", "Export", "Validation", "Sentiment Export"])
        
        with tabs[0]:  # View Data
            st.subheader("Stored Candidates")
            try:
                candidates = load_candidate_data()
                if candidates:
                    # Convert to DataFrame for display
                    df = pd.DataFrame(candidates)
                    
                    # Select columns to display
                    display_cols = ['name_initials', 'years_experience', 'desired_positions', 
                                  'current_location', 'tech_stack', 'timestamp']
                    available_cols = [col for col in display_cols if col in df.columns]
                    
                    st.dataframe(df[available_cols], use_container_width=True)
                    
                    st.info(f"Showing {len(candidates)} candidates (anonymized data)")
                else:
                    st.info("No candidate data available")
            except Exception as e:
                st.error(f"Error loading data: {str(e)}")
        
        with tabs[1]:  # Search
            st.subheader("Search Candidates")
            
            col1, col2 = st.columns(2)
            with col1:
                search_query = st.text_input("Search Query")
            with col2:
                search_field = st.selectbox(
                    "Search Field",
                    ["All Fields", "tech_stack", "desired_positions", "current_location", "years_experience"]
                )
            
            if st.button("Search") and search_query:
                try:
                    field = None if search_field == "All Fields" else search_field
                    results = search_candidates(search_query, field)
                    
                    if results:
                        st.success(f"Found {len(results)} matching candidates")
                        df_results = pd.DataFrame(results)
                        st.dataframe(df_results, use_container_width=True)
                    else:
                        st.info("No matching candidates found")
                except Exception as e:
                    st.error(f"Search error: {str(e)}")
        
        with tabs[2]:  # Export
            st.subheader("Export Data")
            
            export_format = st.radio("Export Format", ["JSON", "CSV"])
            
            if st.button("Export Data"):
                try:
                    exported_data = export_data(export_format.lower())
                    
                    if exported_data:
                        filename = f"candidates_export.{export_format.lower()}"
                        st.download_button(
                            label=f"Download {export_format}",
                            data=exported_data,
                            file_name=filename,
                            mime=f"application/{export_format.lower()}"
                        )
                    else:
                        st.info("No data to export")
                except Exception as e:
                    st.error(f"Export error: {str(e)}")
        
        with tabs[3]:  # Validation
            st.subheader("Data Validation")
            
            if st.button("Validate Data Integrity"):
                try:
                    validation_results = validate_data_integrity()
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Records", validation_results['total_records'])
                    with col2:
                        st.metric("Valid Records", validation_results['valid_records'])
                    with col3:
                        st.metric("Invalid Records", validation_results['invalid_records'])
                    
                    if validation_results['errors']:
                        st.subheader("Validation Errors")
                        for error in validation_results['errors']:
                            st.error(error)
                    else:
                        st.success("All data is valid!")
                        
                except Exception as e:
                    st.error(f"Validation error: {str(e)}")
        
        with tabs[4]:  # Sentiment Export
            st.subheader("Sentiment Data Export")
            
            if st.session_state.sentiment_history:
                st.info(f"Available sentiment records: {len(st.session_state.sentiment_history)}")
                
                export_sentiment_format = st.radio("Sentiment Export Format", ["JSON", "CSV"], key="sentiment_export")
                
                if st.button("Export Sentiment Data"):
                    try:
                        sentiment_data = []
                        for entry in st.session_state.sentiment_history:
                            safe_sentiment = self.get_safe_sentiment_data(entry)
                            sentiment_data.append({
                                'timestamp': entry.get('timestamp', datetime.now().isoformat()),
                                'text': entry.get('text', ''),
                                'sentiment_label': safe_sentiment['label'],
                                'sentiment_score': safe_sentiment['score']
                            })
                        
                        if export_sentiment_format == "JSON":
                            import json
                            exported_sentiment = json.dumps(sentiment_data, indent=2)
                            mime_type = "application/json"
                        else:  # CSV
                            df_sentiment_export = pd.DataFrame(sentiment_data)
                            exported_sentiment = df_sentiment_export.to_csv(index=False)
                            mime_type = "text/csv"
                        
                        filename = f"sentiment_analysis.{export_sentiment_format.lower()}"
                        st.download_button(
                            label=f"Download Sentiment {export_sentiment_format}",
                            data=exported_sentiment,
                            file_name=filename,
                            mime=mime_type
                        )
                    except Exception as e:
                        st.error(f"Sentiment export error: {str(e)}")
                
                # Show sentiment statistics
                st.subheader("Sentiment Statistics")
                if st.session_state.sentiment_history:
                    try:
                        sentiment_stats = []
                        for entry in st.session_state.sentiment_history:
                            safe_sentiment = self.get_safe_sentiment_data(entry)
                            sentiment_stats.append({
                                'sentiment': safe_sentiment['label'],
                                'score': safe_sentiment['score']
                            })
                        
                        if sentiment_stats:
                            sentiment_df = pd.DataFrame(sentiment_stats)
                            
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Total Analyzed", len(sentiment_df))
                            with col2:
                                avg_score = sentiment_df['score'].mean()
                                st.metric("Average Score", f"{avg_score:.3f}")
                            with col3:
                                most_common = sentiment_df['sentiment'].mode()[0] if not sentiment_df.empty else 'neutral'
                                st.metric("Most Common", most_common.title())
                            
                            # Sentiment breakdown
                            st.subheader("Sentiment Breakdown")
                            sentiment_counts = sentiment_df['sentiment'].value_counts()
                            for sentiment, count in sentiment_counts.items():
                                percentage = (count / len(sentiment_df)) * 100
                                st.write(f"**{sentiment.title()}**: {count} ({percentage:.1f}%)")
                        else:
                            st.info("No valid sentiment data for statistics")
                    except Exception as e:
                        st.error(f"Error calculating sentiment statistics: {str(e)}")
            else:
                st.info("No sentiment data available for export")

    def run(self):
        """Main application runner"""
        # Configure page
        st.set_page_config(
            page_title="TalentScout - AI Hiring Assistant",
            page_icon="🎯",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Custom CSS
        st.markdown("""
        <style>
        .main > div {
            padding: 1rem;
        }
        .stChatMessage {
            margin-bottom: 1rem;
        }
        .stChatInputContainer {
            border-top: 1px solid #e0e0e0;
            padding-top: 1rem;
            margin-top: 2rem;
        }
        .chat-container {
            height: 60vh;
            overflow-y: auto;
            padding: 1rem;
            border: 1px solid #e0e0e0;
            border-radius: 10px;
            margin-bottom: 1rem;
        }
        .sentiment-positive {
            background-color: #d4edda;
            border-left: 4px solid #28a745;
            padding: 10px;
            margin: 5px 0;
        }
        .sentiment-negative {
            background-color: #f8d7da;
            border-left: 4px solid #dc3545;
            padding: 10px;
            margin: 5px 0;
        }
        .sentiment-neutral {
            background-color: #e2e3e5;
            border-left: 4px solid #6c757d;
            padding: 10px;
            margin: 5px 0;
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Render sidebar and get current page
        current_page = self.render_sidebar()
        
        # Route to appropriate page
        if current_page == "Interview Prep":
            self.render_chat_interface()
        elif current_page == "Analytics Dashboard":
            self.render_analytics_dashboard()
        elif current_page == "Data Management":
            self.render_data_management()
        
        # Footer
        st.markdown("---")
        st.markdown("*TalentScout - AI-Powered Technical Interview Preparation with Sentiment Analysis*")

# Main execution
if __name__ == "__main__":
    app = TalentScoutApp()
    app.run()