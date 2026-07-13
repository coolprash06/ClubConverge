# Demo Recording Script

**Target Length**: Approximately 3 to 5 minutes.

## 1. Brief Problem Statement
*Narration*: "Welcome to the ClubConverge demo. Our university tech club faces a classic 'too many cooks' problem. Council members propose events, but disagree on support, volunteer availability, calendar suitability, venue readiness, and affordability. ClubConverge solves this by gathering these inputs and producing one advisory feasibility result to help the President make a final decision."

## 2. Login as Council Member
*Action*: Navigate to the login page and enter credentials for `MTC001`.
*Narration*: "First, let's log in as a Council Member. This is a predefined secure account."

## 3. Dashboard and Event Proposal
*Action*: Show the dashboard, then click to propose a new event. Fill out the details (e.g., an offline tech workshop) and submit.
*Narration*: "On the dashboard, we can see current events. Let's propose a new offline workshop, specifying the date, expected attendance, and cost."

## 4. Vote and Availability
*Action*: Click on the newly created event to view details. Cast a positive vote and submit volunteer availability.
*Narration*: "As a Council Member, I can view event details, cast my vote, and pledge my availability to help. Other members would do the same."

## 5. Login as President
*Action*: Log out, then log back in using the credentials for `PRESIDENT001`.
*Narration*: "Now, we log out and log back in as the Club President. The President has special permissions to analyze the collected data."

## 6. Analyze Event
*Action*: Navigate to the newly proposed event's details. Click the **Analyze Event** button.
*Narration*: "As the President, I see the 'Analyze Event' button. Clicking this triggers the deterministic feasibility engine."

## 7. Explain Five Deterministic Score Components
*Action*: Scroll through the generated analysis sections.
*Narration*: "The engine scores the event out of 100 points based on five deterministic components: Council support (25), Volunteer coverage (25), Calendar suitability (20), Venue readiness (15), and Cost practicality (15). It handles hard rules, like penalizing events during exam periods."

## 8. Show Verdict
*Action*: Show the final score and the advisory text at the top of the analysis.
*Narration*: "Here is the final score and the verdict text summarizing the event's feasibility."

## 9. Show Event Rankings
*Action*: Navigate to the **Verdicts** tab.
*Narration*: "We can also go to the Verdicts tab, where all analyzed events are ranked."

## 10. Explain Deterministic Tie-Breaking
*Action*: Point to the rankings. If there is a tie, highlight the tie-breaker explanation.
*Narration*: "If two events have the exact same score, our deterministic tie-breaking logic resolves it transparently based on vote ratio, volunteer coverage, venue readiness, and other factors."

## 11. Reiterate Advisory-Only Nature
*Narration*: "It's important to note that this tool provides advisory guidance. The final approval decision always remains with the President."

## 12. Mention Future Improvements
*Narration*: "In the future, we plan to add features like a configurable academic calendar, dynamic user management, notifications, and potentially an AI layer to reformat verdicts. Thank you for watching!"
