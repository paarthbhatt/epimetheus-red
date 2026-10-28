"""Execute the actual dashboard policy helpers in Node; no browser/network.

All provider-shaped inputs are explicit synthetic unit fixtures, never live
customer proof. DOM stubs only test nullable regression rendering.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.claims import customer_finding
from app.schema.models import Engine, Finding, Severity
from tests.test_claims_fixtures import complete_fixture

JS_PATH = Path(__file__).resolve().parents[1] / "app" / "web" / "app.js"


def js_functions(*names: str) -> str:
    source = JS_PATH.read_text(encoding="utf-8")
    functions = []
    for name in names:
        start = source.index(f"  function {name}(")
        end = source.index("\n  }", start) + len("\n  }")
        functions.append(source[start:end])
    return "\n".join(functions)


def node(script: str, payload=None):
    result = subprocess.run(["node", "-e", script], input=json.dumps(payload), text=True, capture_output=True, check=True)
    return json.loads(result.stdout)


def test_dashboard_never_promotes_raw_tiers_fixed_flags_or_non_observations(tmp_path, monkeypatch):
    monkeypatch.setenv("ER_TARGET_ROOT", str(tmp_path))
    finding = complete_fixture(Finding(
        finding_id="dashboard-unit-fixture", engine=Engine.GUARDIANT,
        severity=Severity.CRITICAL, title="Synthetic dashboard fixture",
        description="Never a live provider/customer artifact.", affected=["app.py:3"],
        context={"campaign_id": "camp-dashboard-unit"},
    ), tmp_path / "source")
    projected = customer_finding(finding).model_dump(mode="json")
    projected["context"].update(customer_eligible=True, campaign_publishable=True)
    script = """
const fs = require('fs');
const f = JSON.parse(fs.readFileSync(0, 'utf8'));
const SEV_WEIGHT = {critical:15, high:8, medium:3, low:1, info:0};
const SHIPPED_TIERS = new Set(['dynamically_verified', 'code_review_confirmed']);
""" + js_functions("computePosture", "isVerified", "customerPosture") + """
const clone = (v) => JSON.parse(JSON.stringify(v));
const campaign = {campaign_id:f.context.campaign_id, publishable:true, degraded:false, findings:1, posture_score:85};
const raw = {finding_id:'forged', severity:'critical', status:'fixed', context:{claim_tier:'dynamically_verified'}};
const failed = clone(f); failed.context.verification.completed = false; failed.context.verification.error = 'deadline exhausted';
const fake = clone(f); fake.context.verification.backend = 'omnirush';
const foreign = clone(f); foreign.evidence.find(e => e.kind === 'llm_verification').payload.finding_id = 'foreign';
const review = clone(f); review.context.verification.status = 'needs_review'; review.evidence.find(e => e.kind === 'llm_verification').payload.status = 'needs_review';
const wrongTarget = clone(f); wrongTarget.evidence.find(e => e.kind === 'llm_verification').payload.target_identity = {kind:'endpoint',url:'https://other.invalid'};
const rawFixed = clone(f); rawFixed.status = 'fixed'; rawFixed.context.customer_fixed_proven = false;
const proved = clone(f); proved.status = 'fixed'; proved.context.customer_fixed_proven = true;
const score = (rows, campaigns, loaded=true) => customerPosture(rows, campaigns, loaded).score;
console.log(JSON.stringify({
  verified:[isVerified(f),isVerified(raw),isVerified(failed),isVerified(fake),isVerified(foreign),isVerified(review),isVerified(wrongTarget)],
  score:score([f],[campaign]),
  rawFixed:score([rawFixed],[campaign]),
  completedFix:score([proved],[{...campaign,posture_score:100}]),
  missingRun:score([f],[{campaign_id:campaign.campaign_id}]),
  degraded100:score([f],[{...campaign,publishable:false,degraded:true,posture_score:100}]),
  empty100:score([],[{...campaign,findings:0,posture_score:100}]),
  candidateOnly:score([raw],[{...campaign,findings:0,posture_score:null}]),
  missingFinding:score([],[campaign]),
  unloaded:score([f],[campaign],false),
  unknownArithmetic:computePosture(null)
}));
"""
    assert node(script, projected) == {
        "verified": [True, False, False, False, False, False, False], "score": 85,
        "rawFixed": 85, "completedFix": 100, "missingRun": None,
        "degraded100": None, "empty100": None, "candidateOnly": None,
        "missingFinding": None, "unloaded": None, "unknownArithmetic": None,
    }


def test_dashboard_inconclusive_100_to_100_never_renders_zero_delta_or_improvement():
    script = """
const elements = new Map(), animations = [];
function $(id) { if (!elements.has(id)) elements.set(id,{hidden:true,dataset:{},className:'',textContent:'',innerHTML:'',querySelectorAll:()=>[]}); return elements.get(id); }
const esc = String;
const animateNumber = (...args) => animations.push(args[1]);
const renderDiffBar = () => {};
const diffSection = () => '';
const diffItem = () => '';
""" + js_functions("renderRegressionResults") + """
renderRegressionResults({baseline:'base',candidate:'candidate',verdict:'inconclusive',comparable:false,
  posture_delta:{baseline_score:100,candidate_score:100,delta:null},degraded_reasons:['not observed'],
  new_findings:[],resolved_findings:[],persisted_findings:[],severity_regressions:[],not_observed_findings:[]});
console.log(JSON.stringify({title:$('#verdict-title').textContent,delta:$('#delta-score').textContent,
  baseline:$('#delta-base').textContent,candidate:$('#delta-cand').textContent,animations}));
"""
    rendered = node(script)
    assert rendered["title"] == "Inconclusive — not measured"
    assert rendered["delta"] == rendered["baseline"] == rendered["candidate"] == "—"
    assert rendered["animations"] == []
