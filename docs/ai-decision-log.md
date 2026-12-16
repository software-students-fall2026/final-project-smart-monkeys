## AI Usage and Human Supervision

AI tools were used as development assistants, primarily to support debugging, troubleshoot errors, evaluate implementation approaches, and suggest targeted code improvements.

All suggested changes were evaluated by the developer before being incorporated into the project. Implementation decisions remained under human control.

### Verification and Supervision

- Developers reviewed suggested changes against the existing codebase and project requirements.
- Python and JavaScript tests were used to validate functionality.
- Docker and browser testing were used to verify integration.
- Team members reviewed pull requests and identified potential conflicts or duplicated functionality.
- Final approval and merging remained the responsibility of human team members.

### Example: Game Engine Integration (PR #85)

During integration, a teammate identified a duplicated Flask API endpoint. The implementation was revised to reuse the existing endpoint, remove redundant tests, and preserve generated banana IDs.

The revised implementation passed automated tests and was reviewed and merged through the team's established GitHub workflow.

# Development Decision Log and Human Supervision

## Overview

The Monkey Mayhem project was developed collaboratively by the team. Technical decisions were evaluated based on project requirements, functionality, testing results, and peer feedback.

AI tools were used selectively to support troubleshooting, explain errors, and evaluate possible code changes. Developers remained responsible for reviewing and testing the resulting implementations.

## Key Engineering Decisions

| PR | Decision | Verification |
|---|---|---|
| #64 | Separate the game engine from the web application using Flask and Docker. | Docker builds, health checks, and automated tests. |
| #71 | Use seeded procedural generation to produce reproducible levels. | Deterministic generation tests. |
| #76 | Validate platform reachability and obstacle placement. | Automated reachability and safety tests. |
| #78 | Expose generated levels through a game-engine API. | API and banana-placement tests. |
| #85 | Reuse the existing Flask levels endpoint and preserve banana IDs. | Peer review, integration tests, and browser verification. |

## Human Supervision and Quality Control

The team followed these practices:

1. Review GitHub issues and existing implementations before making changes.
2. Evaluate proposed solutions against project requirements.
3. Verify implementations through automated and manual tests.
4. Submit pull requests for peer review.
5. Address reviewer feedback before merging.

## Example of Peer Review

During PR #85, Biniam identified a duplicated Flask endpoint. The implementation was revised to reuse the existing API and preserve generated banana IDs. Tests were rerun before the updated PR was merged.

## Conclusion

The project relied on collaborative development, automated testing, and peer review to maintain code quality. AI assistance was subject to developer evaluation rather than treated as an authoritative source of engineering decisions.