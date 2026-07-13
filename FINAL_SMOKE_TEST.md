# Final Smoke-Test Checklist

## Authentication
- [ ] Council Member login
- [ ] President login
- [ ] Invalid password handling
- [ ] Logout
- [ ] Protected-route redirect (unauthenticated users sent to login)
- [ ] Refresh session restore (refreshing the page keeps the user logged in)

## Event Creation
- [ ] Create an online event
- [ ] Create an offline event
- [ ] Verify validation (required fields enforce entry)
- [ ] View Dashboard to ensure new events appear
- [ ] View Event Details for created events

## Voting
- [ ] Submit a vote
- [ ] Update a vote
- [ ] Confirm no duplicate votes are allowed
- [ ] Check vote totals update correctly

## Availability
- [ ] Submit volunteer availability
- [ ] Update volunteer availability
- [ ] Check shortage and surplus calculations

## Analysis
- [ ] Verify Council Member cannot see the Analyze button
- [ ] Verify President sees the Analyze button
- [ ] President analyzes an event
- [ ] Verify score and sections appear
- [ ] Dashboard status changes to "Analyzed"
- [ ] Verdict persists after page refresh
- [ ] Reanalysis updates the existing verdict successfully

## Verdicts and Ranking
- [ ] Verify all authenticated users can open the Verdicts tab
- [ ] Verify analyzed events are ranked correctly
- [ ] Score is visible
- [ ] Component scores are visible
- [ ] Tie-breaker explanation appears only when relevant
- [ ] "View Event Details" button works
- [ ] Verify Council Members cannot trigger analysis from the Verdicts page

## Security
- [ ] Council Member direct API analysis attempt returns a 403 Forbidden error
- [ ] Unauthenticated protected requests fail
- [ ] No password hashes appear in any frontend network requests or UI

## Final Quality
- [ ] Frontend works at `http://localhost:5173`
- [ ] Backend works at `http://localhost:8000`
- [ ] No console-breaking errors in browser DevTools
- [ ] Layout is readable and responsive
- [x] Advisory wording is present ("This is an advisory result...")

## AI Verdict (Phase 8 Extension)
- [x] Verify `test_verdicts.py` passes without modifications (54/54 tests passed), confirming deterministic logic is isolated.
- [x] Verify `test_verdict_ranking.py` passes without modifications (55/55 tests passed), confirming ranking logic is unaffected.
- [x] Verify `test_groq_ai_verdict.py` passes (11/11 tests passed), confirming Groq API handles requests and enforces rule validators correctly.
- [x] Verify AI Verdict UI renders on the Event Details and Verdicts pages without disrupting existing deterministic components.
- [x] Verify AI status gracefully handles `disabled`, `unavailable`, and `invalid_response` scenarios.
