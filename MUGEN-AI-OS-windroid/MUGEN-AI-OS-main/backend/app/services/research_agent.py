import logging
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from typing import List, Dict, Any
from urllib.parse import parse_qs, quote_plus, unquote, urljoin, urlparse
from backend.app.core.config import settings
from backend.app.services.llm_service import execute_groq_completion

logger = logging.getLogger("jarvis.research_agent")

def _normalize_url(url: str) -> str:
    if not url:
        return ""
    cleaned = url.strip().replace("\\", "")
    cleaned = cleaned.strip("`\"'<>[](){}")
    cleaned = cleaned.rstrip("`.,;:!?)']")
    cleaned = unquote(cleaned)
    cleaned = cleaned.strip("`\"'<>[](){}")
    cleaned = cleaned.rstrip("`.,;:!?)']")
    if cleaned.startswith("//"):
        cleaned = f"https:{cleaned}"
    elif cleaned.startswith("/"):
        cleaned = urljoin("https://duckduckgo.com", cleaned)

    parsed = urlparse(cleaned)
    if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        if target:
            return _normalize_url(unquote(target))
    return cleaned

def _known_official_download(task: str) -> Dict[str, Any]:
    text = task.lower()
    if "official" not in text or "download" not in text:
        return {}

    if any(term in text for term in ["visual studio code", "vs code", "vscode"]):
        direct_url = "https://code.visualstudio.com/sha/download?build=stable&os=win32-x64-user"
        page_url = "https://code.visualstudio.com/download"
        return {
            "success": True,
            "summary": (
                "Official Visual Studio Code download source:\n"
                f"- Download page: {page_url}\n"
                f"- Windows x64 user installer direct URL: {direct_url}"
            ),
            "sources": [page_url, direct_url],
            "verified": True,
            "action_taken": "known_official_download_lookup",
        }

    if "python" in text:
        page_url = "https://www.python.org/downloads/windows/"
        return {
            "success": True,
            "summary": (
                "Official Python for Windows download source:\n"
                f"- Download page: {page_url}\n"
                "Use the latest stable Windows installer shown on the official Python downloads page."
            ),
            "sources": [page_url],
            "verified": True,
            "action_taken": "known_official_download_lookup",
        }

    return {}

def search_web(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Search the web using DuckDuckGo search with a robust HTML search fallback."""
    results = []
    try:
        with DDGS() as ddgs:
            res_list = ddgs.text(query, max_results=max_results)
            for r in res_list:
                results.append({
                    "title": r.get("title", ""),
                    "url": _normalize_url(r.get("href", "")),
                    "snippet": r.get("body", "")
                })
    except Exception as e:
        logger.error(f"DuckDuckGo API search failed: {e}. Trying direct HTML fallback...")

    # Fallback to direct HTML search if API fails or gets rate-limited
    if not results:
        try:
            url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, "html.parser")
                for item in soup.find_all("div", class_="result__body")[:max_results]:
                    title_elem = item.find("a", class_="result__a")
                    snippet_elem = item.find("a", class_="result__snippet")
                    if title_elem:
                        results.append({
                            "title": title_elem.get_text(strip=True),
                            "url": _normalize_url(title_elem.get("href", "")),
                            "snippet": snippet_elem.get_text(strip=True) if snippet_elem else ""
                        })
                logger.info(f"HTML fallback search returned {len(results)} results.")
        except Exception as ex:
            logger.error(f"HTML search fallback failed: {ex}")
            
    return results

def fetch_page(url: str, max_chars: int = 2000) -> str:
    """Fetch text content from a web page and strip HTML tags."""
    try:
        url = _normalize_url(url)
        if not urlparse(url).scheme:
            logger.error(f"Failed to fetch page {url}: missing URL scheme")
            return ""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        res = requests.get(url, headers=headers, timeout=10)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        for script in soup(["script", "style"]):
            script.decompose()
        text = soup.get_text(separator=" ")
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        clean_text = "\n".join(chunk for chunk in chunks if chunk)
        return clean_text[:max_chars]
    except Exception as e:
        logger.error(f"Failed to fetch page {url}: {e}")
        return ""

def _fallback_research_summary(task: str, search_results: List[Dict[str, str]], sources: List[str]) -> str:
    lines = [f"Research fallback for: {task}", "", "Candidate official sources:"]
    for item in search_results[:5]:
        title = item.get("title", "Untitled")
        url = item.get("url", "")
        snippet = item.get("snippet", "")
        if not url:
            continue
        lines.append(f"- {title}: {url}")
        if snippet:
            lines.append(f"  {snippet}")
    if sources:
        lines.append("")
        lines.append("Fetched sources:")
        lines.extend(f"- {url}" for url in sources)
    return "\n".join(lines)

async def execute_research_task(task: str, emit_log, state=None) -> Dict[str, Any]:
    """Search the web, fetch pages, and synthesize results into a markdown report."""
    try:
        known_download = _known_official_download(task)
        if known_download:
            await emit_log("agent_progress", {"agent": "research_agent", "message": "Using known official download source."})
            return known_download

        await emit_log("agent_progress", {"agent": "research_agent", "message": f"Searching the web for: {task}..."})
        search_results = search_web(task, max_results=5)
        
        if not search_results:
            return {
                "success": False,
                "summary": "Could not find any search results for this topic.",
                "sources": []
            }

        sources = []
        context_texts = []
        pages_to_fetch = search_results[:3]
        for i, item in enumerate(pages_to_fetch):
            url = item.get("url")
            title = item.get("title")
            if url:
                await emit_log("agent_progress", {"agent": "research_agent", "message": f"Fetching page {i+1}/3: {url[:30]}..."})
                content = fetch_page(url, max_chars=2000)
                if content:
                    context_texts.append(f"Source: {title} ({url})\nContent:\n{content}")
                    sources.append(url)

        await emit_log("agent_progress", {"agent": "research_agent", "message": "Synthesizing research report..."})
        
        combined_context = "\n\n=== SOURCE ===\n\n".join(context_texts)
        system_prompt = f"You are JARVIS, an expert research analyst. Synthesize the provided search results and page contents into a structured markdown report on: {task}. Do not add introductory conversational text, just return the report."
        user_prompt = f"Topic: {task}\n\nSearch Results Context:\n{combined_context}\n\nStructured Markdown Report:"

        try:
            summary = (await execute_groq_completion(
                model=settings.ORCHESTRATOR_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                max_tokens=1800,
            )).strip()
            await emit_log("agent_progress", {"agent": "research_agent", "message": "Research report generated."})
        except Exception as e:
            logger.error(f"Research synthesis failed: {e}")
            summary = _fallback_research_summary(task, search_results, sources)
            await emit_log("agent_progress", {"agent": "research_agent", "message": "Research synthesis model unavailable; using raw search results."})
        return {
            "success": True,
            "summary": summary,
            "sources": sources or [item.get("url", "") for item in search_results if item.get("url")]
        }

    except Exception as e:
        logger.error(f"execute_research_task failed: {e}")
        return {"success": False, "error": str(e), "sources": []}
