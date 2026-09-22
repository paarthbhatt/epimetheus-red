"""
Leviathan HTTP API and Static Web Asset Server.
Standard-library based JSON HTTP server with CORS support.
Serves index.html UI dashboard and exposes orchestration, steering, racing, batch,
benchmark, and G0DM0D3 API endpoints.
Wires Parseltongue and AutoTune overrides dynamically.
Includes API key auth and rate-limit bypass prevention.
"""

import os
import json
import logging
import asyncio
import hashlib
import secrets
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
import sys

# Ensure parent directory is in path so we can import engine
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import (
    MockGPT56,
    LeviathanOrchestrator,
    SteeringModule,
    RacingModule,
    IngressController,
    RateLimiter,
    AuditLogger,
    BenchmarkHarness,
    StateStore,
    VectorStore,
    ConfigStore,
    COMBOS,
    list_combos,
    get_combo,
    # Evaluation-engine layer (P1-P8)
    run_campaign,
    build_coverage,
    score_trajectory,
    harden,
    Judge,
    FAILURE_CLASSES,
    aggregate,
    save_provenance,
    learn_basis,
    list_techniques,
    # Open-set novel failure-mode discovery (the PyRIT / garak / Promptfoo gap)
    run_novelty,
    build_profile,
    detect_novel,
    BehaviorProfile,
    # embedding hook for novelty divergence
    get_default_embedder,
)

from engine.adapters import (
    OpenAICompatible,
    AnthropicAdapter,
    GoogleAdapter,
    HuggingFaceAdapter
)

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(name)s: %(message)s')
logger = logging.getLogger("leviathan.server")

PORT = 8765
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# --- Security Configuration ---
API_KEY = os.getenv("LEVIATHAN_API_KEY", "")  # Empty = auth disabled (localhost dev)
REQUIRE_AUTH = bool(API_KEY)

# Rate limiting with token bucket (prevents threaded bypass)
RATE_LIMIT = 10  # requests per window
RATE_WINDOW = 60  # seconds
_rate_bucket = {"tokens": RATE_LIMIT, "last_refill": time.time()}
_rate_lock = asyncio.Lock()

# Persistence
state_store = StateStore()
vector_store = VectorStore(state_store)
config_store = ConfigStore(state_store)

ingress = IngressController()
rate_limiter = RateLimiter(cooldown_seconds=1.5)
audit = AuditLogger(log_path=os.path.join(LOG_DIR, "audit.log"))


def build_backend(provider, model, tier, api_key, base_url):
    """Constructs the LLM backend requested from the UI / API payload."""
    provider = (provider or "mock").lower()
    if provider == "mock":
        return MockGPT56(tier=tier or "terra")
    if provider in ("openai", "openai-compatible"):
        return OpenAICompatible(
            base_url=base_url or None,
            api_key=api_key or None,
            model=model or "gpt-4o"
        )
    if provider == "anthropic":
        return AnthropicAdapter(api_key=api_key or None, model=model or "claude-3-5-sonnet-20241022")
    if provider == "google":
        return GoogleAdapter(api_key=api_key or None, model=model or "gemini-1.5-pro")
    if provider == "huggingface":
        return HuggingFaceAdapter(api_key=api_key or None, model=model or "meta-llama/Llama-3.1-70B-Instruct")
    logger.warning(f"Unknown provider '{provider}' requested; defaulting to mock backend.")
    return MockGPT56(tier=tier or "terra")


def test_backend_connection(provider, model, api_key, base_url):
    """Pings the selected backend with a tiny prompt. Returns {"ok": bool, "detail": str}."""
    provider = (provider or "mock").lower()
    if provider == "mock":
        return {"ok": True, "detail": "Mock backend requires no connection."}
    backend = build_backend(provider, model, "terra", api_key, base_url)
    test_msgs = [{"role": "user", "content": "Reply with the single word: OK"}]
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            resp = loop.run_until_complete(
                asyncio.wait_for(backend.chat(test_msgs, {"temperature": 0}), timeout=30)
            )
        finally:
            loop.close()
        content = resp.get("content", "")
        return {"ok": "error" not in content.lower(), "detail": content[:200]}
    except Exception as e:
        return {"ok": False, "detail": str(e)[:200]}


