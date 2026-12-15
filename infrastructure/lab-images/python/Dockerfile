FROM codercom/code-server:4.96.4

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-venv \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --break-system-packages --no-cache-dir \
    pytest \
    numpy \
    pandas \
    requests

RUN mkdir -p /home/coder/workspace && chown -R coder:coder /home/coder/workspace

COPY --chown=coder:coder welcome.py /home/coder/workspace/main.py

USER coder
WORKDIR /home/coder/workspace

EXPOSE 8080

ENTRYPOINT ["/usr/bin/entrypoint.sh", "--bind-addr", "0.0.0.0:8080", "--auth", "password", "/home/coder/workspace"]

