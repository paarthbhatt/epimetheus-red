"""Epimetheus Red — LLM verification layer (PLAN-PRECISION.md Phase 1b).

Public surface:
    llm_verifier: Verdict, VerifierBackend protocol, OmnirushBackend,
                  HcnsecBackend, prompt building + JSON extraction
    verifier:     verify_findings (annotation + Evidence persistence)
"""
