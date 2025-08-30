# bonus_features.py - Additional Features Implementation

import re
from typing import Dict, List, Tuple, Optional
from textblob import TextBlob
from langdetect import detect, DetectorFactory
from llm_client import ask_llm
from prompts import get_sentiment_analysis_prompt, get_multilingual_greeting_prompt

# Set seed for consistent language detection
DetectorFactory.seed = 0

class SentimentAnalyzer:
    """
    Sentiment analysis for candidate responses during interviews.
    """
    
    def __init__(self):
        self.confidence_keywords = {
            'high': ['definitely', 'absolutely', 'certainly', 'confident', 'sure', 'exactly', 'precisely'],
            'medium': ['think', 'believe', 'probably', 'likely', 'assume', 'suppose'],
            'low': ['maybe', 'perhaps', 'uncertain', 'not sure', 'difficult', 'challenging', 'confused']
        }
        
        self.positive_indicators = ['excited', 'love', 'enjoy', 'passionate', 'great', 'excellent', 'amazing']
        self.negative_indicators = ['hate', 'dislike', 'difficult', 'challenging', 'struggle', 'problem', 'issue']
    
    def analyze_sentiment(self, text: str) -> Dict[str, any]:
        """
        Analyze sentiment of candidate response.
        
        Args:
            text: The candidate's response text
            
        Returns:
            Dict containing sentiment analysis results
        """
        if not text or not text.strip():
            return self._empty_analysis()
        
        # Basic TextBlob analysis
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity  # -1 to 1
        subjectivity = blob.sentiment.subjectivity  # 0 to 1
        
        # Determine sentiment category
        if polarity > 0.1:
            sentiment = "Positive"
        elif polarity < -0.1:
            sentiment = "Negative"
        else:
            sentiment = "Neutral"
        
        # Analyze confidence level
        confidence = self._analyze_confidence(text.lower())
        
        # Count keywords
        positive_count = sum(1 for word in self.positive_indicators if word in text.lower())
        negative_count = sum(1 for word in self.negative_indicators if word in text.lower())
        
        # Technical depth analysis
        technical_depth = self._analyze_technical_depth(text)
        
        # Generate AI-powered insights
        ai_insights = self._get_ai_insights(text)
        
        return {
            "sentiment": sentiment,
            "polarity_score": round(polarity, 3),
            "subjectivity_score": round(subjectivity, 3),
            "confidence_level": confidence,
            "positive_indicators": positive_count,
            "negative_indicators": negative_count,
            "technical_depth": technical_depth,
            "word_count": len(text.split()),
            "ai_insights": ai_insights,
            "suggestions": self._generate_suggestions(sentiment, confidence, technical_depth)
        }
    
    def _analyze_confidence(self, text: str) -> str:
        """Analyze confidence level based on language patterns."""
        high_count = sum(1 for word in self.confidence_keywords['high'] if word in text)
        medium_count = sum(1 for word in self.confidence_keywords['medium'] if word in text)
        low_count = sum(1 for word in self.confidence_keywords['low'] if word in text)
        
        # Question marks and hedging language
        question_marks = text.count('?')
        hedging_words = ['kind of', 'sort of', 'i think', 'maybe', 'probably']
        hedging_count = sum(1 for phrase in hedging_words if phrase in text)
        
        # Calculate confidence score
        confidence_score = (high_count * 3) - (low_count * 2) - (question_marks * 1) - (hedging_count * 1.5)
        
        if confidence_score > 2:
            return "High"
        elif confidence_score > 0:
            return "Medium"
        else:
            return "Low"
    
    def _analyze_technical_depth(self, text: str) -> str:
        """Analyze the technical depth of the response."""
        technical_indicators = [
            'implementation', 'architecture', 'algorithm', 'optimization', 'scalability',
            'performance', 'database', 'API', 'framework', 'library', 'design pattern',
            'microservices', 'deployment', 'testing', 'debugging', 'refactoring'
        ]
        
        advanced_indicators = [
            'asynchronous', 'concurrency', 'distributed', 'fault tolerance', 'caching',
            'load balancing', 'containerization', 'orchestration', 'CI/CD', 'monitoring'
        ]
        
        technical_count = sum(1 for word in technical_indicators if word.lower() in text.lower())
        advanced_count = sum(1 for word in advanced_indicators if word.lower() in text.lower())
        
        if advanced_count >= 2 or technical_count >= 4:
            return "Advanced"
        elif technical_count >= 2:
            return "Intermediate"
        else:
            return "Basic"
    
    def _get_ai_insights(self, text: str) -> str:
        """Get AI-powered insights about the candidate response."""
        try:
            insights = ask_llm(
                get_sentiment_analysis_prompt(text),
                max_tokens=200,
                temperature=0.3
            )
            return insights
        except Exception as e:
            return f"Unable to generate AI insights: {str(e)}"
    
    def _generate_suggestions(self, sentiment: str, confidence: str, technical_depth: str) -> List[str]:
        """Generate suggestions for improvement."""
        suggestions = []
        
        if sentiment == "Negative":
            suggestions.append("Try to focus on positive aspects and learning experiences")
        
        if confidence == "Low":
            suggestions.append("Practice articulating your thoughts more confidently")
            suggestions.append("Use concrete examples to support your points")
        
        if technical_depth == "Basic":
            suggestions.append("Include more technical details and implementation specifics")
            suggestions.append("Discuss architecture and design considerations")
        
        if not suggestions:
            suggestions.append("Great response! Continue with this level of detail and confidence")
        
        return suggestions
    
    def _empty_analysis(self) -> Dict[str, any]:
        """Return empty analysis for invalid input."""
        return {
            "sentiment": "Neutral",
            "polarity_score": 0.0,
            "subjectivity_score": 0.0,
            "confidence_level": "Low",
            "positive_indicators": 0,
            "negative_indicators": 0,
            "technical_depth": "Basic",
            "word_count": 0,
            "ai_insights": "No text provided for analysis",
            "suggestions": ["Please provide a response to analyze"]
        }


