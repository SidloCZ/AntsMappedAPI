# AntsMappedAPI container for Hugging Face Docker Spaces (also runs anywhere Docker runs).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    WEB_CONCURRENCY=2

# Hugging Face runs Docker Spaces as a non-root user with UID 1000.
RUN useradd --create-home --uid 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    MPLCONFIGDIR=/home/user/.cache/matplotlib
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

COPY --chown=user app.py .
COPY --chown=user data/ant_distribution.db data/bentities_geometry.json data/
COPY --chown=user services/ services/
COPY --chown=user option_2b_image_api/api_server.py option_2b_image_api/

# Build the Matplotlib font cache now, so the first request after a cold start is not slower.
RUN python -c "import matplotlib.pyplot"

EXPOSE 7860
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT} --workers ${WEB_CONCURRENCY}"]
