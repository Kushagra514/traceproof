#!/usr/bin/env bash
# Keep the shop (8080) and Jaeger (16686) reachable from this laptop. Restarts a forward if it dies (e.g. after reset.sh).
# Run once in its own terminal before a demo:  ./scripts/port-forwards.sh
fwd(){ while true; do kubectl port-forward "$1" "$2" >/dev/null 2>&1; sleep 2; done; }
fwd svc/frontend 8080:80 &
fwd svc/jaeger 16686:16686 &
echo "Shop: http://localhost:8080   Jaeger: http://localhost:16686   (Ctrl+C to stop)"
wait
