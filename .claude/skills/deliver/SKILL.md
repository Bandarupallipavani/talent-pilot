---
name: deliver
description: Take the current TalentPilot change from testing to deployment with the software-team agents (test-engineer, code-reviewer, security-auditor, release-manager, deploy-verifier). Use when the user asks to test, review, ship, release or deploy their work.
---

# Deliver: testing → review → security → release → deploy verification

Run the TalentPilot software team in order. Each stage is a gate: if a stage fails, stop, report, and do not run the
later stages. Use the Agent tool with the named `subagent_type`. Give each agent the context it needs (what changed,
the commit range, the tag, the URL); agents do not see this conversation.

Arguments (all optional): `tag` (also cut a version tag), `url=<APP_URL>` (environment to verify after deploy),
`full` (full test run instead of only the changed areas).

## 0. Scope
Run `git status -sb`, `git diff --stat HEAD` and `git log --oneline origin/main..HEAD`. Together these are the
change: uncommitted work plus unpushed commits. If there's nothing, say so and stop.

## 1. Test — `test-engineer`
Ask it to run the checks for the changed areas (or everything, if `full`), add tests for untested changed behaviour,
and report a results table. **Gate:** every check passes.
Don't continue past a failure. Fix it yourself, or report it and ask the user how to proceed.

## 2. Review and security, in parallel: `code-reviewer` and `security-auditor`
Launch both in one message, on the same change scope.
**Gate:**
- The reviewer has no **blocker** findings.
- The security auditor reports **CLEAR**.

Fix the should-fix findings, or list them for the user, then rerun step 1 for the areas you touched.

## 3. Ask for approval
Show the user a short summary: what's in the change, the test results, the review verdict and the security result.
Then ask, as separate yes/no items: commit (with the proposed message), push to `main`, and, if `tag` was given,
tag `vX.Y.Z`. Pushing to `main` publishes images and deploys to staging, if staging is configured. A version tag also
queues production, which waits for a reviewer in GitHub.
Only the items the user approves go to the next stage.

## 4. Release — `release-manager`
Pass it the approved items, the commit message and the tag. It commits, pushes and tags as approved. Then it follows
the Actions runs until CI, the publish/scan step and the deploy jobs finish, or until the production deploy is
waiting for approval.
**Gate:** every workflow finished successfully. A deploy job that is skipped because `DEPLOY_ENVIRONMENTS` doesn't
include it is not a failure.

## 5. Verify — `deploy-verifier`
Run this step only if a deploy job ran and you have `url=` (or the user gives you the APP_URL). Pass the URL and the
image tag that should be live. If the result is **Unhealthy**, show the user the rollback options from its report.
Don't roll back without the user's go-ahead.

## Final report
List each stage with its result (✅ / ❌ / skipped and why), the commit SHA and image tag, the links to the workflow
runs, and anything still waiting on the user (e.g. approving production in GitHub).
