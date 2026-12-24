"""Guardrails switched on by guardrails.json (pure functions, no I/O).
- selective data masking: listed receipt fields are replaced by "***"; other fields stay readable.
- tenant isolation: each tenant's events are replayed alone, so a verifier name shared across tenants
  cannot revoke or roll back anything in another tenant.
- zero-retention prompt flow: only the SHA-256 of the prompt is kept, never the prompt text."""
import hashlib
from domain.ledger import replay


def apply(receipt, prompt, cfg):
    masked = {k: ("***" if k in cfg.get("mask_fields", ()) else v) for k, v in receipt.items()}
    out = {"receipt": masked}
    if cfg.get("zero_retention"):
        out["prompt_sha256"] = hashlib.sha256(prompt.encode()).hexdigest()
    else:
        out["prompt"] = prompt
    return out


def replay_tenant(events, tenant, cfg, **kw):
    key = cfg.get("tenant_key", "tenant")
    scoped = events if tenant is None else [e for e in events if e.get(key) == tenant]
    return replay(scoped, **kw)
