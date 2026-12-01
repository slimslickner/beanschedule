# Changelog

## 2.0.0

Beanschedule is rewritten to be **reconciliation-native**. A schedule is a real
Beancount transaction carrying an `id` and an `rrule`; there is no beangulp
import hook and no `custom "schedule"` directive vocabulary. Import runs
normally, then reconciliation — `beanschedule reconcile` or the Fava report —
matches imported transactions to schedules, tags them, and advances each
schedule to its next occurrence. One pure core drives the CLI, the Beancount
plugin and the Fava report.

### Added

- A two-tab Fava report: **Schedules** (the default) and **Detail**. Schedules merges the outstanding-occurrence ledger and the schedule list behind an **Upcoming / All** switch over one table — **Next due · Status · Schedule · Payee / narration · Amount · Posting account** — rendered from a shared row model so both scopes agree on the label (the payee, with the narration in parentheses) and the schedule link. Both scopes offer **Reconcile** and **New schedule**, and the table scrolls inside a full-height panel. Detail is the per-schedule drill-down (rule, postings, diagnostics, amortization, edit).
- A per-schedule **History** (a Details/History sub-view of Detail) listing the occurrences that posted, each linking to the transaction's context popup; skipped and moved occurrences leave no trace, so history is what actually posted.
- Add and update schedules entirely through the Fava UI. **New schedule** on either Schedules scope opens the Detail create form, where a normal/amortization choice keeps amortization fields out of the way, a recurrence builder (frequency, interval, weekday and month-day pickers, optional end date) composes the RRULE, and posting legs autocomplete from the ledger's open accounts. The form is grouped and labelled with aligned fields (Identity, Matching, Recurrence, Postings, Description, Amortization), and a heading and rule separate the picker from the body. Editing prefills the same form from the rule, with the raw source kept as an advanced fallback; Enter never submits a form. The interactivity is a Fava extension JS module (`Schedules.js`), so it works on in-app navigation, not just a full page load.
- `beanschedule upcoming` (one ledger of outstanding occurrences) and
  `beanschedule amortize` (each loan's amortization to payoff), with `--json` on
  the read-only reporting commands.
- `--days N` on `report`, `list` and `upcoming` for an exact-day forward window
  (overdue occurrences are always kept), so `--days 14` shows what is overdue or
  expected in the next two weeks; `list` filters to schedules that need
  attention.
- Shell completion via `argcomplete` — Beancount file paths, and live schedule
  ids for `skip`, `move`, `edit` and `amortize --id`. With fzf-tab, the
  completions surface in fzf.
- An amortization projection in the shared view model, and a `due` flag on an
  occurrence (the reference date is within the schedule's match window).
- Diagnostics: `E015` (amortized but no matched amount), `W002` (no `interest`
  leg), `W003` (`escrow` and its leg disagree) and `W004` (`amount-tolerance`
  without a matched amount).
- Reconciliation (`beanschedule.reconcile`): a pure plan that links imported
  transactions to a schedule's outstanding occurrences (greedily and
  chronologically, with the ½-gap consumption rule), enriches them with the
  schedule's postings, and advances each schedule's frontier. Applied
  opt-in only, and idempotent.
- Schedules as transactions: a real `Transaction` with `id`, `rrule`, optional
  matching hints and its split as postings. The first balance-sheet posting (or
  `match-account`) is the matched account.
- Amortization via posting legs (`schedule-leg: "principal" | "interest" |
  "escrow"`), whose amounts the engine recomputes; `static` (from `rate`/`term`)
  or `balance-from-ledger`.
- A schedule or pending transaction's tags, links and user metadata — on the
  transaction and on its postings — are carried onto the transaction it
  reconciles, and survive a frontier advance.
- A Fava **Reconcile** action alongside create / skip / move / edit / delete.
- The Beancount plugin relabels pending transactions (tag + flag, config-driven)
  and validates the schedules file by path, reporting the engine's diagnostics
  as ordinary Beancount errors.
- `beanschedule migrate-ledger` rewrites a v1 ledger for the new model: rename
  `schedule_id` to `schedule`, remove the v1 tracking metadata, and delete
  placeholder transactions, in place and dry-run by default.
- The Fava extension reads `schedules_file`/`pending_file` from the plugin's
  config; its own config is reduced to a `write` opt-in (`true`, or a path) and
  `months`.

### Changed

- Matching moves from import time to a post-import reconciliation step; the two
  ledger topology (`main.bean` vs `main_no_plugins.bean`) is gone, and schedules
  are simply a file the ledger does not include.
- A schedule's date **is** its next occurrence; `skip` and `move` are date edits.
- The Fava extension loads the schedules file by path and grows a reconcile
  action.
- The schedules file is parsed without Beancount's interpolation and validation,
  so an amortized schedule's amount-less leg postings are kept and the engine's
  own diagnostics are the ones reported.
- Amortization treats `escrow` as the escrow portion of the matched payment, so
  the principal/interest split is computed from the P+I remainder and the legs
  always sum to the matched amount.

### Removed

- The beangulp import hook (`hook.py`) and the plugin's forecast injection.
- The `custom "schedule"` verbs (`new`, `posting`, `skip`, `move`) and the
  verb registry; the schema is now a metadata-key registry.
- `BEANSCHEDULE_SCHEDULES` / `BEANSCHEDULE_PENDING`; the plugin config string is
  the single source of truth.

### Performance

- The occurrence horizon is a fixed span from the reference date, never the
  ledger's latest directive, so a far-future directive cannot expand a series
  across millennia.
- Posted transactions are resolved against a rule's precomputed nominal list by
  bisect, and amortization enumerates each series once.

### Fixed

- `report` lists an overdue occurrence among a schedule's detail lines instead of hiding it in the `overdue` summary, so it no longer appears to drop off once its match window closes.
- Date arithmetic is clamped to the representable range.
- Forecast and enrichment never emit a posting with no amount.
- An amortized schedule whose leg postings omit their amounts is no longer
  dropped when the schedules file is loaded.
- Amortization no longer counts escrow twice, so an enriched payment's legs sum
  to the matched amount.
- Saving an edited schedule from the Fava report works again: the schedules file
  is not part of the ledger, so the report edits it directly under Fava's lock
  instead of through Fava's source API, which refused it as a non-source file.
