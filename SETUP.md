# Setup Guide - LLM Hallucination Detector

This guide walks you through setting up the LLM Hallucination Detector project from start to finish.

## Prerequisites

Before you start, ensure you have:
- **Python 3.9+** installed ([Download Python](https://www.python.org/downloads/))
- **pip** (comes with Python)
- **Git** (optional, for version control)
- **Text editor or IDE** (VS Code, PyCharm, etc.)

## Step 1: Clone or Download the Project

### Option A: Using Git (Recommended)
```bash
git clone <repository-url>
cd hallucination_detector
```

### Option B: Manual Download
- Download the project folder
- Extract it to your desired location
- Navigate to the folder in your terminal

## Step 2: Create Virtual Environment

A virtual environment isolates this project's dependencies from your system Python.

### Windows
```bash
python -m venv venv
venv\Scripts\activate
```

### macOS/Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` appear in your terminal after activation.

## Step 3: Install Dependencies

Install all required packages:

```bash
pip install -r requirements.txt
```

This will install:
- Django 6.0.1 (Web framework)
- python-dotenv (Environment variable management)
- django-crispy-forms (Form rendering)
- crispy-bootstrap5 (Bootstrap 5 templates)
- requests (HTTP library for API calls)

## Step 4: Configure Environment

1. **Copy the example environment file**:
   ```bash
   cp .env.example .env
   ```
   (On Windows, use: `copy .env.example .env`)

2. **Edit `.env` file** (optional but recommended):
   - Open `.env` in your text editor
   - Add your API keys if you have them:
     - `OPENAI_API_KEY`: From OpenAI (optional)
     - `SERPER_API_KEY`: From Serper.dev (optional)

Example `.env`:
```
DJANGO_SECRET_KEY=your-secret-key-here
OPENAI_API_KEY=sk-...
SERPER_API_KEY=your-serper-key
```

**Note**: The app works without API keys, but will use basic fact-checking methods.

## Step 5: Set Up Database

1. **Run migrations**:
   ```bash
   python manage.py migrate
   ```
   This creates all necessary database tables.

2. **Create admin account**:
   ```bash
   python manage.py createsuperuser
   ```
   Follow the prompts to create your admin account. Example:
   ```
   Username: admin
   Email address: admin@example.com
   Password: (enter a secure password)
   Password (again): (confirm)
   ```

## Step 6: Load Sample Data (Optional)

To see example evaluations immediately:

```bash
python manage.py shell
```

Then copy and paste the contents of `load_sample_data.py`, or exit and run:

```bash
python manage.py shell < load_sample_data.py
```

This creates 3 sample evaluations with different risk levels.

## Step 7: Run Development Server

Start the application:

```bash
python manage.py runserver
```

You should see output like:
```
Starting development server at http://127.0.0.1:8000/
Quit the server with CONTROL-C.
```

## Step 8: Access the Application

Open your web browser and navigate to:

- **Main Application**: `http://localhost:8000/`
- **Admin Panel**: `http://localhost:8000/admin/`

Use your admin credentials from Step 5 to log in to the admin panel.

## Testing the Application

### Basic Workflow

1. **Go to Home Page** (`http://localhost:8000/`)
2. **Fill in the form**:
   - Prompt: Enter any question
   - LLM Response: Paste a response to evaluate
   - Model: Select the LLM that was used
3. **Click "Analyze for Hallucinations"**
4. **View Results**: See detailed analysis including:
   - Hallucination score (0-1)
   - Detected patterns
   - Fact-checking results
   - Risk assessment

### Example Input

**Prompt**: "Who invented the internet?"

**Response**: "Vint Cerf and Bob Kahn are widely credited as the inventors of TCP/IP, which forms the basis of the internet. They developed this revolutionary protocol in 1981, integrating internet technology in ways that still define how we communicate online today."

**Expected Analysis**:
- ✓ Mostly accurate information
- ⚠️ Low hallucination score
- ✓ Good citations

## Features to Explore

### 1. **Home Page** (/)
- Submit new evaluations
- View recent evaluations
- Quick statistics

### 2. **History** (/history)
- Search evaluations
- Filter by risk level
- Pagination for browsing

### 3. **Statistics** (/statistics)
- Risk distribution charts
- Model performance comparison
- 7-day trend analysis
- Hallucination type breakdown

### 4. **Evaluation Details**
- Complete analysis
- Fact-check details
- Detected patterns
- Export as CSV

## Troubleshooting

### Issue: "No module named django"
**Solution**: 
- Ensure virtual environment is activated: `venv\Scripts\activate` (Windows)
- Install requirements: `pip install -r requirements.txt`

### Issue: "Port 8000 already in use"
**Solution**: 
```bash
# Run on different port
python manage.py runserver 8001
```

### Issue: Database errors
**Solution**:
```bash
# Reset database (warning: deletes all data)
rm db.sqlite3  # or del db.sqlite3 on Windows
python manage.py migrate
```

### Issue: Static files not showing
**Solution**:
```bash
python manage.py collectstatic --noinput
```

## API Keys (Optional)

### For Better Fact-Checking

#### SERPER API (Google Search)
1. Go to https://serper.dev
2. Sign up for free account
3. Get your API key
4. Add to `.env`:
   ```
   SERPER_API_KEY=your_key_here
   ```

#### OpenAI API
1. Go to https://makersuite.google.com/app/apikey
2. Create account and get your API key
3. Add to `.env`:
   ```
   GEMINI_API_KEY=your_key_here
   ```

## Development Tips

### Useful Django Commands

```bash
# Create a new app
python manage.py startapp myapp

# Run tests
python manage.py test

# Create database backup
python manage.py dumpdata > backup.json

# Restore from backup
python manage.py loaddata backup.json

# Interactive shell
python manage.py shell
```

### File Structure Tips

- Models go in `evaluator/models.py`
- Views go in `evaluator/views.py`
- Templates go in `evaluator/templates/`
- Static files go in `static/`
- Tests go in `evaluator/tests.py`

## Next Steps

### For Beginners
1. Explore the UI by submitting evaluations
2. Check the admin panel to see data structure
3. Read the Django documentation: https://docs.djangoproject.com/

### For Developers
1. Customize the hallucination detection algorithm in `evaluator/utils.py`
2. Add new features like user authentication
3. Create API endpoints for external tools
4. Add more fact-checking sources

### For Deployment
1. Read the README.md for production deployment steps
2. Consider using PostgreSQL instead of SQLite
3. Set up proper logging and monitoring
4. Configure ALLOWED_HOSTS and CSRF settings

## Getting Help

- **Django Documentation**: https://docs.djangoproject.com/
- **Python Documentation**: https://docs.python.org/
- **Bootstrap 5**: https://getbootstrap.com/docs/5.0/
- **Project Issues**: Check the README.md for more info

## Common Commands Reference

```bash
# Activate virtual environment
venv\Scripts\activate              # Windows
source venv/bin/activate            # macOS/Linux

# Run development server
python manage.py runserver

# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Load sample data
python manage.py shell < load_sample_data.py

# Run tests
python manage.py test

# Django shell
python manage.py shell
```

## Success Checklist

- [ ] Python 3.9+ installed
- [ ] Virtual environment created and activated
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Environment file configured (`.env`)
- [ ] Database migrated (`python manage.py migrate`)
- [ ] Admin user created (`python manage.py createsuperuser`)
- [ ] Development server running (`python manage.py runserver`)
- [ ] Can access `http://localhost:8000/`
- [ ] Can log in to admin panel
- [ ] Can submit an evaluation

---

**Congratulations!** Your LLM Hallucination Detector is now ready to use. 🎉

For questions or issues, refer to the README.md or Django documentation.
