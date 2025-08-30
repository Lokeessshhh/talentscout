# 🎯 TalentScout - AI Hiring Assistant Chatbot

An intelligent hiring assistant that helps candidates prepare for technical interviews by collecting their information, analyzing their tech stack, and generating personalized technical questions using NVIDIA's Nemotron-9B LLM.

## 🚀 Features

- **Interactive Chat Interface**: Clean Streamlit-based conversational UI
- **Smart Data Collection**: Collects candidate information through natural conversation
- **Privacy-First Anonymization**: Hashes sensitive data (email, phone) and reduces names to initials
- **Personalized Question Generation**: Creates 3-5 technical questions per technology in the candidate's stack
- **Multiple Difficulty Levels**: Questions range from basic concepts to advanced architecture scenarios
- **Real-time Processing**: Uses NVIDIA Nemotron-9B for intelligent response generation
- **Data Analytics**: Built-in statistics and search capabilities
- **Multilingual Support**: Basic support for multiple languages
- **Sentiment Analysis**: Optional analysis of candidate responses

## 📋 Requirements

- Python 3.8+
- NVIDIA API Key (for Nemotron-9B access)
- Streamlit
- OpenAI Python client

## 🛠️ Installation & Setup

### 1. Clone or Create Project Directory

```bash
mkdir talentscout
cd talentscout
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Set Up Environment Variables

Create a `.env` file in the project root:

```env
NVIDIA_API_KEY=your_nvidia_api_key_here
DEBUG_MODE=false
```

**Or** use Streamlit secrets by creating `.streamlit/secrets.toml`:

```toml
NVIDIA_API_KEY = "your_nvidia_api_key_here"
```

### 4. Get Your NVIDIA API Key

1. Visit [NVIDIA Developer Portal](https://developer.nvidia.com/)
2. Sign up/Login and navigate to API services
3. Generate an API key for Nemotron-9B access
4. Add it to your environment variables

### 5. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

## 🏗️ Project Structure

```
talentscout/
├── app.py                    # Main Streamlit application
├── llm_client.py            # NVIDIA API client wrapper
├── prompts.py               # Prompt templates and management
├── data_store.py            # Data anonymization and storage
├── requirements.txt         # Python dependencies
├── README.md               # This file
├── candidates_anonymized.jsonl  # Generated data file (created at runtime)
└── .streamlit/             # Streamlit configuration (optional)
    └── secrets.toml        # API keys and secrets
```

## 🔐 Privacy & Anonymization

TalentScout implements robust privacy protection:

### Data Anonymization Process

1. **Name Reduction**: Full names are converted to initials only
   - "John Smith" → "J.S."

2. **Sensitive Data Hashing**: Email and phone numbers are hashed using SHA-256 with salt
   - "john@email.com" → "a1b2c3d4e5f6..."
   - "+1-555-123-4567" → "x9y8z7w6v5u4..."

3. **Metadata Addition**: 
   - Timestamps for analytics
   - Session IDs for tracking (non-reversible)
   - Technology counts and preferences

### Data Storage

- **Format**: JSONL (JSON Lines) for efficient streaming and processing
- **Location**: Local file `candidates_anonymized.jsonl`
- **Retention**: Configurable cleanup after 90 days (default)

## 🤖 Prompt Engineering Strategy

### 1. Greeting Prompts
- Warm, professional welcome
- Sets expectations about the process
- Encourages engagement

### 2. Question Generation Prompts
- **Structured Output**: Forces JSON format for consistency
- **Difficulty Levels**: Explicitly requests easy, intermediate, and advanced questions
- **Real-world Focus**: Emphasizes practical over theoretical knowledge
- **Technology-Specific**: Tailored questions per technology

### 3. Error Handling
- Graceful degradation when LLM responses fail
- Fallback question generation
- User-friendly error messages

### Example Question Generation Strategy:
```
For each technology (e.g., Python):
1. Basic: "What are Python's main data types?"
2. Intermediate: "Explain decorators and provide a practical example"
3. Advanced: "How would you design a scalable Python API architecture?"
```

## 💡 Usage Examples

### Basic Conversation Flow

1. **Start**: User opens the app and sees greeting
2. **Data Collection**: Bot asks for name, email, phone, experience, etc.
3. **Tech Stack Declaration**: "Python, Django, React, PostgreSQL"
4. **Question Generation**: Bot generates 3-5 questions per technology
5. **Completion**: User receives personalized interview questions

### Sample Generated Questions

**Python:**
- What are the key differences between lists and tuples in Python?
- Explain how Python's GIL affects multi-threading and suggest alternatives.
- Design a scalable microservice architecture using Python for an e-commerce platform.

**React:**
- What is the virtual DOM and how does it improve performance?
- Implement a custom hook for managing API calls with loading states.
- How would you structure a large React application for maintainability?

## 🎛️ Configuration Options

### Environment Variables

- `NVIDIA_API_KEY`: Your NVIDIA API key (required)
- `DEBUG_MODE`: Enable debug logging (optional, default: false)
- `MAX_RETRIES`: Maximum API retry attempts (optional, default: 3)
- `DATA_RETENTION_DAYS`: Days to keep candidate data (optional, default: 90)

### Streamlit Configuration

Create `.streamlit/config.toml` for UI customization:

```toml
[theme]
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"

