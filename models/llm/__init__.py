"""Provider-agnostic LLM layer.

Add a vendor by subclassing `LLMProvider` and calling `register(...)`; nothing
in `backend/reasoning_engine` or `frontend/` changes. Phase 4's multi-model comparison
plugs in at this seam.
"""

from models.llm.provider import (  # noqa: F401
    DISABLED_PROVIDERS,
    LLMProvider,
    Message,
    ProviderResponse,
    ProviderUnavailable,
    all_models,
    available_models,
    get_provider,
    provider_for_model,
    provider_status,
    providers,
    register,
)
