# Analysis container for the DVC pipeline (dvc.yaml): clustering the word layout
# into themes. Build with `make analysis-docker`; run stages with `make repro`.
# The repo is bind-mounted at /code, so this image only holds the toolchain.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY containers/requirements-analysis.txt /tmp/requirements-analysis.txt
RUN pip install --no-cache-dir -r /tmp/requirements-analysis.txt \
    && python3 -c "import click, numpy, sklearn, yaml, dvc, gensim, nltk, umap, bs4, yelp_uri; print('analysis container OK')"

# NLTK's sentence tokenizer data (the notebooks used sent_tokenize).
ENV NLTK_DATA=/usr/local/share/nltk_data
RUN python3 -m nltk.downloader -d $NLTK_DATA punkt punkt_tab

# Let git (used by DVC) work on the bind-mounted repo whatever the host uid.
RUN git config --system --add safe.directory /code

WORKDIR /code
# nga-kupu/ holds the taumahi package (Te Hiku Media); its upstream repo is no longer public.
ENV PYTHONPATH=/code:/code/nga-kupu
# Fixed hash seed so gensim's vocabulary order, and so the word vectors, are reproducible.
ENV PYTHONHASHSEED=0
# numba (used by UMAP) needs a writable cache directory.
ENV NUMBA_CACHE_DIR=/tmp/numba
