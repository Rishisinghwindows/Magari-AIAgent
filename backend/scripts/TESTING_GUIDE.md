# Magari AiGENT Chat Testing Guide

## Quick Start

1. **Start Backend**: `cd backend && source venv/bin/activate && uvicorn app.main:app --reload`
2. **Start Frontend**: `cd frontend && npm run dev`
3. **Open Browser**: http://localhost:3000

## Test Users

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@magari.com | magari123 |
| Leadership | rishi@magari.com | magari123 |
| Design | designer@magari.com | magari123 |
| Sales | sales@magari.com | magari123 |
| Operations | ops@magari.com | magari123 |

## Manual Test Scenarios

### Test 1: Knowledge Query (Happy Path)

**Steps:**
1. Login as Sales user
2. Type: "What wood types do you use for dining tables?"
3. **Expected:** AI response with citations from the materials brain
4. Type: "What are the dimensions of the premium sofa?"
5. **Expected:** AI response with product catalog citations

### Test 2: Document Upload

**Steps:**
1. Login as Admin
2. Navigate to Knowledge Base
3. Upload a PDF document
4. Select brain category (e.g., "Product")
5. **Expected:** Document appears in list with "Processing" status
6. **Expected:** Status changes to "Ready" after processing

### Test 3: Brain-Specific Query

**Steps:**
1. Login as Design user
2. Type: "Show me ergonomic guidelines for office chairs"
3. **Expected:** Response draws from ergonomics brain
4. Type: "What are the current interior design trends?"
5. **Expected:** Response draws from design brain

## API Test Scripts

Run from `backend/` directory:

```bash
source venv/bin/activate
python scripts/test_chat_simple.py all
python scripts/test_chat_flow.py
```
