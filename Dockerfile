FROM node:22-bookworm-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-pip \
    && npm install -g @openai/codex \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt

COPY . .

ENV HOST=0.0.0.0
ENV PORT=8765
ENV OPEN_BROWSER=false
ENV AI_AGENT_BACKEND=codex
ENV CODEX_COMMAND=codex
ENV STRICT_CODEX_BACKEND=true
ENV THINKING_MUSIC=false

EXPOSE 8765

CMD ["python3", "web_app.py"]
