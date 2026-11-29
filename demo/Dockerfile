FROM python:3.12-slim
WORKDIR /app
COPY run_all.sh Makefile ./
COPY demo/ ./demo/
COPY trustswarm/ ./trustswarm/
COPY tests/ ./tests/
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["bash", "run_all.sh"]