import os
from typing import Any, Dict

import yaml
from dotenv import dotenv_values
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# CORS: allow the grader page (or any origin) to call this endpoint directly
# from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Layer 1: hardcoded defaults (lowest precedence)
# ---------------------------------------------------------------------------
DEFAULTS: Dict[str, Any] = {
    "port": 8000,
    "workers": 1,
    "debug": False,
    "log_level": "info",
    "api_key": "default-secret-000",
}

# Which environment-specific YAML file to load (config.<env>.yaml)
ENV_NAME = os.environ.get("APP_ENV", "development")


# ---------------------------------------------------------------------------
# Layer 2: environment-specific YAML
# ---------------------------------------------------------------------------
def load_yaml_layer(env_name: str) -> Dict[str, Any]:
    path = f"config.{env_name}.yaml"
    if os.path.exists(path):
        with open(path) as f:
            data = yaml.safe_load(f) or {}
        return data
    return {}


# ---------------------------------------------------------------------------
# Layer 3: .env file
# ---------------------------------------------------------------------------
def load_dotenv_layer(path: str = ".env") -> Dict[str, Any]:
    raw = dotenv_values(path)
    result: Dict[str, Any] = {}
    for k, v in raw.items():
        if v is None:
            continue
        if k == "NUM_WORKERS":
            # Special alias: NUM_WORKERS in the .env layer maps to `workers`
            key = "workers"
        elif k.startswith("APP_"):
            key = k[len("APP_"):].lower()
        else:
            key = k.lower()
        result[key] = v
    return result


# ---------------------------------------------------------------------------
# Layer 4: OS-level environment variables (APP_* prefix)
# ---------------------------------------------------------------------------
def load_os_env_layer() -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for k, v in os.environ.items():
        if k.startswith("APP_") and k != "APP_ENV":
            key = k[len("APP_"):].lower()
            result[key] = v
    return result


# ---------------------------------------------------------------------------
# Layer 5: CLI overrides, passed as ?set=key=value query params (highest
# precedence). Multiple `set` params are allowed.
# ---------------------------------------------------------------------------
def parse_cli_overrides(request: Request) -> Dict[str, Any]:
    overrides: Dict[str, Any] = {}
    for key, value in request.query_params.multi_items():
        if key == "set" and "=" in value:
            k, v = value.split("=", 1)
            overrides[k] = v
    return overrides


# ---------------------------------------------------------------------------
# Type coercion
# ---------------------------------------------------------------------------
def coerce(key: str, value: Any) -> Any:
    if value is None:
        return value
    if key in ("port", "workers"):
        try:
            return int(value)
        except (TypeError, ValueError):
            return value
    if key == "debug":
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ("true", "1", "yes", "on")
    # log_level and all other keys -> string
    return str(value)


@app.get("/effective-config")
def effective_config(request: Request):
    merged: Dict[str, Any] = {}
    merged.update(DEFAULTS)
    merged.update(load_yaml_layer(ENV_NAME))
    merged.update(load_dotenv_layer())
    merged.update(load_os_env_layer())
    merged.update(parse_cli_overrides(request))

    result: Dict[str, Any] = {}
    for key in ("port", "workers", "debug", "log_level", "api_key"):
        result[key] = coerce(key, merged.get(key))

    # Secret masking: never expose the real api_key value.
    result["api_key"] = "****"

    return result


@app.get("/")
def root():
    return {"status": "ok", "endpoint": "/effective-config"}
