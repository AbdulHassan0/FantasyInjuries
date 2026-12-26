# Commercial Launch Gates — Fantasy Injury Report

**Status: NOT CLEARED FOR PAID LAUNCH.** This checklist is not legal advice or a certification.

## Gate 1 — Sleeper commercial API permission
- [ ] Send licensing inquiry to api@sleeper.app from the operator's business email.
- [ ] Describe endpoints, request volume, UX, caching, attribution, monetization, and use of user-provided identifiers.
- [ ] Obtain written authorization and any required agreement.
- [ ] Record approved uses, rate limits, retention, attribution, restrictions, fees, and renewal/termination terms.
- [ ] Do not charge users before approval.

## Gate 2 — Third-party data and software
- [ ] Inventory every runtime data URL, package, dependency, font, image, and hosted service.
- [ ] Pin each source to a release/version and record its exact license and attribution.
- [ ] Check the exact nflverse injury and weekly stats releases; most nflverse releases are CC BY 4.0, but exceptions exist.
- [ ] Resolve GPL-3.0 implications for the DynastyProcess player-ID crosswalk and hosted/commercial use. Consider an alternative only after verifying provenance, license, completeness, and mapping accuracy.
- [ ] Preserve source-specific notices and attribution.
- [ ] Obtain counsel review of share-alike, copyleft, database, trademark, and API obligations.

## Gate 3 — Privacy and terms
- [ ] Identify operator/legal entity, address, support/privacy contacts, jurisdictions, and intended user age.
- [ ] Verify data flows, hosting logs, retention, cache behavior, analytics, cookies, and subprocessors.
- [ ] Complete and counsel-review docs/PRIVACY_POLICY_DRAFT.md.
- [ ] Complete and counsel-review docs/TERMS_OF_SERVICE_DRAFT.md.
- [ ] Define billing, cancellation, refunds, taxes, support, and consumer disclosures before accepting payment.
- [ ] Publish effective-dated policies and privacy request process.

## Gate 4 — Hosting and operations
- [x] Health endpoint at /api/health.
- [x] Render deploy history and request/application logs available.
- [x] Request validation, basic in-process throttling, and browser security headers.
- [ ] Upgrade current Free service to a suitable paid plan for durable storage and reliability.
- [ ] Configure persistent cache under a disk mount such as /var/data after provisioning.
- [ ] Configure backups/snapshots and test restoration; define recovery objectives.
- [ ] Add external uptime checks and alert routing.
- [ ] Add error monitoring and structured logs without submitted Sleeper identifiers or league data.
- [ ] Add distributed rate limiting if multiple instances are used.
- [ ] Test rollback and incident response.
- [ ] Document region, plan, recurring costs, support owner, and service levels.

Render currently uses an ephemeral filesystem on the Free service. Render documents persistent disks for paid services; disk snapshots are automatic daily and retained for seven days. Disks constrain scaling and disable zero-downtime deploys. Approve recurring costs before provisioning.

## Gate 5 — Independent validation
- [ ] Create reproducible synthetic fixtures with hand-calculated expected outputs.
- [ ] Test 8/10/12/14-team leagues; standard, half-PPR, PPR, superflex, 2QB, TE premium, IDP/DEF, kicker, and custom bonuses.
- [ ] Test partial seasons, bye weeks, playoffs, empty weeks, trades, free-agent additions, roster moves, duplicate IDs, unmatched IDs, missing history, and injury-status changes.
- [ ] Validate at least 3–5 real leagues with league-owner permission and redact identifiers from artifacts.
- [ ] Check weekly injury attribution against roster history and confirmed reports.
- [ ] Compare expected points and VOR with actual starting lineups and a counterfactual replacement lineup.
- [ ] Report mapping/scoring coverage, missing data, sensitivity, and known failure cases.
- [ ] Obtain independent reviewer sign-off on calculations and definitions.
- [ ] Publish methodology and limitations.

## Environment snapshot
- App: https://fantasy-injuries.onrender.com/
- Repository: https://github.com/AbdulHassan0/FantasyInjuries
- Render service: srv-dco3pq4s728c73ftsbt0
- Workspace: tea-d3g0ldpgv73c739f8ck0
- Observed plan: Free, Ohio; no Postgres provisioned.
- No commercial approval, legal review, or multi-league validation is represented as complete.

## Cost approval
Do not upgrade the service, attach a paid disk, provision paid databases, add paid monitoring, or enable billing until the owner explicitly approves expected recurring costs and provider terms.
