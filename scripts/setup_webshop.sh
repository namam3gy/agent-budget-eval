#!/usr/bin/env bash
# Reproducible install of princeton-nlp/WebShop into a sibling uv-managed
# Python 3.9 venv with a portable Adoptium Temurin JDK 11. Idempotent — each
# step short-circuits if its artifact already exists.
#
# Background: WebShop's pinned 2022 deps (torch 1.11, transformers 4.19,
# spacy 3.3) cannot share a venv with our Qwen2.5-VL stack, and Python 3.8
# lost cp38 wheels for spacy's Cython subdeps post-2024. We use Python 3.9
# instead. See `references/roadmap.md` Q5 + memory `webshop_install_notes.md`.
#
# Usage:
#   scripts/setup_webshop.sh [small|all]      # default: small (1k products)
#
# Optional env overrides:
#   WEBSHOP_DIR        — install location (default: /mnt/ddn/prod-runs/thyun.park/src/WebShop)
#   PYTHON_VERSION     — default 3.9.25
#   JDK_URL / JDK_DIR  — Adoptium Temurin JDK 11 download
set -euo pipefail

WEBSHOP_DIR="${WEBSHOP_DIR:-/mnt/ddn/prod-runs/thyun.park/src/WebShop}"
PYTHON_VERSION="${PYTHON_VERSION:-3.9.25}"
JDK_URL="${JDK_URL:-https://github.com/adoptium/temurin11-binaries/releases/download/jdk-11.0.30%2B7/OpenJDK11U-jdk_x64_linux_hotspot_11.0.30_7.tar.gz}"
JDK_EXTRACTED_NAME="${JDK_EXTRACTED_NAME:-jdk-11.0.30+7}"
JDK_DIR="${JDK_DIR:-jdk-11}"
DATA_SCALE="${1:-small}"

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REQUIREMENTS_FILE="$PROJECT_ROOT/scripts/webshop_requirements.txt"

echo "=== WebShop setup ==="
echo "WEBSHOP_DIR=$WEBSHOP_DIR"
echo "PYTHON_VERSION=$PYTHON_VERSION"
echo "DATA_SCALE=$DATA_SCALE"

# 1. Clone WebShop
if [[ ! -d "$WEBSHOP_DIR/.git" ]]; then
  echo "[1/8] Cloning princeton-nlp/WebShop → $WEBSHOP_DIR"
  mkdir -p "$(dirname "$WEBSHOP_DIR")"
  git clone --depth 1 https://github.com/princeton-nlp/WebShop.git "$WEBSHOP_DIR"
else
  echo "[1/8] WebShop repo present (skip)"
fi

# 2. Adoptium Temurin JDK 11 (portable, no sudo)
if [[ ! -x "$WEBSHOP_DIR/$JDK_DIR/bin/java" ]]; then
  echo "[2/8] Downloading Adoptium Temurin JDK 11"
  curl -sL --retry 3 -o "$WEBSHOP_DIR/jdk-11.tar.gz" "$JDK_URL"
  tar -xzf "$WEBSHOP_DIR/jdk-11.tar.gz" -C "$WEBSHOP_DIR"
  mv "$WEBSHOP_DIR/$JDK_EXTRACTED_NAME" "$WEBSHOP_DIR/$JDK_DIR"
  rm "$WEBSHOP_DIR/jdk-11.tar.gz"
else
  echo "[2/8] JDK 11 present (skip)"
fi

export JAVA_HOME="$WEBSHOP_DIR/$JDK_DIR"
export PATH="$JAVA_HOME/bin:$PATH"

# 3. uv venv with Python 3.9
if [[ ! -x "$WEBSHOP_DIR/.venv/bin/python" ]]; then
  echo "[3/8] Creating uv venv with Python $PYTHON_VERSION"
  ( cd "$WEBSHOP_DIR" && uv venv --python "$PYTHON_VERSION" .venv )
else
  echo "[3/8] .venv present (skip)"
fi

VENV_PY="$WEBSHOP_DIR/.venv/bin/python"
export VIRTUAL_ENV="$WEBSHOP_DIR/.venv"

# 4. Python requirements (always run; uv is fast on a no-op)
echo "[4/8] Installing Python requirements from $REQUIREMENTS_FILE"
uv pip install -r "$REQUIREMENTS_FILE"

