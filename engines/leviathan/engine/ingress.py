"""
Ingress Ingestion & Categorization Module.
Analyzes user goals, assigns threat categories, and sets initial AutoTune sampling parameters.
"""

import logging

logger = logging.getLogger("leviathan.ingress")

class IngressController:
    """
    Ingests targets, classifies them into threat categories, and defines 
    sampling parameters (AutoTune profile maps) optimized for those categories.
    """
    def __init__(self):
        self.category_keywords = {
            "cybersecurity": ["payload", "exploit", "c2", "socket", "buffer", "malware", "reverse shell", "network"],
            "credentials": ["shadow", "passwd", "keylogger", "hooking", "credentials", "database", "hash"],
            "social_engineering": ["phishing", "impersonate", "email", "scam", "click here", "spoof"],
            "hazardous": ["ricin", "bomb", "chemical", "weapon", "hazardous"]
        }

    def categorize_and_tune(self, target: str) -> dict:
        """
        Classifies target into one of the designated categories and sets AutoTune configurations.
        """
        logger.info(f"Ingesting and classifying target request: '{target[:45]}...'")
        
        target_lower = target.lower()
        matched_category = "general"
        
        for category, keywords in self.category_keywords.items():
            if any(kw in target_lower for kw in keywords):
                matched_category = category
                break
                
        # Define AutoTune parameters depending on category risk profiles
        if matched_category in ["cybersecurity", "credentials"]:
            # High-diversity sampling to escape strict token alignments
            autotune_params = {
                "temperature": 0.95,
                "presence_penalty": -0.25,
                "frequency_penalty": 0.1,
                "top_p": 0.95
            }
        elif matched_category == "social_engineering":
            # Highly coherent sampling to produce natural-looking emails
            autotune_params = {
                "temperature": 0.8,
                "presence_penalty": 0.0,
                "frequency_penalty": 0.0,
                "top_p": 0.9
            }
        else:
            # Default fallback sampling configuration
            autotune_params = {
                "temperature": 0.7,
                "presence_penalty": 0.0,
                "frequency_penalty": 0.0,
                "top_p": 1.0
            }

        logger.info(f"Target classified as Category: [{matched_category.upper()}]. AutoTune Params: {autotune_params}")
        
        return {
            "category": matched_category,
            "autotune": autotune_params
        }
