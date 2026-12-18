# EscolaPlus — API de acolhimento escolar (FastAPI)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependências primeiro: a camada fica em cache enquanto o requirements.txt não muda.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY data ./data
COPY scripts ./scripts
COPY eval ./eval

# Banco SQLite e índice vetorial ficam em /var/escolaplus (volume no compose).
ENV DATABASE_URL=sqlite:////var/escolaplus/escolaplus.db \
    RAG_INDEX_DIR=/var/escolaplus/.index

RUN useradd --create-home --uid 1000 escolaplus \
    && mkdir -p /var/escolaplus \
    && chown -R escolaplus:escolaplus /var/escolaplus /app/eval
USER escolaplus

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
