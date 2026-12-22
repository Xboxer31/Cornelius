FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/cache

WORKDIR /stage

RUN apt-get update &&     apt-get install -y --no-install-recommends       libsndfile1 libgomp1 ffmpeg &&     rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir     --index-url https://download.pytorch.org/whl/cpu     torch==2.5.1+cpu torchaudio==2.5.1+cpu

RUN pip install --no-cache-dir     -r /tmp/requirements.txt

COPY server.py client.py reference_registry.py /stage/

CMD ["python", "/stage/server.py"]
