# Replication environment: Foundry, the nine evaluated tools at the evaluated versions,
# and the scripts that regenerate every table of the paper.
#   docker build --platform linux/amd64 -t ac-artifact .
#   docker run --rm -it --platform linux/amd64 -v "$PWD:/artifact" ac-artifact make tables
FROM smartbugs/aderyn:0.6.8 AS aderyn

FROM debian:bookworm-slim
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git make perl xz-utils openjdk-17-jre-headless build-essential \
      libxml2-dev libxslt1-dev zlib1g-dev sqlite3 && rm -rf /var/lib/apt/lists/*
# Python 3.8 / 3.10 / 3.12 (uv-managed), Node.js 20, Foundry 1.8.1
RUN curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh \
 && uv python install 3.8 3.10 3.12 \
 && ln -s "$(uv python find 3.8)" /usr/local/bin/python3.8 \
 && ln -s "$(uv python find 3.10)" /usr/local/bin/python3.10 \
 && ln -s "$(uv python find 3.12)" /usr/local/bin/python3.12 \
 && ln -sf /usr/local/bin/python3.12 /usr/local/bin/python3
RUN curl -fsSL https://nodejs.org/dist/v20.18.0/node-v20.18.0-linux-x64.tar.xz | tar -xJ -C /usr/local --strip-components=1
RUN curl -L https://foundry.paradigm.xyz | bash && /root/.foundry/bin/foundryup --install v1.8.1
ENV PATH="/root/.foundry/bin:${PATH}"
COPY --from=aderyn /usr/local/bin/aderyn /usr/local/bin/aderyn
# Tools (installed outside the mounted artifact folder, in /opt/tools/env)
COPY tools/ /opt/tools/
RUN /opt/tools/setup.sh
ENV TOOLS_ENV=/opt/tools/env
WORKDIR /artifact
CMD ["make", "help"]
