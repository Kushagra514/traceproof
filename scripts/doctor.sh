#!/usr/bin/env bash
# Checks the tools TraceProof needs. Works on Linux and macOS (bash 3.2 safe). Changes nothing.
ok=0
chk() { # name, command, hint, [optional]
  if command -v "$2" >/dev/null 2>&1; then
    if [ "$2" = kubectl ]; then v=$(kubectl version --client 2>&1 | head -1); else v=$($2 --version 2>&1 | head -1); fi
    printf "  ok      %-10s %s\n" "$1" "$v"
  else
    printf "  MISSING %-10s %s\n" "$1" "$3"; [ "${4:-}" = optional ] || ok=1
  fi
}
echo "Platform: $(uname -sm)"
chk git git "install git"
chk docker docker "Docker Desktop (Mac) or docker engine (Linux)"
chk kind kind "brew install kind  |  https://kind.sigs.k8s.io/docs/user/quick-start/#installation"
chk kubectl kubectl "brew install kubectl  |  https://kubernetes.io/docs/tasks/tools/"
chk python3 python3 "Python 3.11 or newer"
chk node node "Node 20 or newer"
chk npm npm "comes with node"
chk gh gh "optional: brew install gh" optional
chk k8sgpt k8sgpt "optional: brew install k8sgpt" optional

py=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null)
python3 -c 'import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)' 2>/dev/null || { echo "  PROBLEM python is $py, need >= 3.11"; ok=1; }

if docker info >/dev/null 2>&1; then
  mem=$(docker info --format '{{.MemTotal}}' 2>/dev/null)
  echo "  docker memory: $((mem / 1024 / 1024 / 1024)) GB (need about 6 GB free for the cluster; on Mac raise it in Docker Desktop > Resources)"
  echo "  docker arch:   $(docker info --format '{{.Architecture}}' 2>/dev/null)"
else
  echo "  PROBLEM docker is installed but not running"; ok=1
fi
exit $ok
