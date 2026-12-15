FROM codercom/code-server:4.96.4

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gnupg \
    ca-certificates \
    && curl -fsSL https://repo.mysql.com/RPM-GPG-KEY-mysql-2025 | gpg --dearmor -o /usr/share/keyrings/mysql-archive-keyring.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/mysql-archive-keyring.gpg] http://repo.mysql.com/apt/debian/ bookworm mysql-8.0" > /etc/apt/sources.list.d/mysql.list \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    mysql-community-server \
    mysql-community-client \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /var/run/mysqld /var/log/mysql /home/coder/workspace /var/lib/mysql \
    && chown -R coder:coder /var/run/mysqld /var/log/mysql /var/lib/mysql /home/coder/workspace

COPY --chown=coder:coder sample.sql /home/coder/workspace/sample.sql
COPY entrypoint.sh /usr/local/bin/labbox-mysql-entrypoint.sh
RUN sed -i 's/\r$//' /usr/local/bin/labbox-mysql-entrypoint.sh && chmod +x /usr/local/bin/labbox-mysql-entrypoint.sh

USER coder
WORKDIR /home/coder/workspace

EXPOSE 8080

ENTRYPOINT ["/usr/local/bin/labbox-mysql-entrypoint.sh"]
