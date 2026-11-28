# redbluepurpleAI → Ollama + Qwen

Runs the Arcanum-Sec/redbluepurpleAI bots locally on Ollama with Qwen, with no OpenAI key needed.

## Credit

- Prompt bots: [Arcanum-Sec/redbluepurpleAI](https://github.com/Arcanum-Sec/redbluepurpleAI)
- ai_subdomain and endpoint_agent (patched here for Ollama): originally by
  [xssdoctor](https://github.com/xssdoctor/ai_subdomain) /
  [xssdoctor/endpoint_agent](https://github.com/xssdoctor/endpoint_agent)

This repo does not include copies of the prompt files — it clones the original repo
at setup time. It does include modified copies of the two Python tools above, with
bug fixes and an Ollama/CrewAI-LLM backend swapped in for the OpenAI API calls.

## Setup

1. **Pull a model** (pick one that fits your hardware):
   ```bash
   ollama pull qwen3:8b       # default, needs decent CPU/GPU
   ollama pull qwen2.5:7b     # good general fallback
   ollama pull llama3.2:3b    # smaller/slower hardware
   ```

2. **Clone this repo and the original prompt repo side by side:**
   ```bash
   git clone https://github.com/codewarrior0007/rbp-ollama.git
   cd rbp-ollama
   git clone https://github.com/Arcanum-Sec/redbluepurpleAI.git
   ```

3. **Build the Ollama models from the prompts** (25 of them):
   ```bash
   python3 build_ollama_bots.py ./redbluepurpleAI            # --base qwen3:14b to change model
   ollama list | grep rbp-
   ollama run rbp-blue-splunk-bot
   ```

   On slower/older hardware, use `--lite` to trim filler from the prompts, cap answer
   length, and shrink each bot's context window:
   ```bash
   python3 build_ollama_bots.py ./redbluepurpleAI --lite --base qwen2.5:1.5b
   ollama run rbp-blue-splunk-bot-lite
   ```

   `--lite` removes filler from each prompt (the motivational paragraph, "Related Research
   Terms" lists, "Ph.D. thesis depth"), asks for short answers, caps answers at 400 tokens
   (`--predict` to change), and sizes the memory window per bot.

   Each prompt becomes a Modelfile (`FROM qwen3:8b`, `num_ctx 8192`, the prompt as `SYSTEM`).
   Use `--dry-run` to write the Modelfiles into `./modelfiles` without creating models.
   They also show up in Open WebUI automatically if you use it.

4. **ai_subdomain** (OpenAI SDK → Ollama's OpenAI-compatible API):
   ```bash
   pip install openai
   python3 ai_subdomain/wordlist.py -i subs.txt --httpx $(which httpx) -n 3
   # optional: -m qwen3:14b   --base-url http://otherhost:11434/v1
   ```

5. **endpoint_agent** (CrewAI → Ollama):
   ```bash
   cd endpoint_agent
   pip install -r requirements.txt
   cp .env.example .env          # set OLLAMA_MODEL / OLLAMA_BASE_URL if needed
   python3 main.py endpoints_in.txt
   # writes techstack.txt and endpoints.txt
   ```

## What changed vs upstream

- **ai_subdomain:** points at `http://localhost:11434/v1`; API key and model now default to `ollama` / `qwen3:8b`; strips Qwen3 `<think>` blocks.
  - Fixed: `allSubs.txt` was never written, so httpx had no input.
  - Fixed: the TLD regex missed TLDs longer than 3 letters.
  - Fixed: live hosts found from the AI guesses were never printed.
- **endpoint_agent:** every agent now uses `crewai.LLM(model="ollama/<model>")`.
  - Fixed: old-API calls (`raw_output` → `raw`, invalid `output_instructions`, typo `allow_deligation`).
  - Fixed: `next_parts` passed a string as a task.
  - Fixed: `final_part` was called with the wrong argument count.
  - Fixed: the endpoint-generation agent was never actually run.

Tested with CrewAI 1.15 against a mock OpenAI-compatible endpoint. Output quality depends on the model size you run.
