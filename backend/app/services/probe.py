import asyncio
import base64
import logging
from typing import Dict, Any, List, Optional
from urllib.parse import parse_qsl
from playwright.async_api import async_playwright, Page
from app.models import ProbeResultBase
from app.services.llm import llm_service

logger = logging.getLogger("uvicorn.error")

class ProbeService:
    async def probe_url(self, url: str) -> Dict[str, Any]:
        console_logs: List[Dict[str, Any]] = []
        network_logs: List[Dict[str, Any]] = []

        async with async_playwright() as p:
            logger.info(f"[probe] starting probe for url={url}")
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()

            # Collect console output early
            def handle_console(msg):
                try:
                    msg_type_attr = getattr(msg, "type", None)
                    msg_type = msg_type_attr() if callable(msg_type_attr) else msg_type_attr
                    text_attr = getattr(msg, "text", None)
                    msg_text = text_attr() if callable(text_attr) else text_attr
                    console_logs.append({"type": msg_type, "text": msg_text})
                except Exception as e:  # pragma: no cover - best effort logging
                    console_logs.append({"type": "error", "text": f"console log capture failed: {e}"})

            page.on("console", handle_console)

            # Collect interesting network activity (XHR/Fetch/Document)
            async def handle_response(response):
                try:
                    req = response.request
                    if req.resource_type in ("xhr", "fetch", "document"):
                        entry: Dict[str, Any] = {
                            "url": response.url,
                            "status": response.status,
                            "resource_type": req.resource_type,
                        }
                        try:
                            entry["headers"] = await response.all_headers()
                        except Exception:
                            pass
                        try:
                            text = await response.text()
                            entry["body_snippet"] = text[:500]
                        except Exception:
                            pass
                        network_logs.append(entry)
                except Exception as e:  # pragma: no cover - best effort logging
                    network_logs.append({"url": getattr(response, "url", "unknown"), "error": str(e)})

            page.on("response", lambda response: asyncio.create_task(handle_response(response)))
            
            try:
                # 1. Deep Collection
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                # Screenshot (Initial)
                screenshot_bytes = await page.screenshot(full_page=True)
                screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")

                # HTML snapshot
                html_snapshot = await page.content()
                
                # 2. Rule-based Detection
                detected_fields = await self._detect_fields_rule_based(page)
                logger.info(f"[probe] rule-based detected_fields={len(detected_fields)}")
                
                # 3. Active Probing (Dummy Injection)
                active_probe_result: Dict[str, Any] = {}
                login_template: Optional[Dict[str, Any]] = None
                if detected_fields:
                    active_probe_result, login_template = await self._active_probe(page, detected_fields)

                # Rate limit heuristic from captured network logs
                if isinstance(active_probe_result, dict):
                    if any(log.get("status") == 429 for log in network_logs):
                        active_probe_result["rate_limit_detected"] = True
                        active_probe_result.setdefault("logs", []).append("HTTP 429 detected in network responses")
                
                # 4. LLM Analysis (if enabled)
                llm_analysis = await llm_service.analyze_login_page(
                    screenshot_b64, detected_fields, url
                )
                
                # 5. Feasibility Assessment
                # Combine rule-based and LLM analysis
                feasibility = "Testable" if detected_fields else "Not Supported"
                
                return {
                    "feasibility_level": feasibility,
                    "detected_fields": detected_fields,
                    "screenshot": f"data:image/png;base64,{screenshot_b64}",
                    "active_probe": active_probe_result,
                    "login_template": login_template,
                    "llm_analysis": llm_analysis,
                    "html": html_snapshot,
                    "console_logs": console_logs,
                    "network_logs": network_logs[:50],  # keep payload small
                    "url": url
                }
                
            except Exception as e:
                logger.exception(f"[probe] Probe failed for url={url}: {e}")
                return {
                    "feasibility_level": "Not Supported",
                    "detected_fields": [],
                    "active_probe": {},
                    "login_template": None,
                    "llm_analysis": None,
                    "error": str(e),
                    "url": url
                }
            finally:
                await browser.close()

    async def _detect_fields_rule_based(self, page: Page) -> List[Dict[str, str]]:
        fields = []
        
        # Find inputs
        inputs = await page.query_selector_all("input")
        for i, inp in enumerate(inputs):
            type_attr = await inp.get_attribute("type")
            name_attr = await inp.get_attribute("name")
            id_attr = await inp.get_attribute("id")
            
            # Simple heuristic: treat text/email as username, password as password
            if type_attr in ["text", "email", "password"]:
                role = "unknown"
                if type_attr == "password":
                    role = "password"
                elif type_attr in ["text", "email"]:
                    # Simple guess: if name/id contains 'user', 'login', 'email', it's username
                    lower_name = (name_attr or "").lower()
                    lower_id = (id_attr or "").lower()
                    if any(k in lower_name or k in lower_id for k in ["user", "login", "email", "account"]):
                        role = "username"
                    else:
                        role = "username" # Fallback to username
                
                selector = None
                if name_attr:
                    selector = f"input[name='{name_attr}']"
                elif id_attr:
                    selector = f"input[id='{id_attr}']"
                else:
                    selector = f"input:nth-of-type({i+1})"

                fields.append({
                    "type": type_attr or "text",
                    "name": name_attr or id_attr or f"input_{i}",
                    "selector": selector,
                    "role": role
                })
                
        # Find button (fallback if type missing)
        buttons = await page.query_selector_all("button[type='submit'], input[type='submit'], button, input[type='button']")
        if buttons:
             btn = buttons[0]
             name_attr = await btn.get_attribute("name")
             id_attr = await btn.get_attribute("id")
             fields.append({
                "type": "submit",
                "name": name_attr or id_attr or "submit",
                "selector": f"button[name='{name_attr}']" if name_attr else f"#{id_attr}" if id_attr else "button",
                "role": "submit"
            })

        # Find Captcha (Heuristic)
        # Look for images or iframes with 'captcha' in src, id, class, or alt
        captcha_candidates = await page.query_selector_all("img, iframe, div")
        for cand in captcha_candidates:
            src = await cand.get_attribute("src") or ""
            id_attr = await cand.get_attribute("id") or ""
            class_attr = await cand.get_attribute("class") or ""
            alt_attr = await cand.get_attribute("alt") or ""
            
            if "captcha" in (src + id_attr + class_attr + alt_attr).lower():
                # Try to find a related input field
                fields.append({
                    "type": "captcha",
                    "name": id_attr or "captcha_container",
                    "selector": f"#{id_attr}" if id_attr else f".{class_attr.split()[0]}" if class_attr else "unknown_captcha",
                    "role": "captcha"
                })
                break # Assume one captcha for now
            
        return fields

    async def _active_probe(self, page: Page, fields: List[Dict[str, str]]) -> (Dict[str, Any], Optional[Dict[str, Any]]):
        """
        Perform dummy injection to see how the server responds.
        Includes:
        - Encryption check (intercept request)
        - Rate limit check (heuristic)
        - Captcha Flaw check (try submitting without captcha)
        - Response Analysis (URL change, DOM diff)
        """
        result = {
            "attempted": True,
            "success": False,
            "encryption_detected": False,
            "rate_limit_detected": False,
            "captcha_detected": False,
            "captcha_bypass_success": False,
            "logs": []
        }
        
        login_template: Optional[Dict[str, Any]] = None

        try:
            # Identify Username, Password, Submit, Captcha
            username_field = next((f for f in fields if f.get("role") == "username"), None)
            password_field = next((f for f in fields if f.get("role") == "password"), None)
            submit_btn = next((f for f in fields if f.get("role") == "submit"), None)
            captcha_field = next((f for f in fields if f.get("role") == "captcha"), None)

            # Fallbacks: pick first non-password input as username, first password/unknown as password
            if not username_field:
                username_field = next((f for f in fields if f.get("role") not in ["password", "captcha", "submit"]), None)
            if not password_field:
                password_field = next((f for f in fields if f.get("role") == "password"), None) or next((f for f in fields if f.get("role") == "unknown"), None)
            submit_strategy = "click"
            if not submit_btn:
                # Fallback: no explicit submit button, try pressing Enter on password field
                if password_field:
                    submit_btn = {"selector": password_field["selector"], "role": "submit"}
                    submit_strategy = "enter_key"
                    result["logs"].append("Submit button not found; will press Enter on password field.")
                else:
                    result["logs"].append("Missing submit button; cannot trigger login.")
                    return result, login_template
            if not username_field or not password_field:
                result["logs"].append("Missing username or password field; cannot trigger login.")
                return result, login_template
            
            if captcha_field:
                result["captcha_detected"] = True
                result["logs"].append("Captcha detected. Attempting submission without filling it (Captcha Flaw Test).")
            
            # Setup Request Interception for Encryption Check & template capture
            submitted_data = {}
            captured_requests: List[Dict[str, Any]] = []
            
            async def handle_request(route):
                request = route.request
                try:
                    if request.method.upper() in ("POST", "PUT", "PATCH"):
                        payload = request.post_data or ""
                        captured_requests.append({
                            "url": request.url,
                            "method": request.method,
                            "headers": request.headers,
                            "body": payload
                        })
                        if payload:
                            submitted_data["payload"] = payload
                finally:
                    await route.continue_()

            # Intercept all requests
            await page.route("**/*", handle_request)

            # Fill Dummy Data
            test_user = "admin"
            test_pass = "123456"
            await page.fill(username_field["selector"], test_user)
            await page.fill(password_field["selector"], test_pass)
            
            # Capture state BEFORE submission
            url_before = page.url
            
            # Submit multiple times to probe rate limiting
            for attempt in range(3):
                try:
                    async with page.expect_navigation(timeout=5000):
                        if submit_strategy == "click":
                            await page.click(submit_btn["selector"])
                        else:
                            await page.focus(password_field["selector"])
                            await page.keyboard.press("Enter")
                    result["logs"].append(f"Submission attempt {attempt+1} via {submit_strategy}")
                except Exception as sub_e:
                    result["logs"].append(f"Submission attempt {attempt+1} failed: {sub_e}")
                await page.wait_for_timeout(500)  # small pause between attempts
            logger.info(f"[probe] active probe submitted 3 attempts to {page.url} using {submit_strategy}")
            
            result["logs"].append("Submission triggered")
            
            # Capture state AFTER submission
            url_after = page.url
            content_after = await page.content()
            
            # Response Analysis
            if url_before != url_after:
                result["logs"].append(f"URL changed: {url_before} -> {url_after}")
            else:
                result["logs"].append("URL did not change")

            # Check Encryption / hashing
            payload = submitted_data.get("payload", "")
            if payload:
                if test_pass not in payload:
                    result["encryption_detected"] = True
                    result["logs"].append("Password not found in payload (likely encrypted)")
                else:
                    result["logs"].append("Password found in payload (plaintext)")
                if "md5" in payload.lower() or "sha" in payload.lower() or "base64" in payload.lower():
                    result["logs"].append("Payload hints hashing/encoding keywords")
            else:
                result["logs"].append("No POST payload captured")

            # Rate Limit Heuristic
            if "429" in content_after or "Too Many Requests" in content_after or "Rate limit" in content_after:
                result["rate_limit_detected"] = True
                result["logs"].append("Potential rate limiting detected in response content")
            
            # Captcha Flaw Check
            if captcha_field:
                # If we submitted without captcha and got a success indicator (e.g. "Invalid password" instead of "Invalid captcha")
                # This is hard to generalize. For now, check if we are BLOCKED by captcha message.
                if "captcha" in content_after.lower() and ("invalid" in content_after.lower() or "required" in content_after.lower()):
                     result["logs"].append("Captcha enforced (Submission blocked by captcha message)")
                else:
                     # If no captcha error, maybe we bypassed it? Or maybe it's just a silent fail.
                     result["logs"].append("No explicit captcha error found. Potential bypass or silent failure.")
                     # In a real tool, we'd check if we got a 'wrong password' error which implies captcha was skipped.

            # Build login template from first captured request
            if captured_requests:
                first_req = captured_requests[0]
                # Parse body for structured fields (form-urlencoded)
                parsed_body = dict(parse_qsl(first_req.get("body") or "", keep_blank_values=True))

                def guess_role(key: str, value: str) -> str:
                    lower_key = key.lower()
                    if any(k in lower_key for k in ["user", "login", "account", "email"]):
                        return "username"
                    if "pass" in lower_key or "pwd" in lower_key:
                        return "password"
                    if "captcha" in lower_key or "verify" in lower_key:
                        return "captcha"
                    if "token" in lower_key or "csrf" in lower_key:
                        return "token"
                    return "unknown"

                fields_info = []
                for k, v in parsed_body.items():
                    fields_info.append({
                        "key": k,
                        "value": v,
                        "role": guess_role(k, v),
                        "required": True
                    })

                field_mapping = {
                    "username_field": username_field["selector"],
                    "password_field": password_field["selector"],
                    "captcha_field": captcha_field["selector"] if captcha_field else None,
                }
                login_template = {
                    "url": first_req.get("url"),
                    "method": first_req.get("method"),
                    "headers": first_req.get("headers"),
                    "body": first_req.get("body"),
                    "body_parsed": parsed_body,
                    "fields": fields_info,
                    "field_mapping": field_mapping,
                }
                result["logs"].append("Login request template captured")

            result["success"] = True
            
        except Exception as e:
            result["logs"].append(f"Active probe error: {str(e)}")
            
        return result, login_template

probe_service = ProbeService()
