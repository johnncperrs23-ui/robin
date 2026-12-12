#!/data/data/com.termux/files/usr/bin/bash
# Repairs compiled Python packages that fail to load on Termux with
# "dlopen failed: cannot locate symbol Py..." and checks the result.
# Run from the robin folder:  bash termux/fix.sh
set -u
cd "$(dirname "$0")/.." || exit 1

PY=.venv/bin/python
[ -x "$PY" ] || { echo "No .venv here. Create it first: python -m venv .venv"; exit 1; }
SITE=$("$PY" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')
LIBPY=$("$PY" -c 'import sys; print(f"libpython{sys.version_info[0]}.{sys.version_info[1]}.so")')

# 1. Link compiled modules to libpython, if patchelf works on this device.
if command -v patchelf >/dev/null && patchelf --version >/dev/null 2>&1; then
  echo "[*] Linking compiled modules to $LIBPY..."
  find "$SITE" -name '*.so' | while read -r so; do
    patchelf --print-needed "$so" 2>/dev/null | grep -qx "$LIBPY" || patchelf --add-needed "$LIBPY" "$so" 2>/dev/null
  done
else
  echo "[!] patchelf is missing or broken. Try: pkg upgrade && pkg install patchelf"
fi

# 2. If uuid_utils still won't load, swap in the plain-Python version.
if ! "$PY" -c 'import uuid_utils.compat' 2>/dev/null; then
  echo "[*] Replacing uuid_utils with the plain-Python version..."
  rm -rf "$SITE/uuid_utils"
  cp -r termux/uuid_utils "$SITE/uuid_utils"
fi

# 3. Report anything that still fails.
echo "[*] Checking packages..."
FAILED=0
for mod in uuid_utils.compat pydantic_core jiter tiktoken rpds yaml charset_normalizer \
           xxhash zstandard regex websockets cryptography.hazmat.bindings._rust; do
  if out=$("$PY" -c "import $mod" 2>&1); then
    echo "  ok      $mod"
  elif echo "$out" | grep -q "No module named"; then
    echo "  absent  $mod"
  else
    echo "  BROKEN  $mod: $(echo "$out" | tail -1)"
    FAILED=1
  fi
done

if "$PY" -c 'import robin_cli' 2>/dev/null; then
  echo "[+] Robin loads. Next: .venv/bin/python robin_cli.py --list-models"
else
  echo "[-] Robin still doesn't load:"
  "$PY" -c 'import robin_cli' 2>&1 | tail -3
  FAILED=1
fi
exit $FAILED
