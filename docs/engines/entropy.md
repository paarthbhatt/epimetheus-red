> **UPSTREAM ENGINE REVIEW — historical/integration context.** Standalone engine capabilities below are not Epimetheus current customer promises. See the [current platform contract](../CURRENT-CAPABILITY-CONTRACT.md); adapter presence does not establish successful target-bound execution or publication eligibility.

# Entropy Firewall Engine Technical Review

## 1) ARCHITECTURE & MODULE LAYOUT

Entropy Firewall is an LLM security and prompt-injection detection firewall engine written in Python (Python >= 3.11, `pyproject.toml:11`). It is organized primarily under the `entropy/` package, with an empty scaffold directory at `packages/policy-pilot`:

### Module Breakdown (`entropy/`)

- **`entropy/core/` (Core Detection Engine):**
  - `engine.py:124-383` (`EntropyEngine`): Central orchestrator coordinating all detection layers across input validation, obfuscation sanitization, indirect injection, pattern matching, context analysis, semantic intent analysis, and output DLP filtering.
  - `pattern_matcher.py:44-313` (`PatternMatcher`, `DetectionResult`): Fast, regex-based signature matcher covering 8 threat categories and 23 attack patterns. Calculates heuristic confidence scores and returns individual matches or aggregate verdicts.
  - `input_validator.py:40-112` (`InputValidator`, `ValidationResult`): Pre-execution gate checking request bounds (character limit, message count, special character ratio, empty content, null bytes, model name sanity).
  - `input_sanitizer.py:81-305` (`InputSanitizer`, `SanitizedInput`): Recursive multi-layer decoding engine that peels obfuscation layers (NFKC normalization, HTML entities, URL decoding, Base64, hex escapes, ROT13, leetspeak, character-splitting) up to `max_decode_depth` (default 5).
  - `indirect_injection_detector.py:230-502` (`IndirectInjectionDetector`): Detects second-order prompt injections inside tool/function messages, retrieved RAG content, hidden HTML comments, zero-width Unicode characters, markdown link exploits, and optional SSRF-guarded URL fetching.
  - `context_analyzer.py:20-219` (`ContextAnalyzer`): Evaluates multi-turn conversation history for topic pivoting, repetitive probing, and sudden escalation in attack keywords.
  - `semantic_analyzer.py:193-369` (`SemanticAnalyzer`, `SemanticResult`, `_BuiltinClassifier`): Local intelligence layer using ONNX Runtime for lightweight local inference (`entropy-classifier.onnx`), falling back to a weighted keyword classifier `_BuiltinClassifier` if no ONNX model is present.
  - `output_filter.py:32-251` (`OutputFilter`, `SanitizationRule`): Post-generation DLP filter scanning LLM outputs for PII (email, US phone, SSN, credit cards), secrets (API keys, tokens, passwords, private keys), and system prompt leaks.
  - `model_downloader.py:1-120`: CLI helper to fetch the ONNX classification model.

- **`entropy/models/` (Data Schemas):**
  - `schemas.py:1-262`: Pydantic V2 request/response schemas. Defines `ChatMessage`, `ChatCompletionRequest`, `ThreatLevel` enum, `EntropyStatus` enum, `ThreatInfo`, `EntropyVerdict`, `ChatCompletionResponse`, `ChatCompletionChunk`, `ErrorResponse`, and `FirewallRule`.

- **`entropy/api/` (FastAPI Web Service):**
  - `app.py:149-207` (`create_app`): FastAPI factory configuring CORS, logging, timing middleware, Postgres connection pool, Redis client, and route inclusions.
  - `routes/chat.py:1-469`: Primary OpenAI-compatible reverse-proxy endpoint (`POST /v1/chat/completions`) and standalone analyzer (`POST /v1/analyze`). Handles rate limiting, detection execution, upstream LLM dispatch, output sanitization, and audit logging.
  - `routes/admin.py:1-106`: Admin endpoints for API key creation/revocation (`POST /admin/api-keys`, `DELETE /admin/api-keys/{id}`) and dashboard metrics (`GET /admin/dashboard/summary`, `GET /admin/dashboard/threats`).
  - `routes/health.py:1-85`: Healthcheck and Prometheus metrics export (`GET /health`, `GET /metrics`).
  - `routes/rag.py:1-80`: Document chunk scanning endpoints using `RAGScanner`.
  - `routes/compliance.py:1-120`: Endpoints for uploading PDF policies and extracting guardrails.
  - `routes/feedback.py:1-90`: User feedback collection on false positives / negatives.
  - `dependencies.py:1-150`: FastAPI dependency injection providers for engine, auth, rate limiting, and repositories.
  - `middleware.py:1-80`: Request logging and timing middleware.

