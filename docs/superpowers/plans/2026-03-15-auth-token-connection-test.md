# Auth Token + Connection Test Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `auth_token` (Bearer token) support for Anthropic API and a connection test endpoint

**Architecture:** Add `anthropic_auth_token` to Settings config (read from `.env`). Update ClaudeClient to prefer `auth_token` over `api_key`. Add `POST /api/settings/test-connection` endpoint. Add "Test Connection" button to Settings UI.

**Tech Stack:** Python FastAPI, Anthropic SDK (`auth_token` param), React + TanStack Query

**Spec:** `docs/superpowers/specs/2026-03-15-auth-token-connection-test-design.md`

---

## File Map

| File | Responsibility |
|------|---------------|
| `backend/app/config.py` | Add `anthropic_auth_token` field |
| `backend/app/utils/claude_client.py` | Prefer `auth_token` over `api_key` |
| `backend/app/routers/settings.py` | Add `POST /api/settings/test-connection` |
| `backend/tests/test_claude_client.py` | Auth selection tests |
| `backend/tests/test_settings.py` | Connection test endpoint tests |
| `frontend/src/api/settings.ts` | Add `testConnection()` API call |
| `frontend/src/routes/settings/index.tsx` | Add "Test Connection" button + result display |

---

## Chunk 1: Backend

### Task 1: Config + ClaudeClient Auth Token

**Files:**
- Modify: `backend/app/config.py`
- Modify: `backend/app/utils/claude_client.py`
- Test: `backend/tests/test_claude_client.py`

- [ ] **Step 1: Write failing tests for auth selection**

Add to `backend/tests/test_claude_client.py`:

```python
class TestClaudeClientAuth:
    def test_prefers_auth_token_over_api_key(self):
        with patch("app.utils.claude_client.settings") as mock_settings:
            mock_settings.anthropic_auth_token = "sk-ant-oat01-token"
            mock_settings.anthropic_api_key = "sk-ant-api03-key"
            with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
                ClaudeClient()
                mock_cls.assert_called_once_with(auth_token="sk-ant-oat01-token")

    def test_falls_back_to_api_key(self):
        with patch("app.utils.claude_client.settings") as mock_settings:
            mock_settings.anthropic_auth_token = ""
            mock_settings.anthropic_api_key = "sk-ant-api03-key"
            with patch("app.utils.claude_client.AsyncAnthropic") as mock_cls:
                ClaudeClient()
                mock_cls.assert_called_once_with(api_key="sk-ant-api03-key")

    def test_raises_when_no_auth(self):
        with patch("app.utils.claude_client.settings") as mock_settings:
            mock_settings.anthropic_auth_token = ""
            mock_settings.anthropic_api_key = ""
            with patch("app.utils.claude_client.AsyncAnthropic"):
                with pytest.raises(ValueError, match="auth"):
                    ClaudeClient()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd /Users/leeyc/workspace/사이드/taska/backend
uv run pytest tests/test_claude_client.py::TestClaudeClientAuth -v
```

Expected: FAIL — `anthropic_auth_token` not found / no ValueError raised

- [ ] **Step 3: Add `anthropic_auth_token` to config**

```python
# backend/app/config.py — add field after anthropic_api_key
anthropic_auth_token: str = ""
```

- [ ] **Step 4: Update ClaudeClient `__init__`**

```python
# backend/app/utils/claude_client.py — replace __init__
class ClaudeClient:
    def __init__(self) -> None:
        if settings.anthropic_auth_token:
            self._client = AsyncAnthropic(auth_token=settings.anthropic_auth_token)
        elif settings.anthropic_api_key:
            self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        else:
            raise ValueError(
                "No Anthropic auth configured. "
                "Set ANTHROPIC_AUTH_TOKEN or ANTHROPIC_API_KEY in .env"
            )
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/test_claude_client.py -v
```

Expected: All tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/config.py backend/app/utils/claude_client.py backend/tests/test_claude_client.py
git commit -m "feat: add auth_token support with api_key fallback"
```

---

### Task 2: Connection Test Endpoint

**Files:**
- Modify: `backend/app/routers/settings.py`
- Test: `backend/tests/test_settings.py`

- [ ] **Step 1: Write failing tests for connection test**

Add to `backend/tests/test_settings.py`:

```python
from unittest.mock import AsyncMock, MagicMock, patch as mock_patch


