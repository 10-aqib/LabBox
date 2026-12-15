FROM codercom/code-server:4.96.4

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    gdb \
    cmake \
    make \
    git \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /home/coder/workspace && chown -R coder:coder /home/coder/workspace

COPY --chown=coder:coder main.cpp /home/coder/workspace/main.cpp

USER coder
WORKDIR /home/coder/workspace

EXPOSE 8080

ENTRYPOINT ["/usr/bin/entrypoint.sh", "--bind-addr", "0.0.0.0:8080", "--auth", "password", "/home/coder/workspace"]

