FROM python:3.12-slim

WORKDIR /app

# Install system packages
RUN apt-get update && \
    apt-get install -y curl \
    gettext-base && \
    rm -rf /var/lib/apt/lists/*

# Install kubectl
RUN curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" && \
    install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl && \
    rm kubectl

COPY portal/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY portal/ .

RUN mkdir -p /app/manifests

COPY manifests/workpod-template.yaml /app/manifests/workpod-template.yaml

RUN mkdir -p /app/manifests
COPY ../manifests/workpod-template.yaml /app/manifests/workpod-template.yaml

ENV PYTHONUNBUFFERED=1

EXPOSE 5000

CMD ["python", "app.py"]
