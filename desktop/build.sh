#!/bin/bash
# Builds the Windows installer from Linux inside Windows (WSL): bash desktop/build.sh  ->  dist/Parallel-Lives-Setup-<version>.exe
# (On Windows itself, with Node installed: cd desktop && npm install && npm run build)
# Works in a cache folder, so that the packaging tools (about 300 MB) stay out of the project.
# The Windows program is the single-player version: nothing of the multiplayer one goes in.
set -e; G=$(cd "$(dirname "$0")/.." && pwd); B=${BUILD_DIR:-$HOME/.cache/parallel-lives-desktop}; mkdir -p "$B/desktop" "$B/bin" "$G/dist"
rsync -a --delete --exclude /.git --exclude /tools --exclude /dist --exclude /desktop --exclude '/[ACH]*.md' --exclude '/online*' --exclude /src/net --exclude /assets/people/you --exclude node_modules --exclude __pycache__ "$G/" "$B/game-src/"; rsync -a --exclude node_modules "$G/desktop/" "$B/desktop/"; cd "$B/desktop"
sed -i 's#"from": ".."#"from": "../game-src"#' package.json
[ -x node_modules/.bin/electron-builder ] || ELECTRON_SKIP_BINARY_DOWNLOAD=1 npm install --no-audit --no-fund
# the builder starts one small Windows program through "wine"; here Windows itself can run it
printf '#!/bin/bash\n[ "$1" = --version ] && { echo wine-11.0; exit; }\nexport WSLENV=__COMPAT_LAYER:$WSLENV; chmod +x "$1"; exec "$@"\n' > "$B/bin/wine"; chmod +x "$B/bin/wine"
sed -i 's#path.win32.join("Z:", uninstallerPath)#require("child_process").execFileSync("wslpath", ["-w", path.dirname(uninstallerPath)]).toString().trim() + "\\\\" + path.basename(uninstallerPath)#' node_modules/app-builder-lib/out/targets/nsis/NsisTarget.js
rm -f ../dist/*.exe; PATH="$B/bin:$PATH" npx electron-builder --win nsis --x64 --publish never
cp ../dist/Parallel-Lives-Setup-*.exe "$G/dist/"; ls -la "$G"/dist/*.exe
