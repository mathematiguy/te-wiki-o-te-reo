# TeX Live (latexmk, LuaLaTeX) for the reports in reports/: `make reports` compiles each .tex to a
# PDF beside it. A Dockerfile version of controlled-generation-for-ocr's containers/Singularity.latex.
#   make latex-docker
FROM texlive/texlive:latest-full

ENV DEBIAN_FRONTEND=noninteractive \
    SHELL=/bin/bash \
    LANG=en_NZ.UTF-8 \
    LANGUAGE=en_NZ:en \
    LC_ALL=en_NZ.UTF-8 \
    LC_CTYPE=en_NZ.UTF-8 \
    TZ=Pacific/Auckland

# Locale, time zone, git (for DVC), Python, and entr (rebuild a report on save: make reports-watch)
RUN apt-get update -y \
    && apt-get install -y --no-install-recommends locales tzdata git python3 python3-venv entr \
    && sed -i '/en_NZ.UTF-8/s/^# //' /etc/locale.gen \
    && locale-gen en_NZ.UTF-8 \
    && update-locale LANG=en_NZ.UTF-8 LC_ALL=en_NZ.UTF-8 \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

# Font cache for LuaLaTeX's fontspec (the TeX Live fonts the report style uses: Libertinus,
# Fira Sans, JuliaMono), built here so each compile doesn't rebuild it.
RUN cp $(kpsewhich -var-value TEXMFSYSVAR)/fonts/conf/texlive-fontconfig.conf /etc/fonts/conf.d/09-texlive.conf \
    && fc-cache -f > /dev/null \
    && luaotfload-tool --update > /dev/null

# Python virtual environment with DVC, first on PATH
COPY containers/requirements-latex.txt /tmp/requirements-latex.txt
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements-latex.txt
ENV PATH="/opt/venv/bin:$PATH"

RUN git config --system --add safe.directory /code
WORKDIR /code