[server]
port = 8501
enableCORS = false
```

## 📊 Analytics & Monitoring

### Built-in Statistics

The application provides analytics on:
- Total candidates processed
- Technology stack distribution
- Experience level breakdown
- Geographic distribution
- Recent activity (24-hour window)

### Data Export

Export anonymized data in JSON or CSV format:

```python
from data_store import export_data

# Export as JSON
json_data = export_data("json")

# Export as CSV
csv_data = export_data("csv")
```

## 🌍 Multilingual Support

Basic multilingual support included:

### Supported Languages
- English (primary)
- Spanish
- French
- German
- Portuguese

### Adding New Languages

1. Extend `get_multilingual_greeting_prompt()` in `prompts.py`
2. Add language detection logic
3. Update UI strings in `app.py`

## 🔍 Troubleshooting

### Common Issues

**1. API Key Errors**
```
Error: NVIDIA API key is required
```
- Solution: Ensure your API key is set in environment variables or Streamlit secrets

**2. Connection Timeouts**
```
Error: Failed to get LLM response after 3 attempts
```
- Solution: Check internet connection and API key validity
- Try reducing `max_tokens` parameter

**3. JSON Parsing Errors**
```
Error: Could not parse LLM response as JSON
```
- Solution: The app automatically uses fallback questions when this happens

**4. Data Storage Issues**
```
Error: Permission denied writing to candidates_anonymized.jsonl
```
- Solution: Check file permissions in the project directory

### Performance Optimization

- **Caching**: Enable Streamlit caching for repeated operations
- **Async Processing**: For high-volume deployments, consider async API calls
- **Database Migration**: For production, migrate from JSONL to proper database

## 🚀 Deployment Options

### Local Development
```bash
streamlit run app.py
```

### Cloud Deployment

#### Streamlit Cloud
1. Push code to GitHub repository
2. Connect to Streamlit Cloud
3. Add API key to secrets management
4. Deploy automatically

#### Docker Deployment
Create `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.address", "0.0.0.0"]
```

Build and run:
```bash
docker build -t talentscout .
docker run -p 8501:8501 -e NVIDIA_API_KEY=your_key talentscout
```

#### AWS/GCP/Azure
- Use container services (ECS, Cloud Run, Container Instances)
- Store API keys in secret managers
- Configure load balancing for high availability

## 🧪 Testing

### Manual Testing Checklist

- [ ] Application starts without errors
- [ ] Can collect all required information
- [ ] Generates questions for different tech stacks
- [ ] Handles invalid input gracefully
- [ ] Stores anonymized data correctly
- [ ] Exit commands work properly

### Automated Testing

Create `tests/` directory with unit tests:

```python
# tests/test_data_store.py
import pytest
from data_store import hash_sensitive_data, anonymize_candidate_data

def test_hash_sensitive_data():
    assert hash_sensitive_data("test@email.com") != "test@email.com"
    assert len(hash_sensitive_data("test@email.com")) == 64

def test_anonymize_candidate_data():
    raw_data = {
        "full_name": "John Smith",
        "email": "john@email.com",
        "phone": "555-1234"
    }
    anon_data = anonymize_candidate_data(raw_data)
    assert anon_data["name_initials"] == "J.S."
    assert "email" not in anon_data
    assert "email_hash" in anon_data
```

## 🤝 Contributing

### Development Setup

1. Fork the repository
2. Create a feature branch
3. Follow PEP 8 style guidelines
4. Add tests for new functionality
5. Update documentation
6. Submit a pull request

### Code Style

- Use type hints where applicable
- Follow docstring conventions
- Keep functions focused and small
- Handle errors gracefully

## 📄 License

This project is licensed under the MIT License. See LICENSE file for details.

## 🆘 Support

For support and questions:

1. Check this README first
2. Review the troubleshooting section
3. Check existing GitHub issues
4. Create a new issue with detailed information

## 🔮 Future Enhancements

### Planned Features

- **Advanced Analytics Dashboard**: Real-time statistics and insights
- **Question Difficulty Scoring**: AI-based difficulty assessment
- **Interview Scheduling**: Integration with calendar systems
- **Video Interview Prep**: Integration with video platforms
- **Skills Assessment**: Automated coding challenges
- **Resume Analysis**: AI-powered resume screening
- **Multi-tenant Support**: Support for multiple organizations

### Technical Improvements

- **Database Migration**: Move from JSONL to PostgreSQL/MongoDB
- **API Development**: RESTful API for external integrations
- **Real-time Collaboration**: Multiple users in same session
- **Advanced NLP**: Better understanding of candidate responses
- **Machine Learning**: Predictive candidate scoring

---

**TalentScout v1.0** - Built with ❤️ using Streamlit and NVIDIA Nemotron-9B