# HireTrack interface

Style: Editorial greeting, seed 1030973945. Instrument Sans is hosted locally. The personal greeting names the account, and softly tinted panels separate the pipeline from interview preparation. Application counts use regular-weight tabular figures. A labelled horizontal navigation is used because there are only three destinations; a full sidebar would consume working space. No palette or type redraws.

The primary question is what the applicant should follow up on next. The signature element is the five-stage pipeline immediately followed by application records and a scheduled-interview column. The application detail keeps contacts, follow-up dates, notes, and interview preparation together. Totals derive from stored records, not hard-coded claims. The seven fictional demo opportunities live in seed_demo.py.

Desktop uses a centered 1100px content grid with a two-thirds application list and one-third preparation column. On phones the stage row scrolls within its own region while the main page remains fixed-width. Application cards preserve role, company, location, stage, and next action. Server-rendered forms work without JavaScript. The app records the user's job search; it does not rank candidates or make hiring decisions.

## Review

Reviewed desktop, tablet, and mobile screenshots. The full record list intentionally extends below the shorter decision/preparation rail; stretching that rail would create empty panels. This is the accepted ragged-row warning. All inspector failure checks pass. Mobile controls were compacted into one filter row so the first record appears sooner. Counts and statuses come from the same persisted records and reflect real zero values. Forms, stage changes, approval decisions, and owner isolation are covered by integration tests. The demonstrated records are optional samples, not claimed customers or applications.
