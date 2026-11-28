# endpoint_agent
uses crewai to create a list of possible new endpoints from a list of existing endpoints

# installation
```bash
git clone https://github.com/xssdoctor/endpoint_agent.git
cd endpoint_agent
pip install -r requirements.txt
```

# Usage
```bash
cp .env.example .env && python3 main.py <input_file>
``` 

# WARNING

Many LLM calls per run; slow on small GPUs. Runs on local Ollama (default qwen3:8b); larger Qwen models give better output
