FROM python:3.12-slim
WORKDIR /app
COPY run_demo.py ./
COPY explanation_ledger.py ./
COPY lifecycle.py ./
COPY agents/ ./agents/
COPY experiments/ ./experiments/
CMD ["python", "run_demo.py", "--all"]