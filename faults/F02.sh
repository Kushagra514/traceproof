#!/usr/bin/env bash
# F2 emailservice exits at start -> CrashLoopBackOff
set -euo pipefail
kubectl patch deploy emailservice --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/command","value":["python","-c","import sys;sys.exit(1)"]}]'
echo "F02 injected at $(date -u +%H:%M:%SZ)"
