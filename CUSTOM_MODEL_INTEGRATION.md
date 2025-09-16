# Custom LLM Model Integration

This document explains the changes made to integrate the custom LLM model configuration.

## Changes Made

### 1. Environment Configuration (.env and .env.example)
Added the following environment variables:
```
LLM_API_URL=https://inference.do-ai.run/v1/chat/completions
LLM_MODEL=openai-gpt-oss-120b
MODEL_ACCESS_KEY=your_llm_api_key_here
```

### 2. Updated Dependencies (requirements.txt)
Added:
- `langchain-openai==0.2.0` - For OpenAI-compatible API support
- `python-dotenv==1.0.0` - For loading environment variables

### 3. Modified main.py
- Added environment variable loading with `python-dotenv`
- Added LLM configuration constants:
  ```python
  API_URL: str = os.getenv("LLM_API_URL", "https://inference.do-ai.run/v1/chat/completions")
  MODEL: str = os.getenv("LLM_MODEL", "openai-gpt-oss-120b")
  ```
- Updated model initialization with fallback mechanism:
  - Primary: Custom model using your specified API URL and model
  - Fallback: Anthropic Claude model if custom model fails

### 4. Test Script (test_model.py)
Created a standalone test script to verify the custom model configuration works properly.

## Usage

1. **Install dependencies:**
   ```cmd
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   - Copy `.env.example` to `.env`
   - Update `MODEL_ACCESS_KEY` with your actual API key if required
   - Adjust `LLM_API_URL` and `LLM_MODEL` if needed

3. **Test the model configuration:**
   ```cmd
   python test_model.py
   ```

4. **Run the server:**
   ```cmd
   python main.py
   ```

## Configuration Options

The system now supports:
- **Custom Model**: Uses your specified API URL and model name
- **Fallback**: Automatically falls back to Anthropic Claude if custom model fails
- **Environment-based**: All configuration through environment variables
- **Flexible**: Easy to switch between different models by changing environment variables

## API Endpoints

All existing endpoints (`/chat`, `/test-n8n`, `/test-postgres`) now use the custom model configuration automatically.

## Troubleshooting

1. **Model initialization fails**: Check the logs for specific error messages
2. **API key issues**: Ensure `MODEL_ACCESS_KEY` is set correctly in `.env`
3. **Network issues**: Verify the `LLM_API_URL` is accessible
4. **Fallback activation**: Check logs to see if fallback to Anthropic model occurred
