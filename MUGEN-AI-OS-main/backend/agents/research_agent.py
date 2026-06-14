import logging
import requests
import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from typing import List, Dict, Any
from backend.config import GROQ_CHAT_URL, GROQ_API_KEY, ORCHESTRATOR_MODEL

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

SIMPLE_QUESTION_KEYWORDS = [
    "what is", "what are", "who is", "who are", "how much", "how many",
    "calculate", "compute", "plus", "minus", "times", "divided", "multiply",
    "define", "definition", "explain", "tell me", "give me", "what does",
    "capital of", "how do you", "convert", "translate", "spell", "meaning of",
    "+", "-", "*", "/", "=", "%"
]

def _is_simple_question(task: str) -> bool:
    """Detect if a task is a simple factual/math question that doesn't need web search."""
    task_lower = task.lower().strip()
    # Pure math expression
    import re
    if re.match(r'^[\d\s\+\-\*\/\(\)\.\%\^]+$', task_lower):
        return True
    return any(kw in task_lower for kw in SIMPLE_QUESTION_KEYWORDS)

async def _answer_directly(task: str, emit_log) -> Dict[str, Any]:
    """Answer simple questions directly using the fast model — no web search needed."""
    from backend.config import FAST_MODEL
    await emit_log("agent_progress", {"agent": "research_agent", "message": f"Answering directly: {task}"})
    url = GROQ_CHAT_URL
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {
        "model": FAST_MODEL,
        "messages": [
            {"role": "system", "content": "You are JARVIS, a helpful assistant. Answer the user's question clearly and concisely. For math, show the calculation and result. Keep responses short and direct."},
            {"role": "user", "content": task}
        ],
        "temperature": 0.1
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                answer = result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                await emit_log("agent_progress", {"agent": "research_agent", "message": f"Answer: {answer}"})
                return {"success": True, "summary": answer, "sources": []}
            else:
                return {"success": False, "summary": "Model failed to respond.", "sources": []}
    except Exception as e:
        logger.error(f"_answer_directly failed: {e}")
        return {"success": False, "error": str(e), "sources": []}

async def execute_research_task(task: str, emit_log, state=None) -> Dict[str, Any]:

    """Search the web, fetch pages, and synthesize results into a markdown report."""
    try:
        # Fast path: answer simple factual/math questions directly without web search
        if _is_simple_question(task):
            return await _answer_directly(task, emit_log)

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

        headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
        payload = {
            "model": ORCHESTRATOR_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.3
        }

        url = GROQ_CHAT_URL
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                summary = result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                await emit_log("agent_progress", {"agent": "research_agent", "message": "Research report generated."})
                return {
                    "success": True,
                    "summary": summary,
                    "sources": sources
                }
            else:
                return {
                    "success": False,
                    "summary": "Synthesis model failed to respond.",
                    "sources": sources
                }

    except Exception as e:
        logger.error(f"execute_research_task failed: {e}")
        return {"success": False, "error": str(e), "sources": []}
