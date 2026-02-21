#!/usr/bin/env bash

set -u

BASE_URL="${BASE_URL:-http://localhost:8080}"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

HAS_JQ=0
if command -v jq >/dev/null 2>&1; then
    HAS_JQ=1
fi

PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
fi

if [ "$HAS_JQ" -eq 0 ] && [ -z "$PYTHON_BIN" ]; then
    echo -e "${RED}[ERROR] Neither 'jq' nor Python is installed. Install one to run this script.${NC}"
    exit 1
fi

json_get() {
    local json="$1"
    local path="$2"

    if [ "$HAS_JQ" -eq 1 ]; then
        printf '%s' "$json" | jq -r "$path"
        return
    fi

    JSON_INPUT="$json" "$PYTHON_BIN" - "$path" <<'PY'
import json
import os
import sys

path = sys.argv[1].lstrip('.')

try:
    data = json.loads(os.environ.get('JSON_INPUT', ''))
except Exception:
    print('null')
    raise SystemExit(0)

value = data
for part in [p for p in path.split('.') if p]:
    if isinstance(value, dict):
        value = value.get(part)
    else:
        value = None
        break

if value is None:
    print('null')
elif isinstance(value, (dict, list)):
    print(json.dumps(value))
else:
    print(value)
PY
}

print_json() {
    local json="$1"

    if [ "$HAS_JQ" -eq 1 ]; then
        printf '%s' "$json" | jq .
        return
    fi

    printf '%s' "$json" | "$PYTHON_BIN" -m json.tool 2>/dev/null || printf '%s\n' "$json"
}

print_sources() {
    local json="$1"

    if [ "$HAS_JQ" -eq 1 ]; then
        printf '%s' "$json" | jq -r '.data.sources[]? | "  - \(.documentName) (score: \(.relevanceScore))"'
        return
    fi

    JSON_INPUT="$json" "$PYTHON_BIN" - <<'PY'
import json
import os
import sys

try:
    payload = json.loads(os.environ.get('JSON_INPUT', ''))
except Exception:
    raise SystemExit(0)

sources = ((payload.get('data') or {}).get('sources') or [])
for source in sources:
    name = source.get('documentName', 'unknown')
    score = source.get('relevanceScore', 'n/a')
    print(f"  - {name} (score: {score})")
PY
}

echo "======================================"
echo "Custom AI - Complete API Test"
echo "======================================"
echo ""

# 1. Health Check
echo "1. Health Check"
echo "----------------"
HEALTH=$(curl -s "$BASE_URL/actuator/health")
if echo "$HEALTH" | grep -q "UP"; then
    echo -e "${GREEN}[OK] System is UP${NC}"
else
    echo -e "${RED}[FAIL] System is DOWN${NC}"
    print_json "$HEALTH"
    exit 1
fi
echo ""

# 2. Register User
echo "2. Registering User"
echo "-------------------"
TS=$(date +%s)
REGISTER_RESPONSE=$(curl -s -X POST "$BASE_URL/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"testuser${TS}\",\"email\":\"test${TS}@example.com\",\"password\":\"testpass123\"}")

TOKEN=$(json_get "$REGISTER_RESPONSE" '.data.token')

if [ "$TOKEN" != "null" ] && [ -n "$TOKEN" ]; then
    echo -e "${GREEN}[OK] User registered successfully${NC}"
    echo "Token: ${TOKEN:0:20}..."
else
    echo -e "${RED}[FAIL] Registration failed${NC}"
    print_json "$REGISTER_RESPONSE"
    exit 1
fi
echo ""

# 3. Create test document
echo "3. Creating Test Document"
echo "-------------------------"
echo "Artificial Intelligence is the simulation of human intelligence by machines." > test-doc.txt
echo -e "${GREEN}[OK] Document created: test-doc.txt${NC}"
echo ""

# 4. Upload Document
echo "4. Uploading Document"
echo "---------------------"
UPLOAD_RESPONSE=$(curl -s -X POST "$BASE_URL/api/v1/documents/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test-doc.txt")

DOC_ID=$(json_get "$UPLOAD_RESPONSE" '.data.id')

if [ "$DOC_ID" != "null" ] && [ -n "$DOC_ID" ]; then
    echo -e "${GREEN}[OK] Document uploaded${NC}"
    echo "Document ID: $DOC_ID"
else
    echo -e "${RED}[FAIL] Upload failed${NC}"
    print_json "$UPLOAD_RESPONSE"
    rm -f test-doc.txt
    exit 1
fi
echo ""

# 5. Wait for processing
echo "5. Waiting for Document Processing"
echo "-----------------------------------"
echo -n "Processing"

PROCESSED=0
for i in $(seq 1 30); do
    sleep 1
    echo -n "."

    STATUS_RESPONSE=$(curl -s -X GET "$BASE_URL/api/v1/documents/$DOC_ID" \
      -H "Authorization: Bearer $TOKEN")
    STATUS=$(json_get "$STATUS_RESPONSE" '.data.status')

    if [ "$STATUS" = "COMPLETED" ]; then
        PROCESSED=1
        break
    fi
done

echo ""
if [ "$PROCESSED" -eq 1 ]; then
    echo -e "${GREEN}[OK] Document processed successfully${NC}"
else
    echo -e "${YELLOW}[WARN] Document is not COMPLETED yet (status: ${STATUS:-unknown})${NC}"
fi
echo ""

# 6. List Documents
echo "6. Listing Documents"
echo "--------------------"
DOCS=$(curl -s -X GET "$BASE_URL/api/v1/documents?page=0&size=10" \
  -H "Authorization: Bearer $TOKEN")
DOC_COUNT=$(json_get "$DOCS" '.data.totalElements')
echo -e "${GREEN}[OK] Total documents: $DOC_COUNT${NC}"
echo ""

# 7. Chat Query
echo "7. Sending Chat Query"
echo "---------------------"
CHAT_RESPONSE=$(curl -s -X POST "$BASE_URL/api/v1/chat" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "message": "What is Artificial Intelligence?",
    "temperature": 0.7
  }')

CHAT_TEXT=$(json_get "$CHAT_RESPONSE" '.data.response')

if [ "$CHAT_TEXT" != "null" ] && [ -n "$CHAT_TEXT" ]; then
    echo -e "${GREEN}[OK] Chat successful${NC}"
    echo "Response: ${CHAT_TEXT:0:100}..."
    echo ""
    echo "Sources:"
    print_sources "$CHAT_RESPONSE"
else
    echo -e "${YELLOW}[WARN] Chat returned no response from knowledge base${NC}"
    print_json "$CHAT_RESPONSE"
fi
echo ""

# 8. System Stats
echo "8. System Statistics"
echo "--------------------"
METRICS=$(curl -s "$BASE_URL/actuator/metrics")
if [ "$HAS_JQ" -eq 1 ]; then
    printf '%s' "$METRICS" | jq '{available: true, metricCount: (.names | length)}' 2>/dev/null || \
        echo "Metrics available at: $BASE_URL/actuator/metrics"
else
    echo "Metrics available at: $BASE_URL/actuator/metrics"
fi
echo ""

# Cleanup
rm -f test-doc.txt

echo "======================================"
echo -e "${GREEN}All Tests Completed!${NC}"
echo "======================================"
echo ""
echo "Access Points:"
echo "  - Swagger UI:  http://localhost:8080/swagger-ui/index.html"
echo "  - Python Docs: http://localhost:8000/docs"
echo "  - Metrics:     http://localhost:8080/actuator/prometheus"
echo ""
