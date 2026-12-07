#!/usr/bin/env bash
# redis-cart is hardened with requirepass (password rotation done on the server side only); cartservice has no password, so its Redis commands fail with NOAUTH.
set -euo pipefail
kubectl patch deploy redis-cart -p '{"spec":{"template":{"spec":{"containers":[{"name":"redis","args":["redis-server","--requirepass","s3cr3t-rotated"]}]}}}}'
