#!/usr/bin/env bash
set -euo pipefail

# Switch the active GitHub Profile theme by syncing themes/<name>/ to repo root.
# Preserves Actions-baked data assets (assets/metrics-*.svg, assets/snake-*.svg).

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
THEMES_DIR="${ROOT_DIR}/themes"

if [[ $# -ne 1 ]]; then
  echo "Usage: ./scripts/switch-theme.sh <theme-name>"
  echo "Available themes:"
  for dir in "${THEMES_DIR}"/*/; do
    [[ -d "${dir}" ]] && echo "  - $(basename "${dir}")"
  done
  exit 1
fi

THEME="$1"
SRC_DIR="${THEMES_DIR}/${THEME}"

if [[ ! -d "${SRC_DIR}" || ! -f "${SRC_DIR}/README.md" ]]; then
  echo "Error: Theme '${THEME}' not found (expected ${SRC_DIR}/README.md)." >&2
  exit 1
fi

mkdir -p "${ROOT_DIR}/assets"

# Clean previous theme-owned SVGs while preserving Actions-baked metrics/snake SVGs
shopt -s nullglob
for file in "${ROOT_DIR}"/assets/*.svg; do
  name="$(basename "${file}")"
  if [[ "${name}" == metrics-*.svg || "${name}" == snake-*.svg ]]; then
    continue
  fi
  rm -f "${file}"
done

cp "${SRC_DIR}/README.md" "${ROOT_DIR}/README.md"

if [[ -d "${SRC_DIR}/assets" ]]; then
  for asset in "${SRC_DIR}"/assets/*; do
    [[ -f "${asset}" ]] && cp "${asset}" "${ROOT_DIR}/assets/"
  done
fi

echo "Switched profile theme to '${THEME}'."
echo
echo "Current git status:"
git -C "${ROOT_DIR}" status -s
echo
echo "Next steps:"
echo "  git add README.md assets/"
echo "  git commit -m \"feat(theme): switch profile to ${THEME}\""
echo "  git push origin main"
