FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# Build tools for RNAelem (C++14, static RNAelem binary, freetype for RNAelem-logo) and the
# image converters `elem pipeline` shells out to (rsvg-convert for prf.png, ImageMagick+Ghostscript for rss.png).
RUN apt-get update && apt-get install -y --no-install-recommends \
      g++ make pkg-config libfreetype-dev librsvg2-bin imagemagick ghostscript \
    && rm -rf /var/lib/apt/lists/* \
    && for p in /etc/ImageMagick-*/policy.xml; do \
         sed -i -E 's#<policy domain="coder" rights="none" pattern="(PS|PS2|PS3|EPS|PDF|XPS)" />##' "$p"; \
       done

# Conda env at /app/env: the server imports scripts/ in-process, the job manager runs bare
# "python", and scripts call `elem`, `dishuffle.py`, `kmer-psp.py` via PATH (-> /app/env/bin).
RUN mamba create -y -p /app/env python=3.10 pip && mamba clean -afy
RUN /app/env/bin/pip install --no-cache-dir \
      fastmcp==2.14.1 "mcp<2" pydantic-settings loguru==0.7.3 \
      numpy==2.2.6 scipy==1.15.3 pandas==2.3.3 scikit-learn==1.7.2 click tqdm

# RNAelem, pinned commit, built with waf and installed into /app/env/bin
ARG RNAELEM_COMMIT=d4ba3b4a67f85da11b53acebe30b9be95d0cc0cd
RUN for i in 1 2 3; do git clone https://github.com/iyak/RNAelem /tmp/RNAelem && break; rm -rf /tmp/RNAelem; sleep 5; done \
    && cd /tmp/RNAelem && git checkout ${RNAELEM_COMMIT} \
    && /app/env/bin/python ./waf configure --prefix=/app/env \
    && /app/env/bin/python ./waf build \
    && /app/env/bin/python ./waf install \
    && cp script/gen_preset.py script/conv_uniq_fasta.py /app/env/bin/ \
    && chmod a+rx /app/env/bin/elem /app/env/bin/*.py /app/env/bin/RNAelem* \
    && cd / && rm -rf /tmp/RNAelem \
    && test -x /app/env/bin/RNAelem && test -x /app/env/bin/RNAelem-logo

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app/jobs /app/results /app/tmp

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
