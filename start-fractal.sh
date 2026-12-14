#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

termux=/data/data/com.termux/files
python=$(command -v python3)
fractal=pace/src/fractal/main.py
# Worker-Prozesse pro Smartphone; 0 = Anzahl der Kerne (nproc)
procs_per_phone=0
mpi=(mpirun)
if [[ -n ${PACE_MPI_RUNTIME:-} ]]; then
	runtime=$PACE_MPI_RUNTIME
	mpi=(env "LD_LIBRARY_PATH=$runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" "$runtime/bin/mpirun")
fi
if ! command -v "${mpi[-1]}" >/dev/null; then
	printf '>> Kompatibles mpirun zum PATH hinzufügen oder PACE_MPI_RUNTIME auf das Installationsverzeichnis setzen.\n' >&2
	exit 1
fi

mapfile -t ips < <(awk '{ sub(/#.*/, "") } NF && !seen[$1]++ { print $1 }' pace-hosts)
if ((${#ips[@]} == 0)); then
	printf '>> pace-hosts enthält keine Smartphones.\n' >&2
	exit 1
fi

hostfile=$(mktemp /tmp/pace-fractal-hosts.XXXXXXXX)
trap 'rm -f -- "$hostfile"' EXIT
# localhost führt nur Rang 0 aus (GUI und Verteilung), rechnet aber nicht.
printf 'localhost slots=1\n' >"$hostfile"

apps=(--host localhost -n 1 "$python" "$PWD/$fractal")
total_procs=0
for ip in "${ips[@]}"; do
	procs=$procs_per_phone
	if ((procs == 0)); then
		procs=$(ssh -o BatchMode=yes -o ConnectTimeout=10 "$ip" nproc) || {
			printf '>> Kernanzahl von %s konnte nicht ermittelt werden.\n' "$ip" >&2
			exit 1
		}
	fi
	printf '>> %s: %s Prozess(e)\n' "$ip" "$procs" >&2
	printf '%s slots=%s\n' "$ip" "$procs" >>"$hostfile"
	apps+=(: --host "$ip:$procs" -n "$procs" --wdir "$termux/home/pace"
		"$termux/home/pace-venv/bin/python" "$fractal")
	total_procs=$((total_procs + procs))
done

printf '>> Starte die Fraktalanzeige mit %s MPI-Prozess(en) auf den Smartphones...\n' "$total_procs" >&2
"${mpi[@]}" --hostfile "$hostfile" --prefix "$termux/usr" \
	--launch-agent "$termux/usr/bin/prted" --leave-session-attached \
	--bind-to none --mca pml ob1 --mca btl 'self,tcp' \
	--prtemca prte_if_exclude tun0 \
	--mca btl_tcp_if_include 192.168.2.0/24 \
	"${apps[@]}"
