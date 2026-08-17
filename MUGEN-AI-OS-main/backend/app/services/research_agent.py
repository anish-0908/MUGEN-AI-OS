import logging
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from typing import List, Dict, Any
from backend.app.core.config import settings
from backend.app.services.llm_service import execute_groq_completion

logger = logging.getLogger("jarvis.research_agent")

def search_web(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Search the web using DuckDuckGo search with a robust HTML search fallback."""
    results = []
    try:
        with DDGS() as ddgs:
            res_list = ddgs.text(query, max_results=max_results)
            for r in res_list:
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", "")
                })
    except Exception as e:
        logger.error(f"DuckDuckGo API search failed: {e}. Trying direct HTML fallback...")

    # Fallback to direct HTML search if API fails or gets rate-limited
    if not results:
        try:
            url = f"https://html.duckduckgo.com/html/?q={query}"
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
                            "url": title_elem.get("href", ""),
                            "snippet": snippet_elem.get_text(strip=True) if snippet_elem else ""
                        })
                logger.info(f"HTML fallback search returned {len(results)} results.")
        except Exception as ex:
            logger.error(f"HTML search fallback failed: {ex}")
            
    return results

def fetch_page(url: str, max_chars: int = 2000) -> str:
    """Fetch text content from a web page and strip HTML tags."""
    try:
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

async def execute_research_task(task: str, emit_log, state=None) -> Dict[str, Any]:
    """Search the web, fetch pages, and synthesize results into a markdown report."""
    try:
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
        return {
            "success": True,
            "summary": summary,
            "sources": sources
        }

    except Exception as e:
        logger.error(f"execute_research_task failed: {e}")
        return {"success": False, "error": str(e), "sources": []}
