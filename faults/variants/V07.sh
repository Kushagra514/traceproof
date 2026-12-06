#!/usr/bin/env bash
# paymentservice exits at start
set -euo pipefail
kubectl patch deploy paymentservice --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/command","value":["sh","-c","exit 3"]}]'
