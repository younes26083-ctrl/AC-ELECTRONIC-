FROM python:3.12-slim
WORKDIR /app
COPY server.py index.html ./
USER 65534:65534
ENV PYTHONUNBUFFERED=1
CMD ["python","server.py"]
