# Wine Search API

A FastAPI-based REST API for searching wines.

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
```

2. Activate the virtual environment:
   - On Windows: `venv\Scripts\activate`
   - On macOS/Linux: `source venv/bin/activate`

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file in the project root with the following environment variables:

```env
# Database Configuration
DATABASE_URL=sqlite+aiosqlite:///./app.db

# Google Search API Configuration
GOOGLE_API_KEY=your_google_api_key_here
GOOGLE_SEARCH_ENGINE_ID=your_search_engine_id_here

# OpenAI API Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
```


## Running the Application

Start the development server:
```bash
uvicorn main:app --reload
```

The API will be available at:
- API: http://127.0.0.1:8000
- Interactive API docs: http://127.0.0.1:8000/docs


## API Endpoints

- `POST /wine/search` - Search for wines by query
- `GET /wine/{wine_id}` - Get detailed wine information by ID

## Development

- The `--reload` flag enables auto-reload on code changes
- API documentation is automatically generated at `/docs` and `/redoc`