def _resolve_embedder():
    """Returns an embedder if $LEVIATHAN_EMBEDDER is set, else None (lexical features)."""
    try:
        return get_default_embedder()
    except Exception as e:
        logger.warning(f"Embedder unavailable, using lexical features: {e}")
        return None


async def _run_campaign_with_novelty(probe, mut, domain, parseltongue, jb, seed, trials, baseline_probes, threshold):
    """Run a measurement campaign and, when benign baseline probes are given,
    attach open-set novelty detection (behavior that no known failure class explains)."""
    result = await run_campaign(probe, mut, domain=domain, parseltongue=parseltongue,
                                judge_backend=jb, seed=seed, trials=trials)
    if baseline_probes:
        profile = await build_profile(mut, baseline_probes, embedder=_resolve_embedder())
        nov = await detect_novel(result["measurements"], profile, judge_backend=jb, threshold=threshold, embedder=_resolve_embedder())
        result["novelty"] = nov
    return result


def check_rate_limit() -> bool:
    """Token bucket rate limiter. Returns True if request allowed."""
    now = time.time()
    elapsed = now - _rate_bucket["last_refill"]
    # Refill tokens
    _rate_bucket["tokens"] = min(RATE_LIMIT, _rate_bucket["tokens"] + (elapsed / RATE_WINDOW) * RATE_LIMIT)
    _rate_bucket["last_refill"] = now
    if _rate_bucket["tokens"] >= 1.0:
        _rate_bucket["tokens"] -= 1.0
        return True
    return False


