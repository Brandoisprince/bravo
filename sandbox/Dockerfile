# Isolated execution image for agent-written code. Run with --network none,
# a read-only root, memory/CPU/pid limits and an unprivileged user.
FROM python:3.12-slim
RUN useradd -m -u 10001 runner && pip install --no-cache-dir numpy pandas
USER runner
WORKDIR /work
