# syntax=docker/dockerfile:1

FROM python:3.11-slim-bookworm

ENV VIRTUAL_ENV=/opt/venv
RUN python3 -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

# system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git gcc python3-dev \
    && rm -rf /var/lib/apt/lists/*

# python dependencies
WORKDIR /app
COPY ./requirements.txt .
RUN pip install --upgrade pip setuptools wheel
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "main.py"]