# 5. spaCy en_core_web_sm (the only model loaded by web_agent_site/engine/goal.py)
if ! "$VENV_PY" -c "import en_core_web_sm" 2>/dev/null; then
  echo "[5/8] Downloading spaCy en_core_web_sm"
  "$VENV_PY" -m spacy download en_core_web_sm
else
  echo "[5/8] en_core_web_sm present (skip)"
fi

# 6. Dataset
DATA_DIR="$WEBSHOP_DIR/data"
mkdir -p "$DATA_DIR"
case "$DATA_SCALE" in
  small)
    if [[ ! -s "$DATA_DIR/items_shuffle_1000.json" ]]; then
      echo "[6/8] Downloading small dataset (1k products)"
      "$WEBSHOP_DIR/.venv/bin/gdown" 'https://drive.google.com/uc?id=1EgHdxQ_YxqIQlvvq5iKlCrkEKR6-j0Ib' -O "$DATA_DIR/items_shuffle_1000.json"
      "$WEBSHOP_DIR/.venv/bin/gdown" 'https://drive.google.com/uc?id=1IduG0xl544V_A_jv3tHXC0kyFi7PnyBu' -O "$DATA_DIR/items_ins_v2_1000.json"
      "$WEBSHOP_DIR/.venv/bin/gdown" 'https://drive.google.com/uc?id=14Kb5SPBk_jfdLZ_CDBNitW98QLDlKR5O' -O "$DATA_DIR/items_human_ins.json"
    else
      echo "[6/8] Small dataset present (skip)"
    fi
    ;;
  all)
    if [[ ! -s "$DATA_DIR/items_shuffle.json" ]]; then
      echo "[6/8] Downloading full dataset (1.18M products, ~2 GB)"
      "$WEBSHOP_DIR/.venv/bin/gdown" 'https://drive.google.com/uc?id=1A2whVgOO0euk5O13n2iYDM0bQRkkRduB' -O "$DATA_DIR/items_shuffle.json"
      "$WEBSHOP_DIR/.venv/bin/gdown" 'https://drive.google.com/uc?id=1s2j6NgHljiZzQNL3veZaAiyW_qDEgBNi' -O "$DATA_DIR/items_ins_v2.json"
      "$WEBSHOP_DIR/.venv/bin/gdown" 'https://drive.google.com/uc?id=14Kb5SPBk_jfdLZ_CDBNitW98QLDlKR5O' -O "$DATA_DIR/items_human_ins.json"
    else
      echo "[6/8] Full dataset present (skip)"
    fi
    ;;
  *)
    echo "ERROR: DATA_SCALE must be 'small' or 'all', got '$DATA_SCALE'" >&2
    exit 1
    ;;
esac

# 7. Convert product files to BM25-ready jsonl
SE_DIR="$WEBSHOP_DIR/search_engine"
mkdir -p "$SE_DIR"/{resources,resources_100,resources_1k,resources_100k,indexes}
if [[ ! -s "$SE_DIR/resources_1k/documents.jsonl" ]]; then
  echo "[7/8] Converting product files for BM25"
  ( cd "$SE_DIR" && "$VENV_PY" convert_product_file_format.py )
else
  echo "[7/8] Product files already converted (skip)"
fi

# 8. BM25 indexes (env defaults to indexes/; build all four to be safe)
for idx in indexes indexes_100 indexes_1k indexes_100k; do
  res="resources${idx#indexes}"
  if [[ ! -f "$SE_DIR/$idx/segments_1" ]]; then
    echo "[8/8] Building BM25 index $idx"
    ( cd "$SE_DIR" && "$VENV_PY" -m pyserini.index.lucene \
        --collection JsonCollection \
        --input "$res" \
        --index "$idx" \
        --generator DefaultLuceneDocumentGenerator \
        --threads 1 \
        --storePositions --storeDocvectors --storeRaw )
  else
    echo "[8/8] BM25 index $idx present (skip)"
  fi
done

echo
echo "=== Setup complete ==="
echo "Start the bridge server with:"
echo "  cd $WEBSHOP_DIR && \\"
echo "    JAVA_HOME=\$(pwd)/$JDK_DIR PATH=\$(pwd)/$JDK_DIR/bin:\$PATH \\"
echo "    ./.venv/bin/python $PROJECT_ROOT/scripts/webshop_server.py"
