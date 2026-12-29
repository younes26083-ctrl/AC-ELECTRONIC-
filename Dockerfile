FROM python:3.12-slim
WORKDIR /app
COPY europe.py auswahl.py kaufhilfe.py test_kaufhilfe.py owner_dashboard.py server.py awin_consent.py awin_clickref.py rockbros_enhanced.py rockbros_stock_guard.py test_rockbros_stock_guard.py index.html test_server.py sitemap-seed.txt launch-video.b64 ad-de.b64 ad-en.b64 ./
COPY ratgeber/ ./ratgeber/
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN python -m unittest -v test_server test_kaufhilfe test_rockbros_stock_guard
USER 65534:65534
CMD ["python","server.py"]
