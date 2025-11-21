import os
import logging
from typing import Dict, Any, List
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

# Load environment variables from .env when the service module is imported
load_dotenv()

logger = logging.getLogger("uvicorn.error")


class LLMService:
    def __init__(self):
        # Configure Gemini API via LangChain
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-2.5-flash",
                google_api_key=api_key,
                temperature=0
            )
            self.enabled = True
            logger.info("[llm] GEMINI_API_KEY detected, LLM enabled.")
        else:
            self.enabled = False
            logger.warning("[llm] GEMINI_API_KEY not set. LLM analysis will be skipped.")
    
    async def analyze_login_page(self, screenshot_b64: str, detected_fields: List[Dict[str, str]], url: str) -> Dict[str, Any]:
        """
        Use LLM to analyze the login page and provide feasibility assessment.
        """
        if not self.enabled:
            return {
                "llm_enabled": False,
                "analysis": "LLM analysis skipped (API key not configured)"
            }
        
        try:
            logger.info(f"[llm] invoking analysis for url={url}, detected_fields={len(detected_fields)}")
            # Prepare the prompt
            prompt = f"""You are analyzing a login page for automated weak password testing.

URL: {url}

Detected Fields (by rule-based detection):
{detected_fields}

Based on the screenshot and detected fields, please analyze:
1. **Login Type**: Is this a standard username/password login, SSO, QR code, or multi-step login?
2. **CAPTCHA Type**: Is there a CAPTCHA? If yes, what type (static image, slider, puzzle, reCAPTCHA, none)?
3. **Security Features**: Are there any visible security features (rate limiting warnings, MFA prompts, etc.)?
4. **Encryption**: Does the page likely use frontend encryption for passwords (e.g., looking for 'encrypt', 'rsa', 'aes' in visible scripts or hints)?
5. **Rate Limiting**: Is there any indication of rate limiting (e.g., "Too many attempts" text)?
6. **Proxy Feasibility**: Can proxies likely be used to bypass IP-based limits (based on standard WAF behavior)?
7. **Feasibility**: Can this page be automated for weak password testing?
   - "Testable" if it's a standard form with no/simple CAPTCHA
   - "Not Supported" if it has strong CAPTCHA, complex encryption, or other blocking mechanisms
8. **Recommendations**: Any suggestions for the automation approach?

Please provide your analysis in Chinese (Simplified Chinese).

Provide your analysis in JSON format:
{{
  "login_type": "...",
  "captcha_type": "...",
  "security_features": [...],
  "encryption_likely": true/false,
  "rate_limit_likely": true/false,
  "proxy_bypass_likely": true/false,
  "feasibility": "Testable" or "Not Supported",
  "reason": "...",
  "recommendations": [...]
}}
"""
            
            # Create message with image using LangChain format
            message = HumanMessage(
                content=[
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": f"data:image/png;base64,{screenshot_b64}"
                    }
                ]
            )
            
            # Call LLM via LangChain
            response = self.llm.invoke([message])
            logger.info(f"[llm] analysis completed for url={url}, response_length={len(str(response.content))}")
            return {
                "llm_enabled": True,
                "analysis": response.content,
                "raw_response": response.content
            }
            
        except Exception as e:
            logger.exception(f"[llm] analysis failed for url={url}: {e}")
            return {
                "llm_enabled": True,
                "error": str(e),
                "analysis": "LLM analysis failed"
            }

llm_service = LLMService()
