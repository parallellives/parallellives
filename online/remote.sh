#!/bin/bash
# The multiplayer server on a computer of its own, so that this one can be off: any Linux machine you can reach with ssh, for example a free one at Oracle.
#   bash online/remote.sh use ubuntu@1.2.3.4 [key file]   remember which machine
#   bash online/remote.sh setup      puts Node, cloudflared and the service there (once)
#   bash online/remote.sh push       sends the game's code; players get it when they reload. Run it after every change
#   bash online/remote.sh players    moves players, saves, chats and keys there (asks first; stop the server here before)
#   bash online/remote.sh start | stop | status | log
#   bash online/remote.sh back       fetches a copy of the players' data into ~/parallellives-backup, if anything is new
#   bash online/remote.sh auto on | off   does that by itself (cron): a minute after this Linux starts and every six hours
# Maps, pictures and sounds do not go there: those are on the site (online/publish.mjs). No port has to be opened but ssh.
# Only one server may run at a time, here or there: the site sends players to the one that was started last.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); conf=${PARALLELLIVES_REMOTE:-$HOME/.config/parallellives-remote}; NODE=v22.23.0; what=${1:-help}; DATA=${PARALLELLIVES_DATA:-$here/online/data}
die() { echo "$*" >&2; exit 1; }
if [ "$what" = use ]; then [ -n "${2:-}" ] || die "Which machine? bash online/remote.sh use ubuntu@1.2.3.4 [key file]"; [ -z "${3:-}" ] || [ -f "$3" ] || die "There is no key file $3"; mkdir -p "$(dirname "$conf")"; printf '%s\n%s\n' "$2" "${3:-}" > "$conf"; chmod 600 "$conf"; echo "From now on: $2"; exit; fi
case $what in setup|push|players|start|stop|status|log|back|auto) ;; *) sed -n '2,/^set /{/^#/p}' "$0" | cut -c3-; exit ;; esac
[ -f "$conf" ] || die "First: bash online/remote.sh use ubuntu@1.2.3.4 [key file]"
{ read -r host; read -r key || true; } < "$conf"; S=(ssh -o ConnectTimeout=15 -o ServerAliveInterval=15); [ -z "$key" ] || S+=(-i "$key" -o IdentitiesOnly=yes); on() { "${S[@]}" "$host" "$@" < /dev/null; }; copy() { rsync -az -e "${S[*]}" "$@"; }
unit='systemctl --user'; env='export XDG_RUNTIME_DIR=/run/user/$(id -u);'
case $what in
setup)
  "${S[@]}" "$host" bash -s "$NODE" <<'THERE'
set -euo pipefail; v=$1; mkdir -p ~/parallellives/online ~/.local/bin ~/.config/systemd/user; case $(uname -m) in aarch64|arm64) n=arm64; c=arm64 ;; x86_64) n=x64; c=amd64 ;; *) echo "This kind of processor is not known here: $(uname -m)" >&2; exit 1 ;; esac
if [ "$(~/.local/node/bin/node -v 2>/dev/null)" != "$v" ]; then t=$(mktemp -d); f=node-$v-linux-$n.tar.gz; curl -fsSL -o "$t/$f" "https://nodejs.org/dist/$v/$f"; curl -fsSL -o "$t/sums" "https://nodejs.org/dist/$v/SHASUMS256.txt"; (cd "$t" && grep " $f\$" sums | sha256sum -c --quiet -); rm -rf ~/.local/node; mkdir -p ~/.local/node; tar -xzf "$t/$f" -C ~/.local/node --strip-components=1; rm -rf "$t"; fi
[ -x ~/.local/bin/cloudflared ] || { curl -fsSL -o ~/.local/bin/cloudflared.new "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$c"; chmod +x ~/.local/bin/cloudflared.new; ~/.local/bin/cloudflared.new --version >/dev/null; mv ~/.local/bin/cloudflared.new ~/.local/bin/cloudflared; }
cat > ~/.config/systemd/user/parallellives.service <<'UNIT'
[Unit]
Description=Parallel Lives, multiplayer server
StartLimitIntervalSec=0
[Service]
WorkingDirectory=%h/parallellives
Environment=CLOUDFLARED=%h/.local/bin/cloudflared
ExecStart=%h/.local/node/bin/node online/server.mjs --public
Restart=always
RestartSec=10
TimeoutStopSec=15
[Install]
WantedBy=default.target
UNIT
echo "Node $(~/.local/node/bin/node -v), $(~/.local/bin/cloudflared --version | head -1)"
THERE
  on 'sudo -n loginctl enable-linger "$(id -un)" 2>/dev/null || loginctl enable-linger' || echo "It will not start by itself after a restart of that machine: run there: sudo loginctl enable-linger \$USER"
  on "$env $unit daemon-reload && $unit enable parallellives" || die "The service could not be set up."; echo "Ready. Next: push, then players, then start." ;;
push)
  [ -z "$(git -C "$here" status --porcelain -- src content online online.html vendor 2>/dev/null)" ] || echo "Note: this sends changes that are not committed yet."
  copy --chmod=D755,F644 --delete --delete-after "$here/src" "$here/content" "$here/vendor" "$host:parallellives/"; copy --chmod=D755,F644 --delete --exclude=/data --exclude=/site --exclude=/remote.sh --exclude=/publish.mjs --exclude=/check.mjs "$here/online/" "$host:parallellives/online/"; copy --chmod=F644 "$here/online.html" "$here/online.css" "$here/style.css" "$here/icon.svg" "$host:parallellives/"
  # the code is read afresh by itself; what runs the server only after a restart
  sum=$(cd "$here/online" && cat accounts.mjs chat.mjs hub.mjs public.mjs server.mjs | sha256sum | cut -c1-16); if [ "$(on 'cat ~/parallellives/.running 2>/dev/null' || true)" != "$sum" ]; then on "echo $sum > ~/parallellives/.running; $env ! $unit is-active -q parallellives || $unit restart parallellives"; echo "Sent. The server itself has changed: started again, if it was running."; else echo "Sent. Players get it when they reload the page."; fi ;;
