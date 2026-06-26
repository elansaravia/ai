FROM python:3.13-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends nodejs npm \
    && npm install -g @openai/codex \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV HOST=0.0.0.0
ENV PORT=8765
ENV OPEN_BROWSER=false
ENV AI_AGENT_BACKEND=codex
ENV CODEX_COMMAND=codex

EXPOSE 8765

CMD ["python", "web_app.py"]
