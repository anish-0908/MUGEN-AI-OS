PS C:\git\Mugen Cover\Mugen Cover\Mugen Cover App> cd .\MUGEN-AI-OS-main\                                     
PS C:\git\Mugen Cover\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main> python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload
INFO:     Will watch for changes in these directories: ['C:\\git\\Mugen Cover\\Mugen Cover\\Mugen Cover App\\MUGEN-AI-OS-main']
INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
INFO:     Started reloader process [26168] using WatchFiles
INFO:     Started server process [14584]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     127.0.0.1:55813 - "GET /socket.io/?transport=polling&EIO=4&t=1787081625.3414757 HTTP/1.1" 200 OK
INFO:     ('127.0.0.1', 55814) - "WebSocket /socket.io/?transport=websocket&EIO=4&sid=NrSgAJjltq_y781ZAAAA&t=1787081625.5878174" [accepted]
INFO:     connection open
2026-08-19 01:03:45,597 [jarvis.app] INFO: Client connected: l-rpOvM05sQIGHTWAAAB
INFO:     127.0.0.1:55820 - "GET /status HTTP/1.1" 200 OK
INFO:     127.0.0.1:55846 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:55847 - "GET /status HTTP/1.1" 200 OK
INFO:     127.0.0.1:55854 - "GET /status HTTP/1.1" 200 OK
INFO:     127.0.0.1:55855 - "GET /status HTTP/1.1" 200 OK
INFO:     127.0.0.1:55856 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:55857 - "POST /command HTTP/1.1" 200 OK
2026-08-19 01:04:02,017 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,017 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,018 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,018 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,019 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,019 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,019 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,020 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,020 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:02,020 [jarvis.orchestrator] ERROR: plan_tasks failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
C:\git\Mugen Cover\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main\backend\app\services\research_agent.py:15: RuntimeWarning: This package (`duckduckgo_search`) has been renamed to `ddgs`! Use `pip install ddgs` instead.
  with DDGS() as ddgs:
2026-08-19 01:04:06,122 [primp] INFO: response: https://www.bing.com/search?q=hello 200
2026-08-19 01:04:10,962 [jarvis.research_agent] INFO: HTML fallback search returned 5 results.
2026-08-19 01:04:10,966 [jarvis.research_agent] ERROR: Failed to fetch page //duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.hellomagazine.com%2F&rut=47c204bee7c1db93ca855360a028a6cec1aeb1997eaa931950d07a5615aa5b6f: Invalid URL '//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.hellomagazine.com%2F&rut=47c204bee7c1db93ca855360a028a6cec1aeb1997eaa931950d07a5615aa5b6f': No scheme supplied. Perhaps you meant https:////duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.hellomagazine.com%2F&rut=47c204bee7c1db93ca855360a028a6cec1aeb1997eaa931950d07a5615aa5b6f?
INFO:     127.0.0.1:61983 - "GET /status HTTP/1.1" 200 OK
2026-08-19 01:04:10,971 [jarvis.research_agent] ERROR: Failed to fetch page //duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DYQHsXMglC9A&rut=0134ecfba221a4520f272d8177b2e212f1572629fdd45da9cc5f125666479993: Invalid URL '//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DYQHsXMglC9A&rut=0134ecfba221a4520f272d8177b2e212f1572629fdd45da9cc5f125666479993': No scheme supplied. Perhaps you meant https:////duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DYQHsXMglC9A&rut=0134ecfba221a4520f272d8177b2e212f1572629fdd45da9cc5f125666479993?
2026-08-19 01:04:10,987 [jarvis.research_agent] ERROR: Failed to fetch page //duckduckgo.com/l/?uddg=https%3A%2F%2Fen.wikipedia.org%2Fwiki%2FHello&rut=5b70d865283fdbe18a356e32b67c3ad2659b5db334da1e318e468aabda449ba0: Invalid URL '//duckduckgo.com/l/?uddg=https%3A%2F%2Fen.wikipedia.org%2Fwiki%2FHello&rut=5b70d865283fdbe18a356e32b67c3ad2659b5db334da1e318e468aabda449ba0': No scheme supplied. Perhaps you meant https:////duckduckgo.com/l/?uddg=https%3A%2F%2Fen.wikipedia.org%2Fwiki%2FHello&rut=5b70d865283fdbe18a356e32b67c3ad2659b5db334da1e318e468aabda449ba0?
2026-08-19 01:04:10,999 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,001 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,002 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,010 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,013 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,014 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,015 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,016 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,017 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,018 [jarvis.research_agent] ERROR: execute_research_task failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,023 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,051 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,052 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,063 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,065 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,078 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,079 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,080 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,092 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,092 [jarvis.verifier] ERROR: verify_action failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,120 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,120 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,123 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,124 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,125 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,132 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,133 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,135 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,136 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:11,136 [jarvis.orchestrator] ERROR: replan_after_failure failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
C:\git\Mugen Cover\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main\backend\app\services\research_agent.py:15: RuntimeWarning: This package (`duckduckgo_search`) has been renamed to `ddgs`! Use `pip install ddgs` instead.
  with DDGS() as ddgs:
2026-08-19 01:04:14,805 [primp] INFO: response: https://www.bing.com/search?q=hello 200
2026-08-19 01:04:17,928 [jarvis.research_agent] INFO: HTML fallback search returned 5 results.
2026-08-19 01:04:17,931 [jarvis.research_agent] ERROR: Failed to fetch page //duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.hellomagazine.com%2F&rut=47c204bee7c1db93ca855360a028a6cec1aeb1997eaa931950d07a5615aa5b6f: Invalid URL '//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.hellomagazine.com%2F&rut=47c204bee7c1db93ca855360a028a6cec1aeb1997eaa931950d07a5615aa5b6f': No scheme supplied. Perhaps you meant https:////duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.hellomagazine.com%2F&rut=47c204bee7c1db93ca855360a028a6cec1aeb1997eaa931950d07a5615aa5b6f?
INFO:     127.0.0.1:61986 - "GET /status HTTP/1.1" 200 OK
2026-08-19 01:04:17,932 [jarvis.research_agent] ERROR: Failed to fetch page //duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DYQHsXMglC9A&rut=0134ecfba221a4520f272d8177b2e212f1572629fdd45da9cc5f125666479993: Invalid URL '//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DYQHsXMglC9A&rut=0134ecfba221a4520f272d8177b2e212f1572629fdd45da9cc5f125666479993': No scheme supplied. Perhaps you meant https:////duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DYQHsXMglC9A&rut=0134ecfba221a4520f272d8177b2e212f1572629fdd45da9cc5f125666479993?
2026-08-19 01:04:17,935 [jarvis.research_agent] ERROR: Failed to fetch page //duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3Dbe12BC5pQLE&rut=8ca5c7ede9f435a5fd37d6c682a587615938a0b293a961a38bc43756f4db7105: Invalid URL '//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3Dbe12BC5pQLE&rut=8ca5c7ede9f435a5fd37d6c682a587615938a0b293a961a38bc43756f4db7105': No scheme supplied. Perhaps you meant https:////duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3Dbe12BC5pQLE&rut=8ca5c7ede9f435a5fd37d6c682a587615938a0b293a961a38bc43756f4db7105?
2026-08-19 01:04:17,944 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,945 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,945 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,946 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,946 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,947 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,947 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,947 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,948 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,950 [jarvis.research_agent] ERROR: execute_research_task failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
INFO:     127.0.0.1:61989 - "GET /status HTTP/1.1" 200 OK
2026-08-19 01:04:17,957 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,958 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,960 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,960 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,960 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,960 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,961 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,961 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,962 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,962 [jarvis.verifier] ERROR: verify_action failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,981 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,982 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,982 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,985 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,985 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,985 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,985 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,986 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,986 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:17,986 [jarvis.orchestrator] ERROR: replan_after_failure failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
C:\git\Mugen Cover\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main\backend\app\services\research_agent.py:15: RuntimeWarning: This package (`duckduckgo_search`) has been renamed to `ddgs`! Use `pip install ddgs` instead.
  with DDGS() as ddgs:
2026-08-19 01:04:20,522 [primp] INFO: response: https://www.bing.com/search?q=hello 200
INFO:     127.0.0.1:61991 - "GET /status HTTP/1.1" 200 OK
2026-08-19 01:04:45,068 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,068 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,069 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,069 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,070 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,071 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,071 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,071 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,072 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,072 [jarvis.research_agent] ERROR: execute_research_task failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
INFO:     127.0.0.1:61996 - "GET /status HTTP/1.1" 200 OK
2026-08-19 01:04:45,076 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,076 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,076 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,077 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,077 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,077 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,077 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,077 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,079 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,079 [jarvis.verifier] ERROR: verify_action failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,131 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,132 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,132 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,132 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,132 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,134 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,134 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,134 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,134 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:04:45,135 [jarvis.orchestrator] ERROR: replan_after_failure failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
C:\git\Mugen Cover\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main\backend\app\services\research_agent.py:15: RuntimeWarning: This package (`duckduckgo_search`) has been renamed to `ddgs`! Use `pip install ddgs` instead.
  with DDGS() as ddgs:
2026-08-19 01:04:49,000 [primp] INFO: response: https://www.bing.com/search?q=hello 200
2026-08-19 01:05:08,274 [jarvis.app] INFO: Client disconnected: l-rpOvM05sQIGHTWAAAB
2026-08-19 01:05:08,275 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,275 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,275 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,276 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,276 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,277 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,277 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,277 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,277 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,277 [jarvis.research_agent] ERROR: execute_research_task failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
INFO:     connection closed
2026-08-19 01:05:08,279 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,279 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,281 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,283 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,283 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,283 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,285 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,287 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,289 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,289 [jarvis.verifier] ERROR: verify_action failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,326 [jarvis.llm_service] WARNING: Groq API call failed (attempt 1/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,326 [jarvis.llm_service] WARNING: Groq API call failed (attempt 2/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,326 [jarvis.llm_service] WARNING: Groq API call failed (attempt 3/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,326 [jarvis.llm_service] WARNING: Groq API call failed (attempt 4/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,326 [jarvis.llm_service] WARNING: Groq API call failed (attempt 5/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,328 [jarvis.llm_service] WARNING: Groq API call failed (attempt 6/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,328 [jarvis.llm_service] WARNING: Groq API call failed (attempt 7/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,328 [jarvis.llm_service] WARNING: Groq API call failed (attempt 8/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,328 [jarvis.llm_service] WARNING: Groq API call failed (attempt 9/9): Client.__init__() got an unexpected keyword argument 'proxies'
2026-08-19 01:05:08,328 [jarvis.orchestrator] ERROR: generate_summary failed: All configured API keys failed to complete the request: Client.__init__() got an unexpected keyword argument 'proxies'
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [14584]
INFO:     Stopping reloader process [26168]
PS C:\git\Mugen Cover\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main> 