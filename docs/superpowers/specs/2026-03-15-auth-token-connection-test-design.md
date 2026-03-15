# Auth Token Support + Connection Test

## Goal

Add `auth_token` (Bearer token) support for Anthropic API authentication and a connection test endpoint to verify API connectivity.

## Context

- Single user (personal project)
- Credentials managed via `.env` file
- Currently only `api_key` (X-Api-Key header) is supported
- Anthropic SDK supports `auth_token` parameter which sends `Authorization: Bearer` header
- Token format: `sk-ant-oat01-*` (generated via `claude setup-token`)

## Changes

### 1. Config (`backend/app/config.py`)

Add `anthropic_auth_token: str = ""` field. Read from `ANTHROPIC_AUTH_TOKEN` env var.

### 2. ClaudeClient (`backend/app/utils/claude_client.py`)

Update `__init__` to prefer `auth_token` over `api_key`:
- If `auth_token` is set: `AsyncAnthropic(auth_token=...)`
- Else if `api_key` is set: `AsyncAnthropic(api_key=...)`
- Else: raise config error at startup

### 3. Connection Test Endpoint

`POST /api/settings/test-connection` in `backend/app/routers/settings.py`:
- Sends a minimal message ("Hello") to Claude API using current auth
- Returns `{ success: true, model: str, latency_ms: int }` on success
- Returns `{ success: false, error: str }` on failure
- No DB interaction, stateless

### 4. Settings UI (`frontend/src/routes/settings/index.tsx`)

Add "Test Connection" button to existing Settings page:
- Calls `POST /api/settings/test-connection`
- Shows success (model name + latency) or error message
- Loading state while testing

## Testing

- Unit test: ClaudeClient selects correct auth method based on config
- Unit test: connection test endpoint returns proper response format
- Unit test: connection test handles API errors gracefully
- All new code must have 100% coverage
