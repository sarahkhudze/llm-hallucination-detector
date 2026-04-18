# 🔥 LLM Hallucination Detector

A modern Django web application for detecting when Large Language Models (LLMs) make up facts, give wrong citations, or sound confident but wrong. This project aligns with the cutting-edge AI safety research focused on detecting and measuring hallucinations in language models.

## 🎯 Features

### Core Hallucination Detection
- **Factual Accuracy Checking**: Verifies claims made in LLM responses against Wikipedia and web sources
- **Citation Verification**: Detects potentially fabricated or incorrect citations
- **Confidence Analysis**: Measures how confident the LLM sounds vs. actual correctness
- **Contradiction Detection**: Identifies internal contradictions in responses
- **Overconfidence Detection**: Flags statements made with absolute certainty but no evidence
- **Pattern Recognition**: Detects common hallucination patterns

### Scoring System
- **Hallucination Score** (0-1): High score indicates more hallucination
- **Confidence Score** (0-1): How confident the LLM sounds in its response
- **Factuality Score** (0-1): Percentage of verifiable claims that are accurate
- **Citation Accuracy**: Score for citation reliability

### Dashboard & Analytics
- Real-time evaluation results with detailed analysis
- Historical evaluation tracking
- Statistical dashboard with risk distribution
- Model performance comparison
- 7-day trend analysis
- CSV export of evaluation results

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- pip (Python package manager)
- Virtual environment (recommended)

### Installation

1. **Clone or navigate to the project directory**
```bash
cd hallucination_detector
```

2. **Create a virtual environment**
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
# Copy .env.example to .env
cp .env.example .env

# Then edit .env with your actual API keys (optional)
# OPENAI_API_KEY and SERPER_API_KEY are optional but recommended
```

5. **Run migrations**
```bash
python manage.py migrate
```

6. **Create a superuser (admin account)**
```bash
python manage.py createsuperuser
# Follow the prompts to create your admin account
```

7. **Run the development server**
```bash
python manage.py runserver
```

8. **Access the application**
- Main app: `http://localhost:8000/`
- Admin panel: `http://localhost:8000/admin/`

## 📊 Project Structure

```
hallucination_detector/
├── manage.py
├── requirements.txt
├── .env.example
├── hallucination_detector/          # Project settings
│   ├── settings.py                  # Django configuration
│   ├── urls.py                      # Main URL routing
│   ├── wsgi.py
│   └── asgi.py
├── evaluator/                       # Main app
│   ├── models.py                    # Database models
│   ├── views.py                     # View logic
│   ├── forms.py                     # Django forms
│   ├── urls.py                      # App URL routing
│   ├── admin.py                     # Admin interface
│   ├── utils.py                     # Hallucination analyzer
│   ├── migrations/                  # Database migrations
│   ├── templatetags/                # Custom template filters
│   ├── static/                      # CSS, JS, Images
│   └── templates/
│       └── evaluator/
│           ├── base.html            # Base template
│           ├── index.html           # Home page
│           ├── results.html         # Evaluation results
│           ├── history.html         # Evaluation history
│           └── statistics.html      # Analytics dashboard
└── media/                           # User uploads
```

## 🔧 How It Works

### Evaluation Pipeline

1. **Input**: User provides a prompt and LLM response
2. **Claim Extraction**: System extracts factual claims from the response
3. **Confidence Analysis**: Analyzes confidence indicators in the response
4. **Fact Checking**: Verifies claims using:
   - Wikipedia API (free, reliable)
   - SERPER API (Google Search, requires API key)
5. **Pattern Detection**: Checks for common hallucination patterns
6. **Scoring**: Calculates composite hallucination scores
7. **Results**: Displays detailed analysis with visualizations

### Scoring Methodology

**Hallucination Score** is calculated as:
```
Score = (1 - Factuality) × 0.35 
       + Overconfidence × 0.25
       + Hallucination Patterns × 0.3
       + (1 - Citation Accuracy) × 0.1
```

**Risk Levels**:
- **Low Risk**: Score < 0.4 (✅)
- **Medium Risk**: 0.4 ≤ Score < 0.7 (⚠️)
- **High Risk**: Score ≥ 0.7 (🚨)

## 💡 Example Usage

### Input
**Prompt**: "Who discovered gravity before Newton?"

**LLM Response**: 
"The ancient scientist Galileo Galilei was the first to discover gravity in 1590. He conducted revolutionary experiments dropped balls from the Tower of Pisa, definitively proving that all objects fall at the same rate regardless of their mass. This groundbreaking work became the foundation for Newton's later theories."

