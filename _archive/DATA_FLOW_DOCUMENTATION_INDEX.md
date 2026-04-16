# Data Flow Documentation Index

## Overview
This index guides you through all documentation about how data flows through your SOC platform, from Wazuh alerts to the frontend pages.

---

## 📋 Quick Start (Start Here!)

### For a Quick Overview
1. Read: **QUICK_REFERENCE_CARD.md** (2 min read)
   - Current system status
   - All 12 pages and their data
   - Quick test commands
   - Troubleshooting guide

### For Understanding Data Flow
1. Read: **DATA_FLOW_COMPLETE_GUIDE.md** (10 min read)
   - Architecture overview
   - Page-by-page data flow
   - Data consistency rules
   - Verification steps

### For Seeing What You Should See
1. Read: **EXPECTED_PAGE_DISPLAYS.md** (15 min read)
   - What each page should display
   - Expected values for each page
   - How to test each page
   - What to do if something is wrong

---

## 📚 Complete Documentation Set

### 1. QUICK_REFERENCE_CARD.md
**Purpose**: Quick lookup reference
**Read Time**: 2 minutes
**Contains**:
- Current system status
- All 12 pages and their endpoints
- Quick test commands
- Data consistency checklist
- Expected values
- Troubleshooting quick guide
- File locations
- Common tasks

**When to Use**: When you need a quick answer or reference

---

### 2. DATA_FLOW_COMPLETE_GUIDE.md
**Purpose**: Comprehensive understanding of data flow
**Read Time**: 10 minutes
**Contains**:
- Executive summary
- Data flow architecture diagram
- Page-by-page data flow (all 12 pages)
- Data consistency verification rules
- How to verify data is correct
- Troubleshooting guide
- Summary

**When to Use**: When you want to understand the complete system

---

### 3. EXPECTED_PAGE_DISPLAYS.md
**Purpose**: Know exactly what you should see on each page
**Read Time**: 15 minutes
**Contains**:
- Current system state
- What each page should display (with examples)
- Expected values for each page
- How to test each page
- How to create test incidents
- Data consistency verification
- Summary

**When to Use**: When you want to verify pages are displaying correctly

---

### 4. DATA_FLOW_VERIFICATION_GUIDE.md
**Purpose**: Detailed guide to verifying data is correct
**Read Time**: 10 minutes
**Contains**:
- Overview of all 12 pages
- What each page should show
- Data sources for each page
- Expected responses
- Verification steps for each page
- Data consistency rules
- Troubleshooting checklist
- Quick test commands

**When to Use**: When you need to verify data is correct

---

### 5. PAGE_DATA_FLOW_VISUAL.md
**Purpose**: Visual diagrams of data flow for each page
**Read Time**: 5 minutes
**Contains**:
- Visual diagrams for each page
- Data flow arrows showing where data comes from
- Backend endpoints for each page
- Data consistency check diagram
- Summary

**When to Use**: When you prefer visual representations

---

### 6. TROUBLESHOOTING_DATA_ISSUES.md
**Purpose**: Detailed troubleshooting guide
**Read Time**: 10 minutes
**Contains**:
- Quick diagnosis for common problems
- Problem 1: Connection Refused
- Problem 2: Dashboard Shows Wrong Numbers
- Problem 3: Alerts Page Shows No Data
- Problem 4: Filters Don't Work
- Problem 5: Data Inconsistent Across Pages
- Problem 6: Pagination Not Working
- Problem 7: Search Not Working
- Data validation checklist
- Common issues and fixes
- Performance issues
- Debugging steps
- When to restart backend
- When to clear browser cache
- Summary

**When to Use**: When something is wrong and you need to fix it

---

### 7. CURRENT_DATA_STATUS.md
**Purpose**: Current state of the system right now
**Read Time**: 5 minutes
**Contains**:
- Backend status
- Alert stats (source of truth)
- Dashboard overview
- Alert list sample
- What each page should show right now
- Data flow summary
- How to verify data is correct
- Known issues and fixes
- Next steps
- Summary

**When to Use**: When you want to know the current state

---

## 🎯 How to Use This Documentation

