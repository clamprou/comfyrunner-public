# Prompt Generation Flow Documentation

## Overview

This document explains how prompt generation works behind the scenes in ComfyRunner. When a user provides a concept (e.g., "a serene mountain landscape"), the system transforms it into multiple detailed video prompts using an AI language model (OpenAI's GPT models).

## Architecture Overview

The prompt generation system consists of three main components:

1. **Frontend (React/JSX)** - User interface where users input concepts
2. **Workflow Server (Python/FastAPI)** - Orchestrates workflow execution and calls the AI API
3. **API Server (Python/FastAPI)** - Handles authentication, rate limiting, and communicates with OpenAI

```
┌─────────────┐
│  Frontend   │
│  (React)    │
└──────┬──────┘
       │ 1. User enters concept
       │    POST /generate_video
       ▼
┌─────────────────────┐
│  Workflow Server    │
│  (FastAPI :8000)    │
└──────┬──────────────┘
       │ 2. Retrieves previous prompts (memory)
       │ 3. Calls AI API
       ▼
┌─────────────────────┐
│   API Server        │
│  (FastAPI :8001)    │
└──────┬──────────────┘
       │ 4. Authenticates & validates
       │ 5. Builds system prompt
       │ 6. Calls OpenAI API
       ▼
┌─────────────────────┐
│   OpenAI API        │
│  (GPT Models)       │
└─────────────────────┘
```

## Detailed Flow

### Step 1: User Input (Frontend)

**Location:** `src/pages/TextToVideo.jsx`

The user enters a concept in the frontend interface:

```javascript
// User enters: "a serene mountain landscape"
formData.append('prompt', prompt.trim())  // "a serene mountain landscape"
```

The frontend sends a POST request to the workflow server:

```javascript
const response = await fetch(`${WORKFLOW_BASE_URL}/generate_video`, {
  method: 'POST',
  body: formData  // Contains: prompt, workflow_file, settings, etc.
})
```

**Key Data:**
- `prompt`: The user's concept (e.g., "a serene mountain landscape")
- `workflow_file`: The ComfyUI workflow JSON
- `numberOfClips`: Number of video clips to generate (if multi-clip workflow)

---

### Step 2: Workflow Server Receives Request

**Location:** `workflow-server/main.py`

The workflow server receives the request at the `/generate_video` endpoint:

```python
async def generate_video(
    workflow_file: UploadFile = File(...),
    prompt: str = Form(...),  # "a serene mountain landscape"
    # ... other parameters
)
```

The server then:
1. Creates a unique `workflow_id`
2. Parses the workflow JSON
3. Determines if it's a multi-clip workflow (checks `numberOfClips`)
4. Calls `execute_workflow()` to start the generation process

---

### Step 3: Memory Retrieval (Context from Previous Generations)

**Location:** `workflow-server/workflow_executor.py` → `_execute_text_to_video_workflow()`

Before generating new prompts, the system retrieves previous prompts from memory to avoid repetition:

```python
# Get relevant prompts and summaries from memory using embeddings
previous_prompts, previous_summaries = _get_relevant_prompts(workflow_id, concept, limit=5)
```

**How Memory Works:**
1. **Embedding Generation:** The system generates embeddings for the current concept using OpenAI's embedding API
2. **Similarity Search:** It compares the current concept embedding with previous concept embeddings stored in `prompt_history.json`
3. **Retrieval:** Returns the most similar previous prompts (up to 5) and their summaries

**Memory Storage:**
- **File:** `workflow-server/data/prompt_history.json`
- **Structure:**
  ```json
  {
    "workflow_id": [
      {
        "concept": "mountain landscape",
        "prompts": ["prompt 1", "prompt 2", ...],
        "summary": "Summary of the generation",
        "embedding": [0.123, 0.456, ...],
        "timestamp": "2024-01-01T00:00:00"
      }
    ]
  }
  ```

**Why This Matters:**
- Prevents generating similar prompts for the same workflow
- Creates variety across multiple generations
- Maintains context-aware generation

---

### Step 4: Workflow Server Calls AI Agent

**Location:** `workflow-server/ai_agent.py` → `generate_prompts()`

The workflow server calls the AI agent function:

```python
prompts = generate_prompts(
    concept="a serene mountain landscape",
    numberOfClips=3,
    previous_prompts=previous_prompts if previous_prompts else None,
    previous_summaries=previous_summaries if previous_summaries else None,
    user_id=user_id
)
```

**What Happens:**
1. **Validation:** Checks that `numberOfClips >= 1` and `concept` is not empty
2. **API Request Preparation:** Builds the request payload:

```python
api_url = f"{AI_API_BASE_URL}/api/generate-prompts"  # Default: http://localhost:8001
payload = {
    "concept": "a serene mountain landscape",
    "number_of_clips": 3,
    "previous_summaries": ["Previous generation about mountains..."]  # If available
}
```

3. **HTTP Request:** Sends POST request to API server:

```python
response = requests.post(
    api_url,
    json=payload,
    headers={"Content-Type": "application/json", "X-User-Id": user_id},
    timeout=30
)
```

**Note:** The `X-User-Id` header is used for internal service-to-service authentication.

---

### Step 5: API Server Receives Request

**Location:** `api-server/app/routes_ai.py` → `generate_prompts()`

The API server receives the request at `/api/generate-prompts`:

```python
@router.post("/generate-prompts", response_model=PromptGenerationResponse)
async def generate_prompts(
    request: PromptGenerationRequest,  # Contains: concept, number_of_clips, previous_prompts/summaries
    http_request: Request,
    authorization: Optional[str] = None
)
```

**Authentication & Authorization:**
1. **User ID Extraction:** Gets `user_id` from `X-User-Id` header (internal call) or JWT token (external call)
2. **Subscription Check:** Verifies user has valid subscription using `can_user_execute_workflow(user_id)`
3. **Rate Limiting:** Checks if user has exceeded rate limits
4. **Execution Limit:** Atomically increments execution counter (prevents race conditions)

**Validation:**
- Ensures `number_of_clips >= 1`
- Ensures `concept` is not empty

---

### Step 6: System Prompt Construction

**Location:** `api-server/app/routes_ai.py` → `generate_prompts()`

The API server constructs a detailed system prompt for the LLM:

```python
system_prompt = f"""You are a creative video prompt generator. Your task is to generate {request.number_of_clips} distinct but related video prompts based on the following concept.

Concept: {request.concept}

Requirements:
1. Generate exactly {request.number_of_clips} different prompts
2. Each prompt should be distinct but related to the concept
3. Create a cohesive narrative flow across the prompts (they should work together as a sequence)
4. Each prompt should be detailed and descriptive for video generation
5. Return ONLY a JSON array of strings, with no additional text or explanation
6. Format: ["prompt 1", "prompt 2", "prompt 3", ...]"""
```

**Memory Context Addition:**
If previous summaries or prompts are provided, they're added to the system prompt:

```python
if request.previous_summaries and len(request.previous_summaries) > 0:
    system_prompt += f"""

IMPORTANT - Memory Context:
You have been asked to generate prompts for this concept before. Below are summaries of previous generations that were created for this workflow. You MUST avoid generating prompts that are too similar to these previous ones. Create NEW and DIFFERENT variations while still staying true to the concept.

Previous generation summaries to avoid similarity with:
{chr(10).join([f"- {summary}" for summary in request.previous_summaries[:5]])}

Remember: Generate FRESH, UNIQUE prompts that are different from the previous ones, but still relate to the concept."""
```

**User Message:**
```python
user_message = f"Generate {request.number_of_clips} video prompts for: {request.concept}"
```

**Message Array:**
The messages are formatted as:
```python
messages = [
    ChatMessage(role="system", content=system_prompt),  # Instructions
    ChatMessage(role="user", content=user_message)      # User request
]
```

---

### Step 7: LLM Client Initialization

**Location:** `api-server/app/llm/factory.py` → `get_llm_client()`

The API server gets an LLM client instance:

```python
llm_client = get_llm_client()  # Returns OpenAIClient instance
```

**LLM Client Factory:**
- Reads configuration from `app/config.py`
- Returns `OpenAIClient` (default implementation)
- Can be extended to support other LLM providers

---

### Step 8: OpenAI API Call

**Location:** `api-server/app/llm/openai_client.py` → `chat()`

The LLM client makes the actual API call to OpenAI:

```python
response_content = await llm_client.chat(
    messages=messages,  # System + user messages
    model=settings.openai_model,  # e.g., "gpt-4-turbo-preview"
    temperature=settings.openai_temperature,  # e.g., 0.7
    stream=False  # Non-streaming mode
)
```

**What Happens Internally:**

1. **Message Format Conversion:**
   ```python
   openai_messages = [
       {"role": "system", "content": system_prompt},
       {"role": "user", "content": user_message}
   ]
   ```

2. **API Call:**
   ```python
   response = await self.client.chat.completions.create(
       model=model,  # "gpt-4-turbo-preview"
       messages=openai_messages,
       temperature=temperature,  # 0.7
       stream=False
   )
   ```

3. **Response Extraction:**
   ```python
   content = response.choices[0].message.content  # The generated prompts as text
   ```

**Example OpenAI Response:**
```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1234567890,
  "model": "gpt-4-turbo-preview",
  "choices": [{
    "message": {
      "role": "assistant",
      "content": "[\"A serene sunrise over a misty mountain range with birds flying in the distance\", \"The same mountain range at midday with hikers on a trail\", \"The mountain range at sunset with a campfire in the foreground\"]"
    }
  }],
  "usage": {
    "prompt_tokens": 150,
    "completion_tokens": 45,
    "total_tokens": 195
  }
}
```

---

### Step 9: Response Parsing

**Location:** `api-server/app/routes_ai.py` → `_parse_prompts_from_response()`

The API server parses the LLM response to extract prompts:

```python
prompts = _parse_prompts_from_response(response_content, request.number_of_clips)
```

**Parsing Strategy (in order of preference):**

1. **JSON Array Extraction:**
   ```python
   json_match = re.search(r'\[.*?\]', response, re.DOTALL)
   if json_match:
       prompts = json.loads(json_match.group(0))
   ```

2. **Numbered List Extraction:**
   ```python
   numbered_pattern = r'(?:^|\n)\s*(?:\d+[\.\)]|\-|\*)\s*(.+?)(?=\n\s*(?:\d+[\.\)]|\-|\*)|\n\n|$)'
   matches = re.findall(numbered_pattern, response, re.MULTILINE)
   ```

3. **Line-by-Line Extraction:**
   ```python
   lines = [line.strip() for line in response.split('\n') if line.strip()]
   prompts = [line for line in lines if not line.lower().startswith(('example', 'format', 'requirements'))]
   ```

4. **Delimiter-Based Extraction:**
   ```python
   for delimiter in ['\n\n', '|', ';']:
       parts = [p.strip() for p in response.split(delimiter) if p.strip()]
   ```

**Validation:**
- Ensures the correct number of prompts is returned
- Validates all prompts are non-empty strings
- Handles edge cases (too many/few prompts)

---

### Step 10: Response Return

**Location:** `api-server/app/routes_ai.py` → `generate_prompts()`

The API server returns the parsed prompts:

```python
return PromptGenerationResponse(prompts=prompts)
```

**Response Format:**
```json
{
  "prompts": [
    "A serene sunrise over a misty mountain range with birds flying in the distance",
    "The same mountain range at midday with hikers on a trail",
    "The mountain range at sunset with a campfire in the foreground"
  ]
}
```

---

### Step 11: Workflow Server Receives Prompts

**Location:** `workflow-server/ai_agent.py` → `generate_prompts()`

The workflow server receives the response:

```python
result = response.json()
prompts = result.get('prompts', [])

# Validation
if len(prompts) != numberOfClips:
    raise RuntimeError(f"Expected {numberOfClips}, got {len(prompts)}")

if not all(isinstance(p, str) and p.strip() for p in prompts):
    raise RuntimeError("All prompts must be non-empty strings")
```

**Error Handling:**
- Connection errors (API server unreachable)
- Timeout errors (30-second timeout)
- HTTP errors (4xx, 5xx status codes)
- Invalid response format

---

### Step 12: Prompt History Storage

**Location:** `workflow-server/main.py` → `_save_prompt_history()`

The generated prompts are saved to memory for future reference:

```python
_save_prompt_history(workflow_id, prompts, concept)
```

**What Gets Stored:**
1. **Prompts:** The generated prompt list
2. **Summary:** A concise summary generated by the LLM (via `/api/summarize-prompts`)
3. **Embedding:** Vector embedding of the concept (for similarity search)
4. **Timestamp:** When the generation occurred

**Summary Generation:**
The system calls `/api/summarize-prompts` to create a summary:

```python
summary_payload = {
    "prompts": prompts,
    "concept": concept
}
summary_response = requests.post(f"{AI_API_BASE_URL}/api/summarize-prompts", json=summary_payload)
summary = summary_response.json()["summary"]
```

**Why Summaries?**
- More efficient than storing full prompts in memory context
- Reduces token usage in future API calls
- Maintains semantic meaning for similarity matching

---

### Step 13: Workflow Execution

**Location:** `workflow-server/workflow_executor.py`

The generated prompts are then used to execute the ComfyUI workflow:

```python
# For each prompt, execute a video generation
for i, prompt in enumerate(prompts):
    result = _execute_single_text_to_video_clip(
        workflow_id=workflow_id,
        prompt=prompt,  # Individual generated prompt
        video_workflow=video_workflow,
        comfyui_url=comfyui_url,
        # ... other parameters
    )
```

Each prompt is sent to ComfyUI to generate a video clip, creating a multi-clip video sequence.

---

## Data Flow Summary

```
User Input: "a serene mountain landscape"
    │
    ▼
Frontend: POST /generate_video {prompt: "a serene mountain landscape", numberOfClips: 3}
    │
    ▼
Workflow Server: Retrieves previous prompts from memory (if any)
    │
    ▼
Workflow Server: POST /api/generate-prompts {
    concept: "a serene mountain landscape",
    number_of_clips: 3,
    previous_summaries: ["Previous generation about mountains..."]
}
    │
    ▼
API Server: Authenticates, validates, builds system prompt
    │
    ▼
API Server: Calls OpenAI API with:
    - System: "You are a creative video prompt generator..."
    - User: "Generate 3 video prompts for: a serene mountain landscape"
    │
    ▼
OpenAI API: Returns JSON array of prompts
    │
    ▼
API Server: Parses response, validates, returns prompts
    │
    ▼
Workflow Server: Saves prompts to history, executes ComfyUI workflow
    │
    ▼
Result: 3 video clips generated from the 3 prompts
```

## Key Components

### 1. Memory System
- **Purpose:** Prevents repetitive prompt generation
- **Storage:** `workflow-server/data/prompt_history.json`
- **Method:** Embedding-based similarity search
- **Benefits:** Context-aware, variety in generations

### 2. Prompt Parsing
- **Purpose:** Handles various LLM response formats
- **Methods:** JSON extraction, regex patterns, line-by-line parsing
- **Robustness:** Multiple fallback strategies

### 3. Error Handling
- **Connection Errors:** Handles API server unavailability
- **Timeout Errors:** 30-second timeout for API calls
- **Validation Errors:** Ensures correct number and format of prompts
- **HTTP Errors:** Proper error messages for 4xx/5xx responses

### 4. Authentication & Authorization
- **Internal Calls:** Uses `X-User-Id` header
- **External Calls:** Uses JWT tokens
- **Subscription Check:** Validates user subscription status
- **Rate Limiting:** Prevents abuse

## Configuration

### Environment Variables

**API Server (`api-server/app/config.py`):**
- `OPENAI_API_KEY`: OpenAI API key
- `OPENAI_MODEL`: Model name (default: "gpt-4-turbo-preview")
- `OPENAI_TEMPERATURE`: Temperature setting (default: 0.7)

**Workflow Server (`workflow-server/ai_agent.py`):**
- `AI_API_BASE_URL`: API server URL (default: "http://localhost:8001")

## Example: Complete Request/Response Cycle

### Request (Workflow Server → API Server)
```json
POST /api/generate-prompts
Headers: {
  "Content-Type": "application/json",
  "X-User-Id": "user123"
}
Body: {
  "concept": "a serene mountain landscape",
  "number_of_clips": 3,
  "previous_summaries": [
    "Previous generation focused on mountain peaks and valleys"
  ]
}
```

### System Prompt (Sent to OpenAI)
```
You are a creative video prompt generator. Your task is to generate 3 distinct but related video prompts based on the following concept.

Concept: a serene mountain landscape

Requirements:
1. Generate exactly 3 different prompts
2. Each prompt should be distinct but related to the concept
3. Create a cohesive narrative flow across the prompts (they should work together as a sequence)
4. Each prompt should be detailed and descriptive for video generation
5. Return ONLY a JSON array of strings, with no additional text or explanation
6. Format: ["prompt 1", "prompt 2", "prompt 3", ...]

IMPORTANT - Memory Context:
You have been asked to generate prompts for this concept before. Below are summaries of previous generations that were created for this workflow. You MUST avoid generating prompts that are too similar to these previous ones. Create NEW and DIFFERENT variations while still staying true to the concept.

Previous generation summaries to avoid similarity with:
- Previous generation focused on mountain peaks and valleys

Remember: Generate FRESH, UNIQUE prompts that are different from the previous ones, but still relate to the concept.

Example format:
["A serene sunrise over a misty mountain range with birds flying in the distance", "The same mountain range at midday with hikers on a trail", "The mountain range at sunset with a campfire in the foreground"]

Generate the prompts now:
```

### User Message (Sent to OpenAI)
```
Generate 3 video prompts for: a serene mountain landscape
```

### OpenAI Response
```json
{
  "choices": [{
    "message": {
      "content": "[\"A serene sunrise over a misty mountain range with birds flying in the distance\", \"The same mountain range at midday with hikers on a trail\", \"The mountain range at sunset with a campfire in the foreground\"]"
    }
  }]
}
```

### Response (API Server → Workflow Server)
```json
{
  "prompts": [
    "A serene sunrise over a misty mountain range with birds flying in the distance",
    "The same mountain range at midday with hikers on a trail",
    "The mountain range at sunset with a campfire in the foreground"
  ]
}
```

## Troubleshooting

### Common Issues

1. **"Failed to connect to AI agent"**
   - **Cause:** API server is not running or unreachable
   - **Solution:** Ensure API server is running on port 8001

2. **"AI agent returned incorrect number of prompts"**
   - **Cause:** LLM returned wrong number of prompts
   - **Solution:** System automatically handles this by truncating or padding

3. **"Rate limit exceeded"**
   - **Cause:** User has exceeded rate limits
   - **Solution:** Wait before making another request

4. **"Invalid token payload"**
   - **Cause:** JWT token is invalid or expired
   - **Solution:** Re-authenticate

## Future Enhancements

1. **Multi-Provider Support:** Support for other LLM providers (Anthropic, Google, etc.)
2. **Caching:** Cache common prompt generations to reduce API calls
3. **Prompt Templates:** Allow users to customize prompt generation templates
4. **A/B Testing:** Compare different prompt generation strategies
5. **Analytics:** Track prompt quality and user satisfaction

---

**Last Updated:** 2024-01-01
**Version:** 1.0
