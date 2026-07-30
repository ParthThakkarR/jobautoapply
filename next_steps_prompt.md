# Next Steps: Phase 2 Prompt

You can copy and paste the following prompt to the AI when you are ready to continue to the next phase of the project:

***

**Prompt for next session:**

We have successfully built the Phase 1 MVP of `PlacementFlow`. The backend FastAPI server with the Agentic Loop Orchestrator is running, and the React/TypeScript frontend is fully functional with a premium UI.

Please refer to `brain.md` to understand the architecture and current state.

**Your Goal for Phase 2:**
1. **Real Job API Integration:** The `job_search.py` service currently uses mock data. Please integrate a real job search API (like RapidAPI LinkedIn Jobs, Google Jobs API, or similar) so the Search Agent finds real-world opportunities.
2. **LLM Key Configuration UI:** Right now the `GEMINI_API_KEY` is loaded from the environment. Add a Settings page in the frontend where I can input and save my API key directly from the browser (save it securely to the database or backend config).
3. **Email Integration (SMTP/Gmail):** The `FollowupAgent` and `TailoringAgent` generate cover letters and emails, but they don't actually send them. Integrate `smtplib` or the Gmail API so the agents can autonomously email recruiters or submit applications via email when necessary.
4. **Agent Tools (Function Calling):** Upgrade the `BaseAgent` class to utilize native LLM tool calling (function calling) so agents can perform complex actions (like scraping a specific company website) natively instead of just returning JSON.

Don't stop until these 4 features are fully implemented, tested, and integrated into the existing Orchestrator loop! Keep `brain.md` updated with any architecture changes.