class TestConnectionTest:
    @pytest.mark.asyncio
    async def test_connection_success(self, client, settings_file):
        mock_response = MagicMock()
        mock_response.model = "claude-sonnet-4-6"
        mock_response.content = [MagicMock(type="text", text="Hello")]
        mock_response.usage = MagicMock(input_tokens=5, output_tokens=3)

        with mock_patch("app.routers.settings.ClaudeClient") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.send_message = AsyncMock(
                return_value=MagicMock(
                    text="Hello",
                    model="claude-sonnet-4-6",
                    input_tokens=5,
                    output_tokens=3,
                )
            )
            mock_cls.return_value = mock_instance

            resp = await client.post("/api/settings/test-connection")

        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["model"] == "claude-sonnet-4-6"
        assert "latency_ms" in data

    @pytest.mark.asyncio
    async def test_connection_failure(self, client, settings_file):
        with mock_patch("app.routers.settings.ClaudeClient") as mock_cls:
            mock_cls.side_effect = ValueError("No Anthropic auth configured")

            resp = await client.post("/api/settings/test-connection")

        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is False
        assert "error" in data

    @pytest.mark.asyncio
    async def test_connection_api_error(self, client, settings_file):
        with mock_patch("app.routers.settings.ClaudeClient") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.send_message = AsyncMock(
                side_effect=Exception("API rate limit exceeded")
            )
            mock_cls.return_value = mock_instance

            resp = await client.post("/api/settings/test-connection")

        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is False
        assert "rate limit" in data["error"]
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_settings.py::TestConnectionTest -v
```

Expected: FAIL — endpoint not found (404)

- [ ] **Step 3: Implement connection test endpoint**

Add to `backend/app/routers/settings.py`:

```python
import time

from app.utils.claude_client import ClaudeClient


@router.post("/test-connection")
async def test_connection():
    try:
        client = ClaudeClient()
    except ValueError as e:
        return {"success": False, "error": str(e)}

    try:
        start = time.monotonic()
        result = await client.send_message(
            system_prompt="Respond with just 'ok'.",
            user_message="Hello",
            model="claude-haiku-4-5",
            max_tokens=16,
            temperature=0.0,
        )
        latency_ms = int((time.monotonic() - start) * 1000)
        return {
            "success": True,
            "model": result.model,
            "latency_ms": latency_ms,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_settings.py -v
```

Expected: All tests PASS

- [ ] **Step 5: Run full test suite with coverage**

```bash
uv run pytest --cov=app --cov-report=term-missing -q
```

Expected: 100% coverage, all tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/settings.py backend/tests/test_settings.py
git commit -m "feat: add POST /api/settings/test-connection endpoint"
```

---

## Chunk 2: Frontend

### Task 3: Settings UI — Test Connection Button

**Files:**
- Modify: `frontend/src/api/settings.ts`
- Modify: `frontend/src/routes/settings/index.tsx`

- [ ] **Step 1: Add `testConnection` API function**

Add to `frontend/src/api/settings.ts`:

```typescript
export interface ConnectionTestResult {
  success: boolean;
  model?: string;
  latency_ms?: number;
  error?: string;
}

export function testConnection(): Promise<ConnectionTestResult> {
  return apiFetch<ConnectionTestResult>("/settings/test-connection", {
    method: "POST",
  });
}
```

- [ ] **Step 2: Add Test Connection button to Settings page**

In `frontend/src/routes/settings/index.tsx`:

1. Import `testConnection` and `ConnectionTestResult`
2. Add state: `const [connectionResult, setConnectionResult] = useState<ConnectionTestResult | null>(null)`
3. Add mutation for test connection
4. Add a new Card section after the settings form with "Test Connection" button and result display:

```tsx
<Card>
  <div className="flex flex-col gap-4">
    <div>
      <h3 className="text-lg font-semibold text-text">API Connection</h3>
      <p className="text-muted text-sm mt-1">
        Test your Anthropic API connection (configured via .env)
      </p>
    </div>
    <div className="flex items-center gap-3">
      <Button
        type="button"
        onClick={() => connectionMutation.mutate()}
        disabled={connectionMutation.isPending}
      >
        {connectionMutation.isPending ? "Testing..." : "Test Connection"}
      </Button>
      {connectionResult?.success && (
        <span className="text-sm text-green-600">
          Connected — {connectionResult.model} ({connectionResult.latency_ms}ms)
        </span>
      )}
      {connectionResult?.success === false && (
        <span className="text-sm text-error">
          Failed: {connectionResult.error}
        </span>
      )}
    </div>
  </div>
</Card>
```

- [ ] **Step 3: Verify TypeScript compiles**

```bash
cd /Users/leeyc/workspace/사이드/taska/frontend
npx tsc --noEmit
```

Expected: No errors

- [ ] **Step 4: Commit**

```bash
git add frontend/src/api/settings.ts frontend/src/routes/settings/index.tsx
git commit -m "feat: add Test Connection button to Settings page"
```
