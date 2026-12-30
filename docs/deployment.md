# Run or optionally deploy

Local use is the supported route. There is no hosted service, account or public API key included.

```bash
git clone https://github.com/anujkr1404/Metric-Detective.git
cd Metric-Detective
uv sync --locked
uv run pytest
uv run streamlit run app.py --server.address 127.0.0.1
```

Default `http://localhost:8501`. For a different port, add `--server.port 8502`. Restart after editing `.env`. No keys needed for deterministic demo. Use synthetic data only; never paste actual financial records or keys into the chat input.

For a host supporting uv/Python 3.12, install `uv sync --locked --no-dev`; start `uv run streamlit run app.py --server.address 0.0.0.0 --server.port $PORT` (host-provided PORT). Configure provider variables via the host secret store as process environment variables, not in public Git. Deployment on a third-party host is optional and unverified; check current build/resource/time limits. Bear in mind that the app has no authentication, database persistence, tenant boundaries or rate limiter for general public exposure. Do not attach a paid API key to an unrestricted public demo. Use local or private access when enabling Live Agent Mode.

If the provider health check fails, verify exact model/tool support and key scope, endpoint, provider permissions and quota; use Demo Mode meanwhile. API/online search prices and access vary.