players)
  if curl -s -m 2 -o /dev/null "http://localhost:${PORT:-8092}/"; then die "The server is still running on this computer. Stop it first (Ctrl+C there), or what happens now would be lost."; fi
  newer=$(ls -1d "$HOME"/parallellives-backup/[0-9]*-[0-9]* 2>/dev/null | tail -1 || true); if [ -z "${PARALLELLIVES_DATA:-}" ] && [ -n "$newer" ]; then die "The players' data in this folder is old: they have played on the server machine since. The newest copy: PARALLELLIVES_DATA=$newer bash online/remote.sh players"; fi
  [ -f "$DATA/settings.json" ] || die "There is no settings.json in $DATA"; [ -f "$DATA/users.json" ] || echo "No players yet: the first ones make their characters there."; if on "$env $unit is-active -q parallellives"; then die "The server is running there. First: bash online/remote.sh stop"; fi
  there=$(on 'test -f ~/parallellives/online/data/users.json && echo yes || true'); echo "This copies all players, saves, chats, the passkey and the admin's name and password to $host."; [ -z "$there" ] || echo "There are players there already. They are kept in ~/parallellives/data-before-... and replaced."
  read -r -p "Type yes to go on: " a; [ "$a" = yes ] || die "Nothing was done."; [ -z "$there" ] || on 'cp -a ~/parallellives/online/data ~/parallellives/data-before-$(date +%Y%m%d-%H%M%S)'
  on 'mkdir -p ~/parallellives/online/data && chmod 700 ~/parallellives/online/data'; copy --chmod=D700,F600 --delete "$DATA/" "$host:parallellives/online/data/"; echo "Done. The copy on this computer stays as it is." ;;
start) on 'test -f ~/parallellives/online/server.mjs' || die "First: bash online/remote.sh push"; on 'test -f ~/parallellives/online/data/settings.json' || die "First: bash online/remote.sh players (without them it would begin with a new passkey and no players)"; on "$env $unit start parallellives"; echo "Started. See: bash online/remote.sh log" ;;
stop) on "$env $unit stop parallellives"; echo "Stopped." ;;
status) on "$env $unit is-active parallellives || true; free -m | sed -n 1,2p; df -h ~ | tail -1; uptime" ;;
log) on "$env journalctl --user -u parallellives -n 40 --no-pager" ;;
back)
  # first beside the others: only a whole, readable copy counts, and only if it is different from the last one. The newest 60 stay
  b=${PARALLELLIVES_BACKUP:-$HOME/parallellives-backup}; mkdir -p "$b"; chmod 700 "$b"; exec 9> "$b/.lock"; flock -n 9 || die "Another copy is being made right now."; S+=(-o BatchMode=yes); new=$b/.new; rm -rf "$new"; mkdir "$new"
  copy --exclude='*.new' "$host:parallellives/online/data/" "$new/" || { rm -rf "$new"; die "$(date '+%F %R') The server could not be reached, or the copy broke off. The older copies are still there."; }
  python3 -I - "$new" <<'CHECK' || { rm -rf "$new"; die "$(date '+%F %R') What came back is not whole. The older copies are still there."; }
import json, pathlib, sys
d = pathlib.Path(sys.argv[1]); u = d / 'users.json'; assert json.loads((d / 'settings.json').read_text())['passkey'] and (not u.exists() or isinstance(json.loads(u.read_text())['users'], list)); [json.loads(f.read_text()) for f in d.rglob('*.json')]
CHECK
  last=$(ls -1 "$b" | grep -E '^[0-9]{8}-[0-9]{6}$' | tail -1 || true); if [ -n "$last" ] && diff -rq "$new" "$b/$last" > /dev/null; then rm -rf "$new"; echo "$(date '+%F %R') Nothing new since $last"; exit; fi
  d=$(date +%Y%m%d-%H%M%S); mv "$new" "$b/$d"; echo "$(date '+%F %R') Copied to $b/$d"; ls -1 "$b" | grep -E '^[0-9]{8}-[0-9]{6}$' | head -n -60 | while read -r o; do rm -rf "${b:?}/$o"; done ;;
auto)
  me="bash '$here/online/remote.sh' back"; log='"$HOME/parallellives-backup/log.txt"'; mark='# parallellives-backup'; old=$(crontab -l 2>/dev/null | grep -vF "$mark" || true)
  case ${2:-} in
  on) mkdir -p "$HOME/parallellives-backup"; chmod 700 "$HOME/parallellives-backup"; printf '%s\n' ${old:+"$old"} "@reboot sleep 60; $me >> $log 2>&1 $mark" "17 */6 * * * $me >> $log 2>&1 $mark" | crontab -; echo "On: a minute after this Linux starts and every six hours. See ~/parallellives-backup/log.txt" ;;
  off) if [ -n "$old" ]; then printf '%s\n' "$old" | crontab -; else crontab -r 2>/dev/null || true; fi; echo "Off. The copies stay." ;;
  *) crontab -l 2>/dev/null | grep -F "$mark" || echo "Off." ;; esac ;;
esac