class MultilingualSupport:
    """
    Multilingual support for the TalentScout application.
    """
    
    SUPPORTED_LANGUAGES = {
        'en': 'English',
        'es': 'Spanish',
        'fr': 'French',
        'de': 'German',
        'pt': 'Portuguese',
        'it': 'Italian',
        'nl': 'Dutch',
        'ru': 'Russian',
        'ja': 'Japanese',
        'ko': 'Korean',
        'zh': 'Chinese',
        'hi': 'Hindi'
    }
    
    LANGUAGE_PROMPTS = {
        'es': {
            'greeting': '¡Hola! Soy TalentScout, tu asistente de IA para contratación.',
            'name_prompt': '¿Cuál es tu nombre completo?',
            'email_prompt': '¿Cuál es tu dirección de correo electrónico?',
            'phone_prompt': '¿Cuál es tu número de teléfono?',
            'experience_prompt': '¿Cuántos años de experiencia profesional tienes?',
            'position_prompt': '¿En qué posición(es) estás interesado/a?',
            'location_prompt': '¿Cuál es tu ubicación actual (ciudad, país)?',
            'tech_stack_prompt': 'Por favor, enumera tu stack tecnológico:',
            'questions_generated': 'Preguntas técnicas generadas exitosamente!',
            'goodbye': '¡Gracias por usar TalentScout! ¡Buena suerte!'
        },
        'fr': {
            'greeting': 'Bonjour ! Je suis TalentScout, votre assistant IA de recrutement.',
            'name_prompt': 'Quel est votre nom complet ?',
            'email_prompt': 'Quelle est votre adresse e-mail ?',
            'phone_prompt': 'Quel est votre numéro de téléphone ?',
            'experience_prompt': 'Combien d\'années d\'expérience professionnelle avez-vous ?',
            'position_prompt': 'À quel(s) poste(s) êtes-vous intéressé(e) ?',
            'location_prompt': 'Où vous situez-vous actuellement (ville, pays) ?',
            'tech_stack_prompt': 'Veuillez lister votre stack technologique :',
            'questions_generated': 'Questions techniques générées avec succès !',
            'goodbye': 'Merci d\'avoir utilisé TalentScout ! Bonne chance !'
        },
        'de': {
            'greeting': 'Hallo! Ich bin TalentScout, Ihr KI-Recruiting-Assistent.',
            'name_prompt': 'Wie ist Ihr vollständiger Name?',
            'email_prompt': 'Wie lautet Ihre E-Mail-Adresse?',
            'phone_prompt': 'Wie lautet Ihre Telefonnummer?',
            'experience_prompt': 'Wie viele Jahre Berufserfahrung haben Sie?',
            'position_prompt': 'An welcher/welchen Position(en) sind Sie interessiert?',
            'location_prompt': 'Wo befinden Sie sich derzeit (Stadt, Land)?',
            'tech_stack_prompt': 'Bitte listen Sie Ihren Tech-Stack auf:',
            'questions_generated': 'Technische Fragen erfolgreich generiert!',
            'goodbye': 'Danke, dass Sie TalentScout verwendet haben! Viel Erfolg!'
        },
        'pt': {
            'greeting': 'Olá! Eu sou o TalentScout, seu assistente de IA para recrutamento.',
            'name_prompt': 'Qual é o seu nome completo?',
            'email_prompt': 'Qual é o seu endereço de e-mail?',
            'phone_prompt': 'Qual é o seu número de telefone?',
            'experience_prompt': 'Quantos anos de experiência profissional você tem?',
            'position_prompt': 'Em qual(is) posição(ões) você está interessado(a)?',
            'location_prompt': 'Qual é a sua localização atual (cidade, país)?',
            'tech_stack_prompt': 'Por favor, liste sua stack tecnológica:',
            'questions_generated': 'Perguntas técnicas geradas com sucesso!',
            'goodbye': 'Obrigado por usar o TalentScout! Boa sorte!'
        }
    }
    
    def __init__(self):
        self.current_language = 'en'
        self.detected_language = None
    
    def detect_language(self, text: str) -> str:
        """
        Detect the language of the input text.
        
        Args:
            text: Input text to analyze
            
        Returns:
            str: Detected language code (e.g., 'en', 'es', 'fr')
        """
        try:
            detected = detect(text)
            if detected in self.SUPPORTED_LANGUAGES:
                self.detected_language = detected
                return detected
            else:
                return 'en'  # Default to English
        except:
            return 'en'  # Default to English if detection fails
    
    def set_language(self, language_code: str) -> bool:
        """
        Set the current language for the conversation.
        
        Args:
            language_code: Language code to set
            
        Returns:
            bool: True if language is supported, False otherwise
        """
        if language_code in self.SUPPORTED_LANGUAGES:
            self.current_language = language_code
            return True
        return False
    
    def get_prompt(self, prompt_key: str, language: Optional[str] = None) -> str:
        """
        Get a localized prompt for the specified language.
        
        Args:
            prompt_key: Key for the prompt to retrieve
            language: Language code (uses current language if None)
            
        Returns:
            str: Localized prompt text
        """
        lang = language or self.current_language
        
        if lang in self.LANGUAGE_PROMPTS and prompt_key in self.LANGUAGE_PROMPTS[lang]:
            return self.LANGUAGE_PROMPTS[lang][prompt_key]
        else:
            # Fallback to English or default prompts
            english_defaults = {
                'greeting': 'Hello! I\'m TalentScout, your AI hiring assistant.',
                'name_prompt': 'What\'s your full name?',
                'email_prompt': 'What\'s your email address?',
                'phone_prompt': 'What\'s your phone number?',
                'experience_prompt': 'How many years of professional experience do you have?',
                'position_prompt': 'What position(s) are you interested in?',
                'location_prompt': 'What\'s your current location (city, country)?',
                'tech_stack_prompt': 'Please list your tech stack:',
                'questions_generated': 'Technical questions generated successfully!',
                'goodbye': 'Thank you for using TalentScout! Good luck!'
            }
            return english_defaults.get(prompt_key, 'Prompt not found')
    
    def translate_tech_stack(self, tech_stack: List[str], target_language: str) -> List[str]:
        """
        Translate tech stack terms (though most are universal).
        
        Args:
            tech_stack: List of technologies
            target_language: Target language code
            
        Returns:
            List[str]: Translated tech stack (mostly unchanged for technical terms)
        """
        # Most technical terms are universal, but we can add specific translations
        translations = {
            'es': {
                'database': 'base de datos',
                'framework': 'marco de trabajo',
                'library': 'biblioteca',
                'frontend': 'interfaz de usuario',
                'backend': 'servidor'
            },
            'fr': {
                'database': 'base de données',
                'framework': 'cadre de travail',
                'library': 'bibliothèque',
                'frontend': 'interface utilisateur',
                'backend': 'serveur'
            },
            'de': {
                'database': 'Datenbank',
                'framework': 'Framework',
                'library': 'Bibliothek',
                'frontend': 'Benutzeroberfläche',
                'backend': 'Server'
            }
        }
        
        if target_language not in translations:
            return tech_stack
        
        translated_stack = []
        for tech in tech_stack:
            translated = translations[target_language].get(tech.lower(), tech)
            translated_stack.append(translated)
        
        return translated_stack
    
    def get_language_selector_options(self) -> Dict[str, str]:
        """Get language options for UI selector."""
        return self.SUPPORTED_LANGUAGES
    
    def format_multilingual_response(self, response: str, include_english: bool = True) -> str:
        """
        Format response with both local language and English if needed.
        
        Args:
            response: The response text in current language
            include_english: Whether to include English translation
            
        Returns:
            str: Formatted multilingual response
        """
        if self.current_language == 'en' or not include_english:
            return response
        
        return f"{response}\n\n*(English: {self._get_english_equivalent(response)})*"
    
    def _get_english_equivalent(self, text: str) -> str:
        """Get English equivalent of text (simplified implementation)."""
        # This is a simplified implementation
        # In production, you might use a translation service
        common_translations = {
            'es': {
                '¡Hola!': 'Hello!',
                'Gracias': 'Thank you',
                '¡Buena suerte!': 'Good luck!'
            },
            'fr': {
                'Bonjour!': 'Hello!',
                'Merci': 'Thank you',
                'Bonne chance!': 'Good luck!'
            },
            'de': {
                'Hallo!': 'Hello!',
                'Danke': 'Thank you',
                'Viel Erfolg!': 'Good luck!'
            }
        }
        
        lang_dict = common_translations.get(self.current_language, {})
        for foreign, english in lang_dict.items():
            text = text.replace(foreign, english)
        
        return text


