import json
import httpx
from app.core.config import get_settings
class AIConfigurationError(RuntimeError): pass
class AIProviderError(RuntimeError): pass

def _url(base: str) -> str:
    value=base.rstrip("/")
    if value.endswith("/chat/completions"): return value
    if value.endswith("/v1"): return value+"/chat/completions"
    return value+"/v1/chat/completions"

async def generate_json(system_prompt: str, user_prompt: str) -> dict:
    s=get_settings()
    if not all([s.ai_base_url,s.ai_api_key,s.ai_model]):
        raise AIConfigurationError("AI is not configured. Use mode='rules' or configure AI_BASE_URL, AI_API_KEY and AI_MODEL.")
    payload={"model":s.ai_model,"temperature":0,"response_format":{"type":"json_object"},"messages":[{"role":"system","content":system_prompt},{"role":"user","content":user_prompt}]}
    try:
        async with httpx.AsyncClient(timeout=s.ai_timeout_seconds) as client:
            response=await client.post(_url(s.ai_base_url),headers={"Authorization":f"Bearer {s.ai_api_key}"},json=payload)
            response.raise_for_status(); body=response.json()
            content=body["choices"][0]["message"]["content"]
            parsed=json.loads(content)
            if not isinstance(parsed,dict): raise ValueError("Expected a JSON object")
            return parsed
    except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError) as exc:
        raise AIProviderError("AI provider request failed or returned invalid JSON") from exc