### Scenario 1: "I want to understand how data flows"
1. Start: QUICK_REFERENCE_CARD.md (2 min)
2. Then: DATA_FLOW_COMPLETE_GUIDE.md (10 min)
3. Then: PAGE_DATA_FLOW_VISUAL.md (5 min)
4. Total: 17 minutes

### Scenario 2: "I want to verify everything is working"
1. Start: QUICK_REFERENCE_CARD.md (2 min)
2. Then: EXPECTED_PAGE_DISPLAYS.md (15 min)
3. Then: DATA_FLOW_VERIFICATION_GUIDE.md (10 min)
4. Total: 27 minutes

### Scenario 3: "Something is wrong, help me fix it"
1. Start: TROUBLESHOOTING_DATA_ISSUES.md (10 min)
2. Then: QUICK_REFERENCE_CARD.md (2 min)
3. Then: CURRENT_DATA_STATUS.md (5 min)
4. Total: 17 minutes

### Scenario 4: "I just want a quick reference"
1. Use: QUICK_REFERENCE_CARD.md (2 min)
2. Done!

---

## 📊 Documentation Map

```
┌─────────────────────────────────────────────────────────────┐
│                   START HERE                                │
│            QUICK_REFERENCE_CARD.md (2 min)                  │
│                                                             │
│  Current status, all pages, quick commands, troubleshooting │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ↓            ↓            ↓
   ┌─────────┐  ┌──────────┐  ┌──────────────┐
   │ Want to │  │ Want to  │  │ Something    │
   │ Understand│ Verify   │  │ is Wrong?    │
   │ Flow?   │  │ Data?    │  │              │
   └────┬────┘  └────┬─────┘  └──────┬───────┘
        │            │               │
        ↓            ↓               ↓
   ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐
   │ DATA_FLOW_   │ │ EXPECTED_    │ │ TROUBLESHOOTING_ │
   │ COMPLETE_    │ │ PAGE_        │ │ DATA_ISSUES.md   │
   │ GUIDE.md     │ │ DISPLAYS.md  │ │ (10 min)         │
   │ (10 min)     │ │ (15 min)     │ │                  │
   └────┬─────────┘ └──────┬───────┘ └────────┬─────────┘
        │                  │                  │
        ↓                  ↓                  ↓
   ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐
   │ PAGE_DATA_   │ │ DATA_FLOW_   │ │ CURRENT_DATA_    │
   │ FLOW_VISUAL  │ │ VERIFICATION │ │ STATUS.md        │
   │ .md          │ │ _GUIDE.md    │ │ (5 min)          │
   │ (5 min)      │ │ (10 min)     │ │                  │
   └──────────────┘ └──────────────┘ └──────────────────┘
```

---

## 🔍 Finding Information

### "What should the Dashboard show?"
→ EXPECTED_PAGE_DISPLAYS.md → Section 1

### "What should the Alerts page show?"
→ EXPECTED_PAGE_DISPLAYS.md → Section 2

### "How do I test if data is correct?"
→ DATA_FLOW_VERIFICATION_GUIDE.md → Verification Steps

### "What are the quick test commands?"
→ QUICK_REFERENCE_CARD.md → Quick Test Commands

### "How do I fix a problem?"
→ TROUBLESHOOTING_DATA_ISSUES.md → Common Issues

### "What is the current system status?"
→ CURRENT_DATA_STATUS.md → Backend Status

### "How does data flow through the system?"
→ DATA_FLOW_COMPLETE_GUIDE.md → Data Flow Architecture

### "What are the data consistency rules?"
→ DATA_FLOW_COMPLETE_GUIDE.md → Data Consistency Verification

### "What endpoints does each page use?"
→ QUICK_REFERENCE_CARD.md → The 12 Pages and Their Data

### "What should I see on each page?"
→ EXPECTED_PAGE_DISPLAYS.md → All sections

---

## 📝 Document Summaries

### QUICK_REFERENCE_CARD.md
- **Length**: 1 page
- **Format**: Tables and quick lists
- **Best for**: Quick lookup
- **Key sections**: Status, pages, commands, troubleshooting

