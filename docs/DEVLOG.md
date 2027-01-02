# Development log

## 2026-12-17 — v0.1 foundation
- Built the core: config, SQLite store (objectives, tasks, bus, memory/FTS5,
  approvals, audit, usage, schedules), Claude model layer with cost metering,
  8 agent roles, manual tool loop, orchestrator, toolsmith, CLI/REPL, briefing.
- Decision: custom thin core over LangGraph/AutoGen (see ARCHITECTURE.md).
- Bug found by tests: `python -I` dropped the workspace from sys.path, so agent
  code couldn't import its own modules. Switched to `-E -s`.
- Verified the real SDK request shape against a local fake API server.
- Not yet verified against the live API from this build environment (no key here).
- Next: run real objectives, build the eval harness (ROADMAP phase 2).

## v0.2: phone screen + Windows
- Owner runs a Windows Dell (i7, RTX) and works from an iPhone; this Claude
  account isn't available on the PC. So: BRAVO itself must be reachable from the phone.
- Added `bravo web`: stdlib-only web app served from the PC, protected by a
  secret key in the link. One background job at a time; the page polls progress.
- Refactored the Director's chat turn into `director.py`, shared by terminal and web.
- Windows hardening: all file I/O is UTF-8 (Windows defaults to cp1252), the
  sandbox passes SYSTEMROOT/TEMP so Python can start, the console never crashes on symbols.
- New one-file installer `install_bravo.py` (Windows/Mac/Linux): unpacks, builds the
  venv, asks for the key, self-tests, builds Docker sandbox if available, makes launchers;
  re-running updates code and keeps data/.env.
- Not yet run on real Windows: first Dell install is the test.

## v0.3: zero-confusion setup
- Owner directive: every message must also advance BRAVO.
- Owner opened the install and saw "a bunch of files", so setup had to hide the plumbing.
- Phone pairing by QR code: `bravo web` prints one in the terminal and opens
  /connect (a big scannable QR, served to 127.0.0.1 only because it contains the key).
- Installer now makes a Desktop "BRAVO" icon, writes START HERE.txt, and offers to
  start BRAVO immediately.
- Windows: the server refuses to silently share a busy port (SO_REUSEADDR semantics);
  a second launch tells you BRAVO is already running.
- New dependency: qrcode (BSD-3-Clause, pure Python, no deps).

## v0.3.1: first real Windows contact
- Owner's Dell got Python 3.15 through the new Python install manager.
- Risk: packages without 3.15 wheels would make the install fail. Installer now
  prefers binary wheels and, on Windows, falls back automatically to Python 3.13/3.12
  (installing 3.13 via `py install 3.13` if needed) and retries.

## v0.4: first Windows install succeeded; key setup in the browser
- Real-world result: installer ran on the owner's Dell (Python 3.15), packages
  installed. Owner got stuck at the hidden API-key prompt ("can't type anything").
- Fix: /connect (this PC only) shows a "paste your API key" box when none is set,
  validates it live against the API, writes .env, and applies it without a restart.
  Protected by the page key + loopback-only check. The phone shows a banner until a key exists.
- Installer hides pip's noisy warnings unless the install fails, and explains the hidden prompt.

## v0.5: always-on background BRAVO
- Owner report: "every time I click Enter it disappears / closes". Phone did connect.
  Causes: closing/clicking the console window (QuickEdit pauses Windows consoles;
  closing the window kills BRAVO). Lesson: no user-facing console windows.
- BRAVO now runs windowless (pythonw) from real Windows shortcuts; output goes to
  data/bravo.log. Double-clicking again just reopens the page. `bravo stop` / "BRAVO Stop".
- Optional auto-start at Windows login (Startup folder shortcut).
- The web server now also runs due schedules: BRAVO works while you sleep without
  a separate worker process.
- Console mode disables QuickEdit so clicking the window can't freeze BRAVO.