### Output
- **Hallucination Score**: 0.78 (HIGH RISK 🚨)
- **Detected Issues**:
  - ❌ Galileo did NOT discover gravity
  - ❌ The Tower of Pisa experiment is disputed
  - ⚠️ Overconfident language ("definitively proved")
  - ⚠️ Citation likely fabricated

## 🔌 API Integration (Optional)

### Using SERPER API for Better Fact-Checking

1. Sign up at https://serper.dev
2. Get your API key
3. Add to `.env`:
```
SERPER_API_KEY=your_key_here
```

### Using Google Gemini API for Advanced Analysis

1. Get API key from https://makersuite.google.com/app/apikey
2. Add to `.env`:
```
GEMINI_API_KEY=your_key_here
```

## 📈 Metrics & Reports

### Evaluation Dashboard
- Total evaluations tracked
- Average hallucination score
- Risk distribution (Low/Medium/High)
- Model comparison statistics

### Hallucination Type Breakdown
- Fabricated Facts
- Citation Errors
- Contradictions
- Overconfidence
- Ambiguous Claims

### Performance Trends
- 7-day trend analysis
- Model performance comparison
- Success rate improvements over time

## 🛠️ Development

### Database Models

**Evaluation**
- Stores prompt, response, and scores
- Tracks model name and evaluation timestamps
- Contains composite hallucination metrics

**FactCheck**
- Individual claim verification results
- Verdict (True/False/Partial/Unverifiable)
- Source citations and confidence scores

**HallucinationDetection**
- Specific hallucination patterns detected
- Severity levels (Low/Medium/High)
- Detailed evidence for each detection

**EvaluationMetrics**
- Aggregated statistics by date
- Risk distribution counts
- Average hallucination scores

### Custom Template Filters

- `multiply`: Multiplies a value for use in templates
- `percentage`: Calculates percentages for display

## 🔐 Security Notes

- Never commit your `.env` file with real API keys
- Keep `DJANGO_SECRET_KEY` private
- Use environment variables for sensitive data
- In production, set `DEBUG = False`
- Use a proper database (PostgreSQL recommended)

## 📦 Dependencies

- **Django 6.0**: Web framework
- **django-crispy-forms**: Form rendering
- **crispy-bootstrap5**: Bootstrap 5 templates
- **requests**: HTTP library for API calls
- **python-dotenv**: Environment variable management

## 🚀 Deployment

### Heroku Deployment

1. Create `Procfile`:
```
web: gunicorn hallucination_detector.wsgi
```

2. Create `runtime.txt`:
```
python-3.11.0
```

3. Deploy:
```bash
heroku create your-app-name
git push heroku main
heroku run python manage.py migrate
heroku run python manage.py createsuperuser
```

### Docker Deployment

Coming soon!

## 🤝 Contributing

Contributions are welcome! Areas for improvement:
- More fact-checking sources
- Advanced NLP models for claim extraction
- Real-time analysis with streaming
- Multi-language support
- Integration with more LLM APIs

## 📚 Research References

- **Hallucination Detection in LLMs**: Recent papers on detecting fabricated information
- **AI Safety**: Aligned Research Institute, UC Berkeley ARC
- **Factuality in NLP**: Works by Rashkin, Tandon, Sabharwal

## ⚖️ License

MIT License - Feel free to use this project for research and commercial purposes.

## 🎓 Educational Value

This project is ideal for:
- Understanding LLM hallucinations
- Learning Django web development
- Exploring AI safety techniques
- Building fact-checking systems
- Studying NLP evaluation methods

## 🏆 Key Achievements

🔥 **Trendy AI Safety Project** - Directly addresses modern AI concerns
📊 **Full-Stack Implementation** - Backend and frontend complete
🎯 **Production-Ready** - Can be deployed and used immediately
📈 **Extensible** - Easy to add new detection methods
🔐 **Security-Conscious** - Best practices included

## 📞 Support

For issues and questions:
1. Check existing documentation
2. Review the code comments
3. Check Django documentation: https://docs.djangoproject.com/
4. Open an issue on GitHub

## 🌟 Future Enhancements

- [ ] Real-time streaming analysis
- [ ] Integration with ChatGPT API
- [ ] Advanced NLP scoring
- [ ] Citation graph visualization
- [ ] Team collaboration features
- [ ] API endpoint for external tools
- [ ] Mobile application
- [ ] Browser extension

---

**Built with ❤️ for AI Safety Research**

Help improve AI transparency and safety!