class EnhancedChatbot:
    """
    Enhanced chatbot with sentiment analysis and multilingual support.
    """
    
    def __init__(self, base_chatbot):
        self.base_chatbot = base_chatbot
        self.sentiment_analyzer = SentimentAnalyzer()
        self.multilingual = MultilingualSupport()
        self.conversation_analytics = {
            'sentiment_history': [],
            'language_switches': [],
            'confidence_trend': []
        }
    
    def process_with_sentiment(self, user_input: str) -> Tuple[str, Dict]:
        """
        Process user input with sentiment analysis.
        
        Args:
            user_input: User's input text
            
        Returns:
            Tuple of (response, sentiment_analysis)
        """
        # Detect language
        detected_lang = self.multilingual.detect_language(user_input)
        if detected_lang != self.multilingual.current_language:
            self.multilingual.set_language(detected_lang)
            self.conversation_analytics['language_switches'].append({
                'timestamp': 'now',  # In production, use actual timestamp
                'from_language': self.multilingual.current_language,
                'to_language': detected_lang
            })
        
        # Perform sentiment analysis
        sentiment_result = self.sentiment_analyzer.analyze_sentiment(user_input)
        
        # Store sentiment history
        self.conversation_analytics['sentiment_history'].append({
            'input': user_input[:50] + '...' if len(user_input) > 50 else user_input,
            'sentiment': sentiment_result['sentiment'],
            'confidence': sentiment_result['confidence_level'],
            'technical_depth': sentiment_result['technical_depth']
        })
        
        # Get base response
        base_response = self.base_chatbot.process_user_input(user_input)
        
        # Enhance response based on sentiment
        enhanced_response = self._enhance_response_with_sentiment(
            base_response, sentiment_result
        )
        
        # Apply multilingual formatting if needed
        final_response = self.multilingual.format_multilingual_response(
            enhanced_response, 
            include_english=(self.multilingual.current_language != 'en')
        )
        
        return final_response, sentiment_result
    
    def _enhance_response_with_sentiment(self, response: str, sentiment: Dict) -> str:
        """
        Enhance response based on sentiment analysis.
        
        Args:
            response: Base response
            sentiment: Sentiment analysis results
            
        Returns:
            str: Enhanced response
        """
        enhancements = []
        
        # Add encouragement for low confidence
        if sentiment['confidence_level'] == 'Low':
            enhancements.append("💪 Remember, confidence comes with practice!")
        
        # Acknowledge positive sentiment
        if sentiment['sentiment'] == 'Positive' and sentiment['confidence_level'] == 'High':
            enhancements.append("🌟 I can sense your enthusiasm - that's great!")
        
        # Encourage technical depth
        if sentiment['technical_depth'] == 'Advanced':
            enhancements.append("🚀 Excellent technical insight!")
        
        if enhancements:
            return f"{response}\n\n{' '.join(enhancements)}"
        
        return response
    
    def get_conversation_summary(self) -> Dict:
        """Get summary of conversation analytics."""
        if not self.conversation_analytics['sentiment_history']:
            return {"message": "No conversation data available"}
        
        sentiments = [entry['sentiment'] for entry in self.conversation_analytics['sentiment_history']]
        confidences = [entry['confidence'] for entry in self.conversation_analytics['sentiment_history']]
        
        return {
            "total_interactions": len(self.conversation_analytics['sentiment_history']),
            "dominant_sentiment": max(set(sentiments), key=sentiments.count),
            "average_confidence": max(set(confidences), key=confidences.count),
            "language_switches": len(self.conversation_analytics['language_switches']),
            "current_language": self.multilingual.SUPPORTED_LANGUAGES.get(
                self.multilingual.current_language, 'English'
            ),
            "sentiment_distribution": {
                sentiment: sentiments.count(sentiment) for sentiment in set(sentiments)
            }
        }