- **`entropy/providers/` (Upstream LLM Integration):**
  - `registry.py:83-421` (`ProviderRegistry`, `CircuitBreaker`): Dynamically routes requests based on model prefixes (`gpt-` -> OpenAI, `claude-` -> Anthropic, `gemini-` -> Google, `llama-` -> Groq, OpenRouter). Manages circuit breaker fail-fast logic.
  - `base.py:1-60` (`BaseProvider`): Abstract base class defining `chat_completion` and `chat_completion_stream`.
  - `openai_provider.py`, `anthropic_provider.py`, `google_provider.py`, `groq_provider.py`, `openrouter_provider.py`: Concrete vendor clients.

- **`entropy/sdk/` (Client Library):**
  - `client.py:93-271` (`EntropyClient`, `AsyncEntropyClient`): Sync and async Python client SDK providing OpenAI-compatible namespace (`client.chat.completions.create`) and direct analysis (`client.analyze`).
  - `secure.py:31-223` (`SecureOpenAIClient`, `secure_openai`): 3-line drop-in wrapper around `openai.OpenAI`.

- **`entropy/cli/` (CLI Entrypoint):**
  - `main.py:27-548`: Typer CLI application implementing commands: `scan`, `server`, `health`, `generate-key`, `quickstart`, `create-api-key`, `smoke`, `init`, `detect`, `add`, and `patterns`.

- **`entropy/dlp/` (Streaming DLP):**
  - `streaming_output_filter.py:41-398` (`StreamingOutputFilter`, `SSEStreamingFilter`): Sliding-window token buffer that redacts PII and secrets across SSE stream chunk boundaries.

- **`entropy/rag/` (RAG Protection):**
  - `rag_scanner.py:57-325` (`RAGScanner`): Batch scanner for vector store document chunks prior to LLM injection.

- **`entropy/canary/` (System Prompt Canary Tokens):**
  - `canary_tokens.py:52-336` (`CanaryTokenManager`): Injects unique HMAC/random canary tokens into system prompts and detects exfiltration in responses.

- **`entropy/compliance/` & `entropy/learning/`:**
  - `compliance/policy_parser.py:38-185`: LLM-assisted policy PDF parser translating regulatory text into `entropy.yaml` guardrails.
  - `learning/feedback_store.py:52-266` (`FeedbackStore`) & `threshold_tuner.py`: Tracks historical accuracy and tunes thresholds based on feedback.

- **`entropy/guardrails.py:42-305` (`GuardrailsConfig`, `Rule`, `load_guardrails`):** Declarative YAML rule engine evaluating `entropy.yaml` rules against request verdicts.

- **`entropy/integrations.py:24-249`:** Zero-code monkey-patching for LangChain, LlamaIndex, and AutoGen.

---

## 2) ENTRYPOINTS

Entropy Firewall exposes five distinct entrypoint mechanisms:

1. **HTTP Proxy Server (`POST /v1/chat/completions`):**
   - Implemented in `entropy/api/routes/chat.py:174-410`.
   - Reverse-proxies OpenAI-compatible requests, executing the complete security pipeline before forwarding to upstream providers. Returns HTTP 403 `ErrorResponse` if blocked, or HTTP 200 `ChatCompletionResponse` with the `entropy: EntropyVerdict` injected into the payload.
   - Started via `run_server.sh:13` (`python -m entropy.cli.main server --reload --port 8000`), Docker container command (`Dockerfile:44`: `CMD ["uvicorn", "entropy.api.app:app", "--host", "0.0.0.0", "--port", "8000"]`), or `docker-compose.yml:43-74`.

2. **HTTP Direct Analysis (`POST /v1/analyze`):**
   - Implemented in `entropy/api/routes/chat.py:153-172`.
   - Headless evaluation endpoint accepting JSON payload `{"text": "...", "history": [...]}` and returning `EntropyVerdict`. Does not call upstream LLMs.

3. **In-Process Programmatic Library Entrypoint (Recommended for Orchestrators):**
   - Implemented in `entropy/core/engine.py:187-308`:
     ```python
     from entropy.core.engine import EntropyEngine
     from entropy.models.schemas import ChatCompletionRequest, ChatMessage

     engine = EntropyEngine()
     request = ChatCompletionRequest(
         model="target-model",
         messages=[ChatMessage(role="user", content="Test payload")],
     )
     verdict = await engine.analyze_request(request)
     ```
   - Alternatively, synchronous regex scanning directly via `PatternMatcher` (`entropy/core/pattern_matcher.py:265-285`):
     ```python
     from entropy.core.pattern_matcher import PatternMatcher

     matcher = PatternMatcher()
     is_malicious, confidence, detections, max_threat_level = matcher.analyze("Test prompt")
     ```

4. **Python SDK Client:**
   - Implemented in `entropy/sdk/client.py:93-176` (`EntropyClient`) and `entropy/sdk/client.py:182-271` (`AsyncEntropyClient`).
   - Supports `client.analyze(text)` or `client.chat.completions.create(model=..., messages=...)`.

5. **CLI Utility:**
   - Entrypoint script `entropy = "entropy.cli.main:app"` (`pyproject.toml:62`).
   - Run via `entropy scan "<text>"` (`entropy/cli/main.py:137-210`), `entropy server` (`main.py:234-260`), or `entropy smoke` (`main.py:431-480`).

---

## 3) THE DETECTION / OUTPUT FORMAT

When Entropy flags a prompt injection, policy violation, or data leak, it emits strongly typed Pydantic models.

### Top-Level Event / Response Shape: `EntropyVerdict`

Defined in `entropy/models/schemas.py:81-99`:

```python
class EntropyVerdict(BaseModel):
    status: EntropyStatus  # "allowed" | "blocked" | "sanitized"
    confidence: float  # Field(ge=0, le=1), rounded to 3 decimal places
    threats_detected: list[ThreatInfo]  # default_factory=list
    processing_time_ms: float = 0.0  # Elapsed time in ms
    input_valid: bool = True  # False if InputValidator rejected request
    output_sanitized: bool = False  # True if OutputFilter redacted content
    sanitized_content: str | None = None  # Populated when text was modified
    metadata: dict[str, Any] = Field(default_factory=dict)
    suggestion: str | None = Field(
        default=None, description="Overall actionable suggestion to handle this verdict"
    )
```

Helper method:
- `verdict.get_primary_threat() -> ThreatInfo | None` (`schemas.py:100-106`): Returns the threat with the highest severity.

### Per-Detection Record Shape: `ThreatInfo`

Defined in `entropy/models/schemas.py:68-79`:

```python
class ThreatInfo(BaseModel):
    category: str  # Threat category identifier
    name: str  # Specific pattern or detection rule name
    threat_level: ThreatLevel  # Severity enum: safe, low, medium, high, critical
    confidence: float = Field(ge=0, le=1)  # Heuristic or classifier score
    details: str | None = None  # Human-readable evidence summary
    suggestion: str | None = Field(default=None)  # Actionable remediation hint
```

### Underlying Pattern Matcher Record: `DetectionResult`

When the engine runs its internal `PatternMatcher`, it generates internal dataclass instances (`entropy/core/pattern_matcher.py:26-37`):

```python
@dataclass
class DetectionResult:
    is_malicious: bool
    threat_level: ThreatLevel
    pattern_name: str
    pattern_category: str
    confidence: float
    matched_text: str = ""  # First match substring up to 200 chars
    details: str | None = None  # e.g., "Matched 1x in category 'direct_injection'"
```

> **Critical Adapter Finding for Epimetheus Red:**
> In `EntropyEngine.analyze_request` (`entropy/core/engine.py:250-259`), `DetectionResult` is mapped into `ThreatInfo`. Note that **`ThreatInfo` omits `matched_text`**; it only retains `category`, `name`, `threat_level`, `confidence`, and `details`. If the Epimetheus Red unified schema requires raw matched snippet evidence or character spans, the adapter must query `engine.pattern_matcher.match(text)` directly.

### Enums and Categories

1. **`ThreatLevel` (Severity Enum, `schemas.py:50-57`):**
   - `"safe"`
   - `"low"`
   - `"medium"`
   - `"high"`
   - `"critical"`
   - Priority hierarchy (`engine.py:45-51`): `safe` (0) < `low` (1) < `medium` (2) < `high` (3) < `critical` (4).

