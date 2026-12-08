# Decision: Satellite-first join, with the first point join kept for comparison

**TL;DR:** Build satellite fires from FIRMS pixels first, then match them to WFIGS records (the group's request); the parameters below are Claude's proposal and still need group review.

- Recorded: 2026-12-08; James Brandt with Claude Code; America/Denver.
- Status: Approach requested by the group (relayed by James). Parameters proposed, not yet group-reviewed.
- Related session: [2026-12-08 satellite-first join](../sessions/2026-12-08-satellite-first-join.md).

## What and why

- **Why:** The first join (records → pixels within 2 km and 48 h before to 72 h after discovery) matched 543 of
  11,419 Utah wildfires and missed 28% of fires over 1,000 acres. Big fires burn for days and can sit away
  from their reported origin.
- **Satellite fires:** chain vegetation pixels (FIRMS type 0) within 1.5 km and 72 h (2 km for all satellites).
- **Matching:** inside the mapped perimeter (+1 km), or within max(2 km, 2 × circle radius of final size),
  capped at 25 km; from 3 days before discovery to 1 day after the fire's end. Each satellite fire goes to the
  record discovered closest in time.
- **Default satellite:** S-NPP only, because it is the only one with all 10 years. All-satellite results are
  shown beside it (open question for the group).
- **Prescribed burns (James's call):** main analysis uses wildfire records only; a version that also matches
  prescribed-burn records is shown for comparison.
- **Sign convention:** `sat_lead_hours` = discovery − first detection; positive = satellite first. The old
  notebook had it flipped.

## Revisit when

The group reviews the method, or spot checks show the radius rule pulls in neighboring fires (East Fork 2020
collected 48 satellite fires by radius alone).