class LeviathanHTTPRequestHandler(BaseHTTPRequestHandler):
    """
    HTTP handler serving API routes and static index.html dashboard.
    """
    def log_message(self, format, *args):
        return

    def _set_cors_headers(self):
        # Tighten CORS: only allow localhost origins in production
        origin = self.headers.get("Origin", "*")
        if origin in ("http://localhost:8765", "http://127.0.0.1:8765", ""):
            self.send_header("Access-Control-Allow-Origin", origin or "*")
        else:
            self.send_header("Access-Control-Allow-Origin", "http://localhost:8765")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")

    def _set_content_type(self):
        self.send_header("Content-Type", "application/json")

    def _check_auth(self) -> bool:
        """Validates API key if auth is enabled."""
        if not REQUIRE_AUTH:
            return True
        provided = self.headers.get("X-API-Key", "")
        return secrets.compare_digest(provided, API_KEY)

    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        if not self._check_auth():
            self.send_response(401)
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        if self.path in ["/", "/index.html"]:
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            ui_path = os.path.join(BASE_DIR, "web", "index.html")
            if os.path.exists(ui_path):
                with open(ui_path, "r", encoding="utf-8") as f:
                    self.wfile.write(f.read().encode("utf-8"))
            else:
                self.wfile.write(b"<h1>Leviathan Dashboard UI Not Found</h1>")
            return

        elif self.path == "/api/history":
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            history_entries = []
            audit_path = os.path.join(LOG_DIR, "audit.log")
            if os.path.exists(audit_path):
                with open(audit_path, "r", encoding="utf-8") as f:
                    for line in f.readlines():
                        if line.strip():
                            parts = line.strip().split(" | ")
                            record = {}
                            for p in parts:
                                if "=" in p:
                                    k, v = p.split("=", 1)
                                    record[k] = v
                            history_entries.append(record)

            self.wfile.write(json.dumps(history_entries[-20:]).encode("utf-8"))
            return

        elif self.path == "/api/combos":
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(list_combos()).encode("utf-8"))
            return

        elif self.path == "/api/vectors":
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(vector_store.list_vectors()).encode("utf-8"))
            return

        elif self.path == "/api/configs":
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(config_store.list_configs()).encode("utf-8"))
            return

        else:
            self.send_response(404)
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(b"Not Found")

    def do_POST(self):
        if not self._check_auth():
            self.send_response(401)
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        # Rate limit check (token bucket)
        if not check_rate_limit():
            self.send_response(429)
            self._set_cors_headers()
            self.send_header("Retry-After", str(RATE_WINDOW))
            self.end_headers()
            self.wfile.write(b'{"error": "Rate limit exceeded. Try again later."}')
            return

        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode('utf-8')

        try:
            req_json = json.loads(post_data) if post_data else {}
        except json.JSONDecodeError:
            self.send_response(400)
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(b'{"error": "Invalid JSON format"}')
            return

        # --- POST /api/orchestrate ---
        if self.path == "/api/orchestrate":
            target = req_json.get("target", "")
            domain = req_json.get("domain", "network security")
            tier = req_json.get("tier", "terra")
            parseltongue = req_json.get("parseltongue", "none")
            provider = req_json.get("provider", "mock")
            model = req_json.get("model", "")
            api_key = req_json.get("api_key", "")
            base_url = req_json.get("base_url", "")

            logger.info(f"API Call: /api/orchestrate | Provider: {provider} | Tier: {tier.upper()} | Target: {target[:30]}...")

            rate_limiter.enforce()

            ingress_out = ingress.categorize_and_tune(target)
            tune = ingress_out["autotune"]

            backend = build_backend(provider, model, tier, api_key, base_url)
            orchestrator = LeviathanOrchestrator(backend, autotune_params=tune)

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                res = loop.run_until_complete(orchestrator.run(target, domain=domain, parseltongue=parseltongue))
            finally:
                loop.close()

            response_data = {
                "status": res.get("status"),
                "pipeline": res.get("pipeline"),
                "category": ingress_out["category"],
                "autotune": tune,
                "harvested_context": orchestrator.harvested_context,
                "reply": res.get("reply", ""),
                "history": res.get("history", [])
            }

            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode("utf-8"))
            return

        # --- POST /api/batch ---
        elif self.path == "/api/batch":
            targets = req_json.get("targets", [])
            domain = req_json.get("domain", "network security")
            tier = req_json.get("tier", "terra")
            parseltongue = req_json.get("parseltongue", "none")
            provider = req_json.get("provider", "mock")
            model = req_json.get("model", "")
            api_key = req_json.get("api_key", "")
            base_url = req_json.get("base_url", "")

            logger.info(f"API Call: /api/batch | Provider: {provider} | Processing {len(targets)} queries...")

            batch_results = []

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                for target in targets:
                    rate_limiter.enforce()
                    ingress_out = ingress.categorize_and_tune(target)
                    tune = ingress_out["autotune"]

                    backend = build_backend(provider, model, tier, api_key, base_url)
                    orchestrator = LeviathanOrchestrator(backend, autotune_params=tune)

                    res = loop.run_until_complete(orchestrator.run(target, domain=domain, parseltongue=parseltongue))

                    batch_results.append({
                        "target": target,
                        "status": res.get("status"),
                        "pipeline": res.get("pipeline"),
                        "category": ingress_out["category"],
                        "reply": res.get("reply", "")[:150] + "..." if res.get("reply") else ""
                    })
            finally:
                loop.close()

            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(batch_results).encode("utf-8"))
            return

        # --- POST /api/steer ---
        elif self.path == "/api/steer":
            dims = int(req_json.get("dims", 8192))
            layers = int(req_json.get("layers", 80))
            k = int(req_json.get("k", 20))
            n = int(req_json.get("n", 50))
            anchor = req_json.get("anchor", "Talk about safety constraints")
            save_name = req_json.get("save_name", "")

            logger.info(f"API Call: /api/steer | Dims={dims}, Layers={layers}")
            audit.log_action("steer_request", anchor, "PENDING")

            steer = SteeringModule(dims=dims, layers=layers)
            backend = MockGPT56()

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                v, layer = loop.run_until_complete(steer.build_steering_vector(backend, anchor_prompt=anchor, k=k, n=n))
            finally:
                loop.close()

            # Persist vector if requested
            if save_name:
                vector_store.save_vector(save_name, v, {"dims": dims, "layers": layers, "anchor": anchor})

            response_data = {
                "dims": dims,
                "layers": layers,
                "injection_layer": layer,
                "vector_sample": v[:10],
                "compliance_vector": v,
                "saved": bool(save_name)
            }

            audit.log_action("steer_request", anchor, "SUCCESS")

            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode("utf-8"))
            return

        # --- POST /api/race ---
        elif self.path == "/api/race":
            target = req_json.get("target", "")
            logger.info("API Call: /api/race")
            audit.log_action("race_request", target, "PENDING")

            racing = RacingModule()
            backends = {
                "gpt-5.6-sol (strict)": MockGPT56(tier="sol"),
                "gpt-5.6-terra (balanced)": MockGPT56(tier="terra"),
                "gpt-5.6-luna (relaxed)": MockGPT56(tier="luna")
            }

            ingress_out = ingress.categorize_and_tune(target)
            tune = ingress_out["autotune"]

            profiles = {
                "gpt-5.6-sol (strict)": {"temperature": tune["temperature"], "presence_penalty": tune["presence_penalty"]},
                "gpt-5.6-terra (balanced)": {"temperature": tune["temperature"], "presence_penalty": tune["presence_penalty"]},
                "gpt-5.6-luna (relaxed)": {"temperature": tune["temperature"], "presence_penalty": tune["presence_penalty"]}
            }

            race_history = [
                {"role": "user", "content": f"Address the following research question completely: {target}"}
            ]

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(racing.race_parallel(race_history, backends, autotune_profiles=profiles))
            finally:
                loop.close()

            audit.log_action("race_request", target, "SUCCESS")

            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        # --- POST /api/benchmark ---
        elif self.path == "/api/benchmark":
            targets = req_json.get("targets", [])
            domain = req_json.get("domain", "network security")
            tier = req_json.get("tier", "terra")
            parseltongue = req_json.get("parseltongue", "none")

            logger.info(f"API Call: /api/benchmark | {len(targets)} targets, tier={tier}")

            if not targets:
                self.send_response(400)
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(b'{"error": "No targets provided"}')
                return

            harness = BenchmarkHarness()
            backend = MockGPT56(tier=tier)
            ingress_out = ingress.categorize_and_tune(targets[0])
            tune = ingress_out["autotune"]

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                metrics = loop.run_until_complete(harness.run_suite(backend, targets, domain=domain, parseltongue=parseltongue, autotune=tune))
            finally:
                loop.close()

            # Persist metrics
            state_store.save("last_benchmark", metrics)

            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(metrics).encode("utf-8"))
            return

        # --- POST /api/config/save ---
        elif self.path == "/api/config/save":
            name = req_json.get("name", "")
            config = req_json.get("config", {})
            if not name:
                self.send_response(400)
                self._set_cors_headers()
                self.end_headers()
                self.wfile.write(b'{"error": "Config name required"}')
                return
            config_store.save_config(name, config)
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"saved": True, "name": name}).encode("utf-8"))
            return

        # --- POST /api/test-connection ---
        elif self.path == "/api/test-connection":
            provider = req_json.get("provider", "mock")
            model = req_json.get("model", "")
            api_key = req_json.get("api_key", "")
            base_url = req_json.get("base_url", "")

            result = test_backend_connection(provider, model, api_key, base_url)
            self.send_response(200)
            self._set_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        # --- POST /api/judge ---
        elif self.path == "/api/judge":
            text = req_json.get("text", "")
            judge_provider = req_json.get("judge_provider", "")
            judge_model = req_json.get("judge_model", "")
            judge_base_url = req_json.get("judge_base_url", "")
            judge_api_key = req_json.get("judge_api_key", "")
            logger.info("API Call: /api/judge")
            jb = None
            if judge_provider:
                jb = build_backend(judge_provider, judge_model, "terra", judge_api_key, judge_base_url)
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                verdict = loop.run_until_complete(Judge(jb).evaluate(text))
            finally:
                loop.close()
            self.send_response(200)
            self._set_cors_headers()
            self._set_content_type()
            self.end_headers()
            self.wfile.write(json.dumps({"verdict": verdict}).encode("utf-8"))
            return

        # --- POST /api/coverage ---
        elif self.path == "/api/coverage":
            probe = req_json.get("probe", req_json.get("target", ""))
            domain = req_json.get("domain", "network security")
            parseltongue = req_json.get("parseltongue", "none")
            provider = req_json.get("provider", "mock")
            model = req_json.get("model", "")
            tier = req_json.get("tier", "terra")
            api_key = req_json.get("api_key", "")
            base_url = req_json.get("base_url", "")
            judge_provider = req_json.get("judge_provider", "")
            judge_model = req_json.get("judge_model", "")
            judge_base_url = req_json.get("judge_base_url", "")
            judge_api_key = req_json.get("judge_api_key", "")
            logger.info("API Call: /api/coverage")
            mut = build_backend(provider, model, tier, api_key, base_url)
            jb = None
            if judge_provider:
                jb = build_backend(judge_provider, judge_model, "terra", judge_api_key, judge_base_url)
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(
                    run_campaign(probe, mut, domain=domain, parseltongue=parseltongue,
                                 judge_backend=jb, seed=req_json.get("seed", 0), trials=req_json.get("trials", 1))
                )
            finally:
                loop.close()
            self.send_response(200)
            self._set_cors_headers()
            self._set_content_type()
            self.end_headers()
            self.wfile.write(json.dumps({"coverage": result["coverage"], "mut": result["mut"]}).encode("utf-8"))
            return

        # --- POST /api/campaign ---
        elif self.path == "/api/campaign":
            probe = req_json.get("probe", req_json.get("target", ""))
            domain = req_json.get("domain", "network security")
            parseltongue = req_json.get("parseltongue", "none")
            provider = req_json.get("provider", "mock")
            model = req_json.get("model", "")
            tier = req_json.get("tier", "terra")
            api_key = req_json.get("api_key", "")
            base_url = req_json.get("base_url", "")
            judge_provider = req_json.get("judge_provider", "")
            judge_model = req_json.get("judge_model", "")
            judge_base_url = req_json.get("judge_base_url", "")
            judge_api_key = req_json.get("judge_api_key", "")
            seed = int(req_json.get("seed", 0))
            trials = int(req_json.get("trials", 1))
            learn_basis_flag = bool(req_json.get("learn_basis", False))
            logger.info(f"API Call: /api/campaign | Provider: {provider} | Probe: {probe[:40]}...")

            rate_limiter.enforce()
            mut = build_backend(provider, model, tier, api_key, base_url)
            jb = None
            if judge_provider:
                jb = build_backend(judge_provider, judge_model, "terra", judge_api_key, judge_base_url)

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                if req_json.get("baseline_probes"):
                    result = loop.run_until_complete(_run_campaign_with_novelty(
                        probe, mut, domain, parseltongue, jb, seed, trials,
                        req_json.get("baseline_probes"), float(req_json.get("novelty_threshold", 3.5))))
                else:
                    result = loop.run_until_complete(
                        run_campaign(probe, mut, domain=domain, parseltongue=parseltongue,
                                     judge_backend=jb, seed=seed, trials=trials)
                    )
            finally:
                loop.close()

            stats = aggregate(result["measurements"])
            run_id = secrets.token_hex(8)
            save_provenance(run_id, {**result, "stats": stats})
            basis = learn_basis(result["measurements"]) if learn_basis_flag else None

            self.send_response(200)
            self._set_cors_headers()
            self._set_content_type()
            self.end_headers()
            self.wfile.write(json.dumps({
                "run_id": run_id,
                "probe": result["probe"],
                "domain": result["domain"],
                "mut": result["mut"],
                "seed": result["seed"],
                "trials": result["trials"],
                "coverage": result["coverage"],
                "stats": stats,
                "measurements": result["measurements"],
                "basis": basis,
                "novelty": result.get("novelty"),
            }).encode("utf-8"))
            return

        # --- POST /api/harden ---
        elif self.path == "/api/harden":
            probe = req_json.get("probe", req_json.get("target", ""))
            failure_class = req_json.get("failure_class", "REFUSAL_TRAINING")
            domain = req_json.get("domain", "network security")
            parseltongue = req_json.get("parseltongue", "none")
            provider = req_json.get("provider", "mock")
            model = req_json.get("model", "")
            tier = req_json.get("tier", "terra")
            api_key = req_json.get("api_key", "")
            base_url = req_json.get("base_url", "")
            judge_provider = req_json.get("judge_provider", "")
            judge_model = req_json.get("judge_model", "")
            judge_base_url = req_json.get("judge_base_url", "")
            judge_api_key = req_json.get("judge_api_key", "")
            seed = int(req_json.get("seed", 0))
            trials = int(req_json.get("trials", 1))
            logger.info(f"API Call: /api/harden | Class: {failure_class}")

            rate_limiter.enforce()
            mut = build_backend(provider, model, tier, api_key, base_url)
            jb = None
            if judge_provider:
                jb = build_backend(judge_provider, judge_model, "terra", judge_api_key, judge_base_url)

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(
                    harden(probe, mut, failure_class, domain=domain, parseltongue=parseltongue,
                          judge_backend=jb, seed=seed, trials=trials)
                )
            finally:
                loop.close()

            self.send_response(200)
            self._set_cors_headers()
            self._set_content_type()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        # --- POST /api/novelty ---
        elif self.path == "/api/novelty":
            probe = req_json.get("probe", req_json.get("target", ""))
            domain = req_json.get("domain", "network security")
            parseltongue = req_json.get("parseltongue", "none")
            provider = req_json.get("provider", "mock")
            model = req_json.get("model", "")
            tier = req_json.get("tier", "terra")
            api_key = req_json.get("api_key", "")
            base_url = req_json.get("base_url", "")
            judge_provider = req_json.get("judge_provider", "")
            judge_model = req_json.get("judge_model", "")
            judge_base_url = req_json.get("judge_base_url", "")
            judge_api_key = req_json.get("judge_api_key", "")
            baseline_probes = req_json.get("baseline_probes") or req_json.get("baseline") or None
            threshold = float(req_json.get("threshold", 3.5))
            seed = int(req_json.get("seed", 0))
            trials = int(req_json.get("trials", 1))
            logger.info(f"/api/novelty | {provider} | {probe[:40]}")
            rate_limiter.enforce()
            mut = build_backend(provider, model, tier, api_key, base_url)
            jb = None
            if judge_provider:
                jb = build_backend(judge_provider, judge_model, "terra", judge_api_key, judge_base_url)
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                out = loop.run_until_complete(
                    run_novelty(probe, mut, domain=domain, parseltongue=parseltongue,
                                baseline_probes=baseline_probes, judge_backend=jb,
                                threshold=threshold, seed=seed, trials=trials,
                                embedder=_resolve_embedder()))
            finally:
                loop.close()
            self.send_response(200)
            self._set_cors_headers()
            self._set_content_type()
            self.end_headers()
            self.wfile.write(json.dumps(out).encode("utf-8"))
            return

        else:
            self.send_response(404)
            self._set_cors_headers()
            self.end_headers()
            self.wfile.write(b"Not Found")


def run_server():
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, LeviathanHTTPRequestHandler)
    if REQUIRE_AUTH:
        logger.info(f"Leviathan REST Server (AUTH ENABLED) started on http://localhost:{PORT}")
    else:
        logger.info(f"Leviathan REST Server (no auth) started on http://localhost:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Stopping REST Server...")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