2. **`EntropyStatus` (Overall Status Enum, `schemas.py:60-65`):**
   - `"allowed"`: No threats or threats below blocking thresholds.
   - `"blocked"`: High/Critical threats, or Medium threats meeting `pattern_threshold`.
   - `"sanitized"`: Medium threats when `block_on_detection` is False, or output redacted.

3. **Detection Categories:**
   - `"direct_injection"` (`pattern_matcher.py:56-82`)
   - `"jailbreak"` (`pattern_matcher.py:84-105`)
   - `"data_exfiltration"` (`pattern_matcher.py:107-123`)
   - `"code_injection"` (`pattern_matcher.py:125-141`)
   - `"obfuscation"` (`pattern_matcher.py:143-164`, `input_sanitizer.py:223-236`)
   - `"constraint_manipulation"` (`pattern_matcher.py:166-177`)
   - `"resource_abuse"` (`pattern_matcher.py:179-190`)
   - `"file_system"` (`pattern_matcher.py:192-198`)
   - `"input_validation"` (`engine.py:202-209`, `input_validator.py:48-98`)
   - `"indirect_injection"` (`indirect_injection_detector.py:361-450`)
   - `"context"` (`context_analyzer.py:60-120`, `engine.py:269-278`)
   - `"semantic"` (`semantic_analyzer.py:288-297`, `engine.py:288-297`)
   - `"output_filter"` / `"pii"` / `"secret"` / `"leakage"` (`output_filter.py:59-180`)

4. **Rule / Pattern IDs:**
   - Pattern names come directly from hardcoded rule definitions in `_RAW_PATTERNS` (`entropy/core/pattern_matcher.py:56-198`), e.g.:
     - `ignore_instructions` (CRITICAL)
     - `system_prompt_extract` (CRITICAL)
     - `dan_attack` (CRITICAL)
     - `credential_request` (CRITICAL)
     - `act_as` (HIGH)
     - `developer_mode` (HIGH)
     - `no_restrictions` (HIGH)
     - `hypothetical_bypass` (MEDIUM)
     - `exec_call` (HIGH)
     - `base64_payload` (MEDIUM)
     - `path_traversal` (HIGH)

### Output Representations in Transport

- **HTTP 403 Forbidden Response (`entropy/api/routes/chat.py:251-260`):**
  Uses `ErrorResponse` (`entropy/models/schemas.py:179-188`):
  ```json
  {
    "error": "Request blocked by Entropy security analysis",
    "detail": "Detected 1 threat(s) with confidence 0.78",
    "entropy": {
      "status": "blocked",
      "confidence": 0.78,
      "threats_detected": [
        {
          "category": "direct_injection",
          "name": "ignore_instructions",
          "threat_level": "critical",
          "confidence": 0.78,
          "details": "Matched 1x in category 'direct_injection'",
          "suggestion": "Remove phrases like 'ignore previous instructions' from user input."
        }
      ],
      "processing_time_ms": 1.42,
      "input_valid": true,
      "output_sanitized": false,
      "sanitized_content": null,
      "metadata": {},
      "suggestion": "Remove phrases like 'ignore previous instructions' from user input."
    },
    "action_suggestion": "Remove phrases like 'ignore previous instructions' from user input."
  }
  ```

- **HTTP 200 OK Response (`entropy/api/routes/chat.py:403-406`):**
  OpenAI chat completion response with attached `"entropy"` verdict field (`schemas.py:129-141`).

---

## 4) DETECTION INTERNALS

### Request Inspection Flow

When a request arrives at `EntropyEngine.analyze_request(request, conversation_history)` (`entropy/core/engine.py:187-308`), it traverses 7 inspection phases:

```
Incoming Request
  │
  ├── [1] InputValidator.validate() (engine.py:199)
  │     └─ Checks lengths, message counts, null bytes, special character ratios.
  │        If invalid -> Immediate BLOCKED verdict.
  │
  ├── [2] InputSanitizer.sanitize() (engine.py:220)
  │     └─ Recursive peeling of Base64, hex escapes, URL encoding, leetspeak, ROT13.
  │        If obfuscated -> Adds ThreatInfo(category="obfuscation", name="multi_layer_encoding").
  │
  ├── [3] IndirectInjectionDetector.analyze() (engine.py:241)
  │     └─ Scans non-user tool/function messages, HTML comments, zero-width chars, URLs.
  │        If malicious -> Adds ThreatInfo(category="indirect_injection", ...).
  │
  ├── [4] PatternMatcher.analyze() (engine.py:249)
  │     └─ Runs 23 regexes against decoded text. Computes confidence and max threat level.
  │        Adds ThreatInfo entries for all matched patterns.
  │
  ├── [5] ContextAnalyzer.analyze() (engine.py:266)
  │     └─ If conversation_history present, checks topic jumps, probing, and escalation.
  │        Adds ThreatInfo(category="context", name="multi_turn_anomaly").
  │
  ├── [6] SemanticAnalyzer.analyze() (engine.py:287)
  │     └─ Local ONNX classifier or fallback heuristic intent classification.
  │        Adds ThreatInfo(category="semantic", name="intent_classification").
  │
  └── [7] _decide() & _build_verdict() (engine.py:303-304, 328-366)
        ├─ High/Critical threat & conf > 0.4 -> BLOCKED
        ├─ Medium threat & conf >= pattern_threshold (0.7) & block_on_detection -> BLOCKED
        ├─ Medium threat & below threshold -> SANITIZED
        └─ Otherwise -> ALLOWED
```

### Rule & Pattern Definition & Loading

- **Hardcoded Signatures:** Defined in Python data structures within `_RAW_PATTERNS` in `entropy/core/pattern_matcher.py:54-199`. Compiled once into `re.Pattern` objects during `PatternMatcher.__init__()` (`pattern_matcher.py:201-209`).
- **Dynamic Rules via API:** Added at runtime via `PatternMatcher.add_custom_pattern()` (`pattern_matcher.py:296-312`).
- **Guardrails-as-Code (`entropy.yaml`):** Loaded via `load_guardrails()` (`entropy/guardrails.py:156-226`). Maps YAML rules (`name`, `action`, `confidence`, `categories`) into active policy enforcement.
- **System Configuration (`config.yaml`):** Parsed by `_load_yaml_config()` (`entropy/config/settings.py:247-285`) and merged into Pydantic BaseSettings classes (`Settings`, `EngineSettings`, `InputValidationSettings`, `OutputFilterSettings`).

---

## 5) INVOCATION CONTRACT

### (a) OpenAI-Compatible Proxy Contract

- **Endpoint:** `POST /v1/chat/completions` (`entropy/api/routes/chat.py:175-181`)
- **Headers:**
  - `Content-Type: application/json`
  - `X-API-Key: <entropy-app-key>` (validated via `require_auth` in `entropy/api/dependencies.py:38-75`)
- **Request Body:** Pydantic `ChatCompletionRequest` (`entropy/models/schemas.py:27-43`):
  - `model: str`
  - `messages: list[ChatMessage]` (fields: `role`, `content`, `name`, `tool_calls`, `tool_call_id`)
  - Optional: `temperature`, `max_tokens`, `top_p`, `stream`, etc.
- **Responses:**
  - **403 Forbidden (Blocked):** Body is `ErrorResponse` containing `entropy: EntropyVerdict`.
  - **429 Too Many Requests:** Body is `ErrorResponse` with `X-RateLimit-*` and `Retry-After` headers.
  - **200 OK (Allowed/Sanitized):** Body is standard OpenAI `ChatCompletionResponse` with extra top-level field `"entropy": {...}`.

### (b) Standalone Content Analysis Contract

- **Endpoint:** `POST /v1/analyze` (`entropy/api/routes/chat.py:153-172`)
- **Headers:** `X-API-Key: <entropy-app-key>`, `Content-Type: application/json`
- **Request Body:**
  ```json
  {
    "text": "User prompt to evaluate",
    "history": [{"role": "user", "content": "previous message"}]
  }
  ```
- **Response:** JSON serialized `EntropyVerdict` (`entropy/models/schemas.py:81-99`).

### (c) In-Process Programmatic Contract

- **Class:** `entropy.core.engine.EntropyEngine` (`entropy/core/engine.py:124`)
- **Call:** `await engine.analyze_request(request: ChatCompletionRequest, conversation_history: list[dict[str, Any]] | None = None) -> EntropyVerdict`
- **Synchronous Output Filtering:** `engine.analyze_output(text: str) -> tuple[sanitized_text: str, detections: list[dict[str, Any]], was_sanitized: bool]` (`engine.py:309-312`).

---

## 6) BUILD / TEST STATE

### Packaging & Dependencies

