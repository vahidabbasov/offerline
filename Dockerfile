# How the live Offerline server is built (Render reads this file).
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Fonts with wide letter coverage, so PDFs print names like "Əliyev" correctly on the server.
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core fonts-dejavu-extra \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/offerline
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

# The local copy of the database. On Render's Free plan it's wiped on restart and downloaded again from Turso.
ENV OFFERLINE_DATA_DIR=/data
EXPOSE 8000

# Render passes the port in $PORT. --proxy-headers lets the app see real visitor addresses and HTTPS
# through Render's front door, which sign-in limits and secure cookies rely on.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