## Build 461
- expenses._LOG: cost/was/came to/ran me/set me back + today/yesterday; picked up/grabbed/got X for N with an income-word lookahead placed BEFORE the article (first try let 'got a new job for 5000' through via the empty article); bought X N. tests/test_expense_verbs_461.py (15). Baseline before: 3491 green (covers 460's last edit).

## Build 460
- todochat._GENERIC_PAYER → {'who_ask': 'invoice'|'paid'}; 'got paid [amt] [today]' checked before _INVOICE/_PART (was paid='got'). web._TODO_READ += who_ask. test_invoice_amounts 'my customer' case moved to tests/test_generic_payer_460.py (14).

## Build 459
- todochat._payer rejects everyone/anyone/who/remind(ers) payers; _NUDGE_ALL (late invoices only, ≤8) + _NUDGE2 (chase/nudge/ask for the money/follow up about payment). web._TODO_READ += nudge_all. tests/test_bulk_reminders_459.py (13).

## Build 458
- todochat._NUDGE/_nudge (draft only; 'Hi <first>' for people, 'Hi there' for businesses via leadchat._looks_like_a_person; no invoice → lead/known payer says none open, else '' → AI); _HOW_LATE → owe_q. web._TODO_READ += nudge, owe_q. tests/test_payment_reminder_458.py (12).

## Build 457
- web._reads_only(+store): morning._ASK_BRIEF, carchat read-only keys (readings/engine_hot/codes_tip/safety/which_battery), TV action 'status'. tests/test_undo_reads_457.py (3).

## Build 456
- web._reads_only gate before _LAST_REMOVED.clear(): todo/lead read keys, expenses ask, mileage total/list, servicelog last/history, clock/whatsnew. test_undo_money_361 updated on purpose (AI message ends it, not a time question). tests/test_undo_survives_questions_456.py (4).

## Build 455
- expenses.fits (vehicle group _VEHICLE_COSTS); _BIZ_WORDS module const (433); _ASK: truck cost me / how much on X / <biz word> <period> / total <biz word>. tests/test_truck_costs_455.py (9).

## Build 454
- whatsnew._lead_with_now: first sentence matches _OLD (went to the AI / couldn't / answered “ / …) + a later 'Now…' or '… now …' sentence (or ' — now' in the same one) → '<topic>: “q1” / “q2” → now …'. tests/test_whatsnew_now_first_454.py (5).

## Build 453
- morning._ASK_BRIEF: anything I should/need to know, happening/going on today, fill me in, up to speed, where do things stand. Probe: brief content fine on a Saturday afternoon. tests/test_brief_words_453.py (8).

## Build 452
- homechat.reply: not-connected + ask=check → 'can't check' wording; test_homechat honesty guard accepts "can't check" (still no 'done'). tests/test_home_check_wording_452.py (5).

## Build 451
- servicelog: _HISTORY → list (12 newest); '<kind> done' → 'did <kind>'; clock HELP line. tests/test_service_history_451.py (8).

## Build 450
- New bravo/servicelog.py + services table (add_service/services/delete_service); web chain before mileage; carchat steps aside; undo kind service (+expense, +todo). Done-word required for a log. Not handled: 'oil change done at 45,300'. tests/test_service_log_450.py (16).

## Build 449
- carchat _CAR_ONLY: my range, any/check codes, is the engine hot; _CODES: check/read codes. Skipped 'battery voltage' (no voltage reading — battery % would mislead) and 'is the engine ok'. Backlog: oil-change log ('changed the oil today'). tests/test_car_words_449.py (9).

## Build 448
- clock: _NAMED (US federal + Mother's/Father's/Valentine's/Halloween/Eves), holiday_name, _next_named; _HOLI_Q; _WEEKNO via isocalendar (ISO-year edge). tests/test_clock_holiday_week_448.py (7).

## Build 447
- clock._target_day: weekdays (this/next), 'the Nth', moving holidays (_MOVING); _WHEN_Q (what date is/what day is/when is X) and _WEEKS. Consistency with when.due_from('next friday') checked Mon/Fri/Sat. Not done: 'is Monday a holiday', week number. tests/test_clock_days_447.py (12).

## Build 446
- todochat write_off: 'give up on …', 'mark X as bad debt' (no 'invoice'); nonpay: stiffed/burned/shorted me, isn't paying. Earlier 'write off ace' → AI miss was an already-paid invoice. tests/test_write_off_words_446.py (8).

## Build 445
- todochat _LAST_TODO (_touch on add/repeat-add/move); move with it/that/this → that row if fresh + open. tests/test_move_that_445.py (4), also green under faketime 02:30.

## Build 444
- todochat _MOVE: 'can wait till', 'put off … till', 'do … <day> instead'; undo kind moved (old_due). Checked: 'tomorrow' before 4 AM = the day starting (LATE_NIGHT_END, deliberate). 'it/that can wait' → AI (no pronoun resolution). tests/test_move_words_undo_444.py (6).

## Build 443
- undo kind ticked: chat done + full paid → complete_todo(False). Probe: expense delete undo fine; part payment on a closed invoice / 'move X to friday' / 'write off X' → AI (backlog). tests/test_undo_tick_443.py (3).

## Build 442
- undo kind lead_change (was_status / was_value): leadchat move + value-set + move-with-value. Probe: follow-up to-do undo already fine. tests/test_undo_lead_change_442.py (3).

## Build 441
- store.set_lead_note; leadchat note_for → remember_undo(lead_note, old_note, label); todochat undo kind lead_note restores. 4 exact-reply tests updated for the '(Wrong? Say “undo”.)' tail. Suite green on the real date (Jan 2). tests/test_undo_lead_note_441.py (3).

## Build 440
- leadchat._INFO: where does X live / where is the X job / X's email|info|details|contact; worth flag now im.lastindex == _INFO.groups (group count moved). lead_info: 📍 latest 'address:' note, ✉️ first email. Info no-hit → _first_name_ask ('look it up'). tests/test_lead_info_words_440.py (11).

## Build 439
- leadchat: lives/is at <house-number address> (+ job/house/place) → note_for 'address: …'; _first_name_ask for address + the 367 contact form. tests/test_lead_address_439.py (9).

## Build 438
- leadchat: undecided/wait phrases → note_for (before _GHOST), _first_name_ask on no hit. tests/test_lead_undecided_438.py (9).

## Build 437
- leadchat: _first_name_ask on no-hit for _GHOST and follow-up. Probe: 11 full-name lead sentences, 9 fine ('thinking about it'/'wants to wait' → AI, no stage for it). tests/test_lead_partial_follow_ghost_437.py (8).

## Build 436
- leadchat._first_name_ask: also last word of a person-looking lead. Delete with no strict hit: whole-word match → drop_ask 'did you mean'. Business first-word rule (build 300, capital required) unchanged. tests/test_lead_last_name_436.py (9).

## Build 435
- commands: _EVERYDAY ff 'a bit' + 'shut the tv up'→mute; _CANT skip/ff N secs/mins. test_tv_phrases build-101 'shut the tv up is None' → 'mute, not power off' (deliberate). Probe: 25 TV phrases, 20 fine; bare 'play'/'back' left alone (ambiguous). tests/test_tv_skip_mute_435.py (11).

## Build 434
- expenses._LOG: put N [of gas] in the tank/truck, filled the truck for N, N to fill up (what='gas'). carchat yields via 422. tests/test_fill_up_434.py (7).

## Build 433
- expenses.parse: '<word> N' / 'N [on|for] <word>' (+yesterday/today) for a whitelist of business words → 'spent N on <word>'. Chat test with an enrolled car (carchat yields, build 422). tests/test_bare_expense_433.py (14).

## Build 432
- todochat: forget/missed → overdue show; what's/has been done (+span) → finished; most important/top priority → next. 'what have I done' excluded (test_ai_sentences_stay_ai_380). Probe: 12 to-do questions, 9 already fine. tests/test_todo_questions_432.py (7).

## Build 431
- leadchat.parse: income/profit words + this/last week → earnings week (week questions live in leadchat, month/year in todochat). Chat probe of 429/430 phrasings: months/years fine. tests/test_week_money_words_431.py (7).

## Build 430
- todochat 429 income normalizer + profit/net/take-home, clear/keep/net/profit verbs, 'was I profitable/making money <period>', bare 'am I profitable' → this month. tests/test_profit_words_430.py (11).

## Build 429
- todochat: income/revenue/sales/earnings/gross (+ earn/bring in/gross, 'what came in') with a period → re-parse as 'how much did i make <period>'. tests/test_income_words_429.py (15).

## Build 428
- expenses.parse: 'expenses/spending/costs for <month|year>' and '<month|year> expenses' → 'my expenses in X'. tests/test_expenses_month_words_428.py (7).

## Build 427
- mileage.parse named month (+ optional year) → _named range; label 'in <Month YYYY>'. Probe: back-dated payments on invoices already fine; non-lead payer → AI by design (build 273). tests/test_mileage_month_427.py (5).

## Build 426
- mileage.parse: expenses._PAST (unanchored, before to/for/from or end) → day; run dates via expenses.past_day; total for the trip's year. Probe: expense back-dating already fine (6 forms). tests/test_mileage_past_day_426.py (7).

## Build 425
- when._EVE_WORDS: bare 7–11 + evening activity → PM (after _PM_WORDS). faketime 06:00 / 21:30 on the time tests. tests/test_evening_words_425.py (9).

## Build 424
- recap.month_summary: Kept line only when collected > 0; year_summary kept clause likewise; leadchat earnings week tail '🛒 $X spent.' when got == 0. test_money_out more-out case now logs a $500 payment (deliberate) + new no-payments test. tests/test_recap_no_payments_424.py (4).

## Build 423
- /api/expenses + miles/trips (this year); PAGE loadSpent: miles line; collected 0 → 'no payments logged this month', no red. test_expense_card exact dict updated. Probe: TV/home words don't swallow expense/to-do/mileage logs (12 sentences, clean). tests/test_money_card_miles_423.py (3).

## Build 422
- carchat.parse yields when expenses.parse logs an amount (same guard as mileage, 421). Probe: 11 truck-money sentences. Left to AI by design: bare 'gas 60', 'truck repair 1200', 'put 60 in the tank'. tests/test_truck_expense_422.py (8).

## Build 421
- mileage.parse: strips vehicle words for the _LOG match only (drove/took the truck, in/on my truck; took→drove); carchat yields when mileage.parse logs. Backlog checked: spoken Unpaid (already short), bare pause/volume (already handled). tests/test_mileage_truck_words_421.py (7).

## Build 420
- leadchat._PIPELINE: lined up / open|pending quotes|bids|estimates / total value of leads. Probe of the 502 backlog: owe/quote/pipeline/paid half already handled. 'X called' (419) false-match probe: clean. tests/test_pipeline_words_420.py (4).

## Build 419
- leadchat._MOVE: 'lost X to a cheaper guy/…', 'X called/texted/emailed (me)' → replied; _INFO 'how much is X worth / what's X worth' + worth flag → lead_info no-price hint. tests/test_lead_phrases_419.py (2).

## Build 418
- morning: _RANK ' in one line: ' (3) + ' wrap-up: '; _say shortens the year line; month_wrap/year_wrap: collected 0 → 'no payments logged', no kept clause. Updated test_expense_card / test_spoken_words_334 (deliberate). tests/test_year_wrap_spoken_418.py (2).

## Build 417
- morning.year_wrap(store, year) from export.year_csv; compose adds it on the 1st when month == 1. Full suite green on the real 2027-01-01 clock (UTC and America/New_York). tests/test_year_wrap_brief_417.py (3).

## Build 416
- todochat yq: how am i/how's business … this year, how was/did 20XX|last year (go), how was my year, year in review ('year' group → Jan–Mar default). tests/test_year_questions_416.py (11).

## Build 415
- expenses.run / mileage.run: empty 'this year' in Jan–Mar with last-year rows → a last-year hint. tests/test_new_year_hints_415.py (4).

## Build 414
- todochat: _MOVE accepts 'the Nth/first/end of…'; _move_due reads them with due_from_box; 'remind me (on) the Nth/first/next month/<weekday> the Nth … to X'. when._NTH_STRIP removes the 411–413 date words from the task text. faketime 3 dates 74/74. tests/test_chat_days_414.py (3).

## Build 413
- when._days_norm: weekday + Nth → next month where they agree; next month → 1st; end of next month; full month names out. due_from_box drops 'on/by' before a month date (was 5 PM). faketime 3 dates 97/97. tests/test_days_weekday_413.py (11).

## Build 412
- when._days_norm (ordinal words, 'of the/next month', 'Nth of <month>', end of month → last day 5pm) in due_from + due_from_box; box reads 'the Nth' as a target date (next occurrence). faketime 3 dates pass. tests/test_days_more_412.py (17).

## Build 411
- when._NTH 'on/by/before the Nth' → next occurrence (calendar.monthrange), time from the rest; not with every/each, 'of', or a following noun (floor/coat/…). faketime 12-31 23:50, 01-31, 02-28: 84/84. tests/test_on_the_nth_411.py (10).

## Build 410
- commands.parse: the _LATER check now runs on the whole result (it was late in _parse_one, after mute/power/launch matched) and knows midnight/noon/h:mm/before bed; also the first half of an X-and-Y. One LATER_SAY message. tests/test_tv_later_410.py (13).

## Build 409
- mileage.parse list/delete (by miles + optional note, else latest); help line. tests/test_mileage_trips_409.py.

## Build 408
- mileage._LOG: leading i/we/just, went, bare-number-with-destination, today/yesterday before or after, round trip; _PERSONAL guard; _TOTAL bare 'miles this year'; carchat yields business-mileage questions. tests/test_mileage_more_408.py (14).

## Build 407
- store trips table + add_trip/trips/delete_trip; bravo/mileage.py parse/run (log + totals, km→mi); web said-chain before expenses; todochat undo kind trip; export rows 'Business miles' (blank amount) + total + miles field. tests/test_mileage_407.py (14).

## Build 406
- carchat _CAR_ONLY: bare 'is the battery ok/low…' (cars only, which_battery note) and 'is it / is the truck / is it ok to … safe to drive' → {'safety'}: STATUS + tires + doors, heads_up, fixed caution; never a verdict. 'am i safe to drive' excluded. test_car_words_360 'is the battery ok' moved (deliberate). tests/test_car_battery_safe_406.py (11).

## Build 405
- /api/todo/done done:false on 'Written off:' → set_todo_text back to 'Get paid:' + message; PAGE ⬜/✅ toasts a returned message. tests/test_untick_write_off_405.py (3).

## Build 404
- recap.month_summary: 'Written off:' to-dos count in billed (by created) and a Written off line (by done_at). Matches export (403). tests/test_recap_write_off_404.py.

## Build 403
- export.year_rows: 'Written off:' to-dos count as invoices (note written off) + a 'Written off' row at done_at; year_csv total + written_off field; _who strips the prefix. tests/test_export_write_off_403.py (2).

## Build 402
- export._ASK + chat_answer (year: named / this / last; Jan–Mar → last) with row count from year_csv; web said-chain before expenses. Generic 'give me a report' / 'give me money' / 'get my expenses' excluded. tests/test_export_chat_402.py (19).

## Build 401
- todochat yq regex → year_of (int / this / last; bare year-end → last if month ≤ 3). expenses _PERIOD + _range: 'in 20\\d\\d'. Probe under faketime 2027-01-02. tests/test_year_recap_401.py (12).

## Build 400
- clock.HELP_TEXT: 9 new quoted examples (builds 383–398). test_help_examples_work fixture gains an open Ace Plumbing invoice and a weekly 'Send invoices' repeat so write-off / won't pay / change reminder examples have something to act on. Fragments ('every other Friday') unquoted — every quoted string must be a full command.

## Build 399
- faketime sweep of the 383–398 test files at 12-31 23:50, 01-01 00:30/09:00, 02-28 23:30, 03-14 02:30 (UTC) and 03-13 22:00, 03-14 09:00, 11-06 22:00 (TZ=America/New_York): 102/102 each. No bug found. New tests/test_repeat_dst_sweep_399.py (30): 9 rules × 3 TZs (time.tzset; skipped on Windows) × 60 steps — hour kept, biweekly = 14 d, days:n = n d; yearly:2-29 → Feb 28 / Feb 29.

## Build 398
- todochat move: when-words that are a repeat rule (repeat_from, nothing left) → set_todo_repeat + next_due(first) at the old hour; undo kind rerule. parse: make/set/switch/change X [reminder] [to] every…/weekdays. tests/test_change_repeat_398.py (5).

## Build 397
- when.next_after(rule, due, now, h, m): steps from the to-do's own due past now; used by store.complete_todo and skip_repeat (was next_due(max(due, now)) — broke biweekly/days phase). todochat remove gets skip flag → repeating hit routes to skip_repeat. tests/test_repeat_rhythm_397.py (5).

## Build 396
- when rule days:<n> (2–6): first → next daily slot, then +n days (DST-safe via daily after +(n-1)d+3h). Collision sweep of 31 sentences over builds 383–395 regexes: no misfires. tests/test_every_n_days_396.py (7).

## Build 395
- leadchat._SHOW: hot/warm/interested, haven't contacted/pitched, new/unpitched leads; _INFO: (any|my|show me) notes on/for/about X. tests/test_lead_questions_395.py (13).

## Build 394
- when.due_from: holiday alone (nothing after it) or holiday-first with a bare '6pm' (_BARE) is a date. ⏰ box + chat move skip the rolled note when the when-words name a holiday. tests/test_holidays_box_394.py (9).

## Build 393
- when.HOLIDAY + holiday_date (fixed; _nth for floating US; _easter = anonymous Gregorian). due_from: needs on/by/for/before/after, or holiday first + a time; before/after ±1 day; 'after X' just passed → no holiday date. rolled_note silent for holidays. tests/test_holidays_393.py (18).

## Build 392
- todochat write_off / nonpay (only for a name with an open invoice, else '' → AI). Write-off = text 'Get paid:' → 'Written off:' + complete (not in recap.collected / open_invoices); undo via renamed+untick. tests/test_write_off_392.py (12).

## Build 391
- commands replay rewrite: 'go back|back up a bit/little' only with 'on the tv'; seconds forms + rewind/skip back/jump back unchanged. Single-phrase sweep of 42 remote-ish messages; rest judged OK. tests/test_tv_back_up_391.py (11).

## Build 390
- commands._known_app: in 'steps', a launch app must fullmatch _STREAMING | hdmi N | _GAMING or be an _APP_ALIAS key. Found by a 26-sentence 'X and Y' sweep. tests/test_tv_two_steps_safe_390.py (14).

## Build 389
- commands.parse → _AND split; both halves via _parse_one (second retried with ' on <tv name>'), same device id, no 'status' → {'action':'steps'}; run executes in order, breaks on a failure reply. Old tests that sent 'turn on the tv and open netflix' to the AI updated (deliberate change). Not verified on a real Roku. tests/test_tv_two_steps_389.py (10).

## Build 388
- commands: _EVERYDAY rewrites (press/hit/go/move + up/down/left/right [N times|twice] → 'arrow X'; press back/home/ok; go to the home screen) + _ACTIONS up/down/left/right + _BARE_REMOTE arrow; arrows repeat; _NUM 'twice'. Not verified on a real Roku. tests/test_tv_arrows_388.py (21).

## Build 387
- smarthome.ROKU_KEYS replay → InstantReplay (documented ECP key). commands: _EVERYDAY rewrite (rewind/go back N seconds|a bit, replay that/it, instant replay) → 'instant replay'; _BARE_REMOTE + _ACTIONS replay; _SAID. 'repeat that' deliberately not TV (could be BRAVO's voice). PAGE REMOTE + row. test_tv_probe_320 now uses minutes. Not verified on a real Roku. tests/test_tv_replay_387.py (16).

## Build 386
- expenses._BIG (list; a shared (?P<p>) group can't repeat in one alternation) → {ask, biggest}; run: max row + top 3 categories. _ASK: 'what did I spend <period>'. Bare 'gas 60' left to the AI on purpose ('channel 5', 'volume 20' shape). tests/test_biggest_expense_386.py (7).

## Build 385
- early_hour_note(box=True) wording; /api/todo/add and /api/todo/due append it (due box: 'at ' prefix so the bare time is seen). PAGE: ⏰ reply toasts on /already passed|as the evening/. tests/test_box_evening_note_385.py (4).

## Build 384
- when.early_hour_note(text, due): bare 1–11 → due hour ≥ 17, no am/pm/pm-words → note; added to todochat add + _add_repeating replies. Reading unchanged (1–6 → PM; 7–11 after it's passed → tonight). tests/test_bare_time_note_384.py (9).

## Build 383
- when: rules biweekly:<wd> (first=True → coming day, then +14 via weekly after +7d+3h, DST-safe) and yearly:<m>-<d>; labels. todochat: 'on the \\d' needed (st|nd|rd|th)? (\\b failed on '1st'); 'every 2 weeks, remind me to X' order. _add_repeating passes first=True. tests/test_repeat_biweekly_yearly_383.py (14).

## Build 382
- faketime full-suite sweep at 12-31 23:50 / 01-01 00:30 / 01-01 09:00: green except timing tests that hang or fail under faketime (test_temp_count_bg, test_stuck, test_fleet, test_update::test_update_from_phone_endpoint) — threads + real-time waits, not date logic. Run in two chunks (< / > test_update.py). Fixed test_brief_weather_375 greeting assumption.

## Build 381
- smarthome._pause (default for check_power / launch verify waits); conftest autouse no-op. Test servers serve_forever(0.05) — shutdown poll was 0.5 s per web test. Suite 322 s → 99 s. Guard: tests/test_tv_waits_kept_381.py.

## Build 380
- tests/test_ai_sentences_stay_ai_380.py: 38 STAY_AI sentences with a lead, a to-do and an invoice seeded (+°F say test). morning._say: N°F/°C → N degrees; N mph → miles an hour. Suite now ~320 s — publish timeout 590.

## Build 379
- todochat came_in (today/yesterday/this week/last week/this year) → recap.collected; month spans → {month}. Full-phrase match so 'came in the mail' isn't money. tests/test_came_in_379.py (2).

## Build 378
- todochat: void_inv (one open invoice by name → delete + remember_undo(row)); late_q (is X late / when is X's invoice due) → due date + days late, only if X has an invoice, else AI; excludes anyone/everyone (stays _OWED). tests/test_invoice_questions_378.py (4).

## Build 377
- todochat.parse: payment-method suffix peel (cash/check/zelle/venmo/e-transfer/paypal/card/wire…) → inner paid cmd; 'X zelled|venmoed|sent me N' → 'X paid N'. _OWED + outstanding/late/total owed. Probe left: 'is Bob late', 'when is X's invoice due', 'cancel the X invoice', 'write off X', 'what came in this week'. tests/test_paid_method_377.py (13).

## Build 376
- weather forecast_days 7; _weekend_idx no weekday fallback; 'weekend not in forecast yet'; _ASK + bare rain/snow, temp outside. Probe with car enrolled: truck temperature still → car; 'what's the temperature' → home. tests/test_weather_weekend_376.py (4).

## Build 375
- weather.brief_line(store) (4 s timeout, cached 20 min) → morning.compose after the greeting; _RANK 'Weather:' 1. conftest fake accepts kwargs. UNTESTED live (Open-Meteo blocked here). tests/test_brief_weather_375.py (3).

## Build 374
- bravo/weather.py: parse (set_city/unit/ask + day + 'in <city>'), geocode (US/CA abbreviations pick the state), forecast (20-min cache), describe (WMO codes). Chat: after version, before clock. conftest autouse fake network for weather (help example had hit the real net). test_chat_routes_e2e weather → 'weather'. UNTESTED against live Open-Meteo (host blocked here). Next: weather line in the morning brief. tests/test_weather_374.py (6).

## Build 373
- web._VERSION_Q/_version_answer(text, updates) before clock/whatsnew in chat; 'check/look' forces a feed check. morning _ASK_BRIEF + morning/daily brief|report. todochat 370 regex drops bare 'what's on' (brief keeps it). Probe left: weather (no source — AI says so?). tests/test_version_chat_373.py (14).

## Build 372
- todochat finished: today|yesterday|this week from done_at. tests/test_what_did_i_finish_372.py (6).

## Build 371
- todochat rename (rename|reword|change the name of X to Y) → set_todo_text; remember_undo(renamed, old_text). 'I ordered the drywall' re-checked: works when the to-do is open (probe had ticked it). tests/test_todo_rename_371.py (3).

## Build 370
- todochat: today/tomorrow question forms → due-today / day tomorrow. Night sweep: 78 date test files under faketime at 23:58 and 02:30 green. Probe left: 'I ordered the drywall' (past-tense tick for 'order'), 'what did I finish today', 'snooze that', rename to-do. tests/test_today_questions_370.py (10).

## Build 369
- expenses _DEL_ITEM → {undo, item}: newest expense whose what has that word; remember_undo(expense_row) → re-add. _ASK: what did I spend on X; total spending. test_move_to_past_359 pinned to noon (was flaky 00:00–03:00). Probe left: 'gas 60' / 'home depot 85' bare (ambiguous), 'biggest expense'. tests/test_expense_by_name_369.py (4).

## Build 368
- leadchat follow: (i need to)? follow up|check in|circle back with|on <lead> → todochat.run add + stage line. tests/test_lead_follow_up_368.py (3).

## Build 367
- leadchat: "X's (phone|cell|number|email|address|website|contact) is Y" → note_for 'kind: Y' (one lead match only). tests/test_lead_contact_367.py (2).

## Build 366
- leadchat _MOVE: is/seems interested|keen, wants to talk/meet/chat/hear more, liked the pitch/quote → replied. Kept 'go ahead/move forward' = won (test_lead_everyday_more). tests/test_lead_interest_366.py (9).

## Build 365
- leadchat drop/drop_ask (needs the word lead/leads; one match only); todochat _REMOVE yields to lead phrasing; remember_undo(lead_row) → restore_lead. _SHOW + how are my leads / any leads. Probe left: 'Deck Co is interested', 'follow up with X', 'X's number is …', rename. tests/test_lead_remove_chat_365.py (5).

## Build 364
- commands _everyday: (hit|press|push)? pause|unpause|resume (it|the show…); (hit|press) play/pause (button). Probe of 45 TV phrases; left: 'next episode', bare 'back'/'select'/'ok', 'play <title>' (search not supported). tests/test_tv_pause_words_364.py (12).

## Build 363
- PAGE addSpent spentBusy guard; /api/expense/add dedupe same what(case-insens)+amount within 10 s → {ok, repeat}. Playwright iPhone SE: triple tap → 1, two posts → 1. Audited other money buttons: lead add + Part already disabled while busy. tests/test_spent_double_tap_363.py (3).

## Build 362
- todochat: ' again' peel → cmd['again']; _invoice dedupe (same who+amount, created today, unless again/past); _paid: all candidates same who → oldest. tests/test_invoice_twice_362.py (4).

## Build 361
- todochat.remember_undo(**kind); undo handles expense/invoice(+lead status/value restore)/lead; _UNDO phrases + checked first in parse ('cancel that' was stop_repeat). Expense hint → “undo”. Probe found: same invoice twice → duplicate + confusing “Which Ace Plumbing?” (next). tests/test_undo_money_361.py (9).

## Build 360
- carchat _CAR_ONLY + TOPICS: oil life / how's my oil → maintenance+odometer; trunk/tailgate/frunk/liftgate/hatch (is … open/closed) → door_states. Probe of 25 car phrases with SimulatedCar. tests/test_car_words_360.py (13). Left: 'is the battery ok' (phone vs car) to the AI.

## Build 359
- todochat move branch: when.past_when(cmd['when'], whole=True) → refuse, due unchanged. tests/test_move_to_past_359.py (5).

## Build 358
- when.PAST_WHEN/past_when(text, whole=) (moved from todochat); /api/todo/add → {keep, message} without saving; /api/todo/due → 400 for past; PAGE addTodo restores box from keep. tests/test_past_times_boxes_358.py (12).

## Build 357
- todochat._PAST_WHEN (yesterday/last night/last <weekday>/N days ago [+part of day][+clock] at end) → refuse with how-to; skipped after about/for/from/of/on/since/over/review/recap/re. tests/test_past_reminders_357.py (11).

## Build 356
- morning.job_cost_line (store.job_costs vs lead value, non-lost; over sorted by most over, then ≥90%; max 3); compose after Unpaid; _RANK 'Job costs:' 2. tests/test_brief_job_costs_356.py (2). Noted (not fixed): 'remind me to X yesterday at 3pm' keeps 'yesterday' in the text.

## Build 355
- web.lead_facts: preamble + <lead_facts> fence, strips fake open/close tags, caps 3000/field; pitch_job uses it (button + chat). Prompt-injection hardening for third-party listing text. tests/test_pitch_facts_fenced_355.py (3). Audit trio 353–355: spreadsheet formulas, link schemes, prompt fence.

## Build 354
- prospect._web: fullmatch https?://[no space/quote/<>/control], ≤500, else ''; used for website + maps in _place. PAGE map button re-checks scheme. Audit: 5 innerHTML uses are static/numeric; linkify only http(s); link() only BRAVO's own URLs. tests/test_listing_links_safe_354.py (17).

## Build 353
- export._cell: prefix ' on text cells starting = + - @ \t \r (CSV/formula injection; OWASP). Amounts untouched. tests/test_export_formula_safe_353.py (7).

## Build 352
- bravo/export.py year_rows/year_csv (paid invoices by done_at, invoices by created incl. part-paid add-back, money.part/in audit, expenses with job). POST /api/money/export {year} (2000..this year). PAGE exportYear: Blob+BOM → navigator.share(files) else <a download>. Playwright iPhone SE: download + toast OK (share sheet not testable headless). tests/test_year_export_352.py (3).

## Build 351
- todochat date peel also for billed/invoiced/bill/invoice when an amount was found; _invoice uses past_day for invoice date, due = +INVOICE_DAYS, sets created for recap, late reply. tests/test_invoice_dates_351.py (6). Money dates now done: expenses 348, paid 349, money-in 350, invoices 351.

## Build 350
- todochat.parse date peel triggers on any money-in word (paid|sent|gave|got|received|zelled|venmoed|wired|e-transferred|deposit|check); accepts deposit_q; deposit reply carries past. Non-money untouched (peel only returns for paid/deposit_q). tests/test_money_in_dates_350.py (12).

## Build 349
- todochat.parse peels expenses._PAST (aliased — todochat has its own _PAST; first try shadowed it → 327 failures, caught by the suite) / 'yesterday' off 'paid' messages → cmd['past']; _paid_at; store.audit(at=), complete_todo(at=). _PAST outer prefix no longer eats 'last'. tests/test_paid_dates_349.py (5); money_everyday_words expects past.

## Build 348
- expenses._PAST suffix peel in parse → cmd['past']; past_day (never future; future month-day → last year; bare weekday = most recent incl. today, 'last X' on X = 7 days); run dates it, shows (Dec 20), totals that month if earlier. tests/test_expense_dates_348.py (13); faketime Jan 4 probe.

## Build 347
- when._ON_DATE/_STRIP: optional on|by via conditional group (?(1)…) — bare m/d only before end/at/@. when.rolled/rolled_note (moved from todochat); move reply, /api/todo/add message, /api/todo/due message; PAGE toasts them. tests/test_year_rollover_more_347.py (15).

## Build 346
- when.say adds year if |days|>300 or other year and |days|>45. todochat._rolled + add note. Year-boundary sweep with libfaketime (faketime -f '@2027-01-01 00:30:00') over 46 date-related test files: 503 pass ×3 clocks; full suite under faketime is too slow (timed out). tests/test_year_rollover_346.py (5).

## Build 345
- todochat._NEXT → {next}; run picks earliest due within 36h else oldest created; hint uses the working 'done <text>' form. clock.HELP_TEXT. test_move_reminders pinned time. tests/test_whats_next_345.py (17). Next: audit other tests with fixed Dec 2026 dates before Jan 1.

## Build 344
- homechat._ANY: 'any/are any (of the) lights|doors|windows (still) on|open|unlocked', 'which/what lights … are on'. Probe of 24 home phrases. tests/test_home_any_344.py (12).

## Build 343
- store._insert_fresh: BEGIN IMMEDIATE, id = max(high-water setting, MAX(id)) + 1, saves the mark; used by add_todo/add_lead. tests/test_fresh_ids_343.py (4, incl. 4 threads × 25 inserts); 342 test updated (b != a).

## Build 342
- store.delete_lead parks expenses (lead_id=-id); restore_lead relinks; add_lead/restore without id clear -id parks; job_costs only lead_id>0. tests/test_deleted_lead_costs_342.py (3).

## Build 341
- store.job_costs (grouped); /api/leads adds spent; /api/expenses items carry job name. PAGE lead card spent/left/over line; Spent rows 🔨 job. tests/test_job_costs_card_341.py (3). Playwright iPhone SE: clean.

## Build 340
- expenses.lead_id column (migrated); store.add_expense(lead_id), job_expenses. expenses.job_lead (job word → every word in one lead's name; bare words via match_lead), split_job, _margin; ask 'on X' prefers matching items over a lead. lead_info shows costs. tests/test_job_costs_340.py (4).

## Build 339
- chatfix._EDGES before _FIXES: 'hey bravo,' prefix, trailing emoji, repeated ?!., trailing please, single final full stop (not abbreviations); emoji-only messages untouched. expenses._AMT hedges (like/about/around…); ALL-CAPS item → lower. tests/test_phone_typing_339.py (19). Probe: 30 phone-typed messages.

## Build 338
- expenses: fuel _LOG form (empty what → gas/diesel); strip leading a/an/the/some/my/our from what. tests/test_expense_fuel_338.py (12); test_expenses 'the permit' → 'permit'. Car probe with SimulatedCar: clean.

## Build 337
- leadchat _PITCH → {pitch: id} (known leads only); web pitch_job() shared by /api/lead/pitch and chat; Jobs.submit(shown=) → director_turn(shown=) so history keeps the owner's words. tests/test_pitch_by_chat.py (3).

## Build 336
- leadchat: _INFO → lead_info (status/value/phone/site/last 3 notes), _NOTE → add_lead_note, _ADD +as-a-lead / is-a-lead (pronoun guard), _MOVE bare won/landed, count head kept when nothing open. prospect: 'add X as a lead' only picks when X is in the last search. tests/test_lead_talk_336.py (9).

## Build 335
- commands: _BARE_APP + play; _EVERYDAY 'i want to watch/let's watch/can you put on <app>' → open; 'what is playing' → status (bare 'what's on' still not the TV). tests/test_tv_words_335.py (15). Precedence probe of 40 TV phrases vs expenses/prospect/todo.

## Build 334
- morning._say: NxM → N by M, ' @ ' → at, -$ → minus $, Tap-This-month phrase. month_wrap negative kept wording. tests/test_spoken_words_334.py (8). Probe: Jan 1 busy brief.

## Build 333
- GET /api/expenses (this month, ≤100 rows, total, collected); POST /api/expense/add, /api/expense/delete (audited). PAGE #spentcard + loadSpent/addSpent (stacked inputs after the 320px check). morning.month_wrap spent bit. tests/test_expense_card.py (3).

## Build 332
- recap.month_summary spent/kept lines + numbers['spent']; year_summary spent; leadchat.earnings wraps _earnings with a spent line; todochat _PROFIT → month. Removed store.leads(limit=1000/2000) and todos limit=1000/2000 caps; test_no_small_list_caps_left. tests/test_money_out.py (11).

## Build 331
- tailnet._run encoding=utf-8 errors=replace; errors=replace on devices/security/pc gpu/local gpu/reach. tests/test_windows_text_output.py: every text=True subprocess call must say errors= (9 found).

## Build 330
- store: expenses table + add_expense/expenses/delete_expense. bravo/expenses.py parse/run (_LOG/_ASK/_UNDO, periods, by-item totals). /api/chat before prospect + to-dos; a 'bought X for N' also runs a loose done on 'buy X'. strftime('%-d') removed from store.add_lead_note and todochat paid-q (Windows ValueError); test_no_unix_only_date_formats_anywhere. recap.collected limit 2000→5000. tests/test_expenses.py (29).

## Build 329
- todochat: _ADD_BARE (add + _ACT verb, not aimed at a draft), _OVERDUE → {show,due,overdue}; run filters due < now-60. tests/test_todo_add_overdue.py (20). Probe of 40 to-do/money phrases with AI off; remaining AI fall-throughs: expenses (no feature), "what's next".

## Build 328
- prospect: _NOT_WHAT_ANY + non-business topics, real-estate nouns only as last word; (?P<biz>) suffix overrides the topic block; _TIME_IN_WHERE; _NEAR_ME → where "" → WHERE_SETTING (saved by search()) or ask. tests/test_prospect_chat_misfires.py (23).

## Build 327
- prospect.chat_parse/chat_run (_FIND with _NOT_WHAT/_NOT_WHERE/_NOT_WHAT_ANY guards; _ADD by number/ordinal/name; _LAST top-5 memory). Wired in /api/chat before to-dos. HELP_TEXT line. tests/test_prospect_chat.py (22).

## Build 326
- PAGE linkify(box,text) used by leadNote: http(s) URLs → 🗺 Map / 🌐 Site anchors, NANP phone → tel: anchor, rest createTextNode (no innerHTML); plain-text fast path. tests/test_lead_links.py; test_lead_note_lines extracts linkify too. Playwright iPhone SE: no overflow.

## Build 325
- bravo/prospect.py: Places API (New) searchText, field mask, ideas()/score(), closed filtered, in_leads, 24h cache in settings, plain Google errors, lead_note. vault.SECRET_NAMES + BRAVO_GOOGLE_PLACES_KEY. web: GET /api/prospect/state; POST /api/prospect/{key,forget,search} (vault required). PAGE #findcard (setup / form / results / Unlink). tests/test_prospect.py (9). Playwright iPhone SE: setup + results (route-mocked) clean, add-as-lead lands in Leads. NOT tested against real Google (no key here).

## Build 324
- store.todos default limit 100 → 5000, store.leads 200 → 5000, _paid_q done scan 500 → 5000. tests/test_big_lists.py (2).

## Build 323
- PAGE keyProblem(): 401 with a key → 'old key' text in #keymsg; no key → original text. Playwright iPhone SE: no key / wrong key / short key / right key / offline. tests/test_old_key_message.py (2).

## Build 322
- homechat: _DEV + appliances; _SET2 (light color/percent, make it warmer in here); _ALEXA (comma or command verb after alexa/echo) → reply 'alexa', checked before _NOT. tests/test_home_probe_322.py (21).

## Build 321
- carchat._CAR_ONLY + trunk/tailgate/windows/hazards/defrost/charging/battery/next-service; _CONTROL + pop|shut|roll|blink|defrost…; STATUS + what's up with; maintenance + need anything; start charging excluded from the engine rule. 'flash the lights' stays non-car (test_carchat_more). tests/test_car_probe_321.py (21).

## Build 320
- commands._EVERYDAY + gaming-on / lower|raise volume / close app → home; _CANT (set volume, rewind N sec) → ask. tests/test_tv_probe_320.py (18). Fixed time-of-day assumptions in test_chat_brief + test_chat_short_times.

## Build 319
- store.roll_repeats(now) (called from todos()/due_todos()): open repeating to-dos move to the latest occurrence ≤ now, or today's if it comes round today. tests/test_repeat_rolls_forward.py (3). Probe: morning brief + spoken version on a busy day — otherwise clean.

## Build 318
- leadchat._MOVE: contacted without subject (+phoned/rang/dm), heard-back → replied, wants-a-quote → replied. clock._NIGHT in thanks_answer. tests/test_lead_contact_words.py (21). Workday-probe misses from build 316 all closed.

## Build 317
- todochat: _SHOW gotta/got; _DAY_SHOW '<day> look like'; clear-done 'say'; fetch-verb retry in done (get → ask). _PAST_BASE + grabbed/collected/fetched/dropped. tests/test_todo_misses_317.py (17); test_todo_past_tense allows the ask.

## Build 316
- recap.collected(store,start,end); leadchat.earnings leads with cash. todochat._PAID: the-rest/balance/off forms + 'X is paid up' before the generic form. tests/test_made_counts_cash.py (12). Probe misses left: 'what do I gotta do today', 'texted Garcia' (first name, contacted), 'got the screws', 'clear the done ones', "what's tomorrow look like", 'good night'.

## Build 315
- leadchat._SHOW + count forms ({'show','count'} → open/won count head; empty → 'No leads yet'). todochat._DAY_SHOW + week-look / coming-up forms → 'this week'. tests/test_leads_count_and_week.py (15). Health-check misses from build 312 all closed.

## Build 314
- todochat _DONE +3 loose forms (done <thing>, <thing> done, got <thing> <past participle>) with guards. tests/test_done_more_ways.py (17).

## Build 313
- leadchat.match_lead: 2+-word query also matches whole-word name prefixes, unioned with the 60% rule (so shared prefixes → several hits → 'Which lead?'). tests/test_lead_two_word_names.py (8).

## Build 312
- todochat _FOR_JOB tail on invoice regexes; who strips 'for the X' before an amount and a leading 'the ' before a capital; _MONEY_REQ forms (new invoice / make an invoice / charge / bill / send … a bill). tests/test_invoice_job_words.py (20). Probe misses left: 'sun valley replied' (multi-word lead, lowercase), 'done calling the inspector', 'how many leads', 'how's my week looking'.

## Build 311
- todochat _REPEAT_STOP/_REPEAT_SKIP/_REPEAT_LIST (only repeating to-dos; else re-parse with _plain=True = pre-311 meaning, so 'cancel the order'/'stop the tv' unchanged; 'don't' only as don't repeat/remind). store.restore_todo keeps repeat; set_todo_repeat. Help line. tests/test_repeat_by_chat.py (17).

## Build 310
- todos.repeat column (daily | weekdays | weekly:N | monthly:D). when.repeat_from / next_due (short month → last day) / repeat_label. store.complete_todo makes the next copy; untick removes it. todochat._add_repeating + 'remind me every X to Y' reorder; /api/todo/add and _todo_view repeat_label; PAGE 🔁 line. tests/test_repeating_todos.py (15). Playwright iPhone SE: label shows, no overflow, no JS errors.

## Build 309
- todochat._MOVE + postpone/delay, for/til; _SHIFT (relative to current due); _move_due uses when.due_from_box only when every word is a time word (_TIME_WORDS), else due_from. tests/test_move_reminders.py (13).

## Build 308
- chatfix: tomorrow misspellings/short forms; ' @ N' → ' at N'; short weekday only before a time → 'on <day>'. when.due_from: _ON_DATE ('on|by' + m/d or month d) → that date, time from the rest (default 9 AM); _STRIP removes it. tests/test_chat_short_times.py (10).

## Build 307
- when.due_from_box: box-only normaliser (abbrevs, @, 9a, weekend, after lunch, bare number → 'at N', bare weekday → 'on X', '<day> morning'), m/d and month-name dates (roll to next year), then due_from. /api/todo/due uses it; chat keeps due_from. tests/test_due_box.py (29).

## Build 306
- SW_JS at /sw.js (no key): navigate GETs to / only; network-first, cache.put('/') (no ?k=), offline → cached page (its own offlineShow banner) or a tiny fallback. PAGE registers it on https: or localhost. Playwright (localhost): sw active, cache keys ['/'], server killed → page title BRAVO + banner. tests/test_offline_copy.py.

## Build 305
- away_state(st); GET /connect/away-state (this PC only, proxied → 403) → {state}. _away_html not-ready branches poll it every 10 s and reload on change; steps no longer say refresh. tests/test_away_autorefresh.py.

## Build 304
- Away probe (Playwright, /api aborted): offlineShow already clear. state text de-jargoned; tsHost (100.x / *.ts.net) swaps the Wi-Fi check for the Tailscale one; number host adds the away-from-home line. Note: a service worker would let the Home Screen icon open offline, but iOS only allows it on HTTPS — revisit once Tailscale serve (HTTPS) is set up. tests/test_offline_away.py.

## Build 303
- Busy-day voice probe. morning._shorten appends '; and N more' when it drops items from a '; ' list (counted into the length). tests/test_spoken_and_more.py.

## Build 302
- clock.thanks_answer (anchored; no ok/yes/sure/no thanks) appended to the /api/chat local chain. tests/test_thanks.py (20).

## Build 301
- morning.chat_brief (_ASK_BRIEF, anchored; drops the Question paragraph) wired after clock/help/whatsnew in /api/chat. Checked no overlap with todochat/leadchat. HELP_TEXT +1 (test_help_examples_work runs it). tests/test_chat_brief.py.

## Build 300
- Health check: workday probe 37 msgs (34 local; 'good morning'/'thanks' → AI by design; 'Rivera signed' miss). tabfull.js on all 10 tabs: over [], smallBtns [], errors []. leadchat._first_name_ask: business leads allowed when the typed word starts with a capital in the original text. 2 build-298 cases moved to lowercase. tests/test_lead_first_name.py +5.

## Build 299
- First-name money probe: matching already word-subset (works). _paid passes the invoice's 'who' to _part_paid; _paid_q 'Yes' line uses the done invoice's name. tests/test_paid_full_name.py.

## Build 298
- leadchat._first_name_ask on _MOVE and _QUOTED when match_lead finds nothing: whole first word of a 2-3 word person-looking lead (no _BUSINESS word, apostrophe or digit) → {'ask'} with the sentence re-written to the full name; run() returns ask. No state change. tests/test_lead_first_name.py.

## Build 297
- big.js re-run (earn): 320px, no overflow/small buttons, errors []. Same-name probe: _paid and _change_order ambiguity replies now list who+remaining amount from open_invoices and the exact phrase (with the part/half amount). tests/test_which_bob.py.

## Build 296
- todochat _CO third branch (a4/w3): amount before the name. 'the inspector call is done' already works when the to-do is on the list (in the 295 sweep it had been removed by the undo bug). tests/test_change_order_forms.py (10).

## Build 295
- Workday sweep: 41 mixed messages through /api/chat. Bug: todochat._LAST_REMOVED lived 15 min regardless of other messages. web /api/chat now clears it for every message that isn't an undo (that message's own add/remove re-sets it). tests/test_undo_only_last.py (old code fails 2/3). Sweep leftovers for later: 'change order 1200 for X' and 'the inspector call is done' → AI.

## Build 294
- commands._EVERYDAY rewrites (streaming apps only) before parsing; _GAME → ask (needs ≥1 TV). Bare "play" deliberately NOT mapped (Roku Play is a play/pause toggle). tests/test_tv_talk_like_a_person.py incl. non-TV negatives and /api/chat with no to-do created.

## Build 293
- chatfix: sent/gave/wired/e-transferred + amount → 'paid me N'; zelled/venmoed/cashapped me → paid; lookbehinds skip 'i '/'we '. todochat: _OWED + has everyone paid / anyone late / anybody owe; _DEPOSIT → deposit_q (skipped when an amount is present); _PART[0] allows 'for the X' and today/yesterday. 2 old tests updated. tests/test_money_everyday_words.py (23).

## Build 292
- HELP_TEXT +6 examples (test_help_examples_work runs each through /api/chat; Roku stub now lists tvinput.hdmi2 like a real Roku TV). todochat undo: parse flags bare 'undo/undo that/undo it' → local 'Nothing for me to undo'; 'I didn't mean that' still → AI. commands launch: hdmi N with no tvinput.* apps → stick/box message. 3 old undo tests updated. tests/test_help_misses.py.

## Build 291
- New-Year sweep (Dec records, brief at 2027-01-01 07:00). todochat _PERIOD → recap.named_month (latest past occurrence; year suffix when not this year) / recap.year_summary (per-month numbers + won value; January hint toward last year). morning._shorten no longer cuts inside 'Heading:' and splits '; ' lists. tests/test_year_and_named_month.py (9).

## Build 290
- plainerr.http_words(status). Used in HA ping/run and smarthome control/launch messages. test_roku_locked expectation updated. tests/test_http_words.py guards against '(answered|refused) {status}' in message lines.

## Build 289
- carShow command onclick: catch → plain network/timeout message (timeout re-reads status in 3 s); 'key' rethrown. automotive.PERM_LABEL mirrors PAGE CARPERM (test keeps them in step); run_command's not-permitted message uses it. Playwright old vs new: old stuck on 'Sending…', new says nothing was sent, buttons live, locks still 'locked'. test_automotive updated. tests/test_car_tap_offline.py.

## Build 288
- 5 'X.disabled=true;await api(…)' → try/finally re-enable; update (x, f) and setupBrain → catch: re-enable + rethrow (toast still shows). Playwright old vs new on Paid: old disabled=true after failed tap, new re-enabled, retry marks paid. tests/test_buttons_recover.py bans the pattern.

## Build 287
- undoBar: try/catch around undo(); on failure re-show with the same callback for 20 s. Existing unhandledrejection toast gated on a trusted click within 130 s (lastTap). First draft added a second global handler — removed once the existing one was found. Playwright (iPhone SE): bg failure quiet, tap failure toasts, failed undo → bar back → retry restores. tests/test_tap_offline.py.

## Build 286
- PAGE: queued {kind,t,at} set in sendFail only on a network error; refresh1 success → sendQueued (≤120 s, box unchanged) → send(kind) + toast. Verified in Playwright (iPhone SE) with /api routes aborted then restored: banner text, auto-send, answer shown. test_send_offline updated for sendFail(e,kind,t). tests/test_send_when_back.py runs sendQueued's rules in node.

## Build 285
- homechat: _ANY → look_any (light/switch/fan on, lock unlocked, cover open), _TEMP → look_temp (climate current/target + temperature sensors), _ALL_OFF → change; 'set' moved to _SET (thermostat/heat/ac/temp/alarm only); _NOT += gfci/afci/wiring/to led/supplier/order/buy/pick up. Still nothing is ever sent to a device from chat. tests/test_home_anything_temp.py (13).

## Build 284
- recap/morning _cash wrappers → todochat._cash for Collected / Billed / Still owed (month), weekly collected/owed, month_wrap collected/billed, _unpaid_line total. Lead-value lines untouched (estimates). tests/test_recap_cents.py (3).

## Build 283
- PAGE cash(v) (en-US, cents only when non-integer) replaces all 6 '"$"+Math.round(x).toLocaleString()' (owed list/total/confirm/prompt, won sum, lead value button). test_lead_value_ui updated. tests/test_money_tab_cents.py runs cash() in node and bans the old pattern. node --check + ES2017 gate.

## Build 282
- todochat._cash (cents only when non-integer) for invoice text, owed lines/totals, logged payments; morning._owes_note uses it. _cap skips http(s)://, www. Long-text probe at 320 px (long.js): no overflow, no small buttons. tests/test_invoice_cents.py (3).

## Build 281
- Busy-day probe (3 late invoices, 6 to-dos today, low tire + tailgate open, an unanswered quote): spoken brief 75 words, order safety → money → today. Found due[:4] with no remainder count; added 'Plus N more'. tests/test_morning_busy_day.py (2).

## Build 280
- commands: _console() names, 'console:'/'remember:' tokens from _input_cmd; run(..., store=) handles console (setting tv_input:<dev>:<box>, else ask + tv_input_pending) and remember_input (saves, presses nothing); a launch of 'hdmi N' within 5 min of the ask saves it. web passes store. tests/test_tv_console_input.py (6); test_tv_inputs ask cases trimmed.

## Build 279
- commands._input_cmd: bare hdmi forms → launch 'hdmi N' (existing tvinput.hdmiN app path, match_app handles renamed inputs); console names / bare 'change the input' → ask. Marks the single TV as mentioned. First tried separate ECP InputHDMI keys — dropped: the launch path already existed (test_tv_phrases), so no duplicate route. tests/test_tv_inputs.py (13).

## Build 278
- commands._BARE_APP (fixed streaming list) marks the single TV as mentioned; _APP_ALIAS tried only if the first match fails; 'select' action (ECP Select); _BARE_REMOTE += channel up/down, next/previous channel, skip ahead, press ok. test_commands' 'open netflix must not launch' case replaced with 'open notepad' (deliberate change: one TV = the only target). tests/test_tv_bare_apps.py (20).

## Build 277
- todochat._paid no-invoice branch: part == 'half' → half of the matched lead's value (audit money.in), else ask. tests/test_paid_half_no_invoice.py (3).

## Build 276
- leadchat._PIPELINE += everyday phrasings (plumbing-pipeline questions excluded by the anchored match). Pipeline reply lists up to 8 open leads (replied first, then value desc) and puts the no-price tip on its own line. test_lead_quotes updated for the new layout. tests/test_pipeline_list.py (13).

## Build 275
- todochat _CO (two shapes, amount required, k suffix) → _change_order: open invoice by name words (raise amount, '+$X change order' note, audit money.change_order) else lead (set_lead_value + note, audit lead.change_order) else '' → AI. Verified through /api/chat (leadchat doesn't grab it). tests/test_change_order.py (10).

## Build 274
- todochat _OWE_Q / _QUOTE_Q (multi-alternative, first matched group) → _owe_q (open invoices by name words, else lead → 'Nothing open', else '' → AI) and _quote_q (lead value + stage). tests/test_owe_quote_q.py (6). Remaining from the 273 probe: change orders, 'paid half' with no invoice, 'what's my pipeline'.

## Build 273
- Probe: quotes/deposits/change orders. todochat._paid without an open invoice + amount → audit money.in {who, amt}. recap.month_summary counts money.in as `direct`; part_payments returns them with todo=None; money_lines adds them ("N other payments"). Collected wording now comma-joined. Backlog from the probe: change orders, "how much does X owe me", "what did I quote X", "X paid half" without invoice, "what's my pipeline". tests/test_money_without_invoice.py (3).

## Build 272
- morning.car_line(store): up to 3 vehicles, au.status + carchat.heads_up, never raises; inserted after Security in compose; _RANK 'Before you drive:' = 1. tests/test_morning_car.py (3).

## Build 271
- /api/automotive/status adds heads_up = carchat.heads_up(readings) when ok. carShow draws an orange .carwarn line under the name/pretend-car note. tests/test_car_tab_heads_up.py (3); node --check + ES2017 gate.

## Build 270
- Odd-readings probe on the simulated car. carchat.heads_up(readings): door_states not 'all closed', tire < 207 kPa (30 psi) or < 85% of the highest (positions FL/FR/RL/RR), battery/fuel < 20%; only supported+permitted readings. Shown on overview/problems; tires question keeps tire warnings only. _CAR_ONLY += 'how are the tires', 'tires low/flat'. EV gas question → battery+range with 'it's electric, no gas tank'. conftest autouse clears automotive._LIVE (process-wide adapter cache leaked a pretend truck between tests). Updated test_carchat + test_carchat_gas_truck for the EV wording. tests/test_car_heads_up.py.

## Build 269
- todochat._near_dupe: same word count, exactly one differing word, both alphabetic ≥3 letters, one edit apart (_one_typo), not a capitalized mid-sentence word in either text, no digits. Never blocks the add. _LAST_REMOVED now holds either row (removed) or added (id); undo deletes an undone add only if still open. tests/test_todo_near_dupe.py (8).

## Build 268
- New bravo/chatfix.tidy: narrow regex fixes + spelled-out money (units/tens × hundred/thousand/grand). /api/chat routes on the tidied text; chat_append / add_done / the AI job get raw. Guarded: 'turn of' only before tv/lights/it…, 'has paid' only at the end. 35-sentence typo probe before/after. tests/test_chatfix.py (24).

## Build 267
- Day-one probe of Mind + PC tabs (320px, fresh install): clean. 'Temp files: counting…' looked stuck in one capture but polling showed it fills on the next 3 s pcRefresh — not a bug. sizeMB() in PAGE + pc.size_mb() for the text summary; ≥2000 MB adds the Clean temp hint. tests/test_temp_size_words.py (runs the JS helper in node).

## Build 266
- /api/state 'idle' = no objectives, no pending approvals, no memory rows. Page: #idlex card shown and briefx/statusx cards hidden while idle. Playwright 320px fresh install: one card, no overflow, no errors. tests/test_brief_day_one.py.

## Build 265
- test_chat_routes_e2e: +13 cases (260–264) with a 'day' 📅 signature, + cancel→undo→undo sequence through /api/chat (second undo must not be handled). All green first run.

## Build 264
- leadchat _MOVE: won/lost phrasings + 'met' pseudo-stage (met with/talked to/spoke with/visited/…, optional time tail) → move contacted + met flag; run notes 'Talked with them', moves only from new, no quote hint for won/lost. Needs a single lead match, so 'talked to my wife' / 'met with the inspector' stay with the AI. tests/test_lead_everyday_more.py (19).

## Build 263
- _REMOVE += cancel|call off|skip with strict flag → _close_match (same _todo_key, or ≥2 non-filler query words ⊆ to-do words). _UNDO → {undo}; _LAST_REMOVED (module-level, 15 min, one shot, cleared by autouse conftest fixture) + store.restore_todo. test_todo_everyday's 'cancel the order' → AI caught the first loose version. tests/test_chat_cancel_undo.py (11).

## Build 262
- todochat._DAY_SHOW → {day}; _day_list uses when.due_from('x '+day) for the date (this week = next 7 days). Excludes 'what's on tv tomorrow', weather, 'what are you doing friday'. Through /api/chat with a Roku present: handled before the TV router. HELP_TEXT gets the example (so test_help_examples_work covers it). tests/test_day_list.py (11).

## Build 261
- todochat._SAY_AS/_money_say rewrites imperative billing and check/deposit phrasings into 'billed X N' / 'got N from X' before the _INVOICE/_PART/_PAID loops. Amount required for imperatives so 'invoice the client' / 'bill Johnson' stay with the AI. tests/test_money_everyday_say.py (13). Backlog left from 260's probe: what do I have tomorrow / what's on for friday, cancel the supplier call, X accepted the quote, met with X today.

## Build 260
- 26-sentence construction probe through /api/chat. Fixed in todochat add: _todo_key (lower, collapse spaces, strip punctuation and leading the/a/an/my) + _same_todo; a due on an existing match now set_todo_due instead of being dropped. Still to AI (backlog): 'invoice X 5500', 'got a check from X for 1200', 'X sent the deposit', 'what do I have tomorrow', "what's on for friday", 'cancel the supplier call', 'X accepted the quote', 'met with X today'. tests/test_todo_add_existing.py.

## Build 259
- /api/todos adds owes (morning._owed_by_name + _owes_note) to open, non-'Get paid' items; loadTodos shows a 12px green sub-line. Playwright 320px: fits, 0 overflow, 0 small buttons. tests/test_todo_owes_line.py.

## Build 258
- Busy-weekday spoken brief probe: 53–59 words (~25 s), nothing said twice. Gap found: due to-do naming a debtor didn't mention the debt. morning._owed_by_name (open invoices summed per customer) + _owes_note (whole-word match, longest name first, skips 'Get paid:' items). tests/test_morning_owes_on_call.py.

## Build 257
- Same pattern as 256 for leads: /api/lead/delete returns undo row; /api/lead/restore → store.restore_lead (columns from PRAGMA, same id when free, status whitelisted, 400 on junk). confirm() removed; test_leads_ui updated. Playwright 320px: no dialog, delete hid Deck Co, Undo restored it. Lesson from 256: commit+push only after make publish succeeds.

## Build 256
- /api/todo/delete returns the deleted row as undo; new /api/todo/restore → store.restore_todo(row) re-inserts with the same id when free (else a new id), created/done/done_at/due preserved; 400 on junk. Page: confirm() removed, undoBar with restore. Playwright 320px with 60 to-dos: no dialog, 60→59, bar shown, Undo restored #45. tests/test_todo_delete_undo.py.

## Build 255
- Probe: 60 to-dos, Show more ×2, tick #45 at 320px — scroll held, item silently moved to the done section. Added undoBar(text, undo): fixed bottom snackbar (safe-area aware), 44px Undo, 6 s. Tick (not untick) shows it; Undo PUTs done:false and reloads. Playwright: bar visible 500–556 of 568, within 320 width, Undo restored ⬜, no page errors. tests/test_todo_undo_bar.py.

## Build 254
- bravo/plainerr.why(e): exception → short reason. Replaced type(e).__name__ in ~20 owner-facing messages across carchat, devicecheck, devices, fileinspect, homeassistant, modellab, obd, pc, web. Detail text kept in brackets where it helps debugging (brain test, PC action). Exempt: cli, agents, local, orchestrator, tailnet, logs/audit. tests/test_plain_errors.py scans for regressions (≤3 allowed: AI-team text + setup log). devices: missing arp/ip tool gets its own wording.

## Build 253
- Dead-TV probe (_default_http raising OSError). smarthome.unreachable(name, action) replaces f'({type(e).__name__})' in control/launch; commands status/launch drop the class name; run() avoids 'TV: Couldn't reach TV'. Discovery errors plain. ensure_reachable: _SEARCHED_LATELY[(id, host)] cooldown 60 s after a failed relocate (cleared on success); autouse conftest fixture clears it. tests/test_tv_unplugged.py. Not verified against a real unplugged Roku.

## Build 252
- loadLeads: WON map of normalized names from r.leads; open leads with a hit get a green sub-line in the name cell. Playwright on iPhone SE (320px): badge on the open card only, 0 overflow, 0 small buttons, no page errors.

## Build 251
- leadchat._welcome_back on add: same normalized name with status won → month/year of the latest win (updated), its value, and a count when >1. Lost leads don't count. Tests appended to test_repeat_customer.py.

## Build 250
- Read every HELP_TEXT example's answer in order through /api/chat. Billing marks the lead won, so the next example's "new lead: Ace Plumbing" legitimately made a second lead and every move/for dead-ended on 'Which lead?'. leadchat._same_name_pick at run(): identical normalized names → the single open one, or the latest if all closed; different names still ask. tests/test_repeat_customer.py.

## Build 249
- release/date_sweep.py + release/dateshift/sitecustomize.py: shifts time.time/localtime/gmtime/strftime/ctime via BRAVO_SHIFT (bravo uses only the time module; no datetime.now). Deselects the two tests that age real files on disk (test_pc clean_temp, test_vault phone_flow — security check reads backup st_mtime). Sweep: 2027-01-01 09:00, 07-04 10:00, 03-14 02:30, 12-31 23:50 → all green apart from those two. libfaketime was tried first and abandoned: a frozen clock hangs the job workers, and an offset clock stalled pytest at 13%.

## Build 248
- Christmas-morning probe. _say drops the '<name> paid' hint (the >-strip garbled it). hol[1]==0: unpaid prefix softened (rank 4), quiet-night nag dropped. test_leads.test_morning_money_nudge + test_who_owes_me.test_brief_keeps_very_late_invoices used the real clock and failed on Dec 25 (build 225's wording) — now patch clock.next_holiday. Tests in test_morning_on_the_holiday.py.

## Build 247
- test_chat_routes_e2e: TV_CASES with a fake smarthome._default_http recording POST keypresses (exact sequence asserted, [] for must-not-press). All 8 green first time.

## Build 246
- tests/test_chat_routes_e2e.py: seeded store (2 leads, a to-do, simulated truck) → POST /api/chat per case; shortcut cases must be handled and carry their area's signature; AI cases must not be handled (checked they reach the scripted team). Covers web.py's routing glue, where 245's regression lived. Add a case whenever a probe finds a misroute.

## Build 245
- Regression found by a mixed probe: loose past-tense todo (235) beat lead_msg; with no matching to-do it went to the AI and the lead never moved. web /api/chat: loose todo + lead_msg → run both, join replies. tests/test_past_tense_leads.py (through /api/chat).

## Build 244
- homechat.look(): match words to friendly names (+ domain hints: light/lock/garage/fan/thermostat), same states the PC card already shows; reply() reads when a client exists, never calls run(). Unreachable/no-match replies honest. web passes the HA client. tests/test_homechat_reads.py (fake hub asserts run() is never called). Not tried with a real Home Assistant.

## Build 243
- #carintro hidden by carLoad when vehicles exist (~350 px saved at 320 px wide); tip text updated to gas-truck phrases from build 236. Screenshot check: 0 overflow / small buttons. tests/test_car_tab_top.py.

## Build 242
- PAGE WANT_REMOTE shortcut in send() (local; nothing sent): openTab pc → await smartLoad → pcJumpSettled (re-aim at 0.5/1.2/2.5 s, stops on touch/wheel/key). Playwright caught two bugs: 'No TV added yet' shown before the list loaded; jump landing 600 px short as cards above loaded. test_draft/test_send_offline counts updated for the local shortcut (asserted it calls no api).

## Build 241
- #pcjump row (44px) + pcJump(); ids seccard/awaycard; smartcard → smartlist when devices exist. Playwright 320 px with 8 TVs: lands with the first remote at the top, 0 overflow. tests/test_pc_jump.py.

## Build 240
- Load test of PC tab with 8 TVs at 320 px: 0 overflow / small buttons, 2.5 s first paint. Found: disk total had no unit and decimals; uptime 'on for 0 h'. upFor(); rounded GB. tests/test_pc_card_labels.py. Note: PC tab is ~9,400 px — the TV remote sits far down; consider moving devices up.

## Build 239
- loadLeads: sort by status rank, LEAD_PAGE=15 + Show more. First try used `??` — check_js (ES2017 gate) caught it; replaced with `in` checks. Playwright 40-lead load: replied lead first, 15 cards, button works.

## Build 238
- Load test at 320 px: 40 leads, 60 to-dos, 15 invoices — 0 overflow, 0 small buttons on Chat/To-do/Money/Brief; tabs render in <1 s. loadTodos: sort open→due asc→rest; TODO_PAGE=20 with Show more. Money tab (16,000 px with 40 leads) is next. tests/test_todo_paging.py.

## Build 237
- Read a busy synthetic brief aloud. morning._say: ' (9:00 AM)' → ' at 9 AM', ':00 AM' → ' AM'. _unpaid_line sorts by (late days desc, amount desc); test_morning_unpaid_grouped overflow expectation updated. tests/test_morning_spoken_polish.py.

## Build 236
- Probe: 26 truck sentences. carchat: _CAR_ONLY + need gas / how far can I go / miles left on the tank; service topic + problems/issues; 'why is my check engine light on' → codes (lookahead in _OFFTOPIC; P-code meaning still → AI). STATUS tuple adds fuel_level + maintenance_alerts; unsupported/not-permitted skipped only in the overview. tests/test_carchat_gas_truck.py.

## Build 235
- Probe: 19 to-do sentences on a list with near-duplicates. todochat: bulk mark/clear → {'say'} refusal (bug: 'mark all done' matched 'all' as an item). _PAST (called/ordered/picked up/got/…) → loose done with base verb; vague objects rejected. find(): 4th pass on crude stems (calling→call). test_todochat_more 'clear my list' now expects the refusal. tests/test_todo_past_tense.py.

## Build 234
- PAGE leadNote(): pre-line, first + … + last 2 when >3, 44px 'Show all N notes'. Playwright iPhone SE with a 5-note lead: 0 overflow / small buttons, expand works. tests/test_lead_note_lines.py runs leadNote in node with a DOM stub.

## Build 233
- store.add_lead_note (dated line appended). leadchat _WANTS (wants/needs/asked for/…; one matching lead; must name a day via when.due_from) → note + timed to-do (trailing by/before stripped). Corpus test caught the no-day case. tests/test_lead_wants.py incl. /api/chat.

## Build 232
- leadchat _GHOST (5 patterns; needs exactly one matching lead, so 'my wife is ignoring me' → AI) → _ghost(): age from updated, nudge at ≥3 days, one timed to-do (dedup by prefix), closed leads not re-opened. _SHOW + who should I call/haven't heard from/who's ghosting me. tests/test_lead_ghosting.py incl. /api/chat.

## Build 231
- commands._BARE_REMOTE + too loud/quiet, can't hear it (existing volume rules pick repeat 3/5). 'stop|kill|end [the] [≤3 words] tv' → ask pause-or-off (excludes about/talking/watching…). 'put the game on' still → AI (needs app/channel knowledge). tests/test_tv_everyday.py.

## Build 230
- recap.month_summary(numbers=True) → dict (shared math); morning.month_wrap(); added on tm_mday==1 after 4 AM; speak rank 3. tests/test_morning_month_wrap.py (seeds December by pinning time.time).

## Build 229
- GET /api/month, /api/month/last → recap.month_summary. PAGE loadMonth() renders into #recapout. Playwright iPhone SE: 0 overflow, 0 small buttons, buttons 64px tall; summary shows with a billed invoice. tests/test_month_button.py.

## Build 228
- recap.month_summary(store, now, last) (calendar month, local); billed adds back '$X paid so far'. todochat _MONTH → {'month': this|last}; bare 'how am I doing' left to the AI (may be personal). tests/test_month_summary.py.

## Build 227
- todochat _PAID_Q (did/has/have X pay|paid [me|up|yet|the invoice]; is X paid [up]) → {'paid_q'}; _paid_q matches open invoices by words, else latest done 'Get paid:' by done_at. Rejects I/we/you/it/everyone. tests/test_did_they_pay.py (incl. through /api/chat).

## Build 226
- Probe sent6 (35 everyday sentences through the router). todochat: remind-me-<when>-to rewrite, timer → timed add, wake/alarm → {'say'} honest reply (run returns it), _MOVE rejects status words. leadchat: move/put/set X to|in <status>. Still to the AI (fine): weather, 'did Bob pay', 'how am I doing this month', 'put the game on'. tests/test_chat_everyday_more.py.

## Build 225
- morning: hol[1]==0 → money line prefix 'When you're back at it:' (rank 4). Clock sweep: full suite in parallel under Etc/GMT+2 (Wed 23:43), GMT-2 (Thu 03:43), GMT-3 (Thu 04:43), GMT-14 (Thu 15:43) — all 1437 green; static scan of unpinned time-word asserts found only rolling-week windows (safe). tests/test_morning_on_the_holiday.py.

## Build 224
- All 5 remaining `if(noBrain){openTab("brain")}` → needBrain() (toast + open). Playwright with no brain: thinkNow/labAsk/earnDo/doAllTodos land on brain tab with the toast; only request seen is the background state poll.
- test_todo_everyday.test_move pinned to Wed noon: it failed just after midnight on a Thursday (real-clock dependence; caught by make publish).

## Build 223
- PAGE needBrain() guard on thinkNow/scanNow/evolveNow/marathon(start). Read through the Mind tab at 320 px (wording fine; 0 overflow/small buttons). Playwright: with no brain each lands on the brain tab, toast shown, zero /api calls for the job. tests/test_mind_needs_brain.py.

## Build 222
- PAGE: hm12(), mdLite() (DOM-built, textContent only), briefx pre→div, newbox ▸. Playwright iPhone SE full-page of Brief + Mind: 0 overflow, 0 small buttons; Mind not yet read through. tests/test_brief_tab_readable.py (runs hm12 in node).

## Build 221
- carVal: numbers toLocaleString; no space before %/°F; Remove min-height 44. Playwright iPhone SE with a simulated car: 0 overflow, 0 small buttons (was Remove 154×21). tests/test_car_card_format.py.

## Build 220
- REMOTE + HA_LABEL text labels; device 🗑️ min 44×44 + aria-label. Playwright iPhone SE with a test Roku added: 0 overflow, 0 small buttons (was 🗑️ 41×33). tests/test_remote_labels.py.

## Build 219
- carchat: engine on/off/running question → fixed ask (after _ENGINE_HOT so overheating wins); _CAR_ONLY +'is the engine (on|running|off)'. homechat verbs +flash/blink/flicker. tests/test_carchat_engine_on.py (11).

## Build 218
- carchat._CAR_ONLY +mileage/where did I park$/warning|dash lights/oil change/my tires/honk|beep/flash headlights; TOPICS +oil change (alerts+odometer), dash lights; _CONTROL +beep; _GENERAL +rate/reimburs/deduct/tax/irs/log. Probe of 34 car sentences. tests/test_carchat_more.py (22).

## Build 217
- morning._unpaid_line (single unchanged; multi: total + count, shared lateness once, >4 → 'and N more'). tests/test_morning_unpaid_grouped.py.

## Build 216
- morning.money_nudge excludes 'get paid' and due ≤ end of today from the to-do count; 'N more to-dos on your list' when some were listed above. Found by reading a busy-day brief + spoken version (66 words). Backlog: spoken Unpaid repeats '(3 days late)' per invoice. tests/test_morning_no_double_count.py.

## Build 215
- clock.HELP_TEXT refreshed (34 examples, all pass test_help_examples_work end to end; replies eyeballed). whatsnew._one_line joins a heading bullet with its first sub-bullet. todochat._paid no-invoice reply keeps the part amount.

## Build 214
- leadchat._QUOTED (2 patterns → move contacted + value; existing replied/won guards apply, value still saved) and _PIPELINE → {'pipeline'} (open = new/contacted/replied; total, hot = replied, unpriced count + example). tests/test_lead_quotes.py (17).

## Build 213
- todochat._SHOW +4 alternatives (left/plate/how many/what else/working on). tests/test_todo_show_phrases.py (17).

## Build 212
- todochat: _DONE +3 loose patterns (vague subjects rejected), _MOVE (push/move/bump/reschedule/snooze → when.due_from; non-time → AI), _REMOVE (delete/remove/forget/never mind/scratch; not cancel/drop). run(): move/remove skip 'get paid' unless 'paid'. web: car/home checks also run when the todo parse is loose. tests/test_todo_everyday.py (30).

## Build 211
- POST /api/owed/part {id, amount} → todochat._part_paid (checks it's an open 'Get paid' to-do; amount via leadchat._dollars). Owed card rows wrap; Part button only when amount known. Checked at 320 px in Playwright: 0 overflow, 0 small buttons. tests/test_owed_part.py.

## Build 210
- _part_paid logs audit 'money.part' {todo, amt}; recap.part_payments(store, now) reads the week's; money_lines(todos, now, parts) = paid-this-week remaining amounts + this week's parts, invoice count = distinct ids. Replaces build 209's so-far add-back (which counted older weeks' parts). tests/test_partial_payments.py (+2).

## Build 209
- todochat._PART (3 patterns) → {'paid', 'part'}; _part_paid rewrites the 'Get paid' text (remaining amount first, '; $X paid so far)' note) via new store.set_todo_text; overpay note. recap.money_lines adds so-far for paid invoices. Part-payments on still-open invoices aren't in 'collected this week' (no per-payment timestamps) — backlog. tests/test_partial_payments.py (12).

## Build 208
- todochat._dollarize (trailing bare amount ≥3 digits/comma/k, or 'for N' → $), _MONEY '$' without for/of, owes-me pattern, _payer rejects 'my/our …' except customer/client. Probe sent5.txt (35 money/lead sentences). Still AI: partial payments ('paid half', 'paid 2000 of 4500' — deliberately), 'I quoted X 6500', pipeline total, 'X paid 4500'. tests/test_invoice_amounts.py.

## Build 207
- commands._BARE_REMOTE (whole-message allowlist, no power, no bare 'play' — test_commands keeps it for the AI) → mentioned=True, dev=tvs[0] if one. tests/test_tv_bare.py (24).

## Build 206
- bravo/homechat.py: parse (imperative device verbs + nouns, state questions, 'did I lock…'; excludes TV/car/work/remind/advice words) → fixed reply (HA connected or not); wired after carchat in /api/chat, audit chat.home. Probe sent3.txt (54 sentences). tests/test_homechat.py (37). Backlog seen: bare 'pause'/'volume up' with one TV still go to the AI.

## Build 205
- loadTodos due line uses t.overdue from _todo_view (build 204). Test in test_duebar.py. test_due_todos (pins TZ=New_York) asserted "tomorrow" on the real clock — failed at 00:51 NY after build 202's late-night rule; now pins time.time to noon. Full suite green at 02:51 Sao_Paulo.

## Build 204
- _todo_view adds 'overdue' via morning._overdue (> 1 h past due). renderDue: wrap layout, 44 px buttons, inv branch. Checked by calling renderDue with sample items in Playwright (iPhone SE): 0 overflow, 0 small buttons. tests/test_duebar.py.

## Build 203
- morning._greeting <4 → "You're up late" (speak rank updated); _overdue via todochat.late_days. Two old tests asserted startswith('Good') on the real clock (would fail nightly 12–4 AM) — now accept both. tests/test_morning_late_night.py; green in UTC 03:50 and LA.

## Build 202
- when: LATE_NIGHT_END=4 (tomorrow→day 0 before 4 AM); passed today/tonight/this-<part> → now+60s; eod/cob → 17:00 (+strip). Two old tests asserted 'tomorrow' against the real clock — they'd have failed nightly 12–4 AM; now hour-aware. tests/test_when_late_night.py. Suite green in UTC 02:50 and LA 18:49.

## Build 201
- todochat.late_days (local calendar dates via noon mktime, DST-safe) used by owed_line and /api/owed (+due_today); PAGE shows 'due today'. Time-of-day sweep: TZ=Kiritimati/Kolkata/LA/Pago_Pago/Azores/Noronha/UTC — only Noronha (23:53) failed before; all green after. Fixed-clock tests incl. DST + New Year.

## Build 200
- bravo/whatsnew.py (recent/answer from CHANGELOG.md, packaged with installs); chat route after clock/help; GET /api/whatsnew; Brief <details> card. CHANGELOG reordered (my insert-before-first-'## Build' landed under the 99…45 block; 199 glued to a limitations line). tests/test_whatsnew.py guards order + top == BUILD.
- owed_line/late_days: round to nearest day, min 1 when overdue (15 h late read 'not due yet' — surfaced by the suite running after midnight).

## Build 199
- test_only_one_count_runs_at_a_time: own _TEMP_BUSY lock via monkeypatch. Reproduced the flake by holding the shared lock (calls=0), and proved the fixed test passes under that exact condition. Full suite green twice in a row.

## Build 198
- homeassistant.HA.run: POST exceptions → _never_sent (refused/no route/DNS) vs unsure (timeout/reset) → read back, sent:True, unverified. Pre-read failure still raises (existing test caught my first draft sending anyway). tests/test_ha_slow_send.py. Note: test_temp_count_bg failed once under full-suite load, passed 3/3 alone — watch it.

## Build 197
- smarthome.ROKU_LOCKED + roku_problem(err); control() 403 branch; commands.run status/launch + /api/smart/check + /api/smart/apps use it. Dropout probe on Roku paths: all honest already. tests/test_roku_locked.py.

## Build 196
- obd.Elm.ask raises ObdError on EOF or no '>' prompt before timeout; check() requires a 43/47 header or NO DATA in mode 03/07 replies before reporting zero codes. Dropout injected at every step: old code returned ok:True at all of them. tests/test_obd_dropout.py. Not verified on a real adapter.

## Build 195
- Audited every complete_todo caller: todochat done-path filters 'Get paid:' unless the query says paid; Jobs._finish_todo skips them; _payer rejects ':' in names. tests in test_todo_invoices.py.

## Build 194
- /api/todo/do-all filters 'Get paid:' to-dos; /api/todo/do refuses them. loadTodos: inv rows → Paid button + border. Tests fail 3/3 on the old code, pass now. tests/test_todo_invoices.py.

## Build 193
- todochat._payer: rejects time/self/family words; _paid: no invoice and no lead match → '' (falls through to the AI); timed adds skip 'call/text/email/meet me'. 38-sentence probe: 3 misfires → 0. tests/test_money_phrases_safe.py.

## Build 192
- recap.money_lines from 'Get paid:' to-dos (done_at within 7 days = collected; open = owed; due<now = late); weekly_pipeline inserts them at index 1, guarded. summarize stays pure. tests/test_recap_invoices.py.

## Build 191
- GET /api/owed, POST /api/owed/add (reuses todochat._invoice; must live outside the /api/todo prefix block — caught by the route test: 404). loadOwed/addOwed in PAGE; Paid → /api/todo/done with confirm. Playwright iPhone SE: 0 overflow, 0 small buttons. tests/test_owed_card.py.

## Build 190
- todochat: _OWED, open_invoices, owed_line, _owed. morning: 'Unpaid:' line from open_invoices (no 7-day window), removed from Due today, ranked 2 for speech, counts against the quiet line. tests/test_who_owes_me.py.

## Build 189
- todochat: _INVOICE/_PAID patterns + _payer (pronoun/filler guards), _invoice (lead match → won + value, to-do due 14d 9am), _paid (match open 'Get paid:' to-dos). Help list updated → covered by the end-to-end help test. tests/test_invoice_tracking.py.

## Build 188
- todochat._ADD_TIMED: follow up/check in/call/text/email/meet… + when.due_from gate. leadchat._MOVE: '<verb> the deal/contract/job with|for X' → won; 'lost the bid to X' → lost. Routing probe re-run: only intended changes. tests/test_chat_followups.py.

## Build 187
- commands: _PLACE + _elsewhere (place not in any TV name → None), _pick_device uses the place to choose among TVs, future-time questions → None. Found by a 56-sentence routing probe of everyday speech (other 52 routed correctly). tests/test_tv_rooms.py.

## Build 186
- leadchat._EARN + _period + earnings(); routed via parse→run {'earnings'}. Week = since Monday; Jan 'last month' = Dec (mktime month 0). Help list updated (so it's covered by the end-to-end help test). tests/test_earnings_chat.py.

## Build 185
- recap.summarize: won_this_year by updated >= Jan 1 local; line shown when it adds info beyond the week; won_year/won_year_usd in the result. tests/test_recap_year.py.

## Build 184
- morning.spoken: ranked lines (<9) that overflow are cut to whole clauses via _shorten; if still too long, the question tail is dropped before the line. Test fails on the old code (verified), passes now.

## Build 183
- clock.next_holiday (fixed + nth-weekday US holidays, 7-day window); morning.compose appends countdown to the date line and a holiday line to the money nudge when contacted/replied leads exist and the day is ≥1 away. tests/test_morning_holiday.py.

## Build 182
- tests/test_help_examples_work.py: parses HELP_TEXT examples, runs each through /api/chat with a seeded lead, to-do, test car and a per-URL fake Roku; asserts handled + no 'isn't answering'/'couldn't'. All 21 passed (read every answer by hand too). clock._HELP widened.

## Build 181
- clock: _BARE, _YEAR_Q, _TOMORROW_Q, _UNTIL + _target_day (holidays map + 'Month D' / 'Dth of Month'; next occurrence; invalid dates → ''). HELP_TEXT refreshed. tests/test_clock_more.py.

## Build 180
- pcprocs rows: gap 10, name wraps, Close min 44x64. HA service buttons min-height 44. Playwright iPhone SE sweep of brief/mind/pc/brain/approvals/work: 0 overflow, 0 small buttons, 0 page errors.

## Build 179
- CSS @media (max-width:420px): composer wraps, textarea flex-basis 100%, buttons 44 px, main padding-bottom 180 px. Playwright iPhone SE: box full width, 0 overflow, no page errors. Chat/Car tabs otherwise clean.

## Build 178
- loadLeads: vb min 44x44; row buttons nowrap, min-height 44, flex 1 1 auto; bin fixed 52 px. Playwright iPhone SE: 0 overflow, 0 small buttons (was 3), no page errors.

## Build 177
- loadTodos: min 44x44 on chk/db; text overflow-wrap; action row nowrap with short labels (title attrs keep the long meaning), bin fixed 52 px. Playwright iPhone SE (320 px): 0 overflow, 0 buttons under 34 px (was 6), no page errors.

## Build 176
- smartLoad: msg appended into the pad right after REMOTE_ROWS (roku); smartDo toasts when r.ok===false. Playwright iPhone 12: message 102 px below ⏪ (was below Apps/Wiggle/Check), toast shown, no page errors.

## Build 175
- REMOTE + REMOTE_ROWS: rewind/play/fast_forward row; test that every ROKU_KEYS action (except generic power) has a button. Playwright iPhone 12 check: 21 buttons, 0 overflow, no page errors.
- test_morning_quiet: due=now-60 (now+1h crossed midnight).

## Build 174
- docs.release_invoice_number (only if stored last == n, under the lock). Jobs.submit(invoice_no=…); Jobs._release_invoice on queued-cancel and after the worker's wait (skips done/doc, once only). tests/test_invoice_number_release.py.

## Build 173
- Jobs._run: copy doc/math_warning/result/ready from fin back to job (was doc only). New Jobs._check_chat_money for unsaved chat jobs whose input or reply head mentions invoice/estimate/quote/bid/proposal/receipt/bill. tests/test_math_warning_reaches_phone.py (end-to-end through the server; 2 of 3 fail on the old code).
- Note: build 172's 'test it' step (chat) would not have shown the warning before this build.

## Build 172
- docs._is_grand_total: label words before the $ must all be total-ish (total/grand/due/estimated/usd…). Deposit/payment/credit lines: paid/received/credit/less → -abs adj; otherwise unsure. Warning wording plus/minus with category. tests/test_money_math_totals.py.

## Build 171
- morning.compose: quiet line computed after due/money; wording depends on them; inserted right after the greeting. tests/test_morning_quiet.py.

## Build 170
- leadchat _MOVE: quote/estimate/bid/proposal sent → contacted (both word orders); 'X signed the contract' → won; bare 'lost (the) X (job)' → lost. Invoice deliberately not mapped. Tests in test_leadchat_more.py.

## Build 169
- leadchat: implicit replied→contacted refused (explicit 'mark' still moves); _SPLIT splits on ', ' before note words (wants/needs/referred/…); _VALUE_SET second branch: money verb + number without $ (k/thousand/dollars/bucks). tests/test_leadchat_more.py.
- Probe notes: keep_awake already runs on the main thread (fine); HA/phone offline banner fine.

## Build 168
- homeassistant.check_url: path/query/fragment dropped instead of refused; credentials and non-home hosts still refused; nabu.casa hint. tests updated in test_homeassistant.py.

## Build 167
- obd.remember/last/ago (setting obd_last); /api/automotive/obd stores good checks only. carchat _last_engine (HOT_F 230, <150 = not warm, >1 h = run again) and _last_codes. tests/test_obd_memory.py.
- pc.temp_size_mb: background recount thread (one at a time via a lock), returns the last count at once; None until the first count (0.5 s first wait). UI shows 'counting…'. tests/test_temp_count_bg.py. Likely cause of the flaky fleet pairing test (synchronous walk of 63k temp files under load vs the 5 s fleet timeout).

## Build 166
- carchat: _ENGINE_HOT → {'engine_hot'} fixed safety text (no reading); _CODES → maintenance_alerts + codes_tip. 'engine running hot/temp' added to _CAR_ONLY. Cabin questions unchanged. tests/test_carchat_engine.py.
- Backlog: keep the last OBD check (coolant_f etc.) so chat can quote it with its age.

## Build 165
- todochat._ADD_TIMED: don't forget to / I need to remember to / remind me about|of — added only when when.due_from finds a time. _DUE_SHOW → {'show','due'} lists store.due_todos to end of day. tests/test_todochat_reminders.py.

## Build 164
- commands._launch_query: strips trailing 'on the tv' / leftover 'on the', then 'X on APP' → APP (not when X has and/then/also).
- New actions rewind / fast_forward (ROKU_KEYS Rev / Fwd, repeatable). tests/test_tv_show_on_app.py.
- Probe note: 'tv input hdmi 1' → None (AI); 'switch the tv to hdmi 2' already works via match_app tvinput.hdmi2.

## Build 163
- fleet.overview: one retry (0.4 s pause) on a non-HTTP failure that happened in <2 s; HTTPError and slow timeouts not retried (stays inside the 12 s join budget). tests/test_fleet_blip.py.
- Flaky hunt from 162: test_fleet pairing test passed 8/8 under 8-way CPU load; not reproduced. Still watching.

## Build 162
- store.set_lead_status: no-op when re-setting won→won / lost→lost (keeps original updated). contacted→contacted still re-dates (a real follow-up).
- recap.summarize: replied sorted by value desc (non-numeric value = 0).
- One unidentified flaky failure near test #372 (test_fileinspect/test_fleet area) in one full run; 6 targeted reruns + 2 full runs green. Watch.

## Build 161
- morning.money_nudge: stale contacted leads sorted by oldest updated; replied sorted by value desc then recency; _tagged() adds ($N) when value>0. tests/test_morning_money_order.py.

## Build 160
- when.py: _PM_WORDS lifts a bare hour after tonight/evening/afternoon; a passed bare 7–11 becomes PM if still ahead today; _HALF; weeks unit; 'by <weekday>'; 'tomorrow <part of day>' stripped. tests/test_when_more.py.

## Build 159
- POST /api/todo/due {id, when} (blank clears; 400 on unreadable). store.set_todo_due.
- when.py: bare H[:MM]am/pm times; weekday right before a time counts; a bare time is stripped only as the last word.

## Build 158
- Jobs.due_tick() in the 60 s scheduler: to-dos due within the last 15 min, not yet announced (in-memory set) → pc.act notify; speak if BRAVO_MORNING_SPEAK on and 7≤hour<22. ≤3 per tick; exceptions swallowed. 3 tests. Pop-up/voice not verified on Windows hardware.

## Build 157
- when.strip() removes time words once due is parsed (count guard for 'at N <noun>', weekday only after on/this/next or at end); due_from weekday needs the same. todochat + /api/todo/add store stripped text; dedup re-checked after stripping. 13 tests.

## Build 156
- bravo/when.py: due_from() (in N min/hours/days, at H[:MM][am/pm] with count-vs-time guard, noon/midnight, today/tonight/tomorrow/weekday/next week; bare 1–6 → PM; plain today → 5 PM) + say(). todos.due column (migration), Store.due_todos(). todochat + /api/todo/add set due; /api/todos adds due_label/due_now; /api/state `due`; #duebar banner; morning “Due today:”. Browser-checked: 1-min reminder → banner appears when due → ✓ Done clears it (iPhone SE, no overflow). 27 tests.

## Build 155
- refresh()/pcRefresh() return early when document.hidden; visibilitychange → refresh()+checkUpdate(). Browser-checked: 0 state requests in 6 s hidden, 1 immediately on show. 1 test (+ updated offline-banner test).

## Build 154
- /api/state returns `v` (sha256 of sorted JSON, 16 hex); `?v=` match → {same:true}; client skips re-render when same. Measured 4016 → 39 bytes/poll with 30 chat messages. Browser-checked updates still arrive (own send + outside change). Self-review flagged sha1 → sha256. 2 tests.

## Build 153
- carchat `_GENERAL` blocks the build-132 implied-car shortcut for general questions; commands `_COMPLAINT` (stuck/keeps/broken/frozen/glitch/acting up) → None. Corpus +11 sentences. Probe of 26 new phrasings found 6 misfires, all fixed.

## Build 152
- `<script id="early">` (ES5, checked with acorn ecmaVersion 5) records window errors and, 4 s after load, shows #startfail if the main script never set window.BRAVO_STARTED. AbortController optional. Browser-checked: normal load no box; injected syntax error → box with error + UA. 2 tests.

## Build 151
- release/check_js.py: acorn (cached in ~/.cache/bravo-acorn) parses the PAGE script at ecmaVersion 2017; wired into `make release` (so publish). Manual scan for ?. ?? ||= .at replaceAll etc. found none. tests/test_js_compat.py (skips without node/npm) incl. 4 must-fail samples.

## Build 150
- `linked()` adds tel: links (US formats, +1) without regex lookbehind (Safari < 16.4 can't parse it → whole script dead). Browser-checked 10 strings incl. negatives. Test bans (?<= / (?<! in the page script.

## Build 149
- Global `unhandledrejection` handler maps api() 'network'/'timeout' errors to a toast (covers ~100 api call sites at once). Browser-checked: server killed → Add lead shows the toast, the name field keeps its text, no page errors. 1 test.

## Build 148
- `saveDraft()` → localStorage on input/voice; restored at load if box empty; removed after an accepted send. Browser-checked: type → reload keeps text; send → reload empty. 1 test.

## Build 147
- Updates.auto_tick() extracted from start_auto loop; owner_active() = REACH visit with ok key < 300 s; busy/active → RETRY_SECS 900. 4 tests.

## Build 146
- Updates.apply: download → jobs.stop → mark pending → launch. updater.prune() deletes older BRAVO-install-*.py and trims update.log >1 MB to its last half. 3 tests (the first fails on the old order).

## Build 145
- `/api/lead/value` + `lead_value()` parser ($, commas, k; ''→0; rejects junk/negatives); value chip in loadLeads + won-$ total. Browser-checked at iPhone SE (320 px, no overflow/errors). 15 tests.

## Build 144
- leads.value column (ALTER TABLE migration for old DBs), Store.set_lead_value; leadchat `_VALUE_SET` / `_VALUE_TAIL`; recap won_week_usd / won_all_usd / open_usd. 10 tests incl. old-database migration.

## Build 143
- Flaky-test hunt after build 142's one-off failure: 4 clean reruns didn't reproduce it. Widened fixed polling windows (test_web wait + scheduler, test_local ×3, test_cyberlab ×2, test_stuck.wait_for) to ~20 s. Full suite passes with all 4 CPUs pegged by busy loops (113 s). Cause of the 142 failure not proven — likely a short poll window under load.

## Build 142
- docs `_AMT` takes k/m/thousand/million suffix; `_money` scales. Warning wording without adjustments simplified. 6 tests. One unrelated full-suite run had a single failure that did not reproduce in two reruns — watching for flakiness.

## Build 141
- `send()`: `sending` guard, box cleared only after the API returns (and only if unchanged), try/catch → `sendFail()` toast; 45 s timeout. Browser-checked: offline send keeps text + shows message; online send clears. 2 tests.

## Build 140
- `api()` AbortController timeout (8 s GET, 120 s POST); `refresh()` re-entry guard; `#offline` banner after 4 s of failures, cleared on success or a key error (PC answered). Browser-checked: killing the server shows the banner within 7 s, no page errors.

## Build 139
- `REMOTE_ROWS` layout (null = spacer) rendered as flex rows; checked at iPhone SE width (320 px, no overflow, no page errors). Tests assert every row key is a REMOTE button and a ROKU_KEYS entry, and the d-pad cross shape.

## Build 138
- HA.run: toggle with unknown/unavailable `before` → unverified; `jammed` state short-circuits the verify loop. 3 tests in tests/test_ha_honest.py against the simulated HA. Not verified on real hardware.

## Build 137
- morning.money_nudge names replied leads; `_say` strips markdown marks + emoji ranges; `_speak_rank` greeting by startswith. 4 tests in tests/test_morning_speech.py. Spoken voice not verified on hardware.

## Build 136
- todochat `_SHOW` gains what's-my/the-to-do and bare to-do forms; `_DONE` remove verbs delete/erase/scratch. 17 tests incl. negatives (list price, to-do apps, clear my list).

## Build 135
- leadchat: new `_MOVE` patterns; `explicit` flag on `mark …` moves; `run()` refuses implicit moves out of won/lost. 16 tests in tests/test_leadchat_stages.py.

## Build 134
- ROKU_KEYS += ChannelUp/ChannelDown (documented ECP keys); `_ACTIONS` channel patterns with repeat; REMOTE buttons. 8 tests. Not verified on hardware.

## Build 133
- `commands._EXACT_VOL` → ask reply before launch parsing (Roku ECP has no absolute volume). 9 tests in tests/test_tv_exact_volume.py. Not verified on hardware.

## Build 132
- `carchat._CAR_ONLY` implies the car for unmistakable phrases when ≥1 vehicle exists. 13 tests in tests/test_carchat_implied.py incl. gas-price/bill negatives. Read-only readings; no command path touched.

## Build 131
- `commands._NEGATED` guard right after device detection (before launch/power), with `_NEGATED_OK` carve-out for “can't hear”. Probe found the misfire; 19 new tests in tests/test_tv_negation.py.

## Build 130
- New `/api/reach/lasting` endpoint; `/api/state` carries `lasting` host. Phone JS loads `http://bravo.local:8765/icon.png` via Image (no CORS) only when on a numeric-IP link, reports the result, and shows a switch banner on success. `lasting_html()` on /connect. Test caught a missing `html` import. Browser-checked on iPhone 13 emulation; not verified on real hardware/mDNS.

## Build 129
Second corpus pass (40 more sentences): 3 misfires. leadchat bare `lead` and todochat bare `todo` require `:`/dash; commands.parse returns None when should/what/why/which/whether appears outside a leading question. New tests/test_chat_corpus.py: 54 AI-bound sentences × all 5 shortcut parsers must be None (todo loose-done must run to ''), plus 14 positive shortcuts. 68 tests.

## Build 128
Ran 40 everyday AI-bound sentences through every chat shortcut: 4 misfires. carchat `_ADVICE` (should I, brand, recommend, worth, best, resale, buy/sell, needs new…) → None; leadchat refuses names starting ideas/tips/generation/sources/strategies/lists/ways/help; todochat refuses “remind you…”, and loose tick/cross-off forms (no “my list”) return '' when nothing matches so /api/chat falls through to the AI. 1 test (several asserts).

## Build 127
`leadchat.match_lead` was a plain substring match. Now: exact, else word-boundary prefix covering ≥60% of the normalized lead name. Reproduced before fixing (home→Home Depot, mom→Mom's Bakery, ace→Ace Plumbing). Ambiguity test moved to “Bay Builders East/West”. 5 tests.

## Build 126
`leadchat.parse(text, leads)`: stage patterns (mark X as …, X replied/got back to me, X said no/passed, won/landed the X job, pitched/emailed/contacted X) fire only when `match_lead` (exact, then contains) finds an existing lead; >1 → asks; same status → says so. /api/chat passes `store.leads()`. Help text updated. 11 tests.

## Build 125
`todochat` gains done: `done:/finished:/completed:`, `mark|tick|check off|cross off X (as) done`, `tick/cross off X (from my list)`, `remove X from my list` (ticks, never deletes). `find()` = exact → contains → all-words over open to-dos; 0 hits → not found, >1 → asks, 1 → complete_todo. Chatter like “I'm done for today” isn't matched. Help text updated. 9 tests.

## Build 124
Discoverability of the no-AI chat paths (builds 120–123). `renderChat` picks no-AI starter chips when `noBrain`; `clock.help_answer` (exact help/commands/what can I say) returns HELP_TEXT before the TV/AI path. Checked in headless Chromium on a no-key server: 5 no-AI chips, tapping the first returns the help list, no page errors. 6 tests.

## Build 123
`bravo/leadchat.py`: add (`new lead:`, `add lead`, `add X to my leads/pipeline`; name/note split on dash, colon, paren, “because”; generic names like “a lead” refused) and show (follow up / replied / my pipeline). Parsed with todochat before carchat so “the car wash” isn't a car question; audited `chat.lead`. 16 tests.

## Build 122
Router-order bug from build 121: carchat ran before todochat, so to-dos mentioning the car were read as car questions. `/api/chat` now parses todochat first and skips carchat when it matches (TV was already after). 4 tests; the 2 car cases fail on build 121 (checked by stashing the fix).

## Build 121
`bravo/todochat.py`: fixed-pattern add (add/put…to my list, remind me to, todo:, don't let me forget) and show (what's on my list, what do I have to do, my todos); ≤40 words; keeps the owner's capitals; dedup against open to-dos; timed phrases get an honest “can't remind at a set time yet” note. Wired into /api/chat after the clock answer, audited `chat.todo`. Only adds/reads — never deletes. 17 tests.

## Build 120
No-key probe: every chat returned the rejected-key/no-credit error (wrong diagnosis; is_claude_account_problem also matches “could not resolve authentication”). Error path now checks `has_credentials()` first → “no brain set up yet” message (key_bad not set). `clock.answer(text)`: whole-message time/date questions only (not “in Tokyo”, “my meeting”), intercepted in /api/chat before the TV router. Verified live on a no-key server. 12 tests.

## Build 119
`/api/documents/view {name}` → `docs.read_document` (strict name regex, no `..`, resolved parent must equal the Documents folder — symlinks out are refused; 404 otherwise). Phone: doc rows open an overlay with a `sandbox=""` iframe (srcdoc). Headless Chromium at iPhone 13 width found the Money tab at scrollWidth 792 (earn kind buttons in a non-wrapping `.row`) → `.row` gets `flex-wrap:wrap`; re-measured all 10 tabs with a lead/to-do/car present: all 390. 12 tests.

## Build 118
`Jobs.submit(..., title=)` → `_save_document` passes it to `docs.save_document(title=)`; `/api/earn` invoice jobs get title `invoice INV-nnn` (`earn.invoice_label`) and the ready note includes the number. File still matches `*_invoice*.html` for counting. 2 tests.

## Build 117
Invoice numbering was `1 + count(*_invoice*.html) + pending jobs` → a deleted file made numbers repeat. `docs.claim_invoice_number(settings, store)`: under a lock, n = max(stored last + 1, file-count + 1), persisted in setting `invoice_last_number`; `/api/earn` claims at submit (so concurrent invoices differ without `pending_saves`). 3 tests incl. 12-thread uniqueness.

## Build 116
Probed check_math with 9 realistic shapes: false positives on `Tax (8%)` without $ and an optional add-on between subtotal and total; ranges only passed by coincidence. Now: range line → skip entirely; optional/add-on/upgrade/alternate/excluded/allowance lines and $-less tax/fee/discount lines set `unsure` → total check skipped (item→subtotal still checked). 2 tests.

## Build 115
`docs.check_math(text)`: last $ figure per line; subtotal/total/amount-due labels; tax/fee/discount as adjustments (discount negative); stops at the total (deposits ignored); item-sum check skipped when an item line is a rate ($65/hr, per sq ft). `Jobs._save_document` attaches the warning to the job result + ready note AFTER saving the clean document (estimate/invoice/proposal). 6 tests.

## Build 114
Misfire: `play X on the tv` matched the play/pause action. `play` added to `_LAUNCH_RE`; launch query rejects it/show/movie/something/music so plain play still toggles. Volume: raise/lower, too loud/quiet, can't hear (repeat 3), `^ztvz up|down$` (volume patterns also tested on the ztvz-tokenized text). 11 tests.

## Build 113
Car tab race: `carShow` cleared the view before `await status`, so overlapping calls (permission toggles re-run carLoad) appended a second permissions card. Now a `carGen` token drops stale replies and the view is cleared after the await. Command buttons are disabled while one is in flight (verify loop can take ~8 s). Reproduced in headless Chromium: old code 2 cards, new code 1. 1 test.

## Build 112
`automotive.run_command`: verify loop (VERIFY_TRIES=6, VERIFY_GAP=1.5 s, injectable `sleep`) instead of one immediate read; read errors after an accepted send → `{sent: True}` + “may have worked”; send-time AdapterError → “Nothing was sent.” 2 new tests, 2 updated. Simulated car only — not verified with a real vehicle.

## Build 111
`/api/smart/do` power_on/power_off on Roku now runs `check_power` → `verified` + checked / still-on / can't-confirm message. `/api/smart/*` (except add/find) validate `id` → 400 on junk (was an uncaught ValueError). 1 test.

## Build 110
Rule fix: chat power commands said “turned off ✓” after the keypress alone. `smarthome.check_power(host, want_on)` polls `/query/device-info` power-mode (≤6 reads, 0.8 s; read errors during standby are retried) → yes/no/''. `commands.run` reports checked / still-on / can't-confirm. 4 tests. Not verified on a real Roku.

## Build 109
HA probe: an exception while reading state back AFTER the service POST bubbled to web.py's catch-all → “Couldn't reach Home Assistant”, though an unlock may have happened. `HA.run` now catches read-back errors post-send and returns `{sent: True, ok: False, verified: False}` with an honest message; pre-send failures still raise (nothing sent). Audit says “sent, not checked”. 2 tests.

## Build 108
Bug: `morning.spoken` used `break` on the first paragraph that overflowed the 380-char limit, so a long thoughts line silenced security/approvals/money. Now sorted by `_speak_rank` (greeting, Security, approvals, To chase, rest) and overflowing paragraphs are skipped with `continue`. `_say` turns `N+ word` into `N word or more`. 1 test.

## Build 107
Build-100 visit tracker false positive: the PC browsing its own LAN address was counted as a phone. `counts_as_visit(ip, headers, from_pc)` excludes the PC's own IP (`_own_ip()`, 30 s cache of `lan_ip()`) unless proxy headers show the secure link. `device_name(UA)` → iPhone/iPad/Android phone/computer. 2 tests.

## Build 106
Rendered the phone page in headless Chromium (iPhone 13 profile) with no key / wrong key / right key: all render, no page errors — so the owner's white page is the standalone home-screen web app failing to reach the PC (iOS shows blank white, no error). Removed `apple-mobile-web-app-capable`/`mobile-web-app-capable`; kept the touch icon. New first PHONE_TIP. 1 test. Not verified on a real iPhone.

## Build 105
Owner still gets white pages. Added a read-only lid check to `reach.windows_checks`: `powercfg /query SCHEME_CURRENT SUB_BUTTONS LIDACTION`, `lid_actions()` reads the two hex Current indexes (language-independent). AC sleep/hibernate/shutdown → problem + fix; battery-only → note. 2 tests.

## Build 104
`morning.money_nudge(store, now)` adds stale contacted leads (updated ≤ now − FOLLOW_UP_DAYS=3) first in the “To chase today” line; one name, or “X and N more”. compose passes `now` through. 1 test.

## Build 103
Leads probe: no duplicate guard (double tap → two rows). `Store.find_open_lead` (case/space-insensitive, open leads only); `/api/lead/add` returns `{id, already}`; JS `leadBusy` guard + alert. Follow-up nudge from `updated` (contacted ≥3 d, new ≥7 d). 3 tests.

## Build 102
Probed ~40 car phrases in carchat. Added topics: `charged` → battery+charging; `where did I/we park|leave` → location; `is my car ok/okay/fine` → status. Engine/movement verbs (remote start, start, drive, move, park) now get a specific safety message instead of the generic Car-tab redirect (the Car tab has no start button). 10 tests.

## Build 101
Probed ~80 TV phrases. Misfires fixed: `shut` as a power-off verb; `a bit/a little (bit)/a lot/some` after up/down; `a lot/lots/way` → repeat 5; `turn|set|flip … to X` launches; `match_app` falls back to `tvinput.<hdmiN|avN|component>` ids for renamed inputs. 12 tests (test_tv_phrases).

## Build 100
Owner's phone showed a white page. To tell "network can't reach the PC" from "app/key problem", `_authed` records the last non-PC request in `REACH['visit']` (time, ip, key ok, via) and `visit_html()` renders it at the top of the reach box on /connect. PC's own requests are not counted. 2 tests.

## Build 6: numbered builds
- Owner asked for numbers to tell downloads apart. Every installer sent is now
  `BRAVO-install-<BUILD>.py`; BUILD lives in bravo/__init__.py and shows in the phone
  header, the start page, `bravo --version` and `bravo doctor`.
- Installer refuses (unless confirmed) to replace a newer installed build with an
  older download, and says which number to look for.
- Build history: 1 = v0.2 phone app, 2 = v0.3 QR, 3 = v0.3.1 Python fallback,
  4 = v0.4 key page, 5 = v0.5 background mode, 6 = numbered builds.

## Build 7: BRAVO gets to know its owner
- Owner's first Windows command attempt was `run py BRAVO-install-6.py` from the
  home folder: instructions now always give the exact full command.
- Owner profile: the Director saves lasting facts with `remember_owner` (memory kind
  "owner") and receives the whole profile on every turn, so it stays personal across
  sessions. First contact: it introduces the team and asks what to work on.
- Director replies are tuned for phone reading (short, plain).
- Phone app: tap-to-send starter buttons on an empty chat.
- Installer also shipped as .txt (Python runs it the same) in case mail blocks .py.

## Build 8: safe updates while BRAVO is running
- Real failure on the Dell (build 6 over build 5): background BRAVO held
  `.venv\Scripts\bravo.exe` / `python.exe` open -> WinError 32. The installer misread
  that as a Python-version problem, installed Python 3.13, and then failed to rebuild
  the environment ("Unable to copy ... python.exe").
- Installer now: stops a running BRAVO first (graceful /api/shutdown, then ends any
  process running from BRAVO's own .venv); checks the environment actually works and
  rebuilds it if half-deleted; recognises locked-file errors and gives the real fix
  instead of trying another Python.
- Lesson recorded: background mode + in-place updates need an explicit stop step.

## Build 9: self-update
- Owner: "I wish it could update automatically" (emailing installers is the bottleneck).
- `bravo/updater.py`: reads an update feed (latest.json: build, installer, sha256),
  downloads, verifies the SHA-256 (mismatch = nothing runs), launches the installer
  with the base Python (outside the .venv it replaces) in unattended `--yes` mode, and
  steps aside. Installer stops BRAVO, updates, self-tests, restarts it windowless.
- Phone: "New build N is ready · Update now" banner. Server checks every 6 h and
  auto-updates when idle (BRAVO_AUTO_UPDATE=on by default).
- Verified end-to-end here: build 9 -> 10 via the phone API in ~20 s, no human steps.
- Missing piece: a public place to host the feed (planned: a GitHub repo); the feed
  address gets baked into the next build as updater.DEFAULT_FEED.

## Build 9 (cont.): release tooling lives in the repo
- `release/build.py` + `release/installer_template.py` (moved out of the assistant's
  scratch space): `make release NOTES="..."` -> dist/BRAVO-install-N.py (+ .txt) and
  dist/updates/latest.json with SHA-256. Reproducible, tested (test_release.py), and
  usable later by BRAVO's own Engineer agent to propose releases.
- Waiting on: GitHub connection to host the public update feed.

## Build 9 (cont.): talk without photos
- Owner has been sending phone photos of the PC screen to report problems.
- Phone Brief tab: "Copy BRAVO's status for Claude" -> a plain-text report (build,
  system, key present?, sandbox, update feed, recent objectives/failures, last lines
  of bravo.log and update.log). `bravo diagnostics` prints the same.
- Secrets are scrubbed (Anthropic keys, KEY=/token:/password: values, the web key,
  GitHub tokens); tested.
- Clipboard API needs HTTPS, so on plain-HTTP LAN the page falls back to a selected
  text box with "press and hold -> Copy".

## Build 15: free local brain
- Owner has no API credit, so BRAVO now runs on a local open model (Ollama, `qwen3:8b`) on the
  PC's RTX card. `bravo/local.py` translates Claude-style messages/tools to Ollama and back, so
  every agent, tool and approval works unchanged. Cost recorded as $0.
- `BRAVO_BRAIN=auto`: Claude when its key works; on a rejected key or no credit, the job is
  retried on the local brain automatically. Phone button "Set up free local brain" installs
  Ollama (winget) and downloads the model with progress.
- Limits: smaller model = weaker plans; no web search (that's a Claude server tool).
- Untested on real Windows/Ollama (no access from the build box); tested against a fake Ollama.

## Builds 16-21
- 16: Brain tab (status, free local brain setup, Claude key, brain choice, test). 17-18: update
  banner, no-brain guard. 19: download progress bar. 20: update checks skip GitHub's cache.
- 21: local brain picks the strongest model the NVIDIA card fits (nvidia-smi: 8b / 14b / 30b) and
  gets BRAVO's own read-only web tools (search_web via DuckDuckGo HTML, fetch_page). Both refuse
  loopback / home-network addresses, including after redirects.

## Build 23: self-review pass
Errors found and fixed before they hit the real PC:
- Every child program (sandbox python, shell, nvidia-smi, winget, docker) would flash a black
  console window under the windowless BRAVO → `NO_WINDOW` on all subprocess calls.
- An auto-update could restart BRAVO in the middle of the 5-19 GB brain download → update waits.
- The brain download didn't check disk space → refuses with a plain message if too little.
- Health check's "internet" test said offline on any HTTP error → any GitHub reply = online.
New: 🩺 Health check (Brain tab; also in the status report for Claude). Failed jobs are saved
as "lesson" memories so the agents learn from them.

## Builds 24-29
- 24 Ollama Cloud brain option. 25 phone page reloads after updates; model kept on GPU + warm-up.
- 26 home-screen app icon (drawn in code), full-screen. 27 replies stream word by word.
- 28 home-screen icon keeps the access key (?k= in the address; iOS apps don't share Safari storage).
- 29 Free-thinking mind (`bravo/mind.py`): when on and idle, every N minutes, on the free brain only,
  BRAVO reflects on its memory (owner, past thoughts, lessons, random knowledge) and saves a
  "thought" memory. Mind tab: on/off, interval, Think now (+ topic), live raw thinking, thought feed,
  "Talk about this". The prompt tells it plainly it's a model, not a conscious being.

## Build 30: PC tab (BRAVO as the PC's control center)
- `bravo/pc.py` + 💻 PC tab: live CPU / memory / disk / GPU (nvidia-smi) / battery / uptime, biggest
  programs (close button; Windows, BRAVO and Ollama protected), temp-file size.
- Owner-tapped actions (the tap is the approval; destructive ones confirm): Boost (clean old temp +
  High performance), clean temp (only files >24 h old, in-use files skipped), empty Recycle Bin, power
  plan, list startup programs (read-only), make the PC speak, open a website, lock.
- Agents get a read-only `pc_status` tool (director). Every PC action is written to the audit log.
- New dependency: psutil.

## Build 35: fleet, shared brain, voice, morning brief
- **Fleet**: every BRAVO shows a fleet code (address + key). Paste one PC's code into another
  and the hub shows that PC's live stats and can boost / clean / lock / speak on it.
- **Shared brain**: a weak PC can think with a strong PC's graphics card. It goes through the
  strong PC's BRAVO at `/ollama/...` with the key check, so Ollama itself (no password) is never
  opened to the network. The borrowing PC uses the biggest model the strong PC has.
- **Voice**: 🔇/🔊 in the header reads replies aloud on the phone; 🎤 listens where the browser
  allows it (falls back to the keyboard's dictation mic on iPhone over plain http).
- **Morning brief**: built from memory with no AI call (free, can't make things up): overnight
  thoughts, findings, finished and waiting work, PC health, one question. Ready daily at
  `BRAVO_MORNING_AT` (default 07:30); `BRAVO_MORNING_SPEAK=on` also says it on the PC.
- Not yet verified on real hardware: two real Windows PCs on one Wi-Fi.

## Build 36: security watch + hardware inventory
- `bravo/security.py`: read-only checks (GPU processes with owner and memory, miner detection,
  risky listening ports incl. an exposed Ollama, firewall, Defender, BitLocker, admin-account
  baseline) every 30 minutes; new problems become alerts in the morning brief.
- One-tap hardware inventory of every fleet PC, as text to paste to Claude.
- Director tool `security_check`. Architecture doc: docs/BRAVO_SECURITY_ARCHITECTURE.md.

## Build 37: never stuck again, brain-only keys, away from home
- A single hung message blocked every update (one worker, no stop, updates wait for idle).
  Now: ⏹ Stop on every running job; per-kind time limits (chat 15 min … objectives 90 min,
  `BRAVO_JOB_MAX_MIN` overrides); a job running 20+ minutes or a background thought never
  blocks an update; "Update anyway" stops jobs and updates.
- Brain-only key: a second key that can only use the brain (/ollama/...), for a PC someone
  else uses. The full key stays on the owner's own machines.
- Tailscale: Away-from-home card, private 100.x address, owner-tapped `tailscale serve` https
  link (never funnel). Fleet codes carry the Tailscale address too and try it first (encrypted).
- Fleet shows "last seen" for PCs that are off.

## Build 38: the vault (encryption at rest, backups, recovery)
- `bravo/vault.py`: DEK in a keyring outside data/ (DPAPI on Windows), Argon2id recovery
  slot, XChaCha20-Poly1305 files, AES-256-GCM secrets, SQLCipher database (converted on the
  next start), secretstream backups with a hybrid X25519 + ML-KEM-768 key wrap.
- Rotation, recovery drill, `bravo restore` for a new PC; recovery codes only over
  localhost/Tailscale. Security watch reports encryption, drill age and backup age.
- Found and fixed while testing: same-second backups overwrote each other; DPAPI buffers
  could be freed before Windows read them; apostrophes in Windows paths.
- Not verified on real Windows yet: DPAPI calls and the SQLCipher wheel install.

## Build 39: Cyber Lab, static self-review, Marathon
- `bravo/cyberlab.py`: 8 lenses + report under a defensive constitution; owner-authorized
  test systems (empty by default); experiment notebook; defensive curriculum.
- `bravo/selfcheck.py`: AST static-analysis rules; BRAVO's own code is a test gate. First
  run flagged the approval-gated shell tool, now a documented exception.
- Marathon: N hours of free-brain work, owner messages first, report into the morning brief.
  `bravo marathon --hours 6` and a "BRAVO Marathon 6 hours" desktop script.


## Build 40: first safe defensive demo + full domain curriculum
- `bravo/labkit.py`: data-exfiltration detector on SYNTHETIC flows — catches planted beaconing
  and DNS-tunnel patterns, explains each, honest about limits. Runnable from the Lab card.
- Cyber Lab curriculum expanded to the full domain list (OS, network, reverse engineering,
  web, wireless, forensics, cloud, AI security) so Marathon studies cover them.
- Responds to the cyber-research and distributed-compute specs: defensive, inert, synthetic,
  authorized-only — deployable malware/RAT/credential/propagation parts intentionally not built.


## Build 41: worm/botnet propagation simulator (safe demo)
- `labkit.sir_outbreak` + worm demo: the SIR epidemic model (dI/dt = βI(1−N) − γI) on a
  fictional 10k-machine network, four scenarios (no defenses / fast patching / segmentation /
  both), ASCII curve, defensive lesson. Models containment; builds nothing that spreads.
- Directly answers the distributed-compute doc's "model worm propagation and containment".
  Distributed research across the fleet (option A) continues in the scheduled sessions.

## Build 42: stay reachable (keep the PC awake)
- `pc.keep_awake()`: SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED) on Windows so the
  PC doesn't sleep and drop off the network while BRAVO runs — the top cause of "I lost access".
  Screen may still sleep; released on exit. Health check explains the laptop-lid caveat.
- Honest: nothing can wake a PC that is off, or reach a home PC from outside without Tailscale.

## Build 43: reliable escape hatch for a stuck BRAVO
- `bravo update` (and the "BRAVO Update Now" desktop script) now stops the running BRAVO
  before installing, so a stuck instance can't lock files and fail the update. This is the
  manual recovery when a BRAVO too old to self-heal won't pick up new builds.

## Build 44: stalled-update detection (no more silent update loop)
- Updates writes update-pending.json when it launches a self-update; on restart it checks
  whether the new build actually landed. If still on the old build 10 min later, it's "stalled".
- The phone shows a red banner with the exact PC-side fix (restart, or BRAVO Update Now) instead
  of looping "Updating…". Auto-update stops retrying a build that already stalled.
- This is the fix for the build-28 trap seen in the field: free-thinking kept old BRAVO "busy",
  blocking its own update; now BRAVO tells the owner how to recover.

## Build 45: talk to the PC + a to-do list with a task-completer
- BRAVO can now pop a message on the PC screen: a PowerShell tray balloon (NotifyIcon,
  works on Windows Home and Pro, no install). pc.act("notify", text) + pc.notify_command().
- New "✅ To-do" tab on the phone: add/tick/delete tasks (todos table in the store),
  "📺 Show on PC" pops the task on screen (optionally speaks it), and "🤖 BRAVO do it"
  hands the task straight to the team as a `do` job — a one-tap task-completer.
- Also "💬 Pop a message on the PC screen" from the phone (/api/say), optional 🔊 speak.
- Off Windows every route answers cleanly ("works on Windows only") so tests stay green.

## Build 46: the installer tells you it worked
- When an install/update finishes on Windows, the installer pops a tray balloon:
  "BRAVO is now build N. Open it on your phone." So a double-click gives visible proof it landed,
  instead of a silent black window. No-op on Mac/Linux. Covered by test_release.

## Build 47: one-click Windows updater (BRAVO-Update.bat)
- Saving the raw installer from a browser often opens it in Notepad instead of running it.
  A .bat can't open in an editor on double-click — it just runs. windows/BRAVO-Update.bat
  curls the latest installer to %TEMP% and runs it (py, falling back to python), keeping key/memory.
- release/build.py publishes it to updates/BRAVO-Update.bat for a permanent raw-GitHub link.
  Covered by test_release.

## Build 48: "BRAVO do it" pops the answer on the PC screen when it's done
- Jobs.submit takes notify=True; when such a job finishes (or fails), Jobs._maybe_notify pops
  the result on the PC via pc.act("notify", ...). /api/todo/do defaults pop=True.
- So tapping "🤖 BRAVO do it" on the phone, then walking away, ends with the answer on the
  computer screen — no need to watch the phone. Failures pop too ("Couldn't finish: …").
- Covered by test_todo (success, opt-out, and error paths).

## Build 49: "BRAVO do it" ticks the task off when it's done
- Jobs.submit(todo=<id>) remembers which to-do item a job came from; on success,
  Jobs._finish_todo marks it complete. /api/todo/do passes the id.
- Full loop now: tap "BRAVO do it" -> BRAVO works -> answer pops on the PC -> task auto-ticked.
- A failed task stays on the list (nothing lost). Covered by test_todo.

## Build 50: "BRAVO, do all of these" — the whole list in one tap
- New /api/todo/do-all submits every open to-do as a do-job (notify + auto-tick), run one at a
  time by the single worker. Phone gets a "🤖 BRAVO, do all of these" button (hidden when empty).
- Each answer pops on the PC and ticks its task off, so you can hand over the whole list and
  walk away. Covered by test_todo (runs all, empties the list, then count 0).

## Build 51: fix "BRAVO do it" — simple tasks actually work now
- The to-do task-completer was running the heavy multi-agent "objective" engine (architect writes
  a JSON plan, team executes). A local brain mangled that for simple asks like "write a poem".
- /api/todo/do and /api/todo/do-all now submit a "chat" job: the Director answers directly
  (poem, email, list, question) and can still escalate a big job to the team itself via its
  start_objective tool. Reliable, and it's the same path that already worked in chat.
- test_todo asserts the job is a chat job and returns a real answer.

## Build 52: 💰 Money tab — turn a few details into something that earns
- New bravo/earn.py: build_prompt(kind, details) turns a short note into a strong Director
  instruction that writes a finished, ready-to-send deliverable. Kinds: estimate/quote, invoice,
  listing/ad, proposal/bid, follow-up message, "what should I charge?". General enough for
  construction, real estate, reselling, and selling services. Blank details -> BRAVO asks first.
- Routes: GET /api/earn/kinds, POST /api/earn (runs as a chat job, pops the result on the PC).
- Phone "💰 Money" tab: details box + one-tap buttons; answer shows in Chat and on the PC screen.
- Honest by design: keeps the owner's real numbers, marks missing ones [like this], no fake claims.
- Covered by test_earn (prompt building, kinds, the route, and bad-kind rejection).

## Build 53: Money that's actually usable — business profile + clean PC pop
- Assume-it's-broken pass on build 52 found two real gaps: documents came out full of
  [placeholders], and a long invoice truncated mid-sentence in the PC tray balloon.
- Business profile: new settings KV table (store.set_setting/get_setting). Save company, name,
  phone, rate, license once on the Money tab; earn.build_prompt injects it so estimates/invoices
  fill in with real details. Routes GET/POST /api/business.
- Clean pop: Jobs.submit(ready=...) lets a long deliverable pop "Your invoice is ready — open
  BRAVO" instead of a chopped-off dump. /api/earn sets it.
- Covered by test_earn (profile save+inject, KV upsert, ready note) and existing todo tests.

## Build 54: a paper trail — Money documents saved as files on the PC
- Weak spot: finished estimates/invoices lived only in the phone chat and got lost.
- New bravo/docs.py (save_document/list_documents) writes each deliverable to a "Documents"
  folder in the BRAVO home dir (Settings.documents). Jobs.submit(save=<kind>) + Jobs._save_document
  writes it when the job lands; /api/earn sets save and the "saved to your Documents folder" note.
- pc.open_folder + the "folder" action (Windows only, path chosen by BRAVO not the phone).
- Routes: GET /api/documents (list), POST /api/documents/open (open the folder on the PC).
- Money tab: "📂 Saved documents" card lists them and opens the folder on the PC.
- Covered by test_docs (save/list, slug safety, the earn-saves-a-file flow, open route, guard).

## Build 55: sleek redesign + legit money tools (outreach, authorized bug-bounty reports)
- Full visual refresh of the phone app (CSS only; every class/id kept so JS is untouched):
  glassy blurred header + composer, gradient pill navigation, elevated soft-shadow cards,
  gradient buttons, Apple-style palette, focus rings, section fade-in. Verified with screenshots.
- Two new Money kinds in earn.py, channeling "find bugs / find clients" into legal forms:
  - outreach: a warm, honest pitch to a prospect the owner names (no spam, no fake urgency).
  - bounty: a professional vulnerability write-up ONLY for an authorized target (bug-bounty
    program or a client who hired them); if authorization isn't confirmed it refuses and asks,
    and states that testing without permission is illegal.
- test_earn asserts the bounty tool insists on authorization and outreach stays honest.

## Build 56: bug hunt (hour 2) — no more "CPU NaN%" on the fleet
- Review pass over the fleet code. Real owner-facing bug: when a paired PC runs an OLDER build
  whose /api/pc omits cpu/ram/gpu, the phone rendered "CPU NaN% · RAM NaN% · NaN GB free".
- Fix: a num(v,suffix) JS guard shows "—" for a missing/non-finite value; the fleet stat line
  now routes cpu/ram/disk/gpu through it. Regression test in test_fleet asserts the guard is
  wired and the bare Math.round(p.cpu) is gone.
- Reviewed fleet code parsing, tailnet status, and cyberlab.next_topic — logic there is sound.

## Build 57: Leads & pipeline — turn "find clients" into a real sales funnel (hour 3)
- New leads table + store methods (add_lead/leads/lead/set_lead_status/delete_lead) with the
  stages new→contacted→replied→won/lost (store.LEAD_STATUSES). Won/lost sink to the bottom.
- Routes: GET /api/leads, POST /api/lead/add, /api/lead/status, /api/lead/delete,
  /api/lead/pitch (writes an honest outreach pitch via earn, saved to Documents + popped on PC).
- Money tab "📇 Leads & pipeline" card: add a business + what you noticed; per-lead colored
  status pill, ✍️ Write pitch, →advance stage, delete. Verified with a rendered screenshot.
- The owner supplies the leads (no scraping/harvesting); pitches stay honest (outreach kind).
- Covered by test_leads (store CRUD, bad-status rejection, the routes, and the pitch flow).

## Build 58: pipeline at a glance — follow-up nudge for hot leads (hour 4/5)
- "Assume it's broken" on build 57's leads: no summary, and the hottest leads (ones who REPLIED)
  weren't flagged. Added store.lead_counts() and counts in /api/leads.
- Money tab now shows a pipeline summary line ("🔥 2 replied — follow up! · 3 new · ✅ 1 won"),
  highlights replied leads with an accent border, and leads the eye to who to contact next.
- Covered by test_leads (lead_counts totals + counts in the route).
- Note: deferred this hour's scheduled security tasks (TPM key slot, engineer static-analysis)
  in favor of the owner's stated live priority (money tools). They remain available to pick up.

## Build 59: wrap-up (hour 6) — docs refreshed for the money/task era
- README "What it does" now documents the To-do task-completer, the Money tab (estimates,
  invoices, ads, proposals, client pitches, authorized bug-bounty reports, saved as files),
  the Leads & pipeline tracker, and talk-to-the-PC; plus the one-click BRAVO-Update.bat.
- Full suite green (164), privacy guard clean, public-safe guard clean.

## Build 60: daily morning money nudge (Continuous Evolution cycle)
- OBSERVE/THINK/PLAN: owner's priority is money; the pipeline existed but nothing surfaced it
  daily — the owner had to open the app to remember to follow up.
- BUILD: morning.money_nudge(store) builds a short "To chase today: N replied — follow up,
  N new leads, N to-dos" line. Added to the morning brief, and morning_tick now pops it on the
  PC screen ("☀️ Good morning. …") so the owner is nudged without the phone. Silent when nothing.
- VERIFY: full suite 165 passing; test_leads covers the nudge text and that it rides in compose()
  without touching the quiet-night logic; existing morning tests still green.
- Docs: added CHANGELOG.md; README already current.
- Backlog (next highest-value): (1) one-tap "mark sent" that advances a lead to contacted when a
  pitch is written+copied; (2) PDF export of saved money docs; (3) a weekly pipeline recap.

## Build 61: money documents are now professional printable pages
- Saved estimates/invoices/ads were plain .txt (looks amateur). docs.save_document now writes a
  clean, print-ready .html page (HTML-escaped) — open it and Print > Save as PDF for a real
  document to send a client. list_documents lists .html. The phone chat still shows copyable text.
- test_docs covers the .html output, the printable title, and HTML escaping.

## Build 62: safe file inspector ("Is this download safe?") + cybernetics constitution
- New bravo/fileinspect.py: read-only inspection of a file the owner points at — real type from
  magic bytes, SHA-256, and flags for the classic disguises (executable wearing a .pdf name,
  double extensions like invoice.pdf.exe). NEVER executes or modifies the file. A defensive aid,
  not a virus scan. Route POST /api/inspect (owner-tap, audited); "🔍 Is this file safe?" card
  on the PC tab with a clear colored verdict.
- Added docs/BRAVO_CYBERNETICS_CONSTITUTION.md: BRAVO's governing identity for autonomous technical
  work, with the authorized/defensive-only security boundary that binds the build loop.
- test_fileinspect covers type detection, the disguised-exe and double-extension flags, an honest
  .exe, missing/folder paths, and the route. Full suite 172 passing.

## Build 63: "What's on my Wi-Fi?" — Level 1 (Observation) device discovery
- New bravo/devices.py: PASSIVE, read-only reading of the PC's existing neighbor/ARP cache
  (`ip neigh` on Linux/Mac-ish, `arp -a` on Windows). Sends no packets, scans nothing, touches no
  other device. parse_neighbors() handles all three OS output formats, dedupes by MAC, and drops
  broadcast/incomplete rows. mac_vendor() names a maker only from a small high-confidence OUI map
  (Raspberry Pi, Espressif, Apple) and returns '' otherwise — honesty over coverage, never guessed.
  discover() resolves its runner at call time (so tests can inject/patch) and sorts by IP.
- This is the FIRST step of the Project UBIQUITY "Universal Device Intelligence" vision, deliberately
  built as Level 1 (Observation) ONLY. Device control/actuation is NOT built here: discovering a
  device is not permission to control it, and that is where the real risk and liability live.
- Route POST /api/devices (owner-tap, audited, read-only). "📡 What's on my Wi-Fi?" card on the PC
  tab lists each device (maker · IP · MAC) with a plain note that BRAVO can't control them.
- test_devices covers the three OS formats, broadcast/incomplete skipping, MAC dedupe, mac_vendor
  known/unknown, discover() with an injected runner, command failure, and the route. Suite 180 green.
- Not verified on real hardware from the build environment (parsing covered by captured-output tests;
  the live `ip neigh` / `arp -a` call runs on the owner's own PC).

## Build 64: weekly pipeline recap — "where does my money stand?"
- New bravo/recap.py: summarize(leads, now) is a PURE function (tests pin `now`, feed raw rows) that
  reads the leads pipeline and reports, in plain words: new leads added in the last 7 days, leads
  that advanced this week (moved past 'new' and touched in the window), replies to follow up now
  (named, capped at 3 with a "+N more" marker), leads still awaiting a first pitch, wins this week
  and all-time, and a single prioritized "focus" (replies > first pitches > nudging quiet leads >
  go find work). weekly_pipeline(store) is the defensive entry point — never raises.
- Route GET /api/recap. "📅 This week's pipeline" card at the top of the Money tab; loads on tab open
  and on tap, with a highlighted "👉 focus" line so Brando sees the next best action without reading.
- Builds straight on the leads pipeline + morning money nudge: the nudge is today, the recap is the
  week. test_recap covers the counts, the follow-up naming cap, focus prioritization, an empty
  pipeline, the never-raises guarantee, and the route. Suite 187 green.

## Build 65: My devices — Project UBIQUITY Level 2 (Control), owner's own devices only
- New bravo/smarthome.py. The owner asked to control their TV and home electronics. Built with the
  boundaries enforced IN CODE:
  * Owner-added registry only (JSON in the settings KV, `smart_devices`). No scan-and-control:
    devices.py stays look-only; its list now offers "＋ Add to My devices" that pre-fills the form,
    and the owner still names, types and confirms.
  * is_home_address(): private / link-local / loopback IPs and local-only names (.local/.lan/
    .home/.internal, bare single-label hosts). Public IPs and domains are refused at add time AND
    re-checked at send time (a hand-edited setting can't aim BRAVO at the internet).
  * Documented interfaces only: Roku External Control Protocol (POST :8060/keypress/<Key>, GET
    /query/device-info) and the standard Wake-on-LAN magic packet (6×FF + MAC×16, UDP broadcast :9).
  * Every command is an owner tap through the authenticated phone route, audited (smart.add/
    remove/do). control() never raises; an unreachable TV gets a plain "same Wi-Fi?" hint.
- Routes: GET /api/smart; POST /api/smart/{add,remove,check,do}. "📺 My devices" card on the PC
  tab: add form (Roku or Wake-on-LAN), per-device remote pad, 🔎 Check connection, confirm-to-remove.
- test_smarthome (27): address guard both ways, WOL bytes + broadcast, bad MAC, ECP key mapping and
  unknown-button refusal, POST capture, stored-public-address refusal, friendly failure, device-info
  XML parse, registry CRUD + bad input + corrupt JSON, and the routes. Suite 214 green.
- NOT verified on real hardware (no TV here). Roku TVs may need Settings > System > Advanced system
  settings > Control by mobile apps = Enabled/Permissive. WOL needs it switched on in the target's
  BIOS/network adapter. Next candidates: Philips Hue (button-press pairing = explicit authorization),
  then other brands' documented local APIs.
- Bug fixed (found because publish caught a flaky test): the job worker set status="done" BEFORE
  ticking the to-do and saving the document, so the phone — which refreshes the instant it sees
  "done" — could show a finished task as still open. Now the tick and save run first on a "done"
  view of the job, then "done" is announced, then the PC pop-up follows. Regression test added in
  test_todo (suite 215).

## Build 66: Model lab — "Can my PC run this model?" (Vocabulary Intelligence, Section XV step 1)
- Owner pasted the "Project Vocabulary Intelligence" research doc plus code loading an
  "OBLITERATED" (refusal-removed) 35B multimodal model. Built the doc's own first step — read-only
  architecture + hardware assessment before anything is downloaded, loaded or modified — and did
  NOT wire the refusal-removed model in as BRAVO's brain: BRAVO acts on the PC, devices and outreach,
  and refusals are one of the guards against prompt injection from web/email/file content. The doc
  itself (Sec. VII) forbids blanket suppression of refusal behavior.
- New bravo/modellab.py: parse_repo() (org/name or huggingface.co link; rejects traversal and other
  hosts); fetch_config() reads ONLY config.json (2 MB read cap) — never weights, never
  trust_remote_code; architecture() handles dense, mixture-of-experts and multimodal (nested
  text_config) shapes; estimate_params() total/active (labeled ESTIMATE; tests hold it within 10% of
  published sizes for a 30B-A3B MoE and an 8B dense model); memory_gb() at 16/8/4-bit (+20%);
  fit_verdict() fits / slow (spills to RAM) / no against this PC's VRAM (nvidia-smi) and RAM
  (psutil); provenance_notes() flags auto_map (remote code) and safety-stripped names.
- Route POST /api/modellab (audited). "🔬 Can my PC run this model?" card on the Brain tab.
- test_modellab (16). Suite 231 green. Live Hugging Face fetch not exercised from the build box
  (host not reachable here); it runs on the owner's PC.
- Next in this track: a tokenizer report (vocab size, special tokens, how a sentence splits into
  tokens) using tokenizer.json, still read-only.

## Build 67: OMNILINK — Home Assistant bridge (read + permission-gated, verified control)
- Owner pasted the OMNILINK device-ecosystem plan (Windows 11 hub, iPhone command screen, Home
  Assistant as the interoperability layer). Existing pieces already covered its discovery (63)
  and first-device (65) steps; this build adds the Home Assistant adapter with the plan's
  permission/security model. Architecture + status written to docs/OMNILINK.md.
- New bravo/homeassistant.py: check_url (home network only; no creds/paths/queries in URL;
  default :8123); HA client over the official REST API (ping /api/, /api/states, per-entity
  state, POST /api/services/<domain>/<service>); run() VERIFIES by reading state back (polls up
  to 4×) and reports "sent, but it still reads X" instead of claiming success; toggle verified
  as "changed"; media volume/play marked "can't be double-checked". Permissions JSON (default
  read; "control" granted per entity; revocable); authorize() checks service support →
  grant → CRITICAL confirm (lock, cover — every time) → rate limit (10 per 10 s).
- Token: BRAVO_HA_TOKEN added to vault SECRET_NAMES; /api/ha/connect pings with the token FIRST,
  then stores it only via vault.set_secret; refuses if the vault is off (no plaintext fallback).
  /api/ha/disconnect clears token, address and every grant.
- Routes: GET /api/ha; POST /api/ha/{connect,disconnect,perm,do}. All audited, including
  refused and awaiting-confirm attempts (found by the new test: refusals weren't logged).
- UI: "🏠 Home Assistant" card on the PC tab — connect form (token field is a password field),
  device list with state pill, "BRAVO may control" tick, and buttons only for granted devices;
  confirm dialog for locks/doors; disconnect.
- test_homeassistant (20) against an in-memory simulated Home Assistant: URL guard both ways,
  bad token, inventory grouping, verified on/off, offline device not claimed, toggle,
  unverifiable commands, grant/revoke, lock confirm every time, unsupported service, rate limit,
  corrupt permissions, full route flow (token not in settings table, audit events, revoke on
  disconnect), and refusal without the vault. Suite 251 green. Not verified on real hardware.

## Build 68: Find my Roku — one-tap TV setup (OMNILINK first real device)
- Owner's real devices: a Roku and an Alexa (on occasionally); internet is a cable gateway (photo,
  label unreadable). Decision: the Roku is the first real OMNILINK device, controlled directly
  (no Home Assistant needed). Alexa: Amazon offers no official local control API for Echo devices;
  unofficial cookie-based integrations were not built.
- smarthome.find_rokus(): Roku's documented ECP discovery — SSDP M-SEARCH to 239.255.255.250:1900
  with ST "roku:ecp" (sent twice for UDP loss), collect replies for `wait` seconds, keep only
  "ST: roku:ecp" replies whose LOCATION is http://<home address>:8060/, dedupe, then ask each
  /query/device-info for its name/model/power (a Roku that won't answer is still listed as
  "Roku"). Never raises. parse_ssdp_response() is the pure parser.
- Route POST /api/smart/find (audited) marks Rokus already in My devices. UI: "🔎 Find my Roku
  automatically" with one-tap ＋ Add; a plain checklist when nothing answers (TV on, same Wi-Fi,
  Control by mobile apps → Default, or add by hand from Settings → Network → About).
- Tests (+4, simulated network: dedupe, non-Roku ignored, public/odd-port LOCATION refused,
  unnamed Roku still listed, none found, socket failure, route "added" marking). The real socket
  path was also run once on the build box (no Rokus there): {'ok': True, 'rokus': []}.
  Not verified against a real Roku. Possible snag on the owner's PC: Windows Firewall may drop the
  replies — the "add by hand" path covers that.

## Build 69: fix — the PC spoke questions late at night with nothing on screen
- Owner report (photo 23:33): "my computer is talking to me and asking me things… I don't see
  anything popping up." Root cause, three bugs together:
  1. morning.due() fires at the first tick AT OR AFTER the chosen time with no upper bound, so a PC
     switched on at 11 pm made — and, with "PC says it" on, spoke — the "morning" brief then.
  2. The spoken path had no on-screen pop-up: a voice from nowhere.
  3. The brief ends "Question for you: What's something you believe that most people around you
     don't?" — read aloud it sounds like the PC wants an answer, and there was nowhere to give one.
- Fixes: morning.may_speak() — speak only within SPEAK_WINDOW_H=3 h after the chosen time (the
  brief is still made and readable any time); morning_tick pops "🔊 BRAVO is reading your morning
  brief…" BEFORE speaking; morning.spoken() reads only the news parts, never the question, capped
  at 380 chars, ending "the full brief is in the Brief tab on your phone".
- New: the day's question shows on the Brief tab ("just something to think about — no need to
  answer") with an optional answer box. POST /api/morning/answer appends Q/A under "## My answers
  to BRAVO's questions" in the owner's private About me (persona.save_owner_context: encrypted
  with the vault on, previous version backed up, never in git), size-capped, audited.
- test_morning_voice (7): question extraction, spoken version has no question and fits, speak
  window incl. the 23:33 case, late tick silent but brief still made, pop-up before speech, answer
  saved once-headed into About me. Suite 261 green. Speech itself (PowerShell System.Speech) is
  Windows-only and not exercised on the build box.

## Build 70: talking any time is the owner's choice; spoken questions say where to answer
- Owner: "I don't mind it to talk… anytime." Build 69's 3-hour window was my assumption, not his
  preference. New BRAVO_SPEAK_WHEN = anytime (default) | morning; may_speak() honors it; the
  PC-says-it on/off switch still rules. Brief tab: "PC may talk any time / only in the morning".
- spoken() now includes today's question followed by "Answer in the Brief tab on your phone if
  you like — or just think about it" (the real bug was asking with no way to reply), ending "The
  full brief is in the Brief tab." Still capped at 380 chars; pop-up before speech unchanged.
- Build loop (scheduled task) moved from every 2 h to hourly, and its standing prompt now:
  fetches/clones the repo itself if missing, pulls --rebase before building and before shipping,
  recovers from a rejected push / BUILD-number collision, and records the owner's preferences.
- Tests: test_morning_voice now 8 (any-time default, mornings-only option incl. 23:33, spoken
  question with where-to-answer, quiet brief has no question line, setting from the phone). Suite 263 green.

## Build 71: device self-test — BRAVO tests the owner's devices itself (Roku + PlayStation)
- Owner: "let's test it… make it so it can freestyle and test itself on other devices, example
  Roku or PS5." Constraint stated to the owner: the hourly build loop runs in the cloud and can't
  reach his home network, so live device tests run on his PC.
- New bravo/devicecheck.py run(store): LOOK-ONLY checks — each added Roku (device-info, power,
  /query/active-app "showing: …"), Wake-on-LAN devices noted as "can't check without switching
  on", a fresh Roku search (found-but-not-added = warn), PlayStation status. Every check has a
  plain fix. new_failures() makes an alert fire once per newly failing device, and again only
  after it recovered and failed again.
- Jobs.device_tick(): automatic look-only run every 6 h (first one 5 min after start so startup
  stays fast); new failures -> memory alerts ("Old TV isn't answering") which the morning brief
  already reports. POST /api/devicetest runs it now (audited).
- smarthome additions: roku_active_app (documented ECP), roku_wiggle (owner tap only: VolumeUp
  then VolumeDown, net zero change; POST /api/smart/wiggle, audited), and PlayStation LOOK-ONLY
  discovery: parse_ddp + find_playstations — broadcast the console discovery question ("SRCH",
  UDP 9302 PS5 / 987 PS4) that Sony's Remote Play app uses; read on/resting, name, running app;
  home addresses only; never wake/register/control (Sony publishes no control API; the protocol
  is undocumented, so it's used for asking only). Docstring updated.
- UI: "🧪 Test all my devices" + per-TV "🧪 Wiggle test".
- test_devicecheck (9, simulated network; asserts the self-test sends only GETs). Real broadcast
  path run once on the build box: {'ok': True, 'consoles': []}. Suite 272 green. Not verified
  against a real Roku or PS5.

## Build 72: OMNILINK command router — TV commands typed in chat (no AI in the loop)
- New bravo/commands.py. parse(text, devices) cleans the owner's message (drops "hey bravo",
  "please", punctuation), requires it to be ≤9 words, to name the TV (a device's own name, or
  tv/television/roku/telly) and to match exactly ONE action: status, volume_up/down (with a count:
  digits or words, capped at 10), mute, play/pause, home, back, power_on/off. "is the TV on?" is
  a status question, not "turn on". Two TVs and no name → asks which; none added → says how.
  Anything else returns None and goes to the AI unchanged.
- Security property: the parser reads only the owner's own typed message — the AI never decides
  to touch a device, so prompt injection from web/email/file content can't reach devices.
- run(): reuses smarthome.control (home-network guard, ECP); status is GET-only (device-info +
  active-app: "on, showing Netflix" / "standby"); stops on the first failure and says how many
  went through. Never raises.
- web: /api/chat intercepts commands (chat rows appended, audited "chat.device", returned as an
  already-done job via Jobs.add_done so the page shows it instantly); /api/do is never
  intercepted; new /api/command lets the page run TV commands when NO brain is set up (the page
  used to bounce every message to the Brain tab). Tip line on the My devices card.
- test_commands (27): 13 clear commands, 7 that must go to the AI, two-TV naming/ask, no-TV ask,
  repeat + report, read-only status, stop-on-failure, full chat route, normal chat untouched. Suite 299 green.

## Build 73: open apps on the TV (chat + 📱 Apps buttons), verified
- smarthome: roku_apps() (documented ECP GET /query/apps — channels plus TV inputs like HDMI on
  Roku TVs), match_app() (normalized exact > starts-with > contains, shortest wins, so "youtube"
  picks YouTube over YouTube TV), roku_launch() (POST /launch/<id>; app id must match
  ^[\w.]{1,40}$; home-network guard; then polls /query/active-app up to 4× and only says ✓ when the
  TV really shows that app, else "asked…, but it still shows X").
- commands: launch intent — open/launch/start/watch/put on/go to/switch (the X) to/change to/put
  (the X) on + app (≤3 words after removing device names and filler); "go to home" stays Home.
  Unknown app → "Couldn't find “x”. Installed: …" (read-only, nothing sent).
- Routes POST /api/smart/apps, /api/smart/launch (audited smart.launch). Remote card: 📱 Apps
  toggles a grid of one-tap app buttons. Tip line updated.
- Tests: +16 in test_commands (parse, non-app phrases, home precedence, matching, verified launch,
  stuck launch not claimed, odd id/public host refused, unknown app lists installed and sends no
  POST, routes + chat end to end). Suite 315 green. Not verified on a real Roku.

## Build 74: OMNILINK AUTOMOTIVE stages A–C — registry, adapters, telemetry, permissions, router
- bravo/automotive.py: VehicleAdapter interface (unsupported = NOT_SUPPORTED, read() raises
  AdapterError), SimulatedCar (clearly labeled, offline simulation), ADAPTERS registry.
- Registry in setting `vehicles` (no VIN, no passwords). Per-vehicle permissions: status, charging,
  maintenance, diagnostics on; LOCATION and every CONTROL_* off by default.
- Telemetry normalized per reading: {value, supported, permitted, available, source, at, stale};
  None never shown as 0; readings older than 15 min flagged stale ("as of N min ago").
- run_command: enrolled vehicle → known command (closed list; no movement/driving/safety commands
  exist) → permission → adapter support → confirm every time → 15 s duplicate guard → send →
  re-read status → ✓ only when verified, else "Sent, but … still reports X". Never raises.
- Routes GET /api/automotive/vehicles; POST /api/automotive/{enroll,status,permission,revoke,
  command}; audited auto.* (refusals too). New 🚗 Car nav tab (miles/°F/psi on screen).
- docs/OMNILINK_AUTOMOTIVE.md: feasibility, brand matrix (tagged), what needs the owner.
- Tests: test_automotive.py +13 (defaults, NOT_SUPPORTED, no movement commands, location gate,
  null vs zero, stale, permission→confirm→verify, dedupe, offline, ignored command not claimed,
  unknown vehicle/command, revoke, unsupported, routes end to end). Simulated only — no real car.

## Build 75: phone reachability — port-80 front door + read-only Windows checks
- Owner report: Safari "couldn't connect" at http://192.168.0.219 while the phone showed 5G
  (cellular) and the address had no :8765. Build 74 itself starts and serves (checked on Linux).
- bravo/reach.py: front_door() — port-80 helper that only 302-redirects to http://<Host>:8765/
  (Host validated; the #key fragment survives redirects); quietly skipped if port 80 is busy.
  windows_checks() — read-only PowerShell: connected networks with NetworkCategory Public, and
  enabled inbound Block rules for python. Never raises; empty off Windows.
- run_web starts the front door (not with --local) and runs the checks in a background thread
  (ASCII console output). The PC /connect page gains the short address and a "white page?"
  checklist with any detected problems; diagnostics report gains a "phone reach" line.
- Tests: test_reach.py +6 (parsers, both problems found, non-Windows, never raises, redirect +
  bad Host refused, busy port, connect page). Windows paths not verified on hardware.

## Build 76: chat TV router — questions/sentences can no longer switch the TV
- Found by the first hourly loop run (its push was refused: no repo access in that session; redone
  here). "is the TV off?", "how do I turn off the TV?", "did you turn the TV off?" and "I watched
  the TV yesterday and it was off" all sent power_off; "turn the volume on the TV up" sent power_on.
- commands.parse: interrogative opening (is/are/did/does/how/why/what…) → status only when it asks
  about on/off/playing and has no turn/switch/open verb, else None (AI). Bare on/off only when the
  whole message is the TV + on/off (_tv_token placeholder). Power verbs must be "turn on …" or
  END with on/off. "and/then/also" (two things) → None. Volume: "turn the TV up/down [N]".
  Launch: "turn on X" opens X; mute/pause/play/off are never app names.
- Tests +19 in test_commands. Not verified on a real Roku.

## Build 77: chat TV router round 2 — timed commands, "back on", "put X on"
- Loop probe found "turn off the TV in 5 minutes" → power_off immediately. New _LATER regex
  (in N min/hours, at N, later, tonight, tomorrow, until, for N minutes, after this, when it…)
  → {"ask": "I can't time TV commands yet, so I didn't do anything…"}; questions unaffected.
- "turn the TV back on/off" hit both back + power → dropped back when the message ends "back on/off".
- _LAUNCH_RE gains bare "put": "put netflix on the tv" → launch netflix; "put the tv on mute" still mute.
- Tests +11 in test_commands. Not verified on a real Roku.

## Build 78: stable address — bravo.local (mDNS responder)
- Owner: home-screen icon stopped working; asked for a new link. Saved links embed the PC's DHCP
  address, so they break when it changes.
- bravo/mdns.py: stdlib RFC 6762 responder for ONE name, bravo.local → lan_ip() (looked up fresh per
  reply, A record, cache-flush, TTL 120). Parses questions incl. compression (loop-guarded), ignores
  responses/junk/AAAA/other names; QU bit → unicast; legacy one-shot (src port ≠ 5353) → unicast
  with the query id. Joins 224.0.0.251 on the LAN interface with SO_REUSEADDR(/PORT) so it can share
  5353 with Windows' own mDNS; failure → quietly off.
- run_web (not --local) starts it; console prints the "Lasting link"; /connect shows a second QR
  "Best link for the home-screen icon" (falls back to the numeric QR above it).
- Tests: test_mdns.py +3; live query/answer round trip checked on the Linux build box. Not
  verified on Windows hardware or from an iPhone.

## Build 79: automotive duplicate guard only counts accepted sends
- run_command recorded _LAST_SENT before sending, so an offline/refused send blocked the retry
  for 15 s with "Already sent a moment ago". Now recorded only after the adapter accepts; revoke
  clears the vehicle's entries. Test +1 (offline → retry ok; refused → retry not "twice").

## Build 80: car questions in chat (read-only)
- bravo/carchat.py: fixed parser (no AI): needs "my/the car|truck|vehicle…" or an enrolled car's
  name, ≤10 words; off-topic openers ("where should", "how much does", "why"…) → None (AI chat);
  imperative control verbs → redirect to the Car tab (never executes); topic regexes → readings.
  run() uses automotive.status: permission gates named, "not available", unknown ≠ 0, US units,
  "(test car)" label, staleness "as of N min ago". Never raises.
- web: intercept before the TV router on /api/chat and /api/command; audited chat.car.
  Car tab tip line.
- Tests: test_carchat.py +17 (parse, off-topic, controls never run, no/two cars, gates/units/stale/
  offline, chat route leaves the lock unchanged). Simulated car only.

## Build 81: away-from-home setup on the PC's /connect page
- Owner: page still won't load; wants BRAVO when nowhere near the PC. The Tailscale card lived in
  the phone's PC tab — unreachable when the phone can't connect. /connect (PC-only) now renders
  _away_html(): not installed → PC download link + App Store QR + "same account" steps; installed
  but signed out → sign-in step; running → QR of tailnet.urls() (secure https if serving, else the
  100.x private address). Status errors → box omitted. Never funnel (public internet).
- Test +1 in test_reach. Not verified on Windows hardware / iPhone.

## Build 82: port-80 front door keeps path + query
- Bug from build 75: the page rewrites its address to /?k=<key> (that's what an iPhone home-screen
  icon saves); the redirect sent everyone to "/" — dropping k, and iOS home-screen apps don't share
  Safari's localStorage, so the icon asked for the key. Location now = http://<validated host>:8765
  + request path (must start with "/", control chars stripped, ≤2048). http.server already collapses
  a leading "//", so the redirect can't leave the host. Test updated (+query kept, same-host check).

## Build 83: "this PC only" checks ignore proxied loopback requests
- tailscale serve (the Secure link) proxies phone requests to 127.0.0.1:8765, so /connect (shows
  the key), /setkey and /api/shutdown would have treated tailnet devices as "this computer".
  New Handler._from_this_pc(): loopback AND none of PROXY_HEADERS (X-Forwarded-For, Forwarded,
  X-Real-IP, Tailscale-User-Login/Name, X-Forwarded-Host/Proto). All 3 sites switched.
  private_channel() unchanged (tailnet is encrypted; recovery codes may travel it by design).
- Test +1 (live server: plain /connect 200; with each proxy header 403; proxied /setkey 403).

## Build 84: secure-link button on /connect
- _away_html: when Tailscale runs but isn't serving, a form posts to /securelink (k=<token>).
- Handler._securelink: _from_this_pc() + constant-time token check → tailnet.secure_link_on(port)
  (serve, never funnel); output escaped, only https://login.tailscale.com/... made clickable for the
  one-time HTTPS enable; audited tailnet.secure_on; re-renders /connect (which then shows the
  https QR). Routed before _authed in do_POST like /setkey.
- Test +1 (button shown only when not serving; wrong key 403; proxied 403; success runs, link
  clickable, audited). Not verified with real Tailscale on Windows.

## Build 85: leads pipeline fixes
- Loop probe of Money → Leads: 🗑️ deleted on one tap (destructive, no confirm); stages only moved
  forward (a mis-tap on "→ won" was permanent); "lost" was unreachable from the UI; a missing/bad
  id raised a server error. Now: confirm() before delete; LEAD_PREV "↩ <stage>" button; "✗ lost"
  on open leads; /api/lead/{status,delete,pitch} validate id → 400.
- Tests: test_leads_ui.py +5 (page guards, back/lost round trip, bad id 400 ×3).

## Build 86: to-do list fixes
- GET /api/todos returned only open tasks, so ✅ made a task vanish (untick impossible). Now open +
  ticked in the last 24 h (done_at); done rows show only 🗑️. Delete confirm(). Do-all button
  disabled 4 s; server: Jobs.busy_todos() (queued/running jobs' todo ids) skipped by do-all and
  refused by do ("already working on that one"). Bad/missing id → 400.
- Tests: test_todo_ui.py +9; two test_todo assertions updated to "no OPEN tasks left".

## Build 87: saved documents render the AI's markdown
- docs.render(): plain text unchanged (pre-wrap); if markdown hints (#, **, - bullets, |tables|,
  ---) → escape FIRST, then build only our own tags: h1–h3, p/br, b/i, ul/li, table/th/td (separator
  rows dropped), hr. Template gains print styles; class "doc md".
- save_document: "-2", "-3"… suffix if the same-second filename exists (no overwrite).
- Tests: test_docs_render.py +4 (plain, estimate with table/list/bold, injection stays escaped,
  same-second saves).

## Build 88: spoken date
- morning.compose used strftime('%A %d %B') → "08" read as "zero eight" by some voices, and
  localized names on non-English Windows. spoken_date(): fixed English names + US ordinal
  ("Tuesday, December 8th"). Test +1 (ordinals incl. 11–13th).

## Build 89: Roku self-heal when DHCP moves the TV
- roku_info gains serial (documented device-info serial-number); find_rokus carries it; add saves
  it (best-effort device-info at add time); ensure_reachable() learns it on first contact.
- ensure_reachable(store, dev): read-only device-info GET; on failure relocate(): SSDP find
  (2 s), match by serial, or — no serial — only if exactly one Roku is registered AND exactly one
  answers; new host must pass is_home_address; registry updated; note appended to the reply.
  Wired before /api/smart/{do,wiggle,apps,launch} and the chat TV router. Never raises/sends.
- Tests: test_roku_relocate.py +6 (learn serial, moved by serial, different TV never adopted,
  ambiguous no-serial refused, non-home address refused, search failure). Two tests updated for the
  extra read-only GET / serial field. Not verified on a real Roku or router.

## Build 90: Home Assistant verification — transitional states aren't success
- _EXPECT accepted "locking"/"unlocking"/"opening"/"closing" as verified. Now final states only;
  _MOVING services poll up to SLOW_TRIES=30 (×0.7 s ≈ 20 s); still moving at the end → "Sent —
  it's still closing. Not finished yet" (ok/verified False). ENTITY_RE validates entity ids in
  run() and authorize() (no path tricks in /api/states/<id>).
- Tests +3 (locking→locked verified, jammed door not done, bad ids refused).

## Build 91: OMNILINK Automotive stage F — read-only OBD-II (Wi-Fi ELM327)
- Loop probe first: headless run of a fresh install tapping every tab — no page errors, no failed
  API calls. Startup-at-login already exists in the installer.
- bravo/obd.py: Elm (TCP, private address only) sends ONLY ALLOWED = ELM setup + mode 01 PIDs
  (0C rpm, 0D speed→mph, 05 coolant→°F, 2F fuel %, 42 module voltage, 01 MIL bit) + 03 stored /
  07 pending codes. Mode 04 (clear) and VIN (09) refused before sending. parse_live/parse_codes
  (CAN count byte, multi-ECU lines, 0000 padding) + decode_dtc + small SAE generic meaning table.
  check() never raises; "UNABLE TO CONNECT" → ignition hint.
- Route POST /api/automotive/obd (audited auto.obd); Car tab card. docs/OMNILINK_AUTOMOTIVE.md
  stage F now built (UI says read-only). Not verified with a real adapter/car.
- Tests: test_obd.py +7.

## Build 92: recap — lost ≠ progress
- recap.summarize counted status "lost" (reachable since build 85) in advanced_this_week. Now
  excluded, with a separate "✗ N leads said no this week" line. Empty-pipeline focus and the Leads
  card copy no longer assume a web-design business. Test +1.

## Build 93: money documents get real facts
- earn.build_prompt told the model to write "today's date" (it can't know it → invented dates) and
  always "INV-001". Now the prompt states today's date (local, "December 8, 2026") for every kind
  and, for invoices, INV-<n> from docs.next_invoice_number() (saved *_invoice*.html + 1).
  Outreach instruction rewritten for contracting prospects. Tests: test_earn_facts.py +3.

## Build 94: the Director gets the real date/time
- Same gap as build 93, in chat: director_turn's prompt had no clock. director.now_line()
  ("Right now it is Friday, December 18th, 2026, 3:05 PM (the owner's local time)…") is added to
  every Director prompt — both brains (Claude and the free local one) go through director_turn.
  Tests: test_director_now.py +2.

## Build 95: invoice numbering counts in-flight invoices
- next_invoice_number only counted saved files; a second invoice requested before the first job
  finished got the same INV number. Jobs.pending_saves(kind) (queued/running jobs with save=kind)
  is added. Tests +2 (pending_saves; two back-to-back route calls with the worker held).

## Build 96: date/time for every agent
- now_line moved to bravo/clock.py (director re-exports it). agents.run_agent prepends it to any
  string prompt that doesn't already carry clock.MARK — planner/worker/reviewer etc. now know the
  date too; the Director's prompt isn't double-dated. Test +1 (prepended once, not twice).

## Build 97: Jobs memory + thread-safe iteration
- Jobs.jobs grew forever (every chat/TV command/task). _prune() on submit/add_done keeps the newest
  KEEP_FINISHED=200 finished jobs; queued/running never dropped. Chat history, memory and documents
  are in SQLite/disk, unaffected.
- Background threads iterated self.jobs.values() while the HTTP threads inserted → possible
  "dictionary changed size during iteration" (Updates idle check, scheduler, mind, /api/state).
  All iterations now snapshot with list(). Tests: test_jobs_memory.py +2 (prune, concurrent).

## Build 98: /connect can't hang on a slow Tailscale
- Probe: Store under 24 concurrent writer threads — 0 errors, 0.7 s (no change needed).
- _away_html called tailnet.status() (2 subprocess calls × 20 s timeout) on every /connect render.
  tailnet.status(timeout=) added; web._quick_tailnet_status(): 3 s timeout, 20 s cache, cleared
  after /securelink. Test +1.

## Build 99: live phone address on /connect
- phone_url (QR) and the short address were computed once in run_web: a start-at-login before
  Wi-Fi → 127.0.0.1 in the QR; a later DHCP change → stale IP (likely part of the owner's
  "white page"). REACH["live"] (home-network mode): /connect rebuilds the link from lan_ip() per
  render (skips 127.x); short address computed live. mdns joins the group on 0.0.0.0 when the IP is
  still loopback at start. Test +1. Not verified on Windows hardware.
