from groq import Groq
from .service import key, MODELS
if not key():raise SystemExit('Missing GROQ_API_KEY. See PERSON3_README.md.')
try:
    available={m.id for m in Groq(api_key=key(), timeout=30.0).models.list().data}
except Exception:raise SystemExit('API connection error')
for m in MODELS:print(m, 'AVAILABLE' if m in available else 'UNAVAILABLE')
if len(set(MODELS))!=3 or not set(MODELS)<=available:raise SystemExit('Choose three available distinct model IDs using F1_LLM_MODELS. Available: '+', '.join(sorted(available)))
