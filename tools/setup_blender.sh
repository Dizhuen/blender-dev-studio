#!/usr/bin/env bash
set -euo pipefail

BLENDER_MAJOR_MINOR="${BLENDER_MAJOR_MINOR:-5.3}"
BLENDER_VERSION="${BLENDER_VERSION:-5.3.1}"
INSTALL_ROOT="${BLENDER_INSTALL_ROOT:-$(pwd)/.blender}"
TARGET_DIR="${INSTALL_ROOT}/${BLENDER_VERSION}"
BIN_PATH="${TARGET_DIR}/blender"

if [[ -x "${BIN_PATH}" ]]; then
  echo "Blender ${BLENDER_VERSION} already installed at ${BIN_PATH}"
  "${BIN_PATH}" --version | head -n 2
  exit 0
fi

ARCHIVE="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
URLS=(
  "https://download.blender.org/release/Blender${BLENDER_MAJOR_MINOR}/${ARCHIVE}"
  "https://mirror.clarkson.edu/blender/release/Blender${BLENDER_MAJOR_MINOR}/${ARCHIVE}"
  "https://mirrors.ocf.berkeley.edu/blender/release/Blender${BLENDER_MAJOR_MINOR}/${ARCHIVE}"
  "https://ftp.nluug.nl/pub/graphics/blender/release/Blender${BLENDER_MAJOR_MINOR}/${ARCHIVE}"
)

mkdir -p "${INSTALL_ROOT}"
TMP_ARCHIVE="${INSTALL_ROOT}/${ARCHIVE}.tmp"
rm -f "${TMP_ARCHIVE}"

DOWNLOADED=0
for url in "${URLS[@]}"; do
  echo "Attempting download: ${url}"
  if curl -fL --retry 3 --retry-delay 2 --connect-timeout 15 -o "${TMP_ARCHIVE}" "${url}"; then
    DOWNLOADED=1
    break
  fi
  echo "Mirror failed: ${url}"
  rm -f "${TMP_ARCHIVE}"
done

if [[ "${DOWNLOADED}" -ne 1 ]]; then
  echo "ERROR: Could not download ${ARCHIVE} from any official Blender mirror." >&2
  exit 1
fi

TMP_EXTRACT="${INSTALL_ROOT}/_extract_${BLENDER_VERSION}"
rm -rf "${TMP_EXTRACT}" "${TARGET_DIR}"
mkdir -p "${TMP_EXTRACT}"
tar -xf "${TMP_ARCHIVE}" -C "${TMP_EXTRACT}"
rm -f "${TMP_ARCHIVE}"

EXTRACTED_DIR="$(find "${TMP_EXTRACT}" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
mv "${EXTRACTED_DIR}" "${TARGET_DIR}"
rm -rf "${TMP_EXTRACT}"

if [[ ! -x "${BIN_PATH}" ]]; then
  echo "ERROR: Blender binary missing after extraction at ${BIN_PATH}" >&2
  exit 1
fi

echo "Installed Blender ${BLENDER_VERSION} at ${BIN_PATH}"
"${BIN_PATH}" --version | head -n 2