### DATA_FLOW_COMPLETE_GUIDE.md
- **Length**: 3 pages
- **Format**: Detailed explanations with examples
- **Best for**: Understanding the system
- **Key sections**: Architecture, page-by-page flow, consistency rules

### EXPECTED_PAGE_DISPLAYS.md
- **Length**: 4 pages
- **Format**: Visual examples of what you should see
- **Best for**: Verification
- **Key sections**: Each page with expected display

### DATA_FLOW_VERIFICATION_GUIDE.md
- **Length**: 3 pages
- **Format**: Detailed guide with examples
- **Best for**: Verification and testing
- **Key sections**: Each page with verification steps

### PAGE_DATA_FLOW_VISUAL.md
- **Length**: 2 pages
- **Format**: ASCII diagrams and visual flows
- **Best for**: Visual learners
- **Key sections**: Diagrams for each page

### TROUBLESHOOTING_DATA_ISSUES.md
- **Length**: 3 pages
- **Format**: Problem-solution pairs
- **Best for**: Fixing issues
- **Key sections**: Common problems and solutions

### CURRENT_DATA_STATUS.md
- **Length**: 2 pages
- **Format**: Current state with examples
- **Best for**: Understanding current system
- **Key sections**: Current status, expected displays, next steps

---

## ✅ Verification Checklist

Use this checklist to verify everything is working:

- [ ] Backend running: `curl http://localhost:5000/api/alerts/stats`
- [ ] Dashboard data: `curl http://localhost:5000/api/dashboard/overview`
- [ ] Alert list: `curl "http://localhost:5000/api/alerts/?page=1&page_size=5"`
- [ ] Severity filter: `curl "http://localhost:5000/api/alerts/?severity=Critical"`
- [ ] Status filter: `curl "http://localhost:5000/api/alerts/?status=new"`
- [ ] Pagination: `curl "http://localhost:5000/api/alerts/?page=2&page_size=5"`
- [ ] Data consistency: `python verify_data_consistency.py`
- [ ] Frontend loads: http://localhost:3000
- [ ] Dashboard shows correct numbers
- [ ] Alerts page shows correct stats
- [ ] Filters work correctly
- [ ] Pagination works correctly

---

## 🚀 Next Steps

1. **Read QUICK_REFERENCE_CARD.md** (2 min)
   - Get overview of system

2. **Open Frontend** (http://localhost:3000)
   - Check if pages load

3. **Read EXPECTED_PAGE_DISPLAYS.md** (15 min)
   - Verify pages show correct data

4. **Run Verification Script** (1 min)
   - `python verify_data_consistency.py`

5. **Test Filters and Pagination** (5 min)
   - Verify all features work

6. **Create Test Incident** (2 min)
   - Go to Alerts → Create Incident → Check Incidents page

7. **Read DATA_FLOW_COMPLETE_GUIDE.md** (10 min)
   - Understand complete system

---

## 📞 Support

If you have questions:

1. **Check QUICK_REFERENCE_CARD.md** first (2 min)
2. **Check TROUBLESHOOTING_DATA_ISSUES.md** (10 min)
3. **Run verification script** (1 min)
4. **Check backend logs** (5 min)
5. **Check browser console** (F12 → Console)

---

## 📄 File Locations

All documentation files are in the root directory:
- `QUICK_REFERENCE_CARD.md`
- `DATA_FLOW_COMPLETE_GUIDE.md`
- `EXPECTED_PAGE_DISPLAYS.md`
- `DATA_FLOW_VERIFICATION_GUIDE.md`
- `PAGE_DATA_FLOW_VISUAL.md`
- `TROUBLESHOOTING_DATA_ISSUES.md`
- `CURRENT_DATA_STATUS.md`
- `DATA_FLOW_DOCUMENTATION_INDEX.md` (this file)

---

## Summary

**You now have comprehensive documentation covering:**
- ✅ Quick reference for common tasks
- ✅ Complete guide to data flow
- ✅ Expected displays for each page
- ✅ Verification procedures
- ✅ Visual diagrams
- ✅ Troubleshooting guide
- ✅ Current system status

**Start with**: QUICK_REFERENCE_CARD.md (2 min)

**Then read**: Based on your needs (see scenarios above)

**Questions?**: Check the index above to find the right document
