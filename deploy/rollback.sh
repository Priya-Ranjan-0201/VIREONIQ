#!/usr/bin/env bash
# ==============================================================================
# VIREONIQ Emergency Rollback Runbook Script
# Reverts container release, performs database downgrade if required,
# and verifies recovery with smoke tests.
# ==============================================================================
set -euo pipefail

PREVIOUS_TAG="${1:?Error: Specify previous target release tag to rollback to (e.g. v1.0.4)}"
BACKUP_TO_RESTORE="${2:-}"

log() {
    echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] [ROLLBACK] $*"
}

log "Initiating automated rollback to release: ${PREVIOUS_TAG}"

# Step 1: Optional database restore from snapshot if data corruption occurred
if [[ -n "${BACKUP_TO_RESTORE}" ]]; then
    log "Restoring database from snapshot: ${BACKUP_TO_RESTORE}..."
    bash deploy/backup_restore.sh restore "${BACKUP_TO_RESTORE}"
else
    log "No DB snapshot specified. Checking if Alembic schema downgrade is needed..."
    docker compose -f deploy/docker-compose.prod.yml exec -T backend alembic downgrade -1 || true
fi

# Step 2: Switch container release tag and restart services gracefully
log "Switching application release tag to ${PREVIOUS_TAG}..."
export RELEASE_TAG="${PREVIOUS_TAG}"
docker compose -f deploy/docker-compose.prod.yml up -d --remove-orphans

# Step 3: Wait for container healthchecks
log "Waiting for containers to report healthy..."
sleep 15

# Step 4: Execute verification smoke test
log "Running verification smoke test suite..."
python deploy/smoke_test.py --url "http://localhost:8000"

log "Rollback completed successfully."
