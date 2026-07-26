"""Model Routing Configuration — read/write helpers for the Model Routing dashboard.

Provides a unified view of main model, delegation, auxiliary tasks, and
fallback chain.  Supports presets, diff preview, and safe config writes
with backup + YAML round-trip preservation.
"""
from __future__ import annotations

import copy
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

# ── Paths ─────────────────────────────────────────────────────────────────
HERMES_HOME = Path.home() / ".hermes"
CONFIG_PATH = HERMES_HOME / "config.yaml"

_yaml = YAML()
_yaml.preserve_quotes = True

# ── Role definitions ─────────────────────────────────────────────────────
# Each role maps to a config path and a human-readable label.
ROLE_DEFS: dict[str, dict[str, Any]] = {
    "main": {
        "label": "Main Agent",
        "config_path": ("model",),
        "description": "Primary model for conversation and tool use",
    },
    "delegation": {
        "label": "Delegation / Subagent",
        "config_path": ("delegation",),
        "description": "Model for spawned subagents and background tasks",
    },
    "vision": {
        "label": "Vision",
        "config_path": ("auxiliary", "vision"),
        "description": "Image analysis and visual understanding",
    },
    "compression": {
        "label": "Compression",
        "config_path": ("auxiliary", "compression"),
        "description": "Context compression when approaching token limit",
    },
    "web_extract": {
        "label": "Web Extract",
        "config_path": ("auxiliary", "web_extract"),
        "description": "Fetching and parsing web page content",
    },
    "title_generation": {
        "label": "Title Generation",
        "config_path": ("auxiliary", "title_generation"),
        "description": "Session title auto-generation",
    },
}

