"""
LLM service - handles LLM-based workflow generation.
"""

from typing import Optional

# Optional: OpenAI client
try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore


def call_llm_to_generate_workflow(prompt: str, api_key: Optional[str]) -> str:
    """
    Generate a workflow using LLM (OpenAI).
    For MVP: return a simple instruction string; integrate OpenAI if key provided.
    
    Args:
        prompt: The prompt describing the desired workflow.
        api_key: Optional OpenAI API key.
        
    Returns:
        Generated workflow description or simple instruction.
    """
    if api_key and OpenAI is not None:
        try:
            client = OpenAI(api_key=api_key)
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You output ComfyUI workflow JSON or high-level steps."},
                    {"role": "user", "content": f"Create a workflow for: {prompt}"},
                ],
                temperature=0.2,
            )
            return resp.choices[0].message.content or ""
        except Exception:
            pass
    return f"Generate an image based on: {prompt}"
