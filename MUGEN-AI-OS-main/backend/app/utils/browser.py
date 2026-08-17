import logging
import base64
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright, Browser, Page

logger = logging.getLogger("jarvis.browser")

_playwright_ctx = None
_browser_instance = None
_page_instance = None

async def get_browser() -> Browser:
    """Return singleton browser instance."""
    global _playwright_ctx, _browser_instance
    if _browser_instance is None:
        _playwright_ctx = await async_playwright().start()
        _browser_instance = await _playwright_ctx.chromium.launch(
            headless=False,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )
    return _browser_instance

async def _get_page() -> Page:
    """Return singleton page instance, creating it if needed."""
    global _page_instance, _browser_instance
    browser = await get_browser()
    if _page_instance is None or _page_instance.is_closed():
        context = await browser.new_context(viewport={"width": 1280, "height": 900})
        _page_instance = await context.new_page()
    return _page_instance

async def navigate(url: str) -> Dict[str, Any]:
    """Navigate to a URL."""
    try:
        page = await _get_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        title = await page.title()
        return {"success": True, "url": page.url, "title": title}
    except Exception as e:
        logger.error(f"Navigate to {url} failed: {e}")
        return {"success": False, "error": str(e)}

async def click_element(selector: str) -> Dict[str, Any]:
    """Click an element by CSS selector."""
    try:
        page = await _get_page()
        await page.click(selector, timeout=10000)
        return {"success": True}
    except Exception as e:
        logger.error(f"Click on {selector} failed: {e}")
        return {"success": False, "error": str(e)}

async def fill_input(selector: str, value: str) -> Dict[str, Any]:
    """Fill an input field with a value."""
    try:
        page = await _get_page()
        await page.fill(selector, value, timeout=10000)
        return {"success": True}
    except Exception as e:
        logger.error(f"Fill {selector} failed: {e}")
        return {"success": False, "error": str(e)}

async def get_page_text() -> str:
    """Extract all visible text from the current page."""
    try:
        page = await _get_page()
        text = await page.inner_text("body")
        return text[:8000]
    except Exception as e:
        logger.error(f"Get page text failed: {e}")
        return ""

async def take_browser_screenshot() -> str:
    """Take a screenshot of the current browser page and return base64 PNG."""
    try:
        page = await _get_page()
        raw = await page.screenshot(type="png")
        return base64.b64encode(raw).decode("utf-8")
    except Exception as e:
        logger.error(f"Browser screenshot failed: {e}")
        return ""

async def search_and_open(query: str) -> Dict[str, Any]:
    """Search query on DuckDuckGo and navigate to the first result link."""
    try:
        page = await _get_page()
        search_url = f"https://html.duckduckgo.com/html/?q={query}"
        await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
        # First result link is usually inside class result__a
        first_link = await page.query_selector("a.result__url, a.result__a")
        if first_link:
            href = await first_link.get_attribute("href")
            if href:
                logger.info(f"Navigating to DuckDuckGo first result: {href}")
                return await navigate(href)
        return {"success": False, "error": "No results found"}
    except Exception as e:
        logger.error(f"search_and_open failed: {e}")
        return {"success": False, "error": str(e)}

async def close_browser():
    """Close the singleton browser."""
    global _browser_instance, _playwright_ctx, _page_instance
    try:
        if _page_instance:
            await _page_instance.close()
        if _browser_instance:
            await _browser_instance.close()
        if _playwright_ctx:
            await _playwright_ctx.stop()
    except Exception as e:
        logger.error(f"Error closing browser: {e}")
    _browser_instance = None
    _playwright_ctx = None
    _page_instance = None