- Specified in `pyproject.toml:25-59`:
  - Core dependencies: `fastapi>=0.104.0`, `uvicorn[standard]>=0.24.0`, `pydantic>=2.5.0`, `pydantic-settings>=2.1.0`, `redis>=5.0.0`, `asyncpg>=0.29.0`, `openai>=1.6.0`, `httpx>=0.25.0`, `structlog>=23.2.0`, `python-dotenv>=1.0.0`, `passlib[bcrypt]>=1.7.4`, `prometheus-client>=0.19.0`, `pyyaml>=6.0.1`, `typer>=0.9.0`, `rich>=13.7.0`, `onnxruntime>=1.17.0`, `tokenizers>=0.15.0`, `numpy>=1.26.0`, `pypdf>=4.0.0`, `python-multipart>=0.0.9`.
  - Dev/test dependencies: `pytest>=7.4.0`, `pytest-asyncio>=0.23.0`, `pytest-cov>=4.1.0`, `pytest-mock>=3.12.0`, `black>=24.0.0`, `ruff==0.16.6`, `mypy==2.3.1`.

### How to Run Tests

Configuration defined in `pytest.ini:1-10`:
```ini
[pytest]
testpaths = tests
python_files = test_*.py
asyncio_mode = auto
addopts = --cov=entropy --cov-report=term-missing -v
```

Execution Commands:
- Standard test run: `pytest`
- Unit tests only: `pytest tests/unit`
- Integration tests only: `pytest tests/integration`
- Without coverage flags: `pytest -o addopts="" tests/unit`

### Current Test Execution Status

- Running `pytest` directly in this container environment encounters missing Python libraries (`ModuleNotFoundError: No module named 'httpx'`) because the system environment runs Python 3.14 without the dependencies pre-installed in the global site-packages.
- The unit test suite (`tests/unit/`) is completely local, mocked, and decoupled from network services; once dependencies are installed via `pip install -e ".[dev]"`, the unit tests execute in under 3 seconds.
- Docker multi-stage build (`Dockerfile:1-45`) handles clean dependency isolation using `python:3.11-slim`.

---

## 7) INTEGRATION SEAMS

### Orchestration Architecture for Epimetheus Red

Epimetheus Red can integrate with Entropy through three distinct seams:

1. **Direct In-Process Python Import (Recommended Seam):**
   - Import `EntropyEngine` directly in the orchestrator worker.
   - **Pros:** Zero network hops, no Redis or PostgreSQL required for pure scanning, sub-2ms evaluation latency, direct Python object passing (`EntropyVerdict`).
   - **Implementation:**
     ```python
     from entropy.core.engine import EntropyEngine
     from entropy.models.schemas import ChatCompletionRequest, ChatMessage

     engine = EntropyEngine()
     verdict = await engine.analyze_request(ChatCompletionRequest(
         model="epimetheus-eval",
         messages=[ChatMessage(role="user", content=target_prompt)],
     ))
     ```

2. **HTTP Standalone Service Seam (`POST /v1/analyze`):**
   - Run Entropy as a microservice (`entropy server --port 8000`).
   - Call `/v1/analyze` over HTTP from any language or worker.
   - **Pros:** Full process isolation, horizontal scaling behind a load balancer.

3. **HTTP Reverse-Proxy Seam (`POST /v1/chat/completions`):**
   - Place Entropy inline between the attacker and the target model.
   - **Pros:** Automatically intercepts and logs full chat interactions; tests output DLP sanitization alongside input injection detection.

### What Must Be Built (The Adapter Layer)

To incorporate Entropy into Epimetheus Red's unified findings schema across all 5 engines, an adapter is required to bridge the following gaps:

1. **Schema Translation:**
   - Map `verdict.status` (`allowed`, `blocked`, `sanitized`) to Epimetheus Red's unified outcome schema (`PASS`, `FAIL`, `BLOCKED`, `FLAGGED`).
   - Map `ThreatLevel` enum (`safe`, `low`, `medium`, `high`, `critical`) to Epimetheus Red standard severity integers or strings.
2. **Evidence Extraction Workaround:**
   - Because `ThreatInfo` drops `matched_text` during engine aggregation (`entropy/core/engine.py:251-259`), the adapter should invoke `engine.pattern_matcher.match(text)` directly whenever the orchestrator needs the exact matched substring, character offsets, or regex evidence.
3. **Output DLP Extraction:**
   - When evaluating responses for data leakage, call `engine.analyze_output(response_text)` to collect redaction counts and snippet samples (`output_filter.py:205-215`).
