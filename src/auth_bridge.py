import time
from typing import Dict, Optional
from playwright.sync_api import sync_playwright, BrowserContext, Page

class AuthBridge:
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.context = None

    def maintain_session(self, portal_url: str, success_url_substring: str = "dashboard", timeout: int = 300) -> Dict:
        """
        Lancia un browser Playwright visibile per il login manuale (SPID/CIE).
        Attende che l'URL contenga 'success_url_substring'.
        Ritorna cookie e user-agent.
        """
        session_data = {}
        
        with sync_playwright() as p:
            # Launch browser in headful mode for user interaction
            browser = p.chromium.launch(headless=self.headless, args=["--no-sandbox", "--disable-setuid-sandbox"])
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = context.new_page()
            
            print(f"[*] Navigating to {portal_url}. Please log in via SPID/CIE.")
            page.goto(portal_url)

            # Wait for user to complete login
            try:
                # Polling for URL change or specific element
                # Using a loop to check URL periodically
                start_time = time.time()
                while time.time() - start_time < timeout:
                    current_url = page.url
                    if success_url_substring in current_url:
                        print("[+] Login detected successfully!")
                        break
                    page.wait_for_timeout(1000) # Wait 1 second before checking again
                else:
                    print("[-] Timeout waiting for login.")
                    return {}

                # Capture session data
                cookies = context.cookies()
                ua = page.evaluate("navigator.userAgent")
                
                session_data = {
                    "cookies": cookies,
                    "user_agent": ua,
                    "final_url": page.url
                }
                
                # Optional: Keep session open or return serialized data
                # For this implementation, we return the data needed to reconstruct the session
                
            except Exception as e:
                print(f"[-] Error during authentication: {e}")
            finally:
                browser.close()
                
        return session_data

if __name__ == "__main__":
    # Test stub
    auth = AuthBridge(headless=False)
    # Example usage (commented out to avoid running in CI/CD without display)
    # session = auth.maintain_session("https://www.example.com", "example")
    # print(session)
