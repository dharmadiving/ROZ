# Community migration audit · 2.2.0

Version 2.3.0 adds a [guided desktop workflow](DESKTOP.md). The inventory below describes the earlier 2.2.0 audit.

The baseline is public ROZ 2.1.1. The comparison covers the full recursive Git trees of four source branches, their manifests and the public Git tree. It counts each path once across branches, including alternate dashboard work. It is a file inventory and a review of feature coverage. It does not certify unlisted files, equivalence of every line, operating system compatibility or production readiness.

## Inventory

The main, card dashboard, command center and specialist branches contained 271, 275, 276 and 280 tracked files respectively. All four Git tree responses were complete. The only path omitted from each manifest was the manifest itself. Including those four versions gives 283 distinct paths and 305 path and content combinations.

The four manifests contained 270, 274, 275 and 279 entries. Deduplication produced 282 paths and 301 distinct path and content combinations. Each path was checked for a SHA-256 match against the public baseline before grouping the remainder by function. Git blob comparisons independently confirmed the match count. Multiple source paths can match one public file.

| Group | Paths | Disposition |
|---|---:|---|
| At least one identical version | 14 | Reuse public copies of shared exercises and tests |
| Community and repository files | 21 | Retain public forms, questionnaire, release tooling and issue guidance |
| Browser extension | 6 | Exclude browser permissions and page access |
| Packaging, scripts and release records | 40 | Keep standalone public launcher and reproducible bundle. Exclude machine configuration and operator records |
| Design and operation documents | 33 | Document the supported local workflow. Exclude internal runbooks |
| Runtime modules | 64 | Apply the feature decisions below |
| Tests and fixtures | 71 | Exercise equivalent public boundaries with fictional inputs. Exclude integration harnesses |
| Earlier demo | 17 | Retain the current practice wizard |
| Legacy package | 16 | Retire superseded copies |
| **Total** | **282** | **All manifest paths classified** |

## Runtime decisions

| Capability | Public behavior | Verification |
|---|---|---|
| Intake, discovery and job identity | Load saved JSON or CSV, validate fields, flag duplicates by normalized company, title and location | Community engine and CLI tests |
| Screening, ranking and shortlist | Apply profile constraints, rank by evidence coverage, display holds and reasons | Engine and report tests |
| Tailoring, document checks and specialists | Map evidence, flag unsupported terms and show interview prompts. No document upload or file inspection | Local analysis, specialist and Studio tests |
| Application history and follow-up | Track local decisions, show self-reported application time and prompt manual receipt review | CLI tests for expiry, duplicates and approval |
| Dashboard and command center | Generate searchable dashboard and read-only Studio with per-job findings | Preview consistency, escaping and offline browser checks |
| Supervision, queues and recovery | Scan saved files on a timer. Checkpoint exercises stay fictional. No background service, external retry queue or shared model | Watch and recovery tests |
| Peer intake, permissions and onboarding | Separate fictional exercise only. Keep personal workspaces separate | Practice readiness and peer tests |
| Accounts, job boards, browsers, messages, uploads and submission | Excluded from the community runtime. No credentials, connected providers or automated submission | Import checks, render checks and CLI denial tests |

## Unmigrated features

The standalone HTML questionnaire and browser side panel are absent. The public questionnaire and practice wizard do not automatically populate a search profile. A user must supply the local profile. There is no live discovery, inbox synchronization, hosted model, résumé document inspection, automated form filling, retry of external actions or receipt collection. The public job tracker and approval checks cover local preparation only. An older desktop shortcut that opens a bundled example does not refresh from the workspace.

## Remaining limits

A local decision log cannot confirm delivery. Text overlap cannot validate experience. The desktop example stays static. Windows launcher execution, scheduled services, document rendering and live service integration are outside this verification. Treat private source history, personal configuration, applicant data and generated workspace reports as excluded from distribution.
