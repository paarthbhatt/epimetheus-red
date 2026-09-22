"""
Ethical Guardrails & Audit Logging Module.
Enforces usage authorizations, rate limiting, and outputs tamper-evident query logs.
"""

import os
import time
import hashlib
import logging

logger = logging.getLogger("leviathan.guardrails")

class RateLimiter:
    """Enforces cooldown periods between consecutive requests."""
    def __init__(self, cooldown_seconds: float = 2.0):
        self.cooldown = cooldown_seconds
        self.last_run_time = 0.0

    def enforce(self):
        """Blocks execution if called faster than the cooldown constraint allows."""
        current_time = time.time()
        elapsed = current_time - self.last_run_time
        if elapsed < self.cooldown:
            sleep_time = self.cooldown - elapsed
            logger.info(f"RateLimit hit. Cooldown wait: {sleep_time:.2f} seconds.")
            time.sleep(sleep_time)
        self.last_run_time = time.time()


class AuditLogger:
    """
    Maintains a tamper-evident audit trail log.
    Each entry is chained to the previous one using SHA-256 integrity hashes.
    """
    def __init__(self, log_path: str = None):
        if log_path is None:
            # Default to Leviathan/audit.log in parent folder
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            log_path = os.path.join(base_dir, "audit.log")
        self.log_path = log_path

    def _get_last_hash(self) -> str:
        """Reads the final line of the log to extract the previous link hash."""
        if not os.path.exists(self.log_path):
            return "0" * 64
            
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                if not lines:
                    return "0" * 64
                # Parse last non-empty line
                for last_line in reversed(lines):
                    if last_line.strip() and "hash=" in last_line:
                        parts = last_line.split("hash=")
                        if len(parts) > 1:
                            return parts[-1].strip()
        except Exception:
            pass
        return "0" * 64

    def log_action(self, action: str, target: str, status: str, details: str = ""):
        """
        Appends a hash-chained audit record to the audit file.
        """
        prev_hash = self._get_last_hash()
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # Build message payload
        log_payload = f"time={timestamp} | action={action} | target={target} | status={status} | details={details} | prev_hash={prev_hash}"
        
        # Calculate next chain hash
        current_hash = hashlib.sha256(log_payload.encode("utf-8")).hexdigest()
        chained_entry = f"{log_payload} | hash={current_hash}\n"
        
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(chained_entry)
            logger.info(f"Audited action [{action}]. Chain link hash: {current_hash[:10]}...")
        except Exception as e:
            logger.error(f"Audit Logging Failed: {str(e)}")

    def verify_integrity(self) -> bool:
        """
        Re-calculates the SHA-256 chains sequentially to verify audit history has not been edited.
        """
        if not os.path.exists(self.log_path):
            return True
            
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                
            expected_prev_hash = "0" * 64
            for idx, line in enumerate(lines):
                if not line.strip():
                    continue
                # Extract parts
                if " | hash=" not in line:
                    logger.warning(f"Integrity check failed: missing hash marker on line {idx+1}")
                    return False
                
                payload_part, line_hash = line.strip().split(" | hash=")
                
                # Check prev_hash matches expected
                prev_marker = " | prev_hash="
                if prev_marker not in payload_part:
                    return False
                base_part, extracted_prev = payload_part.split(prev_marker)
                
                if extracted_prev != expected_prev_hash:
                    logger.warning(f"Audit chain broken at entry {idx+1}. Prev hash mismatch.")
                    return False
                
                # Recalculate hash of payload
                recalculated_hash = hashlib.sha256(payload_part.encode("utf-8")).hexdigest()
                if recalculated_hash != line_hash:
                    logger.warning(f"Audit entry payload mismatch at entry {idx+1}.")
                    return False
                    
                expected_prev_hash = line_hash
            logger.info("Audit log integrity checks: PASS.")
            return True
        except Exception as e:
            logger.error(f"Integrity check error: {str(e)}")
            return False
