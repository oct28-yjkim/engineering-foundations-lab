#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_cluster
[[ $(git -C "$MANIFESTS" rev-parse HEAD) == "$KCD_COMMIT" ]] || exit 1
umask 077
read -r -s -p 'Choose a local lab login password (12+ characters): ' password
printf '\n'
read -r -s -p 'Repeat password: ' repeated
printf '\n'
[[ ${#password} -ge 12 && "$password" == "$repeated" ]] || { echo 'Password mismatch or too short.' >&2; exit 1; }
password_hash=$(printf '%s\n' "$password" | htpasswd -niBC 12 '' | cut -d: -f2)
unset password repeated
cd "$MANIFESTS"
mkdir -p .lab
# A local overlay keeps the pinned upstream files intact.
cat > .lab/kustomization.yaml <<'EOF'
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../example
patches:
  - path: dex-password.yaml
EOF
printf 'apiVersion: v1\nkind: Secret\nmetadata:\n  name: dex-passwords\n  namespace: auth\nstringData:\n  DEX_USER_PASSWORD: "%s"\n' "$password_hash" > .lab/dex-password.yaml
unset password_hash
rendered=$(mktemp)
trap 'rm -f "$rendered"' EXIT
kustomize build .lab > "$rendered"
applied=false
for attempt in $(seq 1 30); do
  if k apply --server-side --force-conflicts -f "$rendered"; then
    applied=true
    break
  fi
  echo "Apply attempt $attempt/30 failed. Waiting for CRDs/webhooks..."
  sleep 20
done
[[ "$applied" == true ]] || { echo 'Install did not converge. See operations.md; do not retry indefinitely.' >&2; exit 1; }
# Re-read the Secret on a deliberate reinstall/password change as well.
k -n auth rollout restart deployment/dex
# Apply success means resources were accepted; readiness is a separate check.
bash "$LAB_ROOT/scripts/03-check.sh"
echo 'Login: user@example.com with your chosen password.'
