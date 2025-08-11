# Apply.ai - Python Edition

Clean 4-phase pipeline for agentic job applications.

## Setup

1. **Python 3.8+** required
2. **Install dependencies**:
   ```bash
   source venv/bin/activate
   pip install playwright openai python-dotenv
   playwright install chromium
   ```
3. **Environment**:
   ```bash
   export OPENAI_API_KEY=sk-...
   export OPENAI_MODEL=gpt-4o-mini  # optional
   ```

## Usage

```bash
python applyai.py apply \
  --url "https://jobs.ashbyhq.com/notion/..." \
  --cv-text "Your CV text here..." \
  --first-name "Othman" \
  --last-name "Achki" \
  --email "othman.achki@durham.ac.uk" \
  --phone "+44 7824 415916" \
  --location "Durham, UK" \
  --cv-path "./CVs/resume.pdf" \
  --linkedin "https://linkedin.com/in/othman" \
  --website "https://mouja.app"
```

## Pipeline

1. **COLLECT** → Scrape form inputs + job text
2. **UNDERSTAND** → LLM creates mapping plan  
3. **ACT** → Fill fields with confidence thresholds
4. **VERIFY** → Validate + pause for review

## Output

Each run saves to `runs/timestamp/`:
- `1-collected.json` - Form inputs + job text
- `2-plan.json` - LLM mappings + strategy  
- `3-fill-report.json` - Fill results
- `4-validation.json` - Validation issues

Browser opens visibly by default! 🎯