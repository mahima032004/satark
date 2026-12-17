# Satark server + website. Works on Render (free), Hugging Face Spaces (Docker) or any VPS.
FROM python:3.11-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY web ./web
COPY data ./data
COPY scripts ./scripts
COPY models ./models
# trains the small Layer-2 model at build time so the first request is fast
RUN python -c "from app.engine.ml import train; train()"
ENV PORT=7860
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
