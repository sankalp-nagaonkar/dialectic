#!/bin/sh
# Run from a downloaded checkout. No sudo, global installs, or shell profile edits.
set -eu
umask 077
cd "$(dirname "$0")"
case "${1:-}" in
  -h|--help) echo 'Usage: ./Dialectic.command [--setup] [--research | --no-research] [--login] [--headless] [--check]'; exit 0 ;;
esac

node=v24.24.0
uv=0.14.0
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64)
    platform=darwin-arm64; target=aarch64-apple-darwin
    node_sha=a729e07b7a04780eaf657544ab0a6d6c25a64a06f835cbc4caf50d9fe4126e14
    uv_sha=9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1 ;;
  Darwin-x86_64)
    platform=darwin-x64; target=x86_64-apple-darwin
    node_sha=584e8ea7a28ae61bd74d550c23883026b6febf7c0def35588a0ff62128875272
    uv_sha=07fdb9ee2c47f75a690aa112499a47795d16f4d4c6003e1fb039d129a7f75f45 ;;
  Linux-x86_64)
    platform=linux-x64; target=x86_64-unknown-linux-gnu
    node_sha=dde10a3a9dc4b3a942ecd0aef322dd9ed3ad869eebe7988cfba8101efd6ea937
    uv_sha=5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9 ;;
  Linux-aarch64)
    platform=linux-arm64; target=aarch64-unknown-linux-gnu
    node_sha=b6f6681e3560e4d61ffbcd6686e25640624276f4b6b28015647bbeee0fb9a5a8
    uv_sha=8c02faed8eca1fba99194a9ee56c4795ff78d894bb28559cc2898257d7a88fef ;;
  *) echo 'Dialectic currently supports macOS and glibc Linux on ARM64 and x86-64.' >&2; exit 1 ;;
esac

mkdir -p .runtime
sha256() {
  if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi
}
install_archive() (
  dest=$1; url=$2; expected=$3
  [ ! -d "$dest" ] || exit 0
  echo "Preparing $(basename "$dest") for this folder…"
  temp=$(mktemp -d .runtime/download.XXXXXX)
  trap 'rm -rf "$temp"' EXIT
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 2 -o "$temp/download" "$url"
  digest=$(sha256 "$temp/download")
  if [ "${digest%% *}" != "$expected" ]; then echo "Checksum failed for $url. Stopping." >&2; exit 1; fi
  mkdir "$temp/files"
  tar -xzf "$temp/download" -C "$temp/files" --strip-components=1
  mv "$temp/files" "$dest"
)

node_dir=".runtime/node-$node-$platform"
uv_dir=".runtime/uv-$uv-$target"
install_archive "$node_dir" "https://nodejs.org/dist/$node/node-$node-$platform.tar.gz" "$node_sha"
install_archive "$uv_dir" "https://github.com/astral-sh/uv/releases/download/$uv/uv-$target.tar.gz" "$uv_sha"
export PATH="$PWD/$node_dir/bin:$PATH"
lock=$(sha256 package-lock.json)
if [ ! -x node_modules/.bin/pi ] || [ ! -f "node_modules/.dialectic-${lock%% *}" ]; then
  echo 'Installing Pi locally…'
  npm ci --ignore-scripts --no-fund --no-audit --no-progress --no-update-notifier
  touch "node_modules/.dialectic-${lock%% *}"
fi
if [ ! -x .venv/bin/chainlit ]; then echo 'Setting up the browser interface and research tools…'; fi
export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
"$uv_dir/uv" sync --frozen --python 3.12 --no-dev --quiet
export PATH="$PWD/.venv/bin:$PATH"
exec .venv/bin/python launch.py "$@"
