#!/usr/bin/env bash
# Publiserer index.html, diy.html (med diy-11.jpg, og Gerber-filene og KiCad-bildene fra kicad/produksjon), index.php, .htaccess og delingsbildene til advent.teinum.no med SSH og rsync.
# Bygget på deploy-cpanel.sh fra fly.teinum.no. Kjøres av GitHub Actions med CPANEL_* fra secrets.
set -Eeuo pipefail
fail() { printf 'Deployment error: %s\n' "$*" >&2; exit 1; }
mode=${1:---dry-run}
[[ $# -le 1 && ( "$mode" == --dry-run || "$mode" == --deploy ) ]] || fail 'Usage: deploy-cpanel.sh [--dry-run|--deploy]'
script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
site_dir=$script_dir/..
for name in CPANEL_HOST CPANEL_USERNAME CPANEL_DEPLOY_PATH CPANEL_SSH_KEY CPANEL_SSH_KNOWN_HOSTS; do
  [[ -n "${!name:-}" ]] || fail "Set $name in GitHub Actions secrets."
done
host=$CPANEL_HOST
user=$CPANEL_USERNAME
port=${CPANEL_PORT:-22}
destination=$CPANEL_DEPLOY_PATH
[[ "$host" =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]] || fail 'CPANEL_HOST must be a plain hostname.'
[[ "$user" =~ ^[A-Za-z0-9_][A-Za-z0-9_-]*$ ]] || fail 'CPANEL_USERNAME must be an SSH account username.'
[[ "$port" =~ ^[0-9]{1,5}$ ]] || fail 'Invalid SSH port.'
while [[ "$destination" == */ ]]; do destination=${destination%/}; done
[[ "$destination" =~ ^/([A-Za-z0-9_-][A-Za-z0-9._-]*/)+advent\.teinum\.no$ ]] || fail 'Use the absolute document root ending in /advent.teinum.no.'
for f in kicad/produksjon/adv2b-gerber.zip kicad/produksjon/kort-topp.png kicad/produksjon/kort-3d.png kicad/produksjon/kort-bunn.png index.html diy.html diy-11.jpg index.php .htaccess og-xx.png og-00.png og-01.png og-10.png og-11.png; do [[ -s "$site_dir/$f" ]] || fail "$f is missing."; done

umask 077
ssh_dir=$(mktemp -d "${TMPDIR:-/tmp}/advent-deploy.XXXXXXXX")
agent_started=false
cleanup() {
  if [[ "$agent_started" == true ]]; then ssh-agent -k >/dev/null 2>&1 || true; fi
  rm -rf -- "$ssh_dir"
}
trap cleanup EXIT
printf '%s\n' "$CPANEL_SSH_KEY" | tr -d '\r' > "$ssh_dir/id"
printf '%s\n' "$CPANEL_SSH_KNOWN_HOSTS" | tr -d '\r' > "$ssh_dir/known_hosts"
lookup=$host
if ((10#$port != 22)); then lookup="[$host]:$port"; fi
ssh-keygen -F "$lookup" -f "$ssh_dir/known_hosts" >/dev/null || fail 'No host key entry for the configured SSH host and port.'
cat > "$ssh_dir/askpass" <<'ASKPASS'
#!/usr/bin/env bash
marker="${0%/*}/asked"
[[ ! -e "$marker" ]] || exit 1
: > "$marker"
printf '%s\n' "${CPANEL_PASSWORD:-}"
ASKPASS
chmod 700 "$ssh_dir/askpass"
eval "$(ssh-agent -a "$ssh_dir/agent.sock" -s)" >/dev/null || fail 'Unable to start SSH agent.'
agent_started=true
export CPANEL_PASSWORD=${CPANEL_PASSWORD:-}
SSH_ASKPASS="$ssh_dir/askpass" SSH_ASKPASS_REQUIRE=force DISPLAY=advent:0 \
  ssh-add "$ssh_dir/id" </dev/null >/dev/null 2>&1 || fail 'Unable to load the SSH key. Check key format and passphrase.'
unset CPANEL_SSH_KEY CPANEL_PASSWORD
cat > "$ssh_dir/config" <<CONFIG
Host advent-deploy
  HostName $host
  User $user
  Port $port
  UserKnownHostsFile "$ssh_dir/known_hosts"
  GlobalKnownHostsFile /dev/null
  StrictHostKeyChecking yes
  BatchMode yes
  ConnectTimeout 20
CONFIG

# Domenet må være opprettet i cPanel på forhånd. Lag aldri en dokumentrot herfra.
resolved=$(ssh -n -F "$ssh_dir/config" advent-deploy \
  "command -v rsync >/dev/null && test -d '$destination' && test ! -L '$destination' && test -w '$destination' &&
   (cd -- '$destination' && pwd -P)") || fail 'The document root must exist, be writable and support rsync.'
[[ "$resolved" == "$destination" ]] || fail 'The canonical document root differs from the configured destination.'

options=(-z --chmod=Fu=rw,Fgo=r --no-perms --no-owner --no-group --itemize-changes -e "ssh -F $ssh_dir/config")
[[ "$mode" == --deploy ]] || options+=(--dry-run)
# Bildene først, så siden aldri peker på et bilde som ikke er lastet opp. .htaccess sist:
# før den er på plass svarer index.html som før.
rsync "${options[@]}" -- "$site_dir"/og-*.png "$site_dir"/diy-*.jpg "$site_dir"/kicad/produksjon/adv2b-gerber.zip "$site_dir"/kicad/produksjon/kort-topp.png "$site_dir"/kicad/produksjon/kort-3d.png "$site_dir"/kicad/produksjon/kort-bunn.png "advent-deploy:$destination/"
# Cloudflare holder på bilder og zip i fire timer. Hver fil får derfor sjekksummen sin som ?v= i diy.html,
# så adressen endrer seg når innholdet gjør det. diy.html i repoet har rene filnavn.
diy=$ssh_dir/diy.html
cp -- "$site_dir/diy.html" "$diy"
for f in diy-11.jpg kicad/produksjon/adv2b-gerber.zip kicad/produksjon/kort-topp.png kicad/produksjon/kort-3d.png kicad/produksjon/kort-bunn.png; do
  name=${f##*/}
  sum=$(cksum < "$site_dir/$f"); sum=${sum%% *}
  grep -q -- "$name\"" "$diy" || fail "diy.html does not reference $name."
  sed -i.bak "s/${name//./\\.}\"/$name?v=$sum\"/g" "$diy"
done
rm -f -- "$diy.bak"
for f in index.html diy.html index.php .htaccess; do
  src=$site_dir/$f
  [[ "$f" == diy.html ]] && src=$diy
  rsync "${options[@]}" -- "$src" "advent-deploy:$destination/$f"
done
[[ "$mode" == --deploy ]] && printf 'Published to https://advent.teinum.no/\n' || printf 'Dry run complete; nothing published.\n'
