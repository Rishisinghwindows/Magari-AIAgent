# Magari AiGENT Chat - Manual CURL Commands

Copy and paste these commands one by one to test the chat flow.

## Setup

First, set the base URL:
```bash
export BASE_URL="http://localhost:8000/api/v1"
```

---

## Step 1: Login

Login as Admin:
```bash
export TOKEN=$(curl -s -X POST "$BASE_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@magari.com", "password": "magari123"}' | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

echo "Token: ${TOKEN:0:50}..."
```

---

## Demo 1: Knowledge Query

### Ask about products:
```bash
curl -s -X POST "$BASE_URL/chat/query" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What wood types are used in the premium sofa collection?"}' | python3 -m json.tool
```

### Ask about materials:
```bash
curl -s -X POST "$BASE_URL/chat/query" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What fabric options are available for upholstery?"}' | python3 -m json.tool
```

### Ask about SOPs:
```bash
curl -s -X POST "$BASE_URL/chat/query" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the assembly procedure for dining tables?"}' | python3 -m json.tool
```

---

## Demo 2: List Knowledge Documents

```bash
curl -s "$BASE_URL/knowledge/documents" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

### List brain stats:
```bash
curl -s "$BASE_URL/knowledge/brains" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

---

## Tips

1. **Reset conversation**: Just don't pass `conversationId` to start fresh
2. **See full response**: Pipe to `python3 -m json.tool`
