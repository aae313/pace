#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"

repo_url='https://github.com/aae313/pace.git'

no_run=false
if [ "${1:-}" = '--no-run' ]; then
	no_run=true
	shift
fi

if [ "$#" -ne 0 ]; then
	printf '>> Aktualisieren und Fraktal starten: %s\n' "$0" >&2
	printf '>> Nur aktualisieren: %s --no-run\n' "$0" >&2
	exit 1
fi

hosts=$(awk '
	{ sub(/#.*/, "") }
	NF > 0 { print $1 }
' pace-hosts)
if [ -z "$hosts" ]; then
	echo 'pace-hosts enthält keine Geräte' >&2
	exit 1
fi

expected_commit=''
for host in $hosts; do
	echo ">> $host wird aktualisiert..."
	commit=$(
		ssh -o BatchMode=yes -o ConnectTimeout=10 "$host" \
			bash -s -- "$repo_url" <<-'REMOTE'
				set -eu
				repo_url=$1
				if [ ! -d ~/pace/.git ]; then
					git clone "$repo_url" ~/pace >&2
					cd ~/pace
				else
					cd ~/pace
					if [ "$(git remote get-url origin 2>/dev/null || true)" != "$repo_url" ]; then
						git remote set-url origin "$repo_url" >&2
						git fetch origin >&2
						git checkout -B main origin/main >&2
					else
						git pull --ff-only >&2
					fi
				fi
				commit=$(git rev-parse HEAD)
				test "$commit" = "$(git rev-parse '@{upstream}')"
				echo "$commit"
			REMOTE
	)
	if [ -n "$expected_commit" ] && [ "$commit" != "$expected_commit" ]; then
		echo "Abweichender Commit auf $host" >&2
		exit 1
	fi
	expected_commit=$commit
done

echo ">> Alle Geräte sind auf Commit $expected_commit"
if [ "$no_run" = false ]; then
	exec ./start-fractal.sh
fi
