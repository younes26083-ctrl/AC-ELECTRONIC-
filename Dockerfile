FROM python:3.12-slim
WORKDIR /app
COPY owner_dashboard.py server.py index.html test_server.py launch-video.b64 ad-de.b64 ad-en.b64 ./
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN python -m unittest -v test_server
USER 65534:65534
CMD ["python","server.py"]
