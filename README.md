# AZ4C Campus Assignment, Level 4: HR policy assistant


### 1. Prerequisites
* **Python 3.10+**
* An OpenAI-compatible LLM endpoint (defaults to local **Ollama** running `llama3.2`, or any hosted endpoint configured via environment variables).

### 2. Setup & Installation
Clone the repository, create a virtual environment, and install the dependencies:

```bash
git clone [https://github.com/](https://github.com/)<your-username>/<your-repo>.git
cd <your-repo>

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```
### How to run
1. Generate your personalized handbook:
   `python data/generate.py --me your.email@example.com`
2. Install dependencies:
   `pip install -r requirements.txt`
3. Ensure an OpenAI-compatible LLM endpoint is running (defaults to local Ollama with `llama3.2`, or configure `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY`).
4. Run the test suite and evaluation benchmark:
   `python -m pytest -v`
   `python -m scripts.benchmark`

### What was hard and how I solved it
- **Preserving tables and exact section numbers:** Fixed-size chunking split Markdown tables across boundaries and separated figures from section IDs. I built a heading-aware parser (`assistant/chunker.py`) that keeps each numbered section and its tables together as a single chunk.
- **Avoiding superseded policies (`Appendix A`):** Tagging `Appendix A` sections during parsing (`is_superseded=True`) and filtering them out in `HandbookRetriever` prevented outdated leave and allowance figures from reaching the LLM.
- **Preventing hallucinations on out-of-scope questions:** Combining a retrieval relevance threshold, strict grounding instructions, and post-LLM verification that the cited section ID exists in the retrieved top-k chunks ensured unanswerable questions reliably return `"Please ask HR"`.

### What I would improve with more time
- Add domain-specific synonym normalization (e.g., `remote work` / `WFH`, `RAM` / `memory`) in the tokenizer to handle broader employee phrasing.
- Explicitly detect queries asking about `Appendix A` or superseded policies so they immediately return `"Please ask HR"` instead of matching current policies.
- Add multi-hop retrieval support for compound questions spanning distant chapters.

### How I used AI tools
I used an AI coding assistant to brainstorm the modular architecture (`chunker.py`, `retriever.py`, `qa.py`), draft regexes and unit tests, and debug structured output parsing with local `llama3.2`. I reviewed, tested, and verified all code, evaluation questions, and benchmark results against my generated handbook.
