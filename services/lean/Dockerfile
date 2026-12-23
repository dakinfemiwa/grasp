# Build context: the REPO ROOT (see compose.yaml), so the stdlib-only maths package can be copied in.
FROM debian:bookworm-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends curl git ca-certificates xz-utils \
 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 10002 lean
USER lean
ENV HOME=/home/lean PATH=/home/lean/.elan/bin:$PATH
RUN curl -sSfL https://elan.lean-lang.org/elan-init.sh | sh -s -- -y --default-toolchain none
WORKDIR /home/lean/project
# The manifest pins every dependency revision; Mathlib itself comes from the prebuilt cache.
COPY --chown=lean services/lean/lean-toolchain services/lean/lakefile.toml services/lean/lake-manifest.json ./
RUN lake exe cache get
# Lean REPL, built against the SAME toolchain as Mathlib (the nearest tag at or below v4.37.1).
RUN git clone --depth 1 --branch v4.37.0 https://github.com/leanprover-community/repl /home/lean/repl \
 && cd /home/lean/repl && lake +leanprover/lean4:v4.37.1 build
# Smaller image: drop git history and docs.
RUN find /home/lean/project/.lake/packages -name .git -type d -prune -exec rm -rf {} + \
 && rm -rf /home/lean/repl/.git /home/lean/.elan/toolchains/*/share/doc

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 ca-certificates \
 && rm -rf /var/lib/apt/lists/* && useradd -m -u 10002 lean
COPY --from=build --chown=lean /home/lean/.elan /home/lean/.elan
COPY --from=build --chown=lean /home/lean/project /home/lean/project
COPY --from=build --chown=lean /home/lean/repl /opt/repl
COPY --chown=lean services/lean/server.py services/lean/repl_worker.py /srv/lean/
COPY --chown=lean apps/api/app/mathematics /srv/lean/app/mathematics
RUN touch /srv/lean/app/__init__.py && chown lean /srv/lean/app/__init__.py
USER lean
ENV HOME=/home/lean PATH=/home/lean/.elan/bin:$PATH LEAN_PROJECT_DIR=/home/lean/project LEAN_REPL_BIN=/opt/repl/.lake/build/bin/repl PORT=8080
WORKDIR /srv/lean
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --start-period=240s --retries=3 CMD python3 -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=4).status==200 else 1)"
CMD ["python3", "server.py"]
