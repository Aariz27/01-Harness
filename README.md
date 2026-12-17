# 01-Harness

## Setup

1. Install Python 3.12 or later.
2. Create and activate a virtual environment:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```sh
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and set `OPENAI_API_KEY` and `BASE_URL`.
5. Run the formatted terminal frontend:

   ```sh
   python run.py
   ```

The frontend separates per-call and cumulative token usage, tool calls and results, and the agent's final answer. Cached input tokens are shown separately from uncached prompt tokens when the API reports them. `python agent.py` remains available as the basic CLI.

Keep `.env` private; it is excluded from Git.