# ── Presets ───────────────────────────────────────────────────────────────
# Each preset ONLY sets role routes, never touches fallback_providers.
PRESETS: dict[str, dict[str, Any]] = {
    "premium": {
        "label": "Premium",
        "description": "Best quality across all roles — Anthropic/OpenAI primary",
        "routes": {
            "main":          {"provider": "anthropic", "model": "claude-sonnet-4"},
            "delegation":    {"provider": "anthropic", "model": "claude-sonnet-4"},
            "vision":        {"provider": "google",    "model": "gemini-2.5-flash"},
            "compression":   {"provider": "anthropic", "model": "claude-sonnet-4"},
            "web_extract":   {"provider": "anthropic", "model": "claude-sonnet-4"},
            "title_generation": {"provider": "anthropic", "model": "claude-sonnet-4"},
        },
    },
    "balanced": {
        "label": "Balanced",
        "description": "Good quality, reasonable cost — mix of providers",
        "routes": {
            "main":          {"provider": "openrouter", "model": "anthropic/claude-sonnet-4"},
            "delegation":    {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
            "vision":        {"provider": "google",     "model": "gemini-2.5-flash"},
            "compression":   {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
            "web_extract":   {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
            "title_generation": {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
        },
    },
    "cheap_fast": {
        "label": "Cheap & Fast",
        "description": "Lowest cost — DeepSeek/Gemini Flash for everything",
        "routes": {
            "main":          {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
            "delegation":    {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
            "vision":        {"provider": "google",     "model": "gemini-2.5-flash"},
            "compression":   {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
            "web_extract":   {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
            "title_generation": {"provider": "openrouter", "model": "deepseek/deepseek-chat"},
        },
    },
}

# ── Read helpers ──────────────────────────────────────────────────────────

def _get_nested(cfg: dict, keys: tuple[str, ...]) -> Any:
    """Navigate nested dict by tuple of keys. Returns None if any key missing."""
    cur = cfg
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def load_config() -> dict:
    """Load config.yaml with round-trip preservation."""
    if not CONFIG_PATH.exists():
        return {}
    with open(CONFIG_PATH) as f:
        return _yaml.load(f) or {}


def save_config(cfg: dict) -> None:
    """Save config.yaml with round-trip preservation."""
    with open(CONFIG_PATH, "w") as f:
        _yaml.dump(cfg, f)


def backup_config() -> Path:
    """Create timestamped backup of config.yaml. Returns backup path."""
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = CONFIG_PATH.parent / f"config.yaml.backup-{ts}"
    shutil.copy2(CONFIG_PATH, dest)
    return dest


def _mask_key(key: str) -> str:
    """Mask API key for display."""
    if not key or len(key) < 10:
        return "***"
    return f"{key[:6]}...{key[-4:]}"


def _resolve_role(cfg: dict, role: str) -> dict[str, str]:
    """Resolve provider/model/base_url for a single role from config."""
    if role == "main":
        model_cfg = cfg.get("model", {})
        if isinstance(model_cfg, dict):
            return {
                "provider": str(model_cfg.get("provider", "") or ""),
                "model": str(model_cfg.get("default", model_cfg.get("name", "")) or ""),
                "base_url": str(model_cfg.get("base_url", "") or ""),
            }
        return {"provider": "", "model": str(model_cfg) if model_cfg else "", "base_url": ""}

    if role == "delegation":
        del_cfg = cfg.get("delegation", {})
        if isinstance(del_cfg, dict):
            return {
                "provider": str(del_cfg.get("provider", "") or ""),
                "model": str(del_cfg.get("model", "") or ""),
                "base_url": str(del_cfg.get("base_url", "") or ""),
            }
        return {"provider": "", "model": "", "base_url": ""}

    # Auxiliary tasks
    aux_cfg = cfg.get("auxiliary", {})
    if not isinstance(aux_cfg, dict):
        return {"provider": "auto", "model": "", "base_url": ""}

    task_cfg = aux_cfg.get(role, {})
    if not isinstance(task_cfg, dict):
        return {"provider": "auto", "model": "", "base_url": ""}

    return {
        "provider": str(task_cfg.get("provider", "auto") or "auto"),
        "model": str(task_cfg.get("model", "") or ""),
        "base_url": str(task_cfg.get("base_url", "") or ""),
    }


def _determine_status(resolved: dict, main_provider: str, main_model: str) -> str:
    """Determine status chip for a role route."""
    prov = resolved.get("provider", "")
    model = resolved.get("model", "")

    if not prov and not model:
        return "inherits_main"
    if prov == "auto" and not model:
        return "inherits_main"
    if prov == "main" and not model:
        return "inherits_main"
    if not prov or not model:
        return "missing_provider"
    return "active"


def get_routing_summary(cfg: dict | None = None) -> dict[str, Any]:
    """Build the full routing summary for the dashboard.

    Returns:
        {
            "main": {"provider": ..., "model": ..., "base_url": ...},
            "roles": [
                {"key": "delegation", "label": "...", "provider": ..., "model": ...,
                 "base_url": ..., "source": "config"|"inherits_main", "status": "..."},
                ...
            ],
            "fallback": {"items": [...], "source": "config"},
            "warnings": [...],
        }
    """
    if cfg is None:
        cfg = load_config()

    # Main model
    main = _resolve_role(cfg, "main")
    main_prov = main["provider"]
    main_model = main["model"]

    # Roles (skip "main" — it's the primary)
    roles = []
    for role_key, role_def in ROLE_DEFS.items():
        if role_key == "main":
            continue
        resolved = _resolve_role(cfg, role_key)
        status = _determine_status(resolved, main_prov, main_model)

        roles.append({
            "key": role_key,
            "label": role_def["label"],
            "description": role_def["description"],
            "provider": resolved["provider"],
            "model": resolved["model"],
            "base_url": resolved["base_url"],
            "source": "config" if status == "active" else "inherits_main",
            "status": status,
        })

    # Fallback chain
    try:
        from hermes_cli.fallback_config import get_fallback_chain
        fb_chain = get_fallback_chain(cfg)
    except ImportError:
        fb_chain = cfg.get("fallback_providers", []) or []
    fallback_items = []
    for entry in fb_chain:
        fallback_items.append({
            "provider": str(entry.get("provider", "")),
            "model": str(entry.get("model", "")),
            "base_url": str(entry.get("base_url", "") or ""),
        })

    # Warnings
    warnings = []
    stale_aux = _check_stale_aux(cfg)
    if stale_aux:
        warnings.append({
            "type": "stale_aux",
            "message": f"Auxiliary tasks pinned to different provider than main ({stale_aux})",
        })

    return {
        "main": main,
        "roles": roles,
        "fallback": {
            "items": fallback_items,
            "source": "config",
        },
        "warnings": warnings,
    }


def _check_stale_aux(cfg: dict) -> str | None:
    """Check if any aux task is pinned to a different provider than main."""
    main = _resolve_role(cfg, "main")
    main_prov = main["provider"].lower()
    if not main_prov:
        return None

    stale_tasks = []
    aux_cfg = cfg.get("auxiliary", {})
    if not isinstance(aux_cfg, dict):
        return None

    from hermes_cli.model_routing_config import ROLE_DEFS as _RD
    _aux_roles = [k for k in _RD if k not in ("main", "delegation")]
    for slot in _aux_roles:
        task_cfg = aux_cfg.get(slot, {})
        if not isinstance(task_cfg, dict):
            continue
        prov = str(task_cfg.get("provider", "") or "").strip().lower()
        if prov and prov not in ("auto", "main", "") and prov != main_prov:
            stale_tasks.append(slot)

    return ", ".join(stale_tasks) if stale_tasks else None


# ── Diff preview ──────────────────────────────────────────────────────────

def compute_routing_diff(
    new_routes: dict[str, dict[str, str]],
    cfg: dict | None = None,
) -> dict[str, Any]:
    """Compute diff between current routing and proposed new routes.

    Args:
        new_routes: {role_key: {provider, model, base_url?}}
        cfg: current config (loaded if None)

    Returns:
        {
            "changes": [
                {"role": "vision", "label": "Vision",
                 "old": {"provider": "auto", "model": ""},
                 "new": {"provider": "google", "model": "gemini-2.5-flash"}},
            ],
            "unchanged": [...],
            "is_noop": bool,
        }
    """
    if cfg is None:
        cfg = load_config()

    changes = []
    unchanged = []

    for role_key, new_vals in new_routes.items():
        current = _resolve_role(cfg, role_key)
        new_prov = new_vals.get("provider", "")
        new_model = new_vals.get("model", "")

        # Normalize: empty/auto/main with no model = inherits main
        cur_norm = {
            "provider": current["provider"] if current["provider"] not in ("auto", "main", "") else "",
            "model": current["model"],
        }
        new_norm = {
            "provider": new_prov if new_prov not in ("auto", "main", "") else "",
            "model": new_model,
        }

        if cur_norm == new_norm:
            unchanged.append(role_key)
        else:
            label = ROLE_DEFS.get(role_key, {}).get("label", role_key)
            changes.append({
                "role": role_key,
                "label": label,
                "old": {"provider": current["provider"], "model": current["model"]},
                "new": {"provider": new_prov, "model": new_model},
            })

    return {
        "changes": changes,
        "unchanged": unchanged,
        "is_noop": len(changes) == 0,
    }


# ── Apply routing changes ────────────────────────────────────────────────

def apply_routing_changes(
    new_routes: dict[str, dict[str, str]],
    skip_backup: bool = False,
) -> dict[str, Any]:
    """Apply role route changes to config.yaml.

    Creates a backup first, then writes only the changed role configs.
    Preserves all unknown YAML keys via round-trip.

    Args:
        new_routes: {role_key: {provider, model, base_url?}}
        skip_backup: if True, skip backup (for testing)

    Returns:
        {"success": True, "backup_path": "...", "changes_applied": [...]}
    """
    cfg = load_config()

    # Backup
    backup_path = None
    if not skip_backup and CONFIG_PATH.exists():
        backup_path = str(backup_config())

    # Apply changes
    changes_applied = []
    for role_key, new_vals in new_routes.items():
        if role_key == "main":
            _apply_main_route(cfg, new_vals)
            changes_applied.append(role_key)
        elif role_key == "delegation":
            _apply_delegation_route(cfg, new_vals)
            changes_applied.append(role_key)
        else:
            _apply_aux_route(cfg, role_key, new_vals)
            changes_applied.append(role_key)

    save_config(cfg)

    return {
        "success": True,
        "backup_path": backup_path,
        "changes_applied": changes_applied,
    }


def _apply_main_route(cfg: dict, vals: dict[str, str]) -> None:
    """Apply main model route."""
    model_cfg = cfg.get("model", {})
    if not isinstance(model_cfg, dict):
        model_cfg = {}

    if vals.get("provider"):
        model_cfg["provider"] = vals["provider"]
    if vals.get("model"):
        model_cfg["default"] = vals["model"]
    if "base_url" in vals:
        model_cfg["base_url"] = vals["base_url"]

    cfg["model"] = model_cfg


def _apply_delegation_route(cfg: dict, vals: dict[str, str]) -> None:
    """Apply delegation route."""
    del_cfg = cfg.get("delegation", {})
    if not isinstance(del_cfg, dict):
        del_cfg = {}

    prov = vals.get("provider", "")
    model = vals.get("model", "")

    if not prov and not model:
        # Reset to inherit
        del_cfg.pop("provider", None)
        del_cfg.pop("model", None)
    else:
        if prov:
            del_cfg["provider"] = prov
        if model:
            del_cfg["model"] = model
    if "base_url" in vals:
        if vals["base_url"]:
            del_cfg["base_url"] = vals["base_url"]
        else:
            del_cfg.pop("base_url", None)

    cfg["delegation"] = del_cfg


def _apply_aux_route(cfg: dict, task: str, vals: dict[str, str]) -> None:
    """Apply auxiliary task route."""
    aux_cfg = cfg.get("auxiliary", {})
    if not isinstance(aux_cfg, dict):
        aux_cfg = {}

    task_cfg = aux_cfg.get(task, {})
    if not isinstance(task_cfg, dict):
        task_cfg = {}

    prov = vals.get("provider", "")
    model = vals.get("model", "")

    if not prov and not model:
        # Reset to auto
        task_cfg["provider"] = "auto"
        task_cfg["model"] = ""
    else:
        task_cfg["provider"] = prov or "auto"
        task_cfg["model"] = model
    if "base_url" in vals:
        task_cfg["base_url"] = vals["base_url"]

    aux_cfg[task] = task_cfg
    cfg["auxiliary"] = aux_cfg
