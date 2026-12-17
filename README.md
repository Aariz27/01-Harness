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
5. Run the agent:

   ```sh
   python agent.py
   ```

Keep `.env` private; it is excluded from Git.
