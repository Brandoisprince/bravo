# Changelog

Newest first. Full engineering detail per build is in [docs/DEVLOG.md](docs/DEVLOG.md).
Every build has a unique number; installs self-update from `updates/`.

## Build 461
- More ways to log an expense: “picked up lumber for 300”, “grabbed gas for 60”, “got a parking ticket for 60”, “bought lunch 40”, “gas was 75 today” and “lumber ran me 400” went to the AI. Now they're saved, with “undo” if wrong. Money coming in (“got a new job for 5000”, “got a check for 900”, “got a deposit for 1000”) is never saved as an expense.

## Build 460
- Fixed: “send the customer an invoice for 900” (or “my customer owes me 900”) saved an invoice to someone called “the customer”, and “got paid 500” was read as a payment from someone called “got”. Now BRAVO asks which customer and saves nothing until it has a name. “Got paid” / “the customer paid” shows your open invoices and the exact words to mark one paid.

## Build 459
- Fixed: “send reminders to everyone who owes me” saved a fake invoice for a customer called “send reminders to everyone who”. Now that, and “remind them” or “remind everyone who's late”, writes a reminder for each late invoice for you to copy. Invoices that aren't due yet are skipped. Also new ways to ask for one: “chase Ace”, “nudge Bob Smith”, “ask Ace for the money”, “follow up with Ace about payment”. Nothing is ever sent.

## Build 458
- Payment reminders: “remind Ace Plumbing to pay”, “write a payment reminder for Bob Smith”, “text Ace about the invoice” went to the AI. Now BRAVO writes a short, polite reminder from the invoice itself (amount, date billed, how many days late) for you to copy into a text or email. It never sends anything. Also: “how late is Ace on paying?” shows what they owe.

## Build 457
- “Undo” after more kinds of looking: the morning brief (“good morning”), truck readings (“what's my range?”, “is the truck locked?”) and “is the TV on?” also keep the undo now — like the questions in build 456. Anything that changes something (“lock the truck”, “turn off the TV”) still ends it.

## Build 456
- “Undo” after a question: asking anything between an action and “undo” wiped the undo — “gas 60” → “what has the truck cost me?” → “undo” said there was nothing to undo. Now questions that only read (money totals, your list, the date, the brief, lead info, mileage, the service log, what's new) keep it. Anything that could change something — another action, or a message to the AI — still ends it, so “undo” never reaches back past something else you did.

## Build 455
- What the truck costs: “how much did I spend on the truck?” only counted expenses with the word “truck” in them, so gas, oil changes and tires were left out (it could say “Nothing spent on the truck”). Now “the truck” (or van / car) counts gas, fuel, oil changes, tires, brakes, repairs, inspection, tolls and parking. New ways to ask: “what has the truck cost me?”, “how much on lumber?”, “gas this month”, “total gas”.

## Build 454
- “What's new?” leads with what each build does now. It used to show each entry's first sentence, which often described the old problem (“… went to the AI”), so it read like things had just broken. Now: “‘Anything I should know?’ / ‘what's happening today?’ → now they give today's brief…”.

## Build 453
- “Anything I should know?”, “what's happening today?”, “fill me in”, “bring me up to speed” and “where do things stand?” went to the AI. Now they give today's brief from your own records (same as “good morning”).

## Build 452
- Home questions with nothing connected: “is the front door locked?” / “what's the temperature inside?” answered “…so I didn't do anything”, which reads oddly for a question. Now: “I can't check that — your home devices aren't connected to BRAVO yet” + how to connect. Commands still say nothing was done. Probe: 11 home phrases, all honest, none claim success.

## Build 451
- Truck service log, part 2: “show my service log”, “truck service history” or “what work has been done on the truck?” lists every logged job, newest first (“• 🛢️ Nov 20, 2026 — oil change at 45,000 mi”). “Oil change done at 45,300” now logs too. The help list shows the service-log words.

## Build 450
- Truck service log by chat: “changed the oil today at 45,000 miles”, “got the tires rotated yesterday for 40”, “did the brakes on Dec 20”, “passed inspection” are saved — with the cost as an expense when you say one, and a matching to-do (“Change the oil”) ticked off. Then ask “when did I last change the oil?” → “🛢️ Last oil change: Jan 2 (today) at 45,000 mi.” “Undo” takes it back. Only what you type — BRAVO never reads or sends anything to the truck for this. “Change the oil” on its own is still a to-do, not a log.

## Build 449
- Truck questions without saying “the truck”: “what's my range?”, “how much range do I have left?”, “any codes?”, “check codes” and “is the engine hot?” went to the AI. With a vehicle added they now read the truck (read-only — nothing is changed on it). Not tested on your real truck.

## Build 448
- “Is Monday a holiday?” / “is the 18th a holiday?” and “what week of the year is it?” went to the AI. Now the clock answers: “📅 Yes — Monday, January 18th is MLK Day.” / “📅 No — … isn't a holiday. The next one is …”. Week numbers use the standard Monday-start count, and in the first days of January it tells you honestly that it's still last year's final week.

## Build 447
- Date questions: “how many days till Friday?”, “what date is next Friday?”, “what day is the 15th?”, “how many weeks until March 1?”, “when is Memorial Day?” / Thanksgiving / Labor Day / Mother's Day went to the AI. Now the PC clock answers them straight (“📅 Memorial Day is in 149 days — Monday, May 31st.”). “Next Friday” means the same day it does for reminders.

## Build 446
- Unpaid invoices, more ways to say it: “Ace stiffed me” and “Ace isn't paying” now show your options (nothing changes); “give up on the Ace invoice”, “give up on the money from Ace” and “mark Ace as bad debt” write it off (undo works). They went to the AI before. “My knee stiffed me” with no invoice for it still goes to the AI.

## Build 445
- “That can wait till Monday” / “do it tomorrow instead” right after you add or move a to-do went to the AI. Now “it” / “that” means the to-do you just added or moved (for 15 minutes), and “undo” still puts it back. With nothing recent, it's left to the AI.

## Build 444
- Moving to-dos: “buy screws can wait till Friday”, “put off the supplier call until Monday” and “do buy screws on Friday instead” went to the AI — now they move it. And a move can be taken back: “undo” right after puts the old due time back.

## Build 443
- Undo a tick: “done buy screws” and “Ace Plumbing paid” couldn't be undone in chat — a wrong “paid” stayed in your collected total. Now “undo” right after unticks it (the invoice is open again and out of the total; a repeating to-do's next copy is taken back too). Later on, “Ace Plumbing didn't pay” still works.

## Build 442
- Undo a lead change: moving a lead from chat (“Maria Garcia said yes” → WON) or setting its price (“… is worth 5000”, “we won … for $4,500”) couldn't be undone in chat — the reply sent you to the Leads tab. Now “undo” / “scratch that” right after puts the old stage and price back (“↩️ Put ‘Maria Garcia’ back to new and no price.”).

## Build 441
- Undo a lead note: a note saved from chat (an address, a phone number, “note for …”, “… is thinking about it”) couldn't be taken back — “undo” said there was nothing to undo. Now “undo” / “scratch that” right after puts the lead's notes back the way they were, and the reply reminds you (“Wrong? Say ‘undo’”).

## Build 440
- Looking up a lead: “where does Maria Garcia live?”, “where's the Garcia job?”, “Maria Garcia's email” and “give me Maria Garcia's info” went to the AI. Now they show the lead's card — with the saved address (📍) and email (✉️) on their own lines, like the phone already was. “What's Garcia's number?” asks “Did you mean Maria Garcia?”. “Where does my mom live?” is left to the AI.

## Build 439
- Lead addresses: “Maria Garcia lives at 12 Main St”, “the Garcia job is at 40 Oak Ave” and “Ace Plumbing is at 900 Industrial Pkwy” went to the AI. Now the address is saved on the lead. Only a street address with a house number counts, so “Maria is at lunch” never does. Part of a name (“Garcia lives at…”, “Garcia's number is…”) asks “Did you mean Maria Garcia?”. Stays on your PC — nothing is looked up or sent.

## Build 438
- Leads that haven't decided: “Maria Garcia is thinking about it”, “Ace Plumbing wants to wait until March”, “… is getting other quotes”, “… is on the fence”, “… wants to talk to her husband”, “… is waiting on the bank” went to the AI. Now they're saved as a dated note on that lead (its stage stays the same — they haven't said no). Part of a name asks “Did you mean …?”.

## Build 437
- Leads: “follow up with Garcia” and “Garcia is ghosting me” (part of a lead's name) went to the AI. Now they ask “Did you mean Maria Garcia?” with the exact words, like the other lead sentences. “Follow up with the bank” or “my wife is ghosting me” are left alone.

## Build 436
- Leads by last name: “Garcia called”, “Garcia said no”, “Smith signed” went to the AI. Now BRAVO asks “Did you mean Maria Garcia?” with the exact words to say. “Delete the ace lead” said there was no such lead; now it asks “Did you mean Ace Plumbing?”. Nothing changes or gets deleted on a guess — you confirm with the full name.

## Build 435
- TV: “skip ahead a bit” / “fast forward a little” press ⏩; “shut the TV up” / “silence the TV” mute it (never turn it off). “Skip 30 seconds” / “fast forward 2 minutes” now say plainly that a Roku has no jump-forward button and how to use ⏩ — instead of going to the AI. None of it reacts when you have no TV added. Not tested on a real Roku.

## Build 434
- Fill-ups: “put 60 in the tank”, “filled the truck for 85” and “60 to fill up” went to the AI, and “put $60 of gas in the truck” was wrongly answered with the truck's fuel level. Now they're all logged as a gas expense (add “yesterday” to back-date). “How much gas is in the truck?” still asks the truck.

## Build 433
- Quick expense notes: “gas 60”, “$60 gas”, “lumber 300”, “truck repair 1200”, “$45 for tolls”, “gas 60 yesterday” went to the AI. Now they're logged like “spent 60 on gas”. Only business words count (gas, fuel, lumber, materials, tools, parts, repairs, tires, tolls, parking, permits, dump fees, concrete, drywall, paint…), so “channel 60” or “volume 20” are never taken as money.

## Build 432
- To-do questions: “what did I forget?” / “what have I missed?” now show what's overdue; “what's done?” / “what's been done this week?” show what you ticked off; “what's most important?” / “what's my top priority today?” give the one to do next. These went to the AI, which can't see your list. (“What have I done” is left to the AI — it's usually not about the list.)

## Build 431
- Money questions for a week: the new income and profit words (builds 429–430) worked for months and years but not weeks — “sales this week”, “revenue this week”, “net this week”, “profit last week”, “what did I clear this week?” went to the AI. Now they give the week's numbers, same as “how much did I make this week?”.

## Build 430
- Profit questions: only “what's my profit?” worked. “Profit last year”, “what was my profit in 2026?”, “net income 2026”, “profit for December”, “what did I clear in December?”, “how much did I keep last year?”, “was I profitable last year?” and “am I profitable?” went to the AI. Now they give your numbers for that period — collected, spent and kept.

## Build 429
- Income questions: only “how much did I make …” worked. “Income for December”, “December income”, “what came in in December”, “how much did I earn in December”, “2026 revenue”, “total income 2026”, “gross for 2026”, “sales last year” and “my income this year” went to the AI, which can't see your records. Now they give the same answer from your own numbers. “Income tax” or “sales tax for 2026” are still questions for the AI.

## Build 428
- Expenses by month, more ways to ask: “expenses for December”, “December expenses”, “show me December spending” and “2026 expenses” went to the AI. Now they list what you spent then (“what did I spend in December?” already worked).

## Build 427
- Mileage by month: “business miles in December” and “how many miles did I drive in December?” went to the AI (spending by month already worked). Now they give that month's total — the latest December that has started, or say the year (“mileage for Dec 2026”).

## Build 426
- Mileage log — back-dating for taxes: “drove 30 miles to the job on Dec 29” was logged as TODAY (Jan 1, so the 2027 tax year) with “on dec 29” stuck in the trip name. Now past days work like they do for expenses — “on Dec 29”, “on 12/30”, “last Friday”, “2 days ago”, “last week” — and the trip lands on that day, in last year's spreadsheet. The reply says which year's total it counts toward.

## Build 425
- Reminder times: “remind me to turn off the TV at 10” was set for 10 in the morning, and “dinner at 7” for 7 AM. Evening things — dinner, bed, movie, take out the trash, lock up, turn off the TV/lights — with a plain 7–11 now mean the evening. Work things (“call Bob at 10”, “meet the crew at 7”) and anything with “am” stay as they were.

## Build 424
- Money answers, same fix everywhere: with spending logged but no payments, “how am I doing this month?”, “how much did I make this week?” and the year summary said things like “Kept: -$900 — more went out than came in”. That reads like a loss when you just haven't logged what came in. Now they show what you spent and “nothing marked paid yet”. Once payments are logged, “kept” shows as before — including a real loss.

## Build 423
- 💰 Money tab → this month's spending: with no payments logged, it said “$400 more out than in” in red — alarming when you just didn't log what came in. Now it says “no payments logged this month”. And the card now shows your business miles for the year (“🚗 55 business miles this year (2 trips)”), so you don't have to ask in chat.

## Build 422
- Truck expenses fix: with your truck added, “spent 80 on gas for the truck”, “paid 450 for new tires on the truck”, “bought tires for the truck for 600” and “oil change on the truck cost 90” answered with a truck reading (tire pressure, battery) — and the money was never saved. Now they're saved as expenses, and “how much have I spent on the truck?” adds them up. Truck questions (“how are the tires?”) work as before.

## Build 421
- Mileage log fix: mentioning the truck broke it. “Drove the truck 45 miles to the Smith job” went to the AI, and with the truck added “log 30 miles on my truck” just read the odometer back — nothing was logged. Now those (and “took the truck 20 miles to Home Depot”, “45 miles in the truck”) go in the mileage log. “How many miles on the truck?” still gives the odometer.

## Build 420
- Pipeline questions: “how much work do I have lined up?”, “what are my open quotes?”, “show me my pending bids” and “total value of my leads” went to the AI — now they show your open leads and what they're worth, same as “what's my pipeline?”. (Checked the old backlog too: “how much does Garcia owe me”, “what did I quote Ace”, “Garcia paid half” all already work.)

## Build 419
- Leads in plain words: “Ace Plumbing called” / “Bob texted me” now mark the lead replied 🔥; “lost Bob Smith to a cheaper guy” marks it lost; “how much is Ace Plumbing worth?” shows the price (or says none is saved yet and how to add one). These went to the AI before. Only leads you've added move — “mom called” is still just chat.

## Build 418
- Morning brief, said out loud: the New Year's “whole year” line was too long, so the voice skipped it — now it reads a short version right after what's due. And when no payments were logged, the month and year wrap-ups said “$0 collected, $12,300 spent ($12,300 more out than in)” — alarming when you just didn't log payments. Now it says “no payments logged, $12,300 spent”.

## Build 417
- New Year's morning brief: on Jan 1 the brief gave December's wrap-up but nothing about the whole year. Now it adds one line for last year — collected, spent and kept, billed, written off, business miles — from the same numbers as the 📤 accountant spreadsheet, plus how to get the month-by-month (“how was 2026?”). Nothing recorded, no line.

## Build 416
- Year questions: “how am I doing this year?”, “how's business this year?”, “how was 2026?”, “how did 2026 go?”, “how was last year?”, “how was my year?” and “year in review” went to the AI, which can't see your numbers. Now they give your real year summary (collected, spent, kept, month by month). “How was the game?” or “how was your year?” are still just chat.

## Build 415
- New Year: on Jan 1, “how much did I spend this year?” and “business miles this year?” just said “nothing yet”. Now, from January to March, if last year has numbers, BRAVO adds “The year just started. For 2026, say ‘how much did I spend last year’” (or “business miles last year”) — same as the earnings answer already did.

## Build 414
- Dates in chat: “move renew the insurance to the 15th” and “change call the bank to the 20th at 3pm” went to the AI and nothing moved — they now move the to-do. “Push the inspection to the end of the month” works too. “Remind me the 3rd of January to file” now adds it. And “remind me on Monday the 5th to call Ace” is saved as “Call Ace”, not “Call ace the 5th” (the date lives in the ⏰ due time).

## Build 413
- Dates, round three. “Call on Monday the 5th” was set for Monday the 15th — now it's the next 5th that really is a Monday (“Friday the 13th” works the same way). “Call next month” had no date — now it's the 1st of next month (9am), and “by the end of next month” is its last day at 5pm. In the ⏰ box, “on March 1” came out at 5pm instead of 9am — fixed. “Next month's invoice” isn't read as a date.

## Build 412
- Dates, round two. The ⏰ box: typing “the 15th at 2pm” set the reminder for TODAY at 2pm, and “the 3rd” didn't work at all — both fixed. In chat and the box, these now work too: “on the first”, “first of the month”, “the 3rd of January”, “the 5th of next month”, and “by the end of the month” (the last day at 5pm). “The first coat” or “the second floor” isn't read as a date.

## Build 411
- Reminder fix: “remind me on the 1st to pay rent” (or “on the 15th”, “by the 5th at 3pm”) saved the to-do with NO date — it never reminded you. Now it's due the next time that day comes: this month if it's still ahead, otherwise next month (and a month without a 31st skips to one that has it). “The 1st floor” or “2nd coat” isn't read as a date.

## Build 410
- TV safety fix: “mute the TV at midnight” pressed Mute right away — any TV command with a time (“turn off the TV at 11”, “in 30 minutes”, “tonight”, “before bed”) could fire immediately. Now BRAVO presses nothing and says it can't time TV commands yet, and suggests a reminder instead (“remind me at 11:59pm to mute the TV”). Commands without a time work exactly as before.

## Build 409
- Mileage log: a trip logged by mistake could only be taken back with an immediate “undo” — after that it stayed in your accountant's spreadsheet. Now “show my trips” lists your latest 10, and “delete the 45 mile trip” (or “delete the last trip”, “remove the 30 mile trip to Home Depot”) removes it. The mileage commands are in “help” too.

## Build 408
- Mileage log, more natural: “45 miles to the Smith job”, “I drove 30 miles today to the Ace job”, “just drove 60 miles…”, “went 40 miles to the supplier”, “30 miles round trip” and “miles this year” all work now. A personal drive (“drove 300 miles on vacation”) is no longer logged as business — BRAVO tells you why. With your truck added, “what's my business mileage” now gives the log, not the odometer. A bare “5 miles” isn't logged (it might be answering “how far?”).

## Build 407
- New: business mileage log for tax time. Say “drove 45 miles to the Smith job” (or “log 30 miles”, km works too) and BRAVO keeps it; “how many business miles this year?” gives the total; “undo” takes the last one back. The miles go in the 📤 year spreadsheet for your accountant, with a total. Only what you type — BRAVO never tracks the truck's location for this. No dollar amount: the per-mile rate changes every year, so your accountant applies it.

## Build 406
- Truck questions: with your truck added, “is the battery ok?” and “is it safe to drive?” went to the AI, which can't see the truck (it might just say “sure”). Now “is the battery ok?” gives the truck's battery reading (and says it can't see your phone's). “Is it safe to drive?” lists what the truck reports — alerts, tires, doors, fuel/charge — and never says “yes, it's safe”: BRAVO can only see what the car reports, so any warning light, noise, smell or pull means get it checked. “Am I safe to drive?” is about you, not the truck, so it still goes to the AI.

## Build 405
- Unticking a written-off invoice in the ✅ To-do tab turned it into a plain to-do called “Written off: Ace Plumbing…” — not an invoice, not on “who owes me”. Now unticking it reopens the invoice, it's back on “who owes me”, and the phone says “🧾 Invoice reopened”.

## Build 404
- Monthly money recap (“how am I doing this month?”, “how much did I make in December?”): an invoice you wrote off dropped out of “Billed” and wasn't mentioned anywhere. Now “Billed” includes it, and there's a line “✖️ Written off: $1,200 (1 invoice never paid)”. It still never counts as collected.

## Build 403
- Accountant spreadsheet fix: an invoice you wrote off (“write off Ace Plumbing”) disappeared from the year spreadsheet completely — it wasn't listed as billed or as a bad debt. Now it shows as invoiced (note “written off”), plus a “Written off — bad debt, never paid” line and a “Total written off” at the bottom. It never counts as money in. Your accountant may be able to use that bad-debt line — ask them.

## Build 402
- Tax time: “export my numbers for taxes”, “I need my 2026 numbers for my accountant”, “download my expenses” or “export to Excel” went to the AI. BRAVO now tells you exactly where the spreadsheet button is (💰 Money → “📤 Year for my accountant”), which year it covers (January–March means last year) and how many lines are in it. It never emails or uploads it — you send it on yourself.

## Build 401
- Ready for New Year's Day: “2026 recap”, “how did I do last year?”, “year-end summary”, “what came in last year?” and “how much did I spend in 2026?” went to the AI, which can't see your books. BRAVO now answers from your records — collected, spent, kept, jobs won, month by month. In January–March “year-end summary” means the year that just ended.

## Build 400
- “What can you do?” now lists this week's new tricks: “Ace Plumbing won't pay”, “write off Ace Plumbing”, “what was my biggest expense?”, “which leads are hot?”, “press down 2 times”, “go back 10 seconds”, “turn the TV on and open YouTube”, every-other-week / every-3-days / yearly reminders, “change the invoices reminder to Thursdays” and “remind me to call Mom on New Year's Day”. Every example in that list is tested end to end, so each one is proven to work without the AI.

## Build 399
- Safety check for tonight and the year ahead: I ran this week's new reminder features (holidays, every other week, yearly, every few days, write-offs, the evening-time note) with the clock set to 11:50 PM tonight, 12:30 AM and 9 AM New Year's Day, end of February and the daylight-saving switches, in New York, Los Angeles and London time. All passed. I also added a permanent test: every kind of repeating reminder keeps its time and spacing for a whole year across the clock changes (a Feb 29 reminder lands on Feb 28 in 2027, then Feb 29 in 2028).

## Build 398
- Change how a reminder repeats, by chat: “change the invoices reminder to Thursdays” used to set a one-off date, and “make the stretch reminder every other day” / “switch payroll to every other Friday” went to the AI. Now they change the repeat (keeping its time of day), tell you what it was before, and “undo” puts it back. A one-off to-do can be made repeating the same way; “move X to Friday” still just moves it.

## Build 397
- Two repeating-reminder fixes. (1) “Skip the call the bank reminder” DELETED a repeating reminder for good — now it skips just the next one and keeps repeating (“skip” on a one-off to-do still removes it). (2) Skipping or ticking off an every-other-week (or every-3-days) reminder late counted from “now”, so it could land on the wrong week. It now keeps its own rhythm: due Dec 21 → Jan 4 → Jan 18, however late you tick it.

## Build 396
- Repeating reminders every few days: “remind me every other day to stretch” made a one-off to-do called “Stretch every other day”. Now “every other day”, “every 2 days”, “every 3 days” (up to 6) repeat properly — tick it off and the next one comes back on its own. Also ran a 31-sentence check that everyday chat (“merry Christmas”, “my kid won't pay attention”, “notes on the meeting”…) still goes to the AI after the last week's changes — all clean.

## Build 395
- Leads: “which leads are hot?”, “hot leads”, “leads I haven't contacted”, “who haven't I pitched yet?” and “notes on Joe's Pizza” went to the AI, which can't see your leads. BRAVO now answers from your list — who replied (follow up now), who's gone quiet, and who you haven't pitched — and reads back a lead's notes.

## Build 394
- Holidays everywhere: typing just “Christmas Eve”, “Thanksgiving” or “Easter” in the ⏰ due-time box said “I couldn't read that time”, and “move order turkey to Thanksgiving” went to the AI. Both work now, and neither says the holiday “already passed this year” any more — of course it means the next one.

## Build 393
- Reminders understand holidays. “Remind me to call Mom on New Year's Day” had no date, and “Christmas Eve dinner at 6pm” said today was set for TONIGHT at 6. Now New Year's Eve/Day, Christmas Eve/Day, Valentine's, Easter, Mother's/Father's Day, Memorial Day, July 4th, Labor Day, Halloween, Veterans Day, Thanksgiving and a few more are real dates, and “before Thanksgiving” means the day before. The reply always shows the date (US dates for the moving holidays — if one's off for you, say the date instead). Names inside an item, like “buy Halloween decorations” or “Christmas lights”, don't get a due date.

## Build 392
- Money: “Ace Plumbing won't pay” and “write off the Ace invoice” went to the AI, which can't see your invoices. Now “X won't pay” (or “refuses to pay”, “still hasn't paid”) shows the amount and how long it's been, with your options: chase it, ask BRAVO to draft a firm, polite reminder you can send, or write it off. “Write off X” (or “mark X's invoice as bad debt”) takes it off “who owes me” without counting it as money in, keeps the record in your done list, and “undo” puts it back. Nothing is ever sent to the customer.

## Build 391
- TV safety: since build 387, typing “back up a bit” or “go back a little” jumped the TV back a few seconds — but that's also how you'd ask BRAVO to re-explain something. Those now go to BRAVO as conversation. The TV still jumps back for “rewind a bit”, “go back 10 seconds”, “replay that” or “go back a bit on the TV”.

## Build 390
- Fixed a mistake in build 389's two-step TV commands before it could bite: “go home and play with the kids” would have pressed Home and tried to open an app called “with kids”, and “pause it and go to the bathroom” looked for an app called “bathroom”. In a two-part message BRAVO now only opens a real app (Netflix, YouTube, Disney+, Prime…), an HDMI input or a console. Everyday sentences press nothing; “go home and open Netflix” still works.

## Build 389
- TV by chat: two things in one message — “turn the TV on and open Netflix”, “open YouTube and turn it up”, “press down 2 times then hit OK” — went to the AI. BRAVO now does both, in order, and stops if the first one fails (it won't carry on blind). Only when both halves are clear TV commands for the same TV; “turn off the TV and the lights” or “turn on the TV and tell me a joke” are left as before.

## Build 388
- TV by chat: BRAVO couldn't press the remote's arrow buttons at all — “press down”, “go left”, “press the right arrow twice” went to the AI, and so did “press back”, “hit ok” and “go to the home screen”. Now they press the button on your Roku (“press down 3 times” presses it three times). Only when you've added a TV; “prices go up” or “go down to the basement” are left alone.

## Build 387
- TV: “go back 10 seconds”, “rewind a bit” and “replay that” used to get “I can't skip back a set time”. A Roku has an Instant Replay button (↺) that jumps back a few seconds — BRAVO now presses it, and it's on the phone remote too (↺ Replay). Say it again to go further back. “Rewind 5 minutes” still explains it can't jump a set time; plain “rewind” is still ⏪.

## Build 386
- Money questions: “what was my biggest expense?”, “what did I spend the most on last month?”, “where is my money going?” and “what did I spend this week?” went to the AI, which can't see your expenses. BRAVO now answers from what you saved: the biggest single purchase, where most of the money went, and your top three.

## Build 385
- The “I took 6:30 as the evening” note from build 384 only showed in chat. Typing “load the truck at 6:30” in the ✅ To-do box, or “6:30” with the ⏰ button, still set 6:30 PM without a word. Both now show the note too, with the fix for that screen: “Meant the morning? Tap ⏰ and type “6:30am”.”

## Build 384
- Reminders: a time with no am/pm that BRAVO reads as the evening — “load the truck at 6:30”, “call Bob at 5”, “pour at 7” said in the afternoon — was set for 6:30 PM without a word. A 6:30 start is often the morning, so BRAVO now says how it read it: “I took 6:30 as the evening. Meant the morning? Say “undo” and add it again with “6:30am”.” Works for repeating reminders too. “At 3” (3 PM), “tonight at 6” and anything with am/pm get no note.

## Build 383
- Repeating reminders, fixed and extended: “remind me every other Monday to call the bank” made a one-off to-do called “Call the bank every other”, and “every year on March 1” made one called “Renew my license every year”. Now BRAVO does real every-other-week reminders (“every other Monday”, “every 2 weeks”, “biweekly”) and yearly ones (“every year on March 1”, “every March 1st”) — tick it off and the next one comes back on its own. Also fixed: “remind me on the 1st of every month to pay rent” and “every 2 weeks remind me to …” went to the AI.

## Build 382
- New Year check: I ran BRAVO's whole self-test with the clock set to 11:50 PM on New Year's Eve, 12:30 AM and 9 AM on January 1 — reminders, “tomorrow”, invoices, due dates, the brief, the year rollover. Everything passed; the only failure was one of my own tests (it assumed the brief always starts “Good…”, but at 12:30 AM it correctly says “You're up late… Happy New Year!”). Fixed.

## Build 381
- Behind the scenes: BRAVO's self-test now runs in about 1½ minutes instead of 5½, so each update gets checked and shipped faster and more reliably. Nothing changed in how the app works — after a TV press it still waits and reads the TV back before saying it worked; only the tests (with a pretend TV that answers instantly) skip those waits.

## Build 380
- Safety sweep: after ten builds of new chat shortcuts, I ran 50 everyday sentences that aren't commands (“I paid my dues”, “bob is interested in buying my truck”, “what came in the mail today”, “cancel my netflix subscription”…) — none were swallowed by a to-do, lead, money, weather or TV shortcut. They're now a permanent test, so later builds can't break that.
- Read aloud: the brief's weather says “65 degrees” and “9 miles an hour” instead of reading the ° sign.

## Build 379
- Money by chat: “what came in this week?”, “how much came in today?”, “how much did I collect last week?”, “how much did I get paid this year?” went to the AI, which can't see your money. Now BRAVO totals what you were paid in that span — full payments and part-payments. (“…this month” gives the full month summary as before.) “What came in the mail today” is left alone.

## Build 378
- Invoices by chat: “is Bob Smith late?” and “when is Ace Plumbing's invoice due?” went to the AI — now they answer from your invoices with the actual due date and how many days late. “Cancel the Bob Smith invoice” / “void the invoice for Bob Smith” takes it off “who owes me” (say “undo” to put it back). Questions about anything that isn't one of your customers (“is my flight late?”) still go to the AI.

## Build 377
- Fixed: “Bob Smith paid 600 cash” (or “…by check”, “…on Venmo”, “…via e-transfer”, “Bob Smith zelled me 600”) went to the AI and the payment was never logged — the invoice stayed fully unpaid. Now it counts like “Bob Smith paid 600”. “Bob Smith paid in cash” ticks off the whole invoice.
- “What's outstanding?”, “who's late?”, “any late payments?”, “total owed” now show who owes you (they went to the AI).

## Build 376
- Weather fixes: “will it rain this weekend?” asked midweek only showed Saturday (BRAVO fetched 4 days) — it now gets a week and shows Saturday and Sunday. It never labels a weekday as the weekend; if the weekend is too far out it says so. Short questions work too: “rain tomorrow?”, “any rain coming?”, “temperature outside”.

## Build 375
- Morning brief: once you've told BRAVO your town (“my weather city is Austin, TX”), the brief opens with today's weather — conditions, high/low and chance of rain — and a heads-up on wet days to plan inside work or cover materials. It's read out near the top. No town set, or the PC offline → the brief just skips it (waits at most a few seconds).

## Build 374
- New: real weather in chat. Tell BRAVO your town once — “my weather city is Austin, TX” — then ask “what's the weather?”, “will it rain tomorrow?”, “weather this weekend”, “should I pour concrete tomorrow?”. You get now / high / low / chance of rain, and a 🌧 heads-up on wet days to plan inside work or cover materials. Before, these went to the AI, which has no live weather and could make it up. Until a town is set, BRAVO says so instead of guessing. Free forecast from Open-Meteo (no key); only the town you typed is sent. “use celsius” switches units.

## Build 373
- Chat: “what build are you?”, “are you up to date?”, “check for updates”, “is there an update?” went to the AI, which can't know BRAVO's build and could have made one up. Now BRAVO answers from its real updater: the build it's on, whether a newer one is ready (tap “Update now” on the banner), or why it couldn't check (e.g. no internet on the PC).
- “morning brief”, “my daily brief” and “morning report” now open your brief (they went to the AI). “What's on today?” is the brief again, as before build 370.

## Build 372
- To-do chat: “what did I finish today?” (also “what have I done today”, “what did I get done this week”, “…yesterday”) went to the AI, which can't see your list. Now it lists what you ticked off.

## Build 371
- To-do chat: “rename pick up permit to pick up building permit” went to the AI and nothing changed. Now BRAVO renames that to-do (its due time stays) and “undo” changes it back. If several match it asks which; “rename my file to …” still goes to the AI.

## Build 370
- To-do chat: “what do I have today?”, “what's on today?”, “what have I got on today?” and “what's on my plate tomorrow?” / “what am I doing tomorrow?” went to the AI, which can't see your list. Now they answer from your to-do list (what's due today / tomorrow). “What's on TV today” is left alone.
- Checked every date test at 11:58 PM and 2:30 AM — all pass (no more midnight-only failures).

## Build 369
- Expenses by chat: “delete the gas expense” / “remove the lumber expense” went to the AI, which can't delete anything (and might have said it did). Now BRAVO removes the most recent expense with that word, tells you which one, and “undo” puts it back. No match → nothing removed. Also answered from your records now: “what did I spend on gas?” and “total spending”.
- Fixed a test that failed just after midnight (it assumed “tomorrow” never means the coming morning).

## Build 368
- Leads by chat: “follow up with Ace Plumbing” (also “I need to follow up with…”, “check in on…”) went to the AI and nothing was saved. For a lead you have, it now puts “Follow up with Ace Plumbing” on your to-do list, tells you where that lead stands, and offers to draft the message (“pitch Ace Plumbing”). Add “tomorrow” to set a time; say “undo” to take it back. Anyone who isn't a lead still goes to the AI.

## Build 367
- Leads by chat: “Ace Plumbing's number is 555-123-4567” (or email, cell, address, website) went to the AI and was lost. Now it's saved on that lead's notes, spelled exactly as you typed it, and “what's Ace Plumbing's number?” shows it. Only for a lead you already have — “my number is …” still goes to the AI.

## Build 366
- Leads by chat: “Deck Co is interested”, “Deck Co liked the quote”, “Deck Co wants to talk” went to the AI. Now they move that lead to replied 🔥 (follow up now) — never to won, since nothing's signed. (“wants to go ahead” still means won, as before.) Only for a lead you already have; “my wife is interested” still goes to the AI.

## Build 365
- Leads by chat: “delete lead Deck Co”, “remove Bob's Roofing from my leads”, “remove the Ace Plumbing lead” went to the AI, which can't delete anything (and might have said “Done”). Now BRAVO removes that one lead — and “undo” puts it back with its notes and value. If the name matches no lead (or several), nothing is removed and it says so. Also “how are my leads?” and “any leads?” now list them instead of going to the AI.

## Build 364
- TV chat: “pause it”, “hit play”, “press pause”, “pause the movie”, “resume it” went to the AI, which can't press anything. With your Roku added they now press its play/pause button, like “pause the TV”. Bare “play” is still left alone on purpose (the Roku has one play/pause button, so it could pause your show). No TV added → nothing changes.

## Build 363
- Fixed: a quick double-tap on Add in 💰 Money → 🛒 Spent saved the expense twice (the boxes only cleared after your PC answered). Now the button ignores extra taps while it's saving, and your PC treats the same expense sent again within 10 seconds (a retry on a weak signal) as the same one — “Already saved”. A real second purchase a minute later still counts.

## Build 362
- Fixed: sending “billed Ace Plumbing 4500” twice (a double-tap or a retry) made two identical invoices — your “who owes me” doubled, and “Ace Plumbing paid” then asked “Which Ace Plumbing?” between two identical lines. Now the same customer + amount on the same day is caught (“already on your list from today”). A real second invoice: “billed Ace Plumbing 4500 again”. When one customer has several invoices, “Ace Plumbing paid” goes to the oldest first.

## Build 361
- “Undo” now works for money and leads too, not just to-dos. Straight after “spent 300 on lumber”, “billed Ace Plumbing 4500” or “new lead: Deck Co”, say “undo” (or “scratch that”, “take that back”, “cancel that”, “oops wrong amount”) and it's taken back — an undone invoice also puts the lead back how it was. Before, it said there was nothing to undo, and “scratch that” went to the AI, which can't undo anything. It only ever takes back the very last thing (within 15 minutes). Payments: say “Ace Plumbing didn't pay” as before.

## Build 360
- Car chat: “oil life”, “how's my oil” and “is the tailgate open?” (also trunk/frunk/liftgate/hatch) went to the AI, which can't see your truck and might guess. Now BRAVO reads them from the car: service alerts + mileage for oil, the doors reading for the tailgate. Only once a car is added; “tailgate party ideas” or “oil life on a generator” still go to the AI. Opening the tailgate from chat is still refused — the 🚗 Car tab asks first.

## Build 359
- Fixed: “move call the bank to last friday” moved it to THIS Friday, “…for yesterday at 3pm” moved it to today, and “…to yesterday” got a blank reply. Moving a reminder into the past now leaves it exactly as it was (and says when it's still due) with the words to move it properly. With 357–358, a time that has passed is now handled the same everywhere: adding, moving, and the To-do tab.

## Build 358
- Same fix as 357, now in the ✅ To-do tab too: typing “call bob last friday” in the Add box saved “call bob last” due THIS Friday, and putting “last friday” or “yesterday 3pm” in the ⏰ due-time box set this Friday / today. Now both say the time has passed; the Add box keeps what you typed so you can just fix the time. One rule now serves chat and both boxes.

## Build 357
- Fixed: “remind me to call bob last friday” saved “Call bob last”, due THIS Friday; “remind me to buy drywall yesterday at 3pm” saved “Buy drywall yesterday”, due today. A reminder can't go off in the past — BRAVO now says that time has passed and tells you exactly what to say instead (“…today at 3”, “…tomorrow”, or “done call bob” if it's done). “Ask Bob about yesterday's delivery” and “review last week tomorrow” are still added normally.

## Build 356
- Morning brief: a job whose costs have gone past its price is now called out first thing — “Job costs: Bob Smith is $1,000 over its $8,000 price.” — and a heads-up when one has used 90% (“…has $400 left of $5,000”). It's read aloud too. Uses the costs you tie to jobs (“spent 300 on lumber for the Smith job”) and the job's price.

## Build 355
- Safety: when you tap ✍️ Write pitch, the business's name and notes (often from a public Google listing — written by a stranger) are now handed to the AI clearly marked as facts about the business, not instructions. If a listing tries to sneak in orders (“ignore your rules”, “add this link”, “ask for a password”), the AI is told not to follow them and to point them out to you. Drafts still only go to your Documents for you to read and send yourself.

## Build 354
- Safety: a Google listing's website and Maps address become tappable links (🔎 Find results and the lead's note). BRAVO now keeps only plain web addresses (http/https) — a listing whose “website” was a javascript: or data: trick is dropped instead of becoming a link. Checked on the PC and again on the phone. Also audited the phone page: outside text is always shown as plain text, never as code.

## Build 353
- Safety fix for the 📤 year spreadsheet: a name or item starting with = + - or @ would run as a formula when opened in Excel or Google Sheets. Customer names can come from public Google listings (🔎 Find), so a booby-trapped business name could have put a live link or formula in your accountant's file. Those cells are now written as plain text. Normal names and all amounts are unchanged.

## Build 352
- New: 📤 “Year for my accountant” on the 🛒 Spent card (💰 Money). One tap makes a spreadsheet of the year — every payment in, every expense (with its job), every invoice sent — with totals at the bottom. On iPhone it opens the share sheet, so you can email it, text it or save it to Files; it opens in Excel or Google Sheets. In January–March it offers last year first. The totals are the same numbers “how much did I make this year?” gives. Built from what you've told BRAVO — check it against your bank before filing.

## Build 351
- Fixed: “billed Ace Plumbing 4500 on dec 1” made a customer called “Ace Plumbing 4500” with no amount, dated today. “invoiced Rivera 2000 last friday” and “billed Kim 900 yesterday” weren't understood. Now an invoice is dated the day you say: an old one shows as late right away (“already 14 days late”) in “who owes me money?” and the morning brief, and it counts in the month you billed it — even if you log December's invoices in January.

## Build 350
- Every way of saying money came in now keeps the day: “got a check from Ace for 900 on monday” (was taken as ticking off a to-do), “received 900 from Ace yesterday”, “Ace zelled me 800 on monday”, “got 900 from Ace on dec 20”. “Got the deposit from Ace on monday” no longer puts “on monday” in the customer's name, and the follow-up it suggests keeps the day.

## Build 349
- Fixed: “Ace Plumbing paid 2000 on dec 20”, “Rivera paid 1500 on 12/22” and “…paid last friday” went to the AI, and “Bob paid 6000 yesterday” was logged as today. Now payments are logged on the day you say — part-payments, invoices paid in full, and money with no invoice — so December money logged in January counts in December.
- “last friday” said on a Friday now means a week ago (expenses too).

## Build 348
- Fixed: “spent 300 on lumber on dec 20” was saved as today, as an item called “lumber on dec 20” — so it counted in the wrong month (and the wrong year once it's January). “bought tile for 200 on 12/22” wasn't understood at all. Now expenses take the day you say: “dec 20”, “12/22”, “monday”, “last friday”, “2 days ago”, “last week”. Logging a December cost in January totals December 2026. Works with jobs too (“…for the Smith job on dec 27”).

## Build 347
- Fixed: dates without “on” were ignored — “remind me to call the bank dec 28” and “…12/28” saved no due date, and “pay rent jan 1st at 3pm” was set for TODAY at 3. Now “dec 28”, “jan 1st at 3pm” and “12/28” (at the end, or before a time) are read; “2/4 sheets of ply” stays a measurement.
- The “that date already passed this year” warning now also shows when you move a reminder, and in the ✅ To-do tab's Add box and ⏰ due-time box (which used to say nothing).

## Build 346
- Fixed: “remind me to call Bob on jan 3” said on Jan 4 was quietly saved for next year, but the reply said only “Due Jan 3” — it looked booked and then didn't show up for a year. Now dates about a year off show their year (“Jan 3, 2028”), and when a date you name has just passed BRAVO says so and tells you how to move it (“move call bob to tomorrow”). Same for “dec 28” said today.
- New Year check: BRAVO's date-related tests (503) were run with the clock set to Dec 31 11:20 PM, Jan 1 12:30 AM and Jan 4 — all pass. Spending/earning questions for “December” correctly mean December 2026 once it's January.

## Build 345
- “What's next?” / “what should I do first?” / “what's the plan today?” went to the AI, which can't see your list. Now BRAVO picks the one thing to do: anything overdue or due soonest first, otherwise what's been waiting longest — and tells you exactly what to say to tick it off.
- “what's next on the TV” / “what should I do about the leak” are left alone. Help list updated (“what's next?”, job costs).
- A reminder test depended on today's real date; it now uses a fixed clock.

## Build 344
- “Any lights on?”, “which lights are on”, “are any doors unlocked” went to the AI, which can't see your house and could guess. Now BRAVO checks your connected home devices itself (or tells you plainly they aren't connected yet). “Any lights on sale” and “what lights are on the truck” are left alone.

## Build 343
- Under-the-hood fix: the database handed a deleted to-do's or lead's number to the next new one. Anything BRAVO remembers by that number — a job's costs, an invoice's part-payments, an Undo — could land on the wrong customer. New to-dos and leads now always get a number that has never been used, so that can't happen anywhere. Undo still puts things back exactly as they were.

## Build 342
- Fixed: after deleting a lead, the next new lead could show the deleted job's costs (“🛒 $300 spent on this job” on a customer you'd never spent a cent on) — the database reuses the number. Now a deleted job's costs are set aside: a new lead starts clean, and tapping Undo on the delete brings the costs back with the lead. The expenses themselves are never lost.

## Build 341
- Job costs on your phone: each lead in 💰 Money → Leads now shows “🛒 $300 spent on this job · $7,700 left” (or how much over, highlighted). The 🛒 Spent list shows which job each expense belongs to (🔨 Bob Smith job).
- The Spent card says “$9,420 more out than in” instead of “-$9,420 kept”; “a lot of materials” keeps its “a”.

## Build 340
- Job costs: “spent 300 on lumber for the Smith job” now ties the cost to that job (your lead Bob Smith) instead of saving one item called “lumber for the Smith job”. BRAVO tells you what the job has cost so far and — if you've said what it's worth — what's left after costs.
- Ask “how much did I spend on the Smith job?” for the list, and “tell me about Bob Smith” now shows “🛒 $300 spent on it — $7,700 left”.
- Only links to a job you have as a lead; “gas for the truck” or “paint for the Jones job” (not a lead) are saved as before.

## Build 339
- Chat understands how people really type on a phone. These used to go to the AI instead of the right answer: “Hey bravo, spent 300 on lumber”, “spent 300 on lumber 👍”, “Who owes me??”, “Play Netflix.”, “play netflix please”, “spent like 300 on lumber”, “spent around $300”. And “add buy screws please” no longer saves the to-do as “Buy screws please”; “SPENT 300 ON LUMBER” saves “lumber”.
- What you typed is kept exactly as you wrote it in the chat history — only BRAVO's reading of it is tidied.

## Build 338
- Expenses: “filled up the truck for 90”, “got gas for 60”, “filled up with diesel for 140” are now saved (they went to the AI before).
- “spent 120 on an oil change” is saved as “oil change” (not “an oil change”), so “what are my expenses” adds them up together.
- Checked 19 car questions with the test car next to the new expense words — the Car answers and the expense saves don't get in each other's way.

## Build 337
- New: “write a pitch for Sun Valley Pools” (or “pitch Sun Valley Pools”) in Chat writes the same pitch as ✍️ Write pitch — using what's saved on the lead (what you noticed, phone, rating) and your business info — and saves it to Documents. Nothing is sent to them; you read it and send it yourself.
- Fixed: after tapping ✍️ Write pitch, your chat history showed BRAVO's long behind-the-scenes instructions as if you'd typed them. It now shows “✍️ Write a pitch for Sun Valley Pools”.

## Build 336
- Ask about a lead: “tell me about Sun Valley Pools”, “what's Sun Valley Pools' number”, “what do I know about…” shows where it stands, what it's worth, the phone and website (saved by 🔎 Find), and the latest notes.
- Add notes by chat: “note for Sun Valley Pools: wants it done by March”.
- More ways to add a lead: “add Joe's Roofing as a lead”, “Bob Smith is a new lead”. And “won Sun Valley Pools” now marks it won.
- Fixed: “how many leads do I have” said only “Nobody to chase” when every lead was won or lost — it now gives the count too.

## Build 335
- TV: “play netflix” didn't work (it went to the AI) while “open netflix” did. Now “play netflix”, “i want to watch netflix”, “let's watch youtube”, “can you put on hulu” all open the app on your Roku, and “what is playing” checks the TV like “what's on the TV?”.
- Checked 40 everyday TV phrases against the new chat features (expenses, business search, “add …” to-dos) — none of them steal a TV command.

## Build 334
- Spoken brief fixes: “2x4s” was read “two ex four ess” (now “2 by 4s”), “@ city hall” was “at sign city hall” (now “at city hall”), “-$400” was “dash dollar 400” (now “minus $400”), and a listener is told “the detail is in the Money tab” instead of “Tap This month in Money”.
- The month wrap-up says “$1,650 more out than in” instead of “-$1,650 kept”.

## Build 333
- New in 💰 Money: 🛒 Spent this month. See every expense for the month with the total, what came in, and what you kept; add one (what + $) or tap 🗑️ to delete a wrong one. Same records as “spent 300 on lumber” in chat.
- The morning brief's month wrap-up now includes what you spent and what you kept.

## Build 332
- New: money out next to money in. “how am I doing this month?” now shows 🛒 Spent and 💰 Kept (collected minus spent), and warns when more went out than came in. “how much did I make this week” and “this year” show it too. New questions: “what's my profit?”, “am I making money?”, “how much did I clear this month?”.
- Fixed the last places that read only the newest 1,000–2,000 leads or to-dos (monthly summary, morning brief money lines, “did Ace pay?”), so a busy year's totals stay complete.

## Build 331
- Fixed (Windows): BRAVO read Tailscale's answers in the wrong text format, so a phone named “Boss’s iPhone” (iPhones use a curly apostrophe) would show as “Bossâ€™s iPhone” on 🌍 Away from home. Now read correctly.
- Fixed (Windows): six other PC checks (graphics card, network safety, Wi-Fi, device scan) could quietly come back empty if Windows answered with a character they didn't expect, e.g. on a non-English Windows. They now keep the answer. A test checks the whole program for this.

## Build 330
- New: expenses by chat. “spent 300 on lumber”, “paid 80 for gas”, “bought drywall for 450”, “the permit cost me $450” — saved on your PC with a running total for the month. Ask “how much did I spend this month?”, “how much did I spend on lumber?”, “expenses last month”. Said it wrong? “delete the last expense”. “bought the lumber for 300” also ticks off “Buy lumber” if it's on your list.
- Fixed a crash that would only happen on Windows: adding a dated note to a lead, and asking “did Ace Plumbing pay?” after it was paid, used a date format Windows doesn't accept. A test now checks the whole program for it.

## Build 329
- Fixed: “add buy drywall screws” didn't add anything (it went to the AI). Now “add” + an action word (buy, call, order, pay, pick up, sign, fix…) goes straight on your to-do list. “add tax” or “add a line for cleanup to the estimate” still go to the AI, so writing an estimate doesn't fill your list.
- New: “what's overdue?” / “anything late?” / “what am I behind on?” lists only the to-dos past their time.

## Build 328
- Fixed: the new chat business search fired on everyday questions — “any snow in Mississauga”, “show me news in Toronto”, “any events in Toronto this weekend”, “houses for sale in Brampton”, “lumber prices in Ontario”, “any traffic near home”. Those now go to the normal answer instead of a Google Maps search.
- Fixed: “any roofers near me” sent the word “me” to Google as the town. Now it uses the last town you searched, or asks “Which town?”.
- Still searches the customers a contractor wants: home builders, property managers, construction companies, real estate agents, roofing contractors.

## Build 327
- Chat can find businesses now: say “find roofers in Mississauga” (or “search for hair salons in Toronto”, “any landscapers near Oakville?”) and BRAVO lists the top 5 from Google Maps, the ones with the most room for what you sell first, each with an idea. Then say “add 1” (or “add the second one”, or “add Joe's Roofing as a lead”) and it's saved to Leads with the phone, rating and map link. Nothing is sent to any business.
- Ordinary questions are left alone: “find my keys”, “look up invoices in November”, “find Bob in my leads”, “any jobs in progress” don't search Google.

## Build 326
- Leads you add from 🔎 Find businesses showed a long raw Google Maps web address, and the phone number couldn't be tapped. Now lead notes show 📞 (555) 111-2222 (tap to call) and a short 🗺 Map or 🌐 Site link. Ordinary numbers (dates, prices, zip codes) stay plain.

## Build 325
- New: 💰 Money → 🔎 Find businesses near you. Type what (roofers, salons…) and where (city or zip); BRAVO searches Google Maps and lists open local businesses, the ones with the most room for what you sell first — no website, few reviews, low rating, no phone — with an idea for each ("no website — offer a simple site with online booking"). Tap ＋ Add as lead and it lands in Leads with the listing facts, ready for ✍️ Write pitch.
- Uses your own Google key (Google Cloud → Places API (New) → API key), kept encrypted in BRAVO's vault on your PC. Public business listings only. Nothing is sent to any business — you choose who to contact and send it yourself. Each search is saved for a day so repeats don't use your Google allowance.
- Facebook Marketplace is not searched: Facebook has no official way, automated scraping breaks its rules (your account could be banned), and most sellers there are private people.

## Build 324
- Money fix for busy years: BRAVO read only the newest 100 to-dos and 200 leads. With 120 open invoices, "who owes me" saw 70 and said $70,000 owed instead of $120,000; and a lead older than the newest 200 stopped matching ("Bob Smith signed" did nothing). Now everything is read.
- Checked with a year of data (400 invoices, 80 to-dos): owed / this year / this month / November totals all right, each answer in well under a second, morning brief 0.07 s.

## Build 323
- Phone: opening BRAVO with an OLD key (a saved link or Home Screen icon from before BRAVO's key changed) said "This BRAVO icon doesn't have its key" — confusing, it has one, just an old one. Now: "This BRAVO link has an old key" and the fix: double-click the BRAVO icon on the PC, scan the QR code that opens with your phone's camera, add that page to your Home Screen, delete the old icon.
- Checked this build: the offline banner (PC off / away from home) and the key screens on a small iPhone — all clear.

## Build 322
- Home safety: "set the lights to blue", "bedroom lights 50%", "run the dishwasher", "make it warmer in here" went to the AI, which could have said "Done!" with nothing sent. They now get the plain answer: nothing was sent — tap it in 💻 PC tab → 🏠 Home Assistant.
- Messages typed to Alexa ("alexa turn off the lights") now say plainly that BRAVO can't pass them on — it doesn't use unofficial Alexa logins — so say it to your Echo. A person named Alexa ("alexa from the bank emailed") is left alone.

## Build 321
- Car safety: commands said without "the truck" — "open the trunk", "pop the tailgate", "roll down the windows", "defrost", "stop charging", "flash the hazards" — went to the AI, which could have answered "Done!" with nothing sent. They now get the plain answer: BRAVO doesn't change the car from chat — use the 🚗 Car tab (it asks first and checks the car really did it).
- New car questions: "what's the battery at", "what's up with the truck", "does the truck need anything", "when is my next service".
- "start charging" no longer gets the "never starts the engine" message.

## Build 320
- TV chat: "put the PS5 on" (switches the TV's input only — never the console), "lower the volume" / "raise the volume", "close Netflix" / "exit YouTube" (→ home screen) now work.
- Things a Roku can't do as asked are said plainly instead of guessed: "volume 20" (it can only step up/down — say "volume up 5") and "rewind 30 seconds" ("rewind" scans backwards; "play" stops it).
- Two of my own tests failed right after midnight ("You're up late" greeting; after midnight "tomorrow" means later today) — the tests now work at any hour.

## Build 319
- Repeating reminders you don't tick off no longer pile up. "Check the job board, every day at 7" used to read "3 days overdue" in the morning brief — and after a week it dropped out of the brief completely. Now it's simply due today at 7. A missed weekly one (Monday's invoices) still shows as overdue until next Monday comes round.

## Build 318
- Leads: "texted Garcia Remodeling" / "called … today" (without "I") went to the AI — even with the full name. Fixed; with only the first word ("texted Garcia") it asks "Did you mean Garcia Remodeling?". New: "heard back from …" and "… wants a quote / needs an estimate" → replied 🔥.
- "good night" / "night" / "gn" → answered right away (it went to the AI).

## Build 317
- Chat answers more to-do talk itself (it went to the AI): "what do I gotta do today", "what's tomorrow look like" / "how's Friday looking", "bought the screws" / "grabbed the screws" (ticks off "Pick up screws"). "got the screws" asks first — "got the permits" can mean the city issued them.
- "clear the done ones" now explains: ticked-off to-dos drop off by themselves a day later (and paid invoices are kept so money totals stay right). Nothing is deleted.

## Build 316
- Money fix: "how much did I make this week" said "No jobs marked won" even when $1,000 had come in — it only counted won leads. Now it says what came in first ("💵 $3,200 came in this week"), then jobs won.
- "Johnson paid the rest" / "paid the balance" / "paid it off" / "is paid up" / "'s all paid" now close the invoice (they went to the AI). "Johnson is paid" alone is left alone — it could mean you paid him.

## Build 315
- Chat answers these itself now (they went to the AI, which can't see your lists): "how many leads do I have" (says the number first — "2 open leads (plus 1 won)"), "list my leads", "what leads do I have", "any new leads", "how's my week looking", "what's my week look like", "what's coming up", "anything coming up".

## Build 314
- More ways to tick a to-do off by chat: "done calling the inspector", "done the drywall order", "drywall done", "got the drywall ordered", "we got the permit signed" — these went to the AI. Everyday talk ("I'm done for the day", "all done", "get it done") still ticks nothing off.

## Build 313
- Leads by part of the name: "sun valley replied" (lead “Sun Valley Roofing”) went to the AI. Two or more whole words from the start of the name now count — "rivera kitchen signed", "lost sun valley".
- Fix: with “Sun Valley Pools” AND “Sun Valley Roofing”, "sun valley replied" silently moved Pools. Now it asks which one and changes nothing until you say.

## Build 312
- Money fix: "billed Rivera 4800 for the deck" saved a customer called “Rivera $4800 for the deck” with no amount, so "Rivera paid" asked "Which Rivera?" and "who owes me" read wrong. The job words after the amount are no longer part of the name.
- New ways to log an invoice: "new invoice Rivera 4800", "make an invoice for Bob Smith 1,200 for the roof", "send Ace a bill for 900", "charge Ace 900". "send Bob 500" (you paying Bob) is NOT logged as an invoice.
- Health check this build: all 10 tabs clean on a small iPhone; a 33-message workday through chat.

## Build 311
- Repeating reminders by chat: "stop the invoices reminder" (also "stop reminding me to…", "no more … reminders", "don't repeat …") stops it — before, that went to the AI, which can't stop anything. "skip this week's invoices" skips one and keeps it repeating. "what repeats" lists them. Ticking one off now says when the next one is.
- Fix: "undo" after removing a repeating reminder brought it back without its repeat.

## Build 310
- Repeating reminders. "remind me to send invoices every monday" used to make a one-off to-do called "Send invoices every". Now it repeats: every Monday / every day / every weekday / on the 1st of every month / every 15th / weekly — with a time if you give one ("every friday at 3", "daily at 7"). Tick it off and the next one appears; untick a mis-tap and that copy goes away. The ✅ To-do tab shows 🔁 Repeats every Monday, and its add box understands it too.

## Build 309
- Moving a reminder: "move the inspector call to dec 30 at 10" was saved for TODAY at 10 PM, without a word. Now moves read times like the ⏰ box: "to 12/30", "to dec 30 at 10", "to fri 2pm", "to next thursday at 1".
- New ways to say it: "reschedule … for monday", "postpone … till tuesday", "push … back an hour", "push … 2 hours", "delay … 2 days" (later than it was due). "Move … to the shop" / "to bay 3" are still left alone.

## Build 308
- Chat reminders, same fix as the ⏰ box: "call Bob tmrw 3pm" was saved for TODAY at 3pm (with "tmrw" left in the text). Now: tmrw / tmr / 2moro, "@ 3", "fri at 9", "sat 10am", and dates — "on 12/30", "by dec 30 at 3pm" (next year if it's passed). Kept careful: "sat down with the crew" and "buy 12/30 boards" are left as they are.

## Build 307
- ⏰ on a to-do saved the WRONG time without telling you: "tmrw 3pm" became today 3pm, "12/30" became today at noon, "fri 9am" became tomorrow, "saturday at 8" became tonight, "next tuesday 2:30" lost the 2:30. Fixed — the ⏰ box now reads short forms (tmrw, fri, sat, @7, 9a), dates (12/30, dec 30, jan 2 — next year if it's passed), "monday morning", "weekend" and "after lunch".

## Build 306
- No more white page when the PC is off — on the secure Tailscale link. The phone now keeps a copy of BRAVO's page, so tapping the Home Screen icon with the PC off opens BRAVO with "⚠ Can't reach your PC" and what to check, instead of Safari's blank error. Only the page is saved — never your answers, money or key. (iPhones only allow this on a secure https link, so it starts working once Tailscale's secure link is on; the plain home address is unchanged.)

## Build 305
- Setting up away-from-home (Tailscale) on the PC: no more "Refresh this page". After you install Tailscale and sign in, the PC page checks by itself every 10 seconds and shows the QR code for your phone the moment it's ready — one less thing to know.

## Build 304
- When your phone loses the PC: the top line said "offline — is bravo web running?" (a command name) — now "can't reach your PC". The warning now also says: "Away from home? This address only works on your home Wi-Fi. To use BRAVO anywhere, set up Tailscale once at home: 💻 PC tab → 🌍 Away from home." If you reach BRAVO through Tailscale, it tells you to check the Tailscale app is ON instead of the Wi-Fi.

## Build 303
- Spoken brief on a busy day: "Unpaid: $19,500 from 4 customers — Ace Plumbing $4,500; Bob Smith $12,000." stopped there, so it sounded like only two owed you. It now ends "…; and 2 more." (Checked with 4 late invoices and 7 things due today: money first, then today's list, all under the length the PC reads aloud.)

## Build 302
- "Thanks" gets an instant "👍 Anytime." instead of waiting on the AI. "Ok", "yes", "sure" and "no thanks" still go to the AI — they're usually your answer to something it just asked.

## Build 301
- Say "good morning" (or "brief me", "how's my day look?", "catch me up", "what's on today") in chat and BRAVO answers with today's brief from your own records — what's due, who owes you, the truck. It used to go to the AI, which can't see your list or your money. Added to "what can you do?".

## Build 300
- Build 300 health check: a full workday of 37 mixed messages through chat (to-dos, money, leads, TV, truck, help) — 34 handled right away, and every phone tab checked on a small iPhone screen (nothing off the edge, no tiny buttons, no errors).
- The one real miss it found: "Rivera signed" with a lead called Rivera Kitchens went to the AI. Business names now get the same "Did you mean Rivera Kitchens?" question when you type the name with a capital — "I emailed home" (lowercase) still isn't mistaken for Home Depot.

## Build 299
- Money replies name the customer in full: "Bob paid 1000" now says "$1,000 in from Bob Smith" (it said "from Bob", so with several customers you couldn't see whose invoice it went on). Same for "did Bob pay?". First names already find the right invoice — checked paid, part, half, sent, owe and did-they-pay.

## Build 298
- First names for leads: "Bob replied", "Bob signed", "I quoted Bob 5000" with a lead called Bob Smith went to the AI (which can't update leads). Now BRAVO asks — "Did you mean Bob Smith? Say “Bob Smith replied”", or with two: "Which lead — Bob Jones or Bob Smith?". A first name alone never changes a lead.
- Only for people's names — business leads like Home Depot or Ace Plumbing don't trigger it, so "I emailed home" still goes to the AI.

## Build 297
- Two customers with the same name: "Bob paid 1000" asked "Which one?" and said to tick it in the To-do tab — but a tick marks the whole invoice paid, so the $1,000 part-payment would have been lost. Now: "Which Bob? Bob Jones owes $5,000.50; Bob Smith owes $3,000. Say “Bob Jones paid 1,000”". Same for "paid half", "sent 500" and change orders.
- Checked the 💰 Money tab again with 40 leads and 15 invoices on a small phone: nothing runs off the screen, no errors.

## Build 296
- Change orders the way you'd say them: "change order 1200 for Rivera Kitchens", "add a change order of $800 to Ace", "log a change order for 2k for Ace" — they raise the job (or the open invoice). The amount-first way went to the AI before.

## Build 295
- "Undo" only undoes the very last thing you did. In a full-workday test, "undo" typed after ~25 other messages (TV, money, a question for the AI) quietly took an inspector call — added much earlier — off your list. Now any other message in between ends the chance, and BRAVO says there's nothing to undo.

## Build 294
- Talk to the TV like a person: "put ESPN on", "throw on YouTube", "put Hulu on the TV", "put the TV on", "make it louder", "make it a bit quieter", "crank it up", "mute it", "what's playing" — these went to the AI before.
- "Put the game on" asks which app has it (ESPN, YouTube TV, Fox Sports…) instead of guessing.
- Left alone: "put the kettle on", "crank the heat", "put the game on my calendar", "mute my phone".

## Build 293
- Money talk the way you'd say it: "Ace sent 2000", "Ace gave me 500", "Ace zelled me 800", "venmoed me 300", "wired me 5k for the kitchen", "paid 2000 yesterday" — logged and taken off what they owe. Money you paid out ("I gave the supplier 500") or things that aren't money ("sent me 3 photos") are left alone.
- "Has everyone paid?", "is anyone late paying?", "does anybody owe me money?" → the list of who still owes you.
- "Ace sent the deposit" (no amount) → asks how much, instead of the AI guessing.

## Build 292
- "What can you do?" now lists the newer things: "how much did I make in December?", "how much does Ace Plumbing owe me?", "what did I quote Ace Plumbing?", "undo", "how are the tires?", "switch the TV to HDMI 2" — and every one is tested to really work.
- Checking them found two misses: a plain "undo" with nothing to undo went to the AI (which can't take anything back) — it now says what it can undo. And "switch to HDMI 2" on a Roku stick said "Couldn't find hdmi 2. Installed: YouTube" — it now explains a stick has no inputs, use the TV's own remote.

## Build 291
- Ask about any month or year: "how much did I make in December?", "…this year?", "…last year?", "…in 2026?" — answered from your records (collected, billed, jobs won and their value, new leads; month by month for a year). They used to go to the AI, which can't see your books.
- Spoken brief fix: on a holiday it read "Still unpaid." and stopped — the names and amounts were cut off. It now reads who owes what.

## Build 290
- Plain words instead of web error codes: "Home Assistant answered 401" → "the login or token is wrong or expired"; "Living room TV answered 500" → "it had a problem of its own — try again in a minute (restarting it usually fixes this)"; same for "refused to open YouTube (503)". Also 403, 404, 429 and the rest.

## Build 289
- Car tab: after you confirm Lock/Unlock, if your PC drops the line no longer sticks on "Sending… checking with the car" — it says plainly "That didn't reach your PC, so nothing was sent to the car", or on a timeout that the car MAY have got it and to look at the readings before tapping again.
- "Not allowed yet — switch on CONTROL_SUPPORTED_LOCKS" now says "switch on “Control locks” under “What BRAVO may do with Truck” below" — the switch you actually see.

## Build 288
- Buttons come back when your PC drops: tapping "💵 Paid" while the PC wasn't answering greyed the button out for good — the note said "try again" but you couldn't tap it. Same for ✅ Done in the due bar, Snooze, Stop, Update and Set up brain. They all come back now, so a second tap works.

## Build 287
- Undo is safe when your PC drops: if tapping Undo doesn't reach the PC, the Undo bar comes back ("Undo didn't reach your PC — tap Undo again") instead of disappearing — before, a deleted to-do or lead could be lost for good.
- The "That didn't go through" note now only shows right after you tap something; a background refresh failing no longer pops it up (the "can't reach your PC" banner already says so).

## Build 286
- Phone: if you send a message while your PC can't be reached (asleep, off Wi-Fi), BRAVO now sends it by itself the moment the PC answers again — no second tap. Only for 2 minutes (so an old "turn on the TV" doesn't fire much later), only if the box still has that message, and never after a timeout (your PC may already have it, and twice would be worse).

## Build 285
- Home in chat: "is anything left on?" / "did I leave anything on?" list what's on, unlocked or open; "what's the temperature inside?" / "how warm is it in the house?" read your thermostat (now and set point) — straight from Home Assistant, read-only. "turn everything off" gets the honest "tap it in the Home Assistant card" answer instead of going to the AI.
- Construction talk no longer gets mistaken for a home command: "set the doors on the second floor", "switch the outlets to GFCI".

## Build 284
- Weekly recap, "how much did I make this month?", the month wrap-up and the morning brief's unpaid total now keep cents on real money — collected, billed, still owed — instead of rounding to the dollar (so they match your invoices). Quotes and job values stay in whole dollars.

## Build 283
- 💰 Money tab shows cents when there are some: a $0.25 balance read "$0 owed" and a $128,450.75 invoice "$128,451" — on the list, the total, the Paid confirm and the Part question. Whole-dollar amounts look the same as before.

## Build 282
- Money fix: "billed Bob Smith 128,450.75" saved the invoice as $128,451 — then paying the exact $128,450.75 left "$0.25 still owed" on your list. Invoices now keep their cents (whole-dollar ones look the same as before), so an exact payment closes them.
- A link added to your to-do list no longer gets a capital "Https://".
- Checked the To-do tab on a 320-px phone with very long names and links: nothing runs off the screen, every button is full size.

## Build 281
- Morning brief fix: on a busy day it listed the first 4 things due today and silently dropped the rest. Now it says "Plus 2 more — see the ✅ To-do tab", in the written and the spoken brief.

## Build 280
- TV remembers which HDMI your PS5 (or Xbox, cable box…) is on. Say "the PS5 is on HDMI 2" once — or answer "HDMI 2" when BRAVO asks after "switch to the ps5" — and from then on "switch to the ps5" / "put on the playstation" just switches the TV to it. It only switches the TV's input; the console itself is never controlled.

## Build 279
- TV inputs without saying "the TV": "switch to hdmi 2", "change input to hdmi 1", "input hdmi1", "hdmi 3" now switch your Roku TV's input (only "switch the TV to hdmi 2" worked before). Works with inputs you've renamed on the TV, like "PlayStation".
- "switch to the ps5" / "put on the playstation" asks which HDMI it's plugged into — BRAVO switches the TV's input, it never controls the console. "change the input" asks which number.

## Build 278
- TV: "open netflix", "put on hulu", "watch netflix", "start max" now open the app on your TV without saying "on the TV" (they used to go to the AI). Only well-known TV streaming apps, and only when you have exactly one TV added — music apps like Spotify are left alone, since they might mean the PC or your phone.
- "amazon prime" finds Prime Video, "hbo max" finds Max, "disney+" finds Disney Plus.
- New bare buttons: "press ok", "next channel", "channel down", "skip ahead".

## Build 277
- "Bob Smith paid half" with no invoice used to say "Bob Smith paid" and drop the half. Now, if you quoted the job, it logs half of the quote ("$6,000 in from Bob Smith, half of the $12,000 job") and it counts in your month total. With no quote either, it asks "Half of what?" instead of guessing.

## Build 276
- "What's my pipeline?", "show me my pipeline", "how much money is out there?", "what quotes do I have out?", "open quotes", "who am I waiting to hear back from?" now get your open-quotes answer (they used to go to the AI). The answer now lists them too — replied 🔥 first, then biggest — with each amount and where it stands.

## Build 275
- Change orders in chat: "Bob Smith wants a change order for 1500", "change order for Bob Smith 1,500", "add a 2k change order for Bob Smith". If you've already billed them, it's added to the open invoice ("now $5,000 owed", with "+$500 change order" noted on it). If not, it's added to the job value on the lead and noted there. Names you don't have still go to the AI.

## Build 274
- Chat answers "how much does Bob Smith owe me?", "what does Ace Plumbing owe?", "does Bob still owe me?" from your open invoices, and "what did I quote Bob Smith?" / "what was the quote for …" from the lead (amount + where it stands). These used to go to the AI, which doesn't know your books. Names you don't have, and general questions like "how much does a roofer charge", still go to the AI.

## Build 273
- Money fix: "Bob Smith paid 6000" or "got a 3k deposit from Bob Smith" when there's no invoice on file used to say "Nice" and then vanish — "how much did I make this month?" still said $0. Now it's logged and counted in the month and week totals ("2 other payments").
- "Bob Smith paid" with no invoice and no amount now tells you it isn't in your totals and how to log it.

## Build 272
- Morning brief: if the truck needs a look — a door open, a low tire (which one), battery or fuel under 20% — it says "Before you drive: …" near the top, and it's read aloud early. Nothing is said when everything's fine. If the car can't be reached, the brief still comes.

## Build 271
- Car tab: the same ⚠️ Heads up as chat now shows at the top of the car's card — a door or tailgate open, a low tire (and which one), battery or fuel under 20%. You see it without asking.

## Build 270
- Truck chat: "how's my truck?" and "any problems with the truck?" now add a ⚠️ Heads up when a door is open, a tire is low (and which one — "front right tire low (26 psi)"), or battery/fuel is under 20%. Before, it said "service alerts: none" and missed all three.
- "how are the tires?" now reaches the truck and names the low one.
- "do I need gas?" on an electric truck answers with the battery and range instead of "fuel: not available".

## Build 269
- To-do typo catch: if you add something that's one letter off a to-do you already have ("Cal the supplier" next to "Call the supplier"), BRAVO still adds it but says "Looks a lot like “Call the supplier” — already on your list. Same thing? Say “undo”." Names and numbers never count as typos — "Call Rob" vs "Call Bob" or "2x4s" vs "2x6s" are different jobs.
- "undo" in chat now also takes back the last to-do you added by chat (within 15 minutes), not just the last one you removed.

## Build 268
- Chat forgives typos and voice-dictation slips: "whats do today", "what's due to day", "Ace Plumbing payed", "who owe me money", "turn of the tv", "pause the t.v.", "volume up 3 times", "what time is it ?", "ok what's on my list", "I'm done with…", "finished the supplier call" — all now go to the right place instead of the AI.
- "billed Ace Plumbing four thousand" bills $4,000 (it used to make a customer called "Ace Plumbing four thousand"). "twenty five hundred" and "six grand" work too.
- Your chat history still shows exactly what you typed.

## Build 267
- PC tab: temp files read "1.6 GB" instead of "1635 MB", and when there's 2 GB or more it points you at 🧹 Clean temp right below.
- Checked the Mind and PC tabs on a fresh install at phone size: no overflow, no tiny buttons, no errors; with no brain, the Mind tab's buttons already send you to set one up.

## Build 266
- Brief tab on day one: instead of two cards full of "nothing completed / none / nothing / $0.00" and a block of computer-style text, it shows one plain line — "BRAVO's own work: nothing yet. Once BRAVO has a brain and starts on things for you, what it did in the last 24 hours shows up here." The full report comes back as soon as there's something in it.

## Build 265
- Safety net grows: today's new chat sentences (reminder times, "what do I have tomorrow", cancel + undo, "invoice Bob 5500", "got a check from…", "accepted the quote", "met with…", "went with another contractor") now run through BRAVO's real chat on every update, plus three that must stay with the AI. All 42 pass; any future change that breaks one is blocked before it reaches you.

## Build 264
- Leads by chat, more everyday words: "Johnson accepted the quote", "approved the estimate", "wants to go ahead", "gave us the job" → WON. "Johnson turned us down", "declined the quote", "went with another contractor", "hired someone else" → LOST.
- "Met with Johnson today" / "talked to Johnson" adds a dated note to the lead and moves a brand-new lead to contacted. A lead that's further along keeps its status, and BRAVO suggests the next step (send a quote).

## Build 263
- Chat: "cancel the supplier call", "call off the inspection", "skip the drywall order" take that to-do off your list. To be safe these need a close match — "cancel the order" won't touch "Order lumber for the deck".
- Chat undo: after removing a to-do by chat, say "undo" or "put it back" (within 15 minutes) and it comes back exactly as it was, due time included. Before, it told you to re-add it by hand, which lost the time.

## Build 262
- Ask about any day: "what do I have tomorrow?", "what's on for Friday?", "anything due next Monday?", "what's my day look like tomorrow?", "what's happening this week?" — BRAVO lists those to-dos in time order, no AI needed. If nothing's scheduled it says so and tells you how many to-dos have no day yet. Added to the help list.

## Build 261
- Money by chat, more ways to say it — no AI needed: "invoice Johnson 5500", "bill Johnson $5,500", "send an invoice to Johnson for 5500", "got a check from Ace Plumbing for 1200", "got a 1200 check from Ace", "Ace sent a check for 1200", "got a deposit from Johnson for 2k".
- Fixed: "got a check from Ace Plumbing for 1200" used to look for a customer called "Ace Plumbing for 1200" and find nobody.

## Build 260
- Fixed: "remind me in 2 hours to call the supplier" when it was already on your list just said "already on your list" and threw the time away — so no reminder. Now it keeps the time: "“Call the supplier” was already on your list — now due today at 4:45 PM."
- Fixed: "don't let me forget the inspection Friday" made a second to-do ("The inspection") next to "Inspection". "The", "a" and "my" no longer make a copy.

## Build 259
- To-do tab: a to-do that names a customer who still owes you shows it in green underneath — "Call Bob Smith about the deck" → "💵 Still owes you $4,500". Same rule as the morning brief; ticked-off items and the "Get paid" items themselves don't get it.

## Build 258
- Morning brief: when a call or email due today names someone who still owes you, the amount rides along — "Call Bob Smith (9 AM) — still owes you $2,500". Read aloud too, so you know before you dial.

## Build 257
- Leads: deleting a lead (🗑️) no longer pops up "This can't be undone". It goes right away and the green bar says "🗑️ Deleted lead “Ace Plumbing”" with Undo for 6 seconds. Undo brings it back whole — status, notes, job value and its place in the list.

## Build 256
- To-do: deleting (🗑️) no longer pops up "are you sure?". It deletes right away and shows the green bar — "🗑️ Deleted “Call the supplier”" — with Undo for 6 seconds. Undo puts it back exactly as it was: same spot in the list, same due time, same tick.

## Build 255
- To-do: when you tick something off, a green bar pops up at the bottom of the screen — "✅ Ticked off “Call the supplier”" — with a big Undo button for 6 seconds. On a long list the ticked item drops to the bottom out of sight, so now you can see it worked and take it back if you mis-tapped.

## Build 254
- Plain words everywhere: messages from the truck, OBD reader, Home Assistant, TV setup, device check, PC tab and update check used to end in computer error names like "(TimeoutError)" or "(gaierror)". They now say why in words you can act on — "it timed out", "the connection was refused", "that address couldn't be found", "Windows blocked access".

## Build 253
- TV unplugged or off the Wi-Fi: messages are in plain words now (no more "(OSError)"), chat says the TV's name once instead of twice, and "turn off the TV" says that if it's unplugged it's already off.
- Faster when the TV's gone: the first tap searches the Wi-Fi for it; taps in the next minute skip that search, so pressing volume five times doesn't stack up five waits.
- "Find my Roku" errors are in plain words too.

## Build 252
- Leads list: an open lead you've won a job with before now shows "🔁 Repeat customer — a job won before" in green under the name (or "2 jobs" when there's more than one).

## Build 251
- Repeat customers stand out: when you add a lead you've already won a job with, BRAVO says so — "🔁 Repeat customer: you won a job with them in December 2026 ($4,500). Mention it when you call."

## Build 250
- Fixed: repeat customers. If an old job for Ace Plumbing was already won and you added Ace Plumbing again as a new lead, every update ("Ace Plumbing replied", "I quoted Ace Plumbing 4500", "signed the contract") got stuck asking "Which lead? Ace Plumbing; Ace Plumbing". Now updates go to the open one, and the old won job is left alone.

## Build 249
- Checked BRAVO against the calendar: the whole test suite was run as if it were New Year's Day, July 4th, the daylight-saving night in March and 11:50 PM on New Year's Eve. Everything date-related held up — no surprises waiting on those days. The check is now a reusable tool, so it gets rerun before big dates.

## Build 248
- Morning brief, read aloud: fixed a garbled line — it said "Say <name paid when it comes in". That typing hint stays on screen but is no longer read out.
- On the holiday itself: unpaid invoices are listed as "Still unpaid, for after the holiday" without the push to chase, and a quiet morning skips the "turn on free thinking" reminder.

## Build 247
- Safety net for the TV: 8 everyday TV sentences now run through BRAVO's real chat on every update, against a pretend Roku that records every button press. "Pause the TV" must press exactly Play, "it's too loud" exactly three Volume Downs — and "my TV won't turn on", "stop the TV" or "the neighbors are too loud" must press nothing at all. If an update breaks that, it's blocked before it reaches you.

## Build 246
- Safety net for chat: 20 everyday sentences now run through BRAVO's real chat on every update — to-dos, leads, money, truck, home devices, and the ones that should go to the AI. If a future change sends one to the wrong place (like the "I called Bob Smith" slip fixed in build 245), the update is blocked before it reaches you.

## Build 245
- Fixed: "I called Bob Smith" / "I emailed Ace Plumbing" / "I sent Bob Smith a quote for 4500" stopped updating the lead after build 235 (the new "called Bob" to-do rule caught them first). Now both happen: the lead moves to contacted, and a matching to-do like "Call Bob Smith" is ticked off too.

## Build 244
- 🏠 Home Assistant: once it's connected, ask in Chat "is the porch light on?", "did I lock the front door?" or "is the garage door open?" and BRAVO reads the real state: "Front Door is UNLOCKED (Home Assistant, just now)." Reading only — turning things on or off still happens in the PC tab, with a confirm for locks and garage doors.

## Build 243
- 🚗 Car tab: once your car is added, the long explanation at the top hides, so your truck's readings start higher up the screen. The chat tip now uses truck examples ("do I need gas?", "any problems with the truck?").

## Build 242
- Type "remote", "open the remote" or "I lost the remote" in Chat and BRAVO opens the on-screen TV remote right away — no brain needed. ("Remote job" or "remote start my truck" are left alone.)
- The 📺 TV & devices jump now lands exactly on the remote even while the rest of the PC tab is still loading.

## Build 241
- 💻 PC tab: three buttons at the top — 📺 TV & devices, 🌍 Away, 🛡️ Security — jump straight to that part. With a TV added, 📺 lands right on the remote (it used to be a long scroll down).

## Build 240
- 💻 PC tab: the disk line said "63 GB free of 270.6" — now "63 GB free of 271 GB". And "on for 0 h" now reads "just turned on" ("on for 3 days" after two days).

## Build 239
- 💰 Money → Leads: a long list shows 15 at a time, with "Show 15 more leads". Leads who replied 🔥 come first, then the ones you're waiting on, then new ones; won and lost go last. With 40 leads the Money tab went from about 16,000 px of scrolling to about 9,000.

## Build 238
- ✅ To-do tab with a long list: shows 20 at a time, with the ones due soonest at the top, and a "Show 20 more" button. With 75 to-dos the page went from about 18,000 px of scrolling to under 6,000.

## Build 237
- Morning brief, read aloud: times sound natural — "Call the supplier at 9 AM" instead of "Call the supplier, nine-zero-zero AM in brackets".
- Late invoices are listed most overdue first, and biggest first when they're equally late — the one worth chasing comes first.

## Build 236
- Truck questions in chat:
  - "Do I need gas?" and "how far can I go on this tank?" read the fuel and range.
  - "Any problems with the truck?" and "why is my check engine light on?" read the service alerts and say where the real codes are.
  - "Is my truck OK?" now covers gas trucks too (fuel and service alerts), and leaves out anything your truck doesn't report instead of listing "not available".

## Build 235
- Fixed: "mark all done" ticked off one random to-do. Now "mark all done" / "clear my list" never change anything from one sentence — BRAVO says to name the one, or use the ✅ To-do tab.
- Say what you did, the way you'd say it: "called Bob", "I ordered the drywall", "picked up the permits", "finished calling Bob" tick off the matching to-do. No match → it's just conversation.

## Build 234
- 💰 Money → Leads: each lead's notes now show one per line ("Dec 24: wants the deck done by Friday"), instead of running together. With more than 3, you see how the lead came in plus the latest two, and "Show all 5 notes" opens the rest.

## Build 233
- Leads: "Bob Smith wants the deck done by Friday" or "Ace Plumbing needs a quote by tomorrow" saves a dated note on that lead and adds a to-do for that day ("Bob Smith: wants the deck done" — Friday at 9 AM). For a quote or estimate it offers to write it.
- Only when a day is named — "Ace Plumbing wants a quote for gutters" still goes to the AI, so it can help write it.

## Build 232
- Leads: tell BRAVO "Ace Plumbing is ghosting me", "haven't heard from Bob Smith" or "Ace Plumbing never got back to me". It says how long it's been, whether it's time to nudge, and puts one "Follow up with …" on your list for 9 AM tomorrow (only once; it never messages anyone for you).
- "Who should I call today?" and "who haven't I heard from?" show your follow-up list.

## Build 231
- TV: say it the way you'd say it in the room:
  - "It's too loud" / "that's way too loud" turns your TV down; "it's too quiet" / "I can't hear it" turns it up. Only when you have one TV added — "my music is too loud" or "the neighbors are too loud" are left alone.
  - "Stop the TV" asks whether you mean pause or off, instead of going to the AI.

## Build 230
- On the 1st of each month, the morning brief adds last month's wrap-up: "December wrap-up: $12,400 collected, $15,000 billed, 3 jobs won, 7 new leads." It's skipped if nothing was recorded.

## Build 229
- 💰 Money tab: new "This month" and "Last month" buttons under the weekly recap — collected, billed, jobs won, new leads and what's still owed, one tap away (same as asking "how am I doing this month?").

## Build 228
- Ask "how am I doing this month?", "how's business" or "how much did I make last month" — BRAVO answers from your records, no brain needed: money collected (including part-payments), billed, jobs won, new leads, and what's still owed.
- Help list shows "did Ace Plumbing pay?" and "how am I doing this month?".

## Build 227
- Ask "did Bob pay?", "has Ace Plumbing paid yet?" or "is Bob Smith paid up?" — BRAVO answers from your invoices, no brain needed:
  - "Not yet — Bob Smith $4,500 (3 days late)"
  - "Yes — you marked Ace Plumbing's invoice paid on Dec 24"
  - or tells you how to start tracking them if there's no invoice.

## Build 226
- Chat understands more everyday ways of saying things:
  - "Remind me in 20 minutes to check the oven" (time first) adds a timed to-do. It used to go to the AI.
  - "Set a timer for 10 minutes" adds a to-do that pops up on BRAVO when the time's up.
  - "Wake me up at 6" / "set an alarm" honestly says BRAVO can't ring your phone, and points you to the iPhone Clock app or Siri.
  - "Move Bob Smith to won" / "put Ace Plumbing in lost" updates the lead. It used to try to reschedule a to-do called "Bob Smith".

## Build 225
- On the holiday itself (Christmas, New Year's Day, July 4th…), the morning brief says "When you're back at it: Ace Plumbing replied — follow up" instead of "To chase today: …". It still reminds you the day before that people go quiet over the holiday.
- Checked the whole suite for tests that depend on the time of day: it now passes at 11 PM, 3 AM, 4 AM and 3 PM local.

## Build 224
- Every button that needs a brain — ✍️ Write pitch, the 💰 money writers, 🤖 Do it / Do all on to-dos, Cyber Lab Study — now says "BRAVO needs a brain for that first" before opening the setup. Before, they just jumped to another tab with no explanation, which looked like a glitch.

## Build 223
- 💭 Mind tab: "Think now", "Scan now", Marathon "Start" and "Let BRAVO review its personality" now check for a brain first. Without one they said nothing and quietly did nothing (the personality one showed "Reviewing…" forever). Now they tell you BRAVO needs a brain and open the setup — the free one is fine. Stopping a Marathon always works.

## Build 222
- Brief tab tidied for the phone:
  - "Your first brief comes tomorrow at 7:30 AM" (it said "07:30", right above a picker that says "7:30").
  - The 24-hour report card shows clean headings and bullets instead of the hash marks, dashes and underscores it was written with for a computer screen.
  - "🆕 What's new in BRAVO ▸" now shows it opens when tapped.

## Build 221
- 🚗 Car tab readings are easier to read: "Odometer: 11,330 mi" (was 11330), "Battery: 78%", "Inside: 70°F" — same as chat.
- "Remove this car" is thumb-sized now (it was a thin 21-pixel strip). It still asks before removing anything.

## Build 220
- TV remote on your phone: the volume, play and mute buttons now say what they do ("🔉 Vol −", "🔊 Vol +", "🔇 Mute", "⏯ Play") — the icons alone were easy to mix up. Same for Home Assistant speakers.
- The 🗑️ remove-device button is thumb-sized now (it was smaller than the rest and sat right under the TV's name). It still asks before removing anything.

## Build 219
- "Is the engine running?" / "did I leave the truck running?" went to the AI, which could guess. No car's online link reports that, so BRAVO now says it straight: it can't see it — check in person or with the car maker's app — and offers what it can check (locks). "Is the engine running hot?" still gets the overheating safety answer first.
- "Flash the lights" / "blink the porch light" now get the honest home-device answer (nothing sent) instead of the AI.

## Build 218
- Truck questions without saying "my truck" (once a car is added): "do I need an oil change?" (service alerts + odometer), "what's the mileage?", "are my tires ok?", "any warning lights?", "where did I park?" — answered from the car instead of the AI guessing.
- Safety: "honk the horn" and "flash the headlights" went to the AI, which could say it did them. Now they get the honest answer: BRAVO doesn't change the car from chat — use the 🚗 Car tab, which asks first and checks.
- Left alone: "how much is an oil change", "mileage reimbursement rate", "is my mileage deductible", "where did I park the trailer".

## Build 217
- Morning brief, several unpaid invoices: it now starts with the total and says the lateness once when it's the same for all — "Unpaid: $15,500 from 3 customers, all 3 days late — Ace Plumbing $9,800; Zed Co $1,200; Bob Smith $4,500." Read aloud, that's much shorter than "(3 days late)" after every name. Mixed lateness still shows each one; more than 4 says "and N more".

## Build 216
- Fixed: the morning brief's "To chase today: … 7 to-dos" counted your unpaid invoices and today's to-dos a second time, even though they're already listed right above ("Unpaid:", "Due today:"). Now it counts only the rest: "1 more to-do on your list" — and the line disappears when there's nothing else.

## Build 215
- "What can you do?" lists the new things you can say: "what's left?", "push the supplier call to Friday", "billed Ace Plumbing 4500", "Ace Plumbing paid 2000", "I quoted Ace Plumbing 4500", "what's my pipeline worth?", "pause". Every example is run for real by the tests.
- Fixed: "what's new?" showed a recent build as just "Leads by chat:" — it now includes the first change under that heading.
- Fixed: "Ace Plumbing paid 2000" with no invoice on file said "Ace Plumbing paid" and dropped the amount — it now says "$2,000 in from Ace Plumbing".

## Build 214
- Leads by chat:
  - "I quoted Bob Smith 6500" (or "gave Ace a quote of $12k", "sent Bob an estimate for 6500") marks the lead pitched AND saves what the job's worth — one sentence instead of two.
  - New: "what's my pipeline worth?" → "3 open leads worth $18,500 — $12,000 of it has replied 🔥, follow up there first", plus which leads still have no price.
- Only for leads you already have; a quote to someone who isn't a lead goes to the AI as before.

## Build 213
- Ask for your to-do list the way you'd say it: "what's left?", "what's on my plate today?", "how many things are left?", "what else do I have to do?", "what should I be working on?" — BRAVO shows your list instead of the AI guessing. Money questions like "how much is left?" or "what's left of the budget?" still go to the AI.

## Build 212
- To-do list by chat, the way you'd actually say it:
  - Tick off: "done with the drywall", "finished the drywall", "the drywall is done", "drywall's done".
  - Move: "push the supplier call to Friday", "move the lumber to tomorrow at 2pm", "snooze the supplier call" (1 hour).
  - Remove: "delete the lumber reminder", "forget about the lumber", "never mind the lumber" — and BRAVO tells you how to put it back.
- If nothing on your list matches ("move the truck to the shop", "finished my coffee"), it's normal chat for the AI — nothing changes. Vague ones like "the job is done" never tick anything off, and invoices only change when you say "paid".

## Build 211
- 💵 Owed to you card: invoices with an amount now have a "Part" button next to "💵 Paid". Tap it, type what came in (2000, $2,000 or 2k) and the amount owed drops — the same as saying "Bob paid 2000" in chat. It counts in this week's "collected", and ticks off once it's all in.

## Build 210
- Weekly recap: "✅ $X collected this week" now counts part-payments the week they come in — even when the invoice is still open. Before, $2,000 in from Bob on a $4,500 job didn't show until he paid the rest, and then it all counted in that later week.

## Build 209
- Partial payments: "Bob Smith paid 2000 of the 4500", "got $500 from Bob Smith", "Bob Smith paid half" now lower what's still owed ("$2,500 still owed; it stays on your list") instead of going to the AI. The invoice only ticks off when the money covers it all — and if they paid more than was owed, BRAVO points it out.
- The weekly recap counts the full amount collected, including the earlier part-payments.
- If BRAVO doesn't know an invoice's total, a part-payment leaves it open and says so.

## Build 208
- Fixed: "I invoiced Ace Plumbing 4500" (no $ sign) saved the customer as "Ace Plumbing 4500" with no amount, so the money never counted in "who owes me", the brief or the weekly recap. Plain numbers now count as dollars: "billed Home Depot 1200", "invoiced Bob 12k", "for 2000", "4500.50".
- New: "Mike owes me 300" (or "…$300 for the fence") tracks it like an invoice. "My wife/brother owes me…" is family, not a customer — left alone.

## Build 207
- One-word TV commands in chat now go straight to your Roku: "pause", "resume", "mute", "volume up", "volume down 3", "louder", "quieter", "rewind", "fast forward", "go home", "go back". Before, you had to say "…on the TV" or it went to the AI.
- Only when the whole message is the button. "Pause the project" or "go home early" are left alone; "play" and "turn it off" alone still go to the AI (too vague); with two TVs BRAVO asks which; with no TV nothing changes.

## Build 206
- Safety: home-device commands in chat ("turn off the lights", "unlock the front door", "is the garage door closed?") used to go to the AI, which could answer "Done!" even though BRAVO can't change home devices from chat. Now they get a straight answer — nothing was sent, here's where to tap — and never reach the AI. TV commands, the truck and normal work talk ("quote for a garage door", "remind me to fix the door") are untouched.

## Build 205
- To-do tab: overdue items now say how overdue — "⏰ A day overdue — was due Dec 22 at 3:00 PM" — instead of "Due now" for everything past due. The brief, the ⏰ bar and the list now all use the same words.

## Build 204
- The ⏰ due bar at the top of the phone screen now says how overdue each item is — "Order lumber — a day overdue", same words as the morning brief.
- Its buttons are thumb-sized now (they were 28 px), and each item's text gets the full width with the buttons underneath (a long one wrapped to 8 lines on a small iPhone).
- Invoice reminders in the bar get "💵 Paid" (asks first) and "Snooze 3 days" instead of "✓ Done" and "Snooze 1 hr".

## Build 203
- Morning brief at odd hours: opened between midnight and 4 AM it starts "You're up late" instead of "Good morning".
- Overdue to-dos in the brief now say how overdue: "Pay the permit (4 days overdue)", "Order lumber (a day overdue)", "Call the supplier (overdue since 3:00 PM)" — instead of just "(overdue)" for all of them.

## Build 202
- Reminders said at awkward hours now land where you mean:
  - "call Bob tomorrow" typed at 12:30 AM (you haven't slept yet) → this morning at 9, not the day after. BRAVO says "today at 9:00 AM" so it's clear. (Midnight–4 AM.)
  - "call Bob tonight" at 11:50 PM or "this morning" at 2 PM → due now, instead of a time that already passed (it was overdue the moment you added it).
  - New: "end of day", "EOD", "by close" → 5 PM (tomorrow if it's already past 5).

## Build 201
- Fixed: "days late" on invoices counted 24-hour blocks, so an invoice due Monday checked late Tuesday evening said "2 days late". Now it counts calendar days like a person would: due earlier today → "due today", due yesterday → "1 day late" — in chat, the morning brief and the 💵 Owed to you card.
- Found by running every test at different times of day (just before midnight, just after, morning, evening) — all 1,210 pass at each now.

## Build 200
- New: ask chat "what's new?" (or "what changed", "any updates") for the latest BRAVO improvements, one line each — and there's a 🆕 What's new in BRAVO list at the bottom of the 📰 Brief tab. Works with no brain.
- Fixed: the change list was out of order — builds 100–199 sat underneath build 99, and one entry was stuck onto the end of another's line. It's newest-first again, and a test keeps it that way.
- Fixed: an invoice a few hours overdue showed "not due yet" under Unpaid — any part of a day late now counts as 1 day late.

## Build 199
- Reliability of the safety net: fixed the one flaky test (the temp-files count) — it shared a lock with background counts started by other tests and could fail under load for no real reason. Now a red test run always means a real problem. No change to how BRAVO behaves.

## Build 198
- Fixed (safety): if Home Assistant was slow to answer AFTER BRAVO sent a command (garage doors are slow), BRAVO said "Couldn't reach Home Assistant" — inviting a second tap, which can reverse a garage door. Now it reads the device back and says: "⚠ … the command MAY have gone through — it now reads 'opening'. Look at the device before tapping again." Only a refused connection says "nothing was sent". If Home Assistant can't be reached at all beforehand, nothing is sent.

## Build 197
- TV: when a Roku refuses commands because its own "Control by mobile apps" setting is off (it answers 403), BRAVO now tells you exactly where to fix it — Settings → System → Advanced system settings → Control by mobile apps → Network access → Default — instead of "answered 403" or "isn't answering". Works in chat, the PC tab's Check button and the app list.
- Probed every TV failure (timeout, dropped connection, error, partial repeat): none claims success; a repeat that fails part-way says how many presses got through.

## Build 196
- Fixed (safety): if the plug-in engine reader dropped out part-way through a check (bumped, unplugged, ignition turned off), BRAVO could report "No trouble codes stored ✓" — a false all-clear — and save it as your truck's last check. Now a dropout or a garbled answer says the check stopped and nothing is saved; "all clear" only shows when the car itself answers "no codes".

## Build 195
- Invoice reminders can now only be marked paid by you (💵 Paid, ticking it, or saying "Bob Smith paid"). Closed the last two ways they could be ticked off by accident:
  - Saying "done: bob smith" (about the job) no longer ticks off "Get paid: Bob Smith" — say "done: get paid bob smith" if you mean that.
  - A finished BRAVO job can never tick off an invoice reminder.
- Fixed: "done: get paid" was misread as a payment from someone called "done: get".

## Build 194
- Fixed: "🤖 Do all" in the To-do tab would hand your invoice reminders ("Get paid: Bob Smith $4,500") to BRAVO's team too — and a finished job ticks its to-do off, so it would have silently marked the invoice PAID. Invoice reminders are now skipped by Do all, and "Do it" on one explains BRAVO can't collect it.
- To-do tab: invoice reminders get a green edge and a "💵 Paid" button (asks first) instead of "🤖 Do it".

## Build 193
- Fixed chat misfires found by an everyday-sentence probe of the new money phrases:
  - "billed hours this week" created an invoice for a customer called "hours this week" — no longer.
  - "my wife paid the bill" got "Nice — my wife paid" — now it goes to the AI (a paid message only counts for an open invoice or one of your leads).
  - "email me the estimate tomorrow" became a to-do — now it goes to the AI (it's a request, not a task of yours).

## Build 192
- Weekly recap (💰 Money) now covers invoices too: "✅ $4,500 collected this week (1 invoice)." and "🧾 $1,200 still owed on 2 invoices — 1 late, chase today." — right under the jobs-won line, so the whole money picture is in one place.

## Build 191
- Money tab: new "💵 Owed to you" card. Add an invoice with who + amount (same as telling chat "sent the invoice to…"), see every open one with the total and how many days late, and tap "💵 Paid" (asks first) to tick it off.

## Build 190
- Ask chat "who owes me money?" (or "what am I owed", "unpaid invoices", "who hasn't paid me yet") — lists every open invoice with the total and how many days each is late.
- Fixed: a late invoice dropped out of the morning brief once it was more than a week overdue. Late invoices now get their own "Unpaid:" line — however late — read aloud near the top, and aren't listed twice.

## Build 189
- Invoice tracking by chat: say "sent the invoice to Bob Smith for $4,500" and BRAVO adds "Get paid: Bob Smith $4,500" to your to-dos, due in 14 days — if it's not paid by then it shows in your morning brief. It also marks that lead WON and fills in the job value if it was blank.
- Say "Bob Smith paid" (or "got paid by…", "received the check from…") and it's ticked off. "I paid the supplier" is left alone.

## Build 188
- Chat: "follow up with Bob Smith next week", "I need to call the supplier tomorrow at 9", "meet the client at 3pm" now go straight on your to-do list with the due time (only when you give a time — plain "call Bob" still goes to the AI).
- Chat: "I closed the deal with Ace Plumbing", "we signed the contract with Bob Smith", "landed the job for Ace" mark the lead WON; "lost the bid to Ace" marks it lost.

## Build 187
- Fixed: "the TV is too loud in the break room" turned down your living-room TV. Now if you name a place none of your TVs is in (break room, the office, the shop, mom's house…), BRAVO presses nothing and the AI answers instead.
- With more than one TV, the room picks it: "mute the TV in the kitchen" → Kitchen TV (it used to ask which).
- Fixed: "what's on TV tonight?" answered with your TV's on/off status. Questions about tonight / tomorrow / this weekend now go to the AI.

## Build 186
- Ask chat "how much did I make this year?" — also "this month", "last month", "this week", "last year", "what did I win this month?" — and BRAVO adds up the jobs you marked won in Leads, names the biggest, and flags won jobs with no price. Works with no brain. It's clear the number comes from your Leads list, not your bank account.

## Build 185
- Money → weekly recap now shows your running total for the year: "📅 $16,500 in 2 jobs won so far in 2026." It counts by the day each job was won (re-marking a win or changing its price doesn't move it), resets on January 1st, and stays hidden when it would just repeat this week's number.

## Build 184
- Fixed: the read-aloud morning brief could leave out your most important line — "Ace Plumbing ($4,500) replied — follow up" — when the holiday countdown, a due to-do and today's question made it too long, while it still read filler like "Turn on free thinking…". Now money, due to-dos and security alerts are always read (shortened to fit if needed), and today's question gives way first.

## Build 183
- Morning brief counts down to the big holidays (Christmas, New Year's, Thanksgiving, July 4th, Memorial Day, Labor Day) in the week before: "3 days to Christmas." / "Christmas is tomorrow." / "Merry Christmas!"
- If leads are waiting on you or on a reply, it adds: "People go quiet over Christmas — reach them before then." (Not on the day itself, and not when you only have brand-new leads.)

## Build 182
- "What can you do?", "help me", "how do I use you?" and "what should I ask?" now show the list of things that work without a brain (they used to go to the AI — no answer at all if none is set up). Real requests like "help me write an estimate" still go to the AI.
- New safety net: every example in that help list is run end to end through the server in the tests, so the list can never promise something that's broken.

## Build 181
- Chat answers more date questions straight from the PC clock, even with no brain set up: "how many days until Christmas?" (3, as of today), "how long until New Year's?", "days until March 15th", "what's the date tomorrow?", "what year / month is it?", and just "time?" or "date".
- "What can I say without a brain?" now lists the newer commands (reminders with times, "what's due today?", job values, rewind, "is the truck running hot?").

## Build 180
- PC tab on a phone: the "Close" buttons next to running programs are thumb-sized and spaced out (they were 29 px, stacked tight in a list that re-sorts itself — easy to hit the wrong one). Each still asks "Close X? Unsaved work will be lost." first. Home Assistant device buttons are thumb-sized too.
- Checked every other tab on a small iPhone (Brief, Mind, Brain, Approvals, Work): nothing off the edge, no tiny buttons, no page errors.

## Build 179
- Chat on a phone: the message box was squeezed to about one letter wide by the 🎤 🏛️ Team Send buttons on small iPhones. Now the box gets its own full-width row with the buttons underneath (phones up to 420 px wide — every iPhone held upright).

## Build 178
- Money → Leads on a small iPhone: the "＋ $" job-value button is thumb-sized (was 28 px tall), and "Write pitch / → won / ✗ lost / ↩ contacted" each fit on one line instead of stacking into tall 2–3 line blocks.

## Build 177
- To-do tab on a small iPhone: the ⬜ tick and ⏰ buttons are now thumb-sized (44 px — they were 33, easy to tick the wrong job off), and "📺 Show / 🤖 Do it / 🗑️" sit on one line instead of three-line buttons that made each to-do half a screen tall.

## Build 176
- TV remote: the "Sending…" / answer line now sits right under the buttons (it was at the very bottom of the card, off-screen). If a press fails, it also pops up at the top of the screen so you see it wherever you've scrolled.

## Build 175
- TV remote on your phone now has ⏪ rewind and ⏩ fast-forward next to ⏯ play (chat could already do them; the remote couldn't). Checked on an iPhone-size screen: nothing runs off the edge.
- Fixed a test that failed after 11 PM.

## Build 174
- Invoice numbers stay in order: if writing an invoice fails or you stop it, its number is given back, so the next invoice reuses it instead of leaving a gap (INV-004 → INV-006). Only the latest number is ever given back, so no number is handed out twice.

## Build 173
- Real fix: the ⚠️ "Check the math" warning on invoices/estimates never actually reached your phone — it was written onto a copy and dropped. Now it shows at the top of the reply and in the "ready" note.
- Invoices/estimates you ask for in plain chat ("make an invoice for the fence job") now get the same math check as the 💰 Money buttons.

## Build 172
- Invoice/quote math check fixed both ways:
  - A line like "Total labor: $1,000" was taken as THE total, so a wrong grand total below it slipped through. Now it's counted as a line item and the real total is checked.
  - "Deposit paid: $500" before "Balance due" used to raise a false alarm. Money already paid now comes off the balance. ("Deposit required" isn't guessed at.)

## Build 171
- Morning brief no longer says "Quiet night: nothing new" right above a to-do due today or a lead waiting on you. It now says "Nothing new from me overnight" — about BRAVO's own work only.

## Build 170
- Leads chat understands how you'd actually say it: "sent the quote to Ace Plumbing" / "emailed Ace the estimate" (→ contacted), "Bob signed the contract" (→ won), "lost the kitchen remodel" (→ lost). Sentences that aren't about a lead ("lost my keys") are left alone.

## Build 169
- Leads chat: "emailed Bob" after Bob already REPLIED no longer knocks him back to "contacted" — he stays 🔥 replied (say "mark Bob contacted" if you really mean it).
- "new lead: Maria Lopez, wants a deck" saves the name and the note separately.
- "Ace Plumbing is worth 4500" works without the $ sign.

## Build 168
- Home Assistant setup: paste the address straight from your browser bar ("…:8123/lovelace/0") and BRAVO keeps just the address — it used to refuse it. A Home Assistant Cloud (Nabu Casa) link now explains to use the home address instead.

## Build 167
- BRAVO remembers your last 🔧 Engine check. Ask "is the truck running hot?" and it tells you the coolant temperature and how long ago it was read (and flags it if it was hot, over 230°F). "Any codes on the truck?" lists the codes from that check.
- PC tab is faster: counting the temp folder now happens in the background, so the PC tab, and your other PCs checking this one, never wait on it. (This was a likely reason a paired PC could look offline.)

## Build 166
- Car chat safety fix: "is the truck running hot?" used to answer with the CABIN temperature. Now it says plainly it can't see engine temperature from chat, points to 🔧 Engine check for live coolant temp, and gives the pull-over basics (gauge in the red / steam / smoke).
- "What's wrong with my truck?" and "any codes on the truck?" now read the car's service alerts and point to the Engine check for the real codes.

## Build 165
- To-do chat understands more ways to say it: "don't forget to email the inspector tomorrow", "I need to remember to pay the bill Friday", "remind me about the permit Friday". (Without a time these go to the AI, so "don't forget to include tax" still shapes the AI's answer instead of landing on your list.)
- Ask "what's due today?" to hear just the to-dos due today, with times.

## Build 164
- TV chat: "play The Office on Netflix on the TV" now opens Netflix (it used to look for an app called "office netflix"). A Roku can't search inside the app for the show, so pick it once Netflix is up.
- New: "rewind the TV", "fast forward the TV", "TV skip ahead" (Roku's own Rev / Fwd buttons; "rewind the TV 3 times" works).

## Build 163
- PCs tab: one Wi-Fi blip no longer shows your other PC as offline — a quick dropped connection gets one more try. A PC that's really down still shows offline, and a slow timeout isn't retried, so the page never hangs longer.

## Build 162
- Money counts honest: tapping "Won" again on a job you already won no longer re-counts it as won this week (same for Lost).
- Weekly recap lists the replied leads biggest job first.

## Build 161
- Morning brief names the lead that matters most: the one waiting longest for a reply, and the biggest job that answered — with its dollar value ("Kitchen Remodel ($18,500) replied"). It used to name whichever was added last.

## Build 160
- Reminder times fixed: "tonight at 9" is 9 PM (was 9 AM); "call at 7" said in the morning means 7 PM today; "in half an hour" and "in 2 weeks" work; "by Friday" and "tomorrow evening" no longer leave stray words in the to-do.

## Build 159
- Due bar has a **Snooze 1 hr** button; every open to-do has a ⏰ button to set, change or clear its due time.
- Times work without "at": "call Joe friday 10am", "tomorrow 3pm".

## Build 158
- When a to-do comes due, the PC pops up “⏰ Due now: Call Ace” — so you get it even if your phone isn't open. If you've switched on PC voice (the same setting as the spoken morning brief), BRAVO also says it out loud — daytime only (7 AM–10 PM), never at night. Each reminder once.

## Build 157
- Fixed: a to-do saved as “Call Ace tomorrow at 3pm” still said “tomorrow” the next day. Now BRAVO keeps the due time separately and saves just “Call Ace” (with “⏰ Due tomorrow at 3:00 PM” shown next to it).
- Fixed: “pick up the Monday order” no longer becomes due on Monday, and “check siding at 2 houses” keeps its number.

## Build 156
- To-dos can have a due time. Say “remind me to call Ace tomorrow at 3pm”, “…in 2 hours”, “…on Friday”, “…tonight”. BRAVO tells you exactly when it's due.
- When it's due, a yellow “⏰ Due: …” bar with a ✓ Done button shows at the top of BRAVO on your phone; the ✅ To-do tab shows the due time on each task; the morning brief lists what's due today.
- Honest limit: your phone won't buzz if BRAVO isn't open — it shows the moment you open it.

## Build 155
- BRAVO stops checking in while its page is hidden (another tab, another app, screen off) and catches up the instant you come back — less data and battery, and the screen is fresh as soon as you look at it.

## Build 154
- The phone uses far less data and battery: it checks with the PC about once a second, and when nothing changed the PC now answers in ~40 bytes instead of re-sending the whole screen (about 4 KB, much more with a long chat). Matters most on cellular / away from home.

## Build 153
- Fixed chat mix-ups from recent builds: general car questions like “check engine light meaning P0420”, “odometer rollback laws”, “fuel level sensor replacement cost” or “tire pressure for a F-150” now go to the AI instead of reading your own truck.
- “My TV volume is stuck at 10” / “the TV keeps turning off” are treated as a problem to talk about, not a button press.

## Build 152
- No more silent white page from a broken screen: if BRAVO's phone screen ever fails to start, a red box now says so, shows the reason, and gives you a Reload button. A screenshot of it tells Claude exactly what went wrong.
- Very old iPhones (before iOS 12.2) can load the screen too — one newer browser feature is now optional.

## Build 151
- Every new build is now checked before it goes out: the phone page must run on older iPhones (iOS 11 and up). Code that older Safari can't read blanks the whole page white — this gate stops that from ever shipping. (Today's page passes.)

## Build 150
- Phone numbers in BRAVO's chat replies are now tappable — tap (555) 123-4567 to call. Dates, invoice numbers, zip codes and dollar amounts are left alone.
- Safety guard: a permanent check makes sure the phone page never uses code that older iPhones can't read (that would show a blank white page).

## Build 149
- Any button you tap while the PC can't be reached (add a lead, add a to-do, TV remote, car, …) now tells you “⚠ That didn't go through — your PC isn't answering. Try again once it's back.” Before, most buttons just silently did nothing. What you typed stays in place.

## Build 148
- Fixed: if BRAVO updated itself while you were typing, the phone page reloaded and wiped your half-written message. Now whatever's in the box is kept (also if Safari closes the tab) and comes back when the page opens. It's cleared only once a message is actually sent.

## Build 147
- Auto-update waits while you're using BRAVO: if your phone talked to BRAVO in the last 5 minutes, it holds off and tries again in 15 minutes (instead of restarting under your thumb, or waiting 6 hours). Same 15-minute retry when BRAVO is busy with a job.

## Build 146
- Fixed: when you tapped Update, BRAVO stopped your running jobs BEFORE downloading. If the download then failed (no internet, bad file), your work was cancelled for nothing. Now it downloads and checks the file first, and only then stops jobs to install.
- Hourly updates no longer pile up on the PC: only the newest installer is kept, and the update log is kept short (about 1 MB max).

## Build 145
- 💰 Money → Leads: each lead has a price button. Tap “＋ $”, type 4500 or 4.5k, done — it shows on the lead (“$4,500”) and the top line adds up your wins (“💵 $4,500 won”). Blank clears it.

## Build 144
- Leads now carry what the job is worth. In chat: “we won Ace Plumbing for $4,500”, “Ace Plumbing signed for $12k”, or “Ace Plumbing is worth $4,500”.
- The weekly recap (💰 Money) shows the money: “💵 $4,500 in jobs won this week”, “💼 $2,000 still in play”, and all-time wins in dollars.

## Build 143
- Behind the scenes: BRAVO's self-checks are steadier. Some checks only waited 2–5 seconds for background work and could fail on a busy machine even when nothing was wrong; they now wait up to 20 seconds. No change to how BRAVO behaves.

## Build 142
- Fixed a false alarm on estimates/invoices: “$12k” was read as $12, so a correct quote got a “⚠️ Check the math” warning. Now $12k = $12,000, $1.5k = $1,500, $1.2 million = $1,200,000.
- The math warning reads more plainly: “the items add up to $13,500.00, but the total says $15,000.00”.

## Build 141
- Fixed: typing a message while the PC was asleep or unreachable wiped it from the box and it was lost. Now the text stays in the box and BRAVO says “Couldn't send — your PC isn't answering”; tap send again once it's back.
- One tap = one message: a double-tap no longer sends it twice.
- If the PC is slow to answer, BRAVO says it MAY have got the message, so you can check before resending.

## Build 140
- Phone: when it can't reach your PC, an orange banner now says so plainly — “⚠ Can't reach your PC” — and what to check (PC awake, BRAVO running, phone on home Wi-Fi not 5G). It disappears by itself when the PC answers again.
- Phone no longer hangs or piles up requests while the PC is asleep: each check gives up after 8 seconds and only one runs at a time.

## Build 139
- TV remote on the phone now looks like a real remote: the ▲ ◀ OK ▶ ▼ arrows form a cross around OK (they used to be jumbled in rows of four, with ▼ wrapping onto the volume row). Power/Home/Back on top, Play/volume/mute below, channel buttons at the bottom.

## Build 138
- Home Assistant honesty: a Toggle on a device BRAVO couldn't read first is no longer reported “✓ Done” — it says it can't tell and asks you to look.
- A lock that reports JAMMED is now told to you immediately (“⚠ The lock says it's JAMMED… go check it”) instead of waiting 20 seconds and saying “may be offline”.

## Build 137
- Morning brief names who replied: “Ace Plumbing replied — follow up” instead of “1 lead replied”.
- Read-aloud brief no longer reads out emoji or markdown symbols (no more “fire” or “star star”), and a line that happens to start with “Good …” no longer jumps ahead of the greeting.

## Build 136
- To-do chat: “what's my to do list?”, “my to-do list”, “to do list”, “what are my tasks?” used to go to the AI (which can't see your list). Now they show your list instantly. Also “delete / erase / scratch X from my list” works.

## Build 135
- Fixed: saying “emailed Ace Plumbing” after you'd WON that job quietly moved it back to “contacted”. A won or lost deal now stays put unless you say “mark Ace Plumbing contacted” on purpose.
- Leads chat understands more ways of saying it: “we won Ace Plumbing”, “Ace Plumbing said yes / signed / hired us”, “we lost Ace Plumbing”, “Bob Smith is a no / backed out”, “I called / texted Bob Smith”. Only for leads you already have.

## Build 134
- TV: channel up/down. Say “TV channel up”, “next channel on the TV”, “TV channel down 3”, or tap the new CH ▲ / CH ▼ buttons on the remote. Works on Roku TVs when watching the antenna (Live TV) input.

## Build 133
- TV chat: “set the TV volume to 10” used to get no TV answer. Now BRAVO says plainly that a Roku can't jump to an exact number (it only has up/down buttons), presses nothing, and tells you to say “turn the TV up 5”.

## Build 132
- Car chat: “what's my tire pressure?”, “how much gas do I have?”, “check engine light is on”, “how full is the tank?” now answer from your car without having to say “my truck” (only once a car is added). Gas-price and gas-bill questions still go to the AI.

## Build 131
- Fixed: “don't turn off the TV” used to turn the TV OFF (and “my TV won't turn on” pressed Power). Any negated sentence (don't, never, won't, not, …) now goes to the AI instead of pressing a button. “I can't hear the TV” still turns it up.

## Build 130
- Phone checks by itself whether the lasting link (bravo.local) works. If it does, a one-tap banner offers to switch, so the home-screen icon survives the router changing the PC's number.
- The PC's /connect page now says whether your phone could open the lasting link.

## Build 129
- Three more chat mix-ups fixed: “lead paint rules for old houses” no longer adds a lead, “todo apps you recommend” no longer adds a to-do, and “the TV in the waiting room should play what” no longer presses play — they go to the AI. (A bare “lead” or “todo” now needs a colon: “lead: Bay Builders”, “todo: pick up permits”.)
- New permanent guard: 54 everyday questions are checked on every build so a chat shortcut can never grab them again.

## Build 128
- Chat shortcuts now step aside for real questions: “my truck needs new tires, what brand should I get?” goes to the AI (it used to read your tire pressure), “new lead ideas for my business” no longer adds a lead called “ideas for my business”, and “tick off the boxes in this checklist” goes to the AI when nothing on your list matches.

## Build 127
- Safety fix for build 126: a short word could move the wrong lead — “I contacted mom” marked “Mom's Bakery” contacted, “mom said no” marked it lost. Now the name you type has to be the lead's name (or most of it, from the start). Everyday sentences go to the AI as normal.

## Build 126
- Move leads along from Chat: “I pitched Ace Plumbing”, “Ace Plumbing replied”, “we won the Ace Plumbing job”, “Bay Builders said no”, “mark Bay Builders as contacted”. Only works for leads you already have (anything else goes to the AI). If two leads match, BRAVO asks which. Undo with ↩ in Money → Leads.

## Build 125
- Tick off to-dos from Chat: “done: call the supplier”, “mark order drywall as done”, “cross off permits from my list”. If more than one task matches, BRAVO asks which; nothing is deleted, and a mis-tick can be undone in the To-do tab the same day.

## Build 124
- Chat with no brain set up now starts with buttons that WORK without AI (what can I say, my to-do list, who to follow up with, the time, is the TV on) instead of ones that fail.
- Type “help” any time for the list of things that work instantly without AI.

## Build 123
- Leads from Chat, no AI needed: “new lead: Ace Plumbing — no website” adds the lead with its note; “who do I need to follow up with?” lists who replied, who's waiting 3+ days, and who hasn't been pitched. No duplicates. It never contacts anyone or changes a lead.

## Build 122
- Chat fix: a to-do that mentions your car is now added to your list. “Remind me to check the tire pressure on my truck” used to answer with the tire readings, and “add lock my car to my list” got the Car-tab redirect. To-do phrases now win over car and TV shortcuts.

## Build 121
- To-dos from Chat, no AI needed (works even with no brain set up): “add call the supplier to my to-do list”, “remind me to order drywall”, “todo: pick up permits”, “what's on my to-do list?”. No duplicates. Timed reminders aren't supported yet — BRAVO says so and puts it on your list.

## Build 120
- “What time is it?” / “What's the date?” in Chat are answered instantly by the PC's clock — no AI needed, works even with no brain set up.
- With no brain set up, Chat no longer says “the API key was rejected or the account has no credit” (there was no key). It now says BRAVO has no brain yet, how to add one, and what still works without one.

## Build 119
- Read your estimates and invoices on your phone: Money tab → Saved documents → tap one. It opens full-screen with a ✕ Close button. Only files in your BRAVO Documents folder can be opened.
- Phone layout fix: the Money tab was twice as wide as an iPhone screen (the row of money buttons didn't wrap), so the page shrank or scrolled sideways. All button rows now wrap; every tab checked at iPhone width.

## Build 118
- Saved invoices are named with their number — e.g. `…_invoice-inv-007.html`, and the page title is “invoice INV-007” — so you can find the right one in your Documents folder. The “ready” pop-up says the number too.

## Build 117
- Invoice numbers are never reused: BRAVO now remembers the last number it handed out. Before, deleting an old invoice file made the next invoice repeat an existing number (bad for bookkeeping and taxes). Existing invoices are respected, so numbering continues where you are.

## Build 116
- Fewer false alarms from the money math check (build 115): a tax line given only as a percent, optional add-ons/upgrades/allowances, and price ranges ($500–$800) no longer trigger “Check the math”. Real mistakes are still caught.

## Build 115
- Money safety: after BRAVO writes an estimate, invoice or proposal, it re-adds the numbers itself (line items → subtotal, subtotal + tax − discount → total). If the AI's math is off, you get “⚠️ Check the math before you send this” with the right figures — in Chat and on the PC pop-up only. The saved document your customer sees is never changed.

## Build 114
- TV chat fix: “play YouTube on the TV” now opens YouTube (it used to just press play/pause). “Play the TV” / “play the movie” still press play.
- More volume phrases: “lower the TV”, “raise the TV volume”, “TV up / TV down”, and “the TV is too loud” / “I can't hear the TV” (3 steps). Asking “is the TV too loud?” does nothing.

## Build 113
- Car tab: switching permissions or cars quickly no longer shows the “What BRAVO may do” card twice. While a car command is being sent and checked, the other car buttons wait, so you can't fire two at once.

## Build 112
- Car commands: BRAVO now re-checks the car for about 8 seconds after a lock / climate / charging command (cars report slowly), so a lock that worked isn't reported as “still unlocked”. If the car accepted the command but then stopped answering, BRAVO says it was sent and may have worked — not “nothing happened”. If the car was unreachable before sending, it says nothing was sent.

## Build 111
- Phone remote (PC tab → TV): the power buttons now check the TV really switched before showing ✓ — same as chat in build 110. If it didn't, BRAVO says so.
- A bad device id sent to the TV controls now gets a clean error instead of a crash.

## Build 110
- TV on/off from chat is now CHECKED: BRAVO asks the TV whether the screen really changed before saying “✓”. If it didn't, BRAVO says so (and that Roku sticks/boxes can't switch a TV off). If the TV doesn't report power, BRAVO says it sent it but can't confirm.

## Build 109
- Home Assistant safety: if your Wi-Fi blinks right after BRAVO sends a lock/door/light command, BRAVO no longer says “couldn't reach Home Assistant” (which sounded like nothing happened). It now says the command was sent, it may have worked, and to check the device. The activity log records “sent, not checked”.

## Build 108
- Spoken morning brief: one long paragraph (like overnight thoughts) no longer cuts off everything after it. BRAVO now says the important parts first — security alerts, things waiting for your OK, money to chase — and skips whatever doesn't fit. “3+ days” is read as “3 days or more”.

## Build 107
- PC page phone check is more accurate: opening BRAVO in the PC's own browser by its 192.168… address no longer counts as “your phone reached BRAVO”, and it names the device: “✓ Your iPhone reached BRAVO 2 min ago”.

## Build 106
- iPhone white page: the BRAVO home-screen icon now opens in Safari instead of a full-screen app. A full-screen app goes blank white when it can't reach the PC; Safari shows the real reason and a Reload button. Delete the old icon and add it again to get this.

## Build 105
- Phone white page: the PC's BRAVO page now checks whether closing the laptop lid puts the PC to sleep (the phone then can't reach BRAVO) and shows the exact fix: Change what closing the lid does → When plugged in: Do nothing.

## Build 104
- Morning brief: names leads you contacted 3+ days ago with no reply — “no reply yet from Ace Plumbing after 3+ days — send a follow-up” (same rule as the Leads list reminder).

## Build 103
- Leads: tapping Add twice (or re-adding the same business) no longer makes a duplicate — BRAVO says it's already there. A lead you marked lost can be added fresh.
- Leads waiting 3+ days after you contacted them show “⏰ Waiting N days — time to follow up.” New leads untouched for a week say so.

## Build 102
- Car questions in chat: “where did I park my truck?”, “is the car charged?”, “is my truck OK?” now get real answers. “Remote start my truck” / “start my car” gets an honest no: BRAVO never starts the engine or moves the car (use Climate on in the Car tab instead).

## Build 101
- TV chat understands more everyday phrases: “shut the TV off”, “turn the TV down a bit / a little bit”, “turn it up a lot” (5 steps), “turn/set the TV to HDMI 2”. HDMI inputs are found even if you renamed them on the TV (e.g. “PlayStation”). “Shut the TV up” is not treated as power off.

## Build 100
- The PC's BRAVO page now says whether a phone has actually reached BRAVO, and when: ✓ reached N min ago (home Wi-Fi or Tailscale), reached with an old key (re-scan the QR), or no phone yet (network problem — checklist below).

## 99 — The QR code always shows the PC's current address
The phone link / QR code on the PC was worked out once when BRAVO started. If BRAVO started
before Wi-Fi connected, or the router later gave the PC a new number, the QR pointed to the wrong
place — a white page on the phone. Now it uses the PC's address at the moment you open the page.
bravo.local also works when BRAVO starts before Wi-Fi.

## 98 — The PC's QR page never hangs on Tailscale
The BRAVO page on the PC (with the QR codes) asks Tailscale how it's doing; if Tailscale was slow
that could take up to 40 seconds and look broken. Now it waits at most 3 seconds and remembers
the answer briefly.

## 97 — Steadier when left running for weeks
BRAVO kept every finished chat/command/task in memory forever, so an always-on PC slowly used
more and more memory; and some background parts could trip over the list while it was changing.
Old finished items are now let go (your chat history and documents are kept), and those reads
are safe.

## 96 — BRAVO's whole team knows the date
Build 94 gave Chat the real date; the team that does bigger jobs (Work tab, "BRAVO do it") still
didn't have it. Now every helper gets today's date and time.

## 95 — Two invoices in a row get different numbers
Making two invoices back-to-back could give both the same number (the first wasn't saved yet).
Invoices still being written now count too.

## 94 — BRAVO knows what day it is
Chat didn't know today's date or the time, so "what's due Friday?" or "write a note dated today"
meant guessing. Every message now carries the PC's real date and time.

## 93 — Invoices get the real date and their own number
Invoices and estimates now carry today's real date (before, the AI had to guess it), and
invoices count up — INV-001, INV-002, … — instead of all being INV-001. "Pitch a client" now
writes for homeowners, landlords and property managers, not website clients.

## 92 — Weekly recap tells the truth about lost leads
Money tab → This week's pipeline: a lead you marked "lost" was counted as "moved forward".
Now it's shown on its own line ("said no this week"). Wording fits contracting work, not websites.

## 91 — 🔧 Engine check (read your check-engine codes)
Car tab → Engine check: with a ~$20 Wi-Fi OBD-II reader plugged in under the dashboard, BRAVO
reads the check-engine codes in plain English (e.g. "P0442 — small EVAP leak, often a loose gas
cap"), whether the light is on, RPM, coolant, battery voltage and fuel. Read-only: it can't clear
codes or change anything on the car.

## 90 — Locks and doors: ✓ only when really finished
Home Assistant: a lock that said "locking" or a door that said "closing" was already reported as
✓ Done — even though a door can jam halfway. Now BRAVO keeps checking (up to ~20 seconds) and only
says ✓ when it's actually locked/closed; otherwise it tells you it's still moving.

## 89 — The TV keeps working when its address changes
Your router can give the TV a new address (it happened to the PC's link too) — then every TV
command failed with "Couldn't reach". Now BRAVO notices, finds the same TV again on your Wi-Fi
(by its serial number), saves the new address and carries on. It never switches to a different TV.

## 88 — The PC says the date properly
The morning brief now says "Friday, December 18th" instead of "Friday 18 December" (which some
PC voices read as "zero eight" on single-digit days).

## 87 — Estimates and invoices print clean
Saved documents (estimates, invoices, proposals) no longer show raw ** and | symbols when the AI
uses formatting — headings, bold, bullet lists and price tables now print as a proper, clean page.
Two documents saved at the same moment no longer overwrite each other.

## 86 — To-do: untick a mis-tap, no accidental deletes, no double work
Ticked tasks now stay on the list (crossed out) for a day so you can untick a mis-tap — before,
they vanished instantly. 🗑️ asks first. Tapping "BRAVO, do all of these" twice no longer makes
BRAVO do every task twice.

## 85 — Leads: no more accidental deletes, and you can undo a stage
Money tab → Leads: 🗑️ now asks before deleting a lead. New "↩" button moves a lead back a stage
if you tapped too far, and "✗ lost" marks a lead that said no (before, there was no way to).

## 84 — One-click secure link on the PC
Once Tailscale is set up, the PC's BRAVO page has a "🔒 Turn on secure link" button. It gives
your phone a private https:// link that goes around the Windows firewall — the most reliable way
to reach BRAVO from anywhere. If Tailscale needs a one-time "Enable", the page shows the link.

## 83 — Safer away-from-home link
Behind-the-scenes safety fix before you set up Tailscale: the PC-only pages (the one showing
BRAVO's key, saving the Claude key, stopping BRAVO) now stay PC-only even when your phone reaches
BRAVO through Tailscale's secure link.

## 82 — Short address keeps your key
Fixed: opening BRAVO through the short address (http://192.168.x.y, no :8765) lost the key part of
a saved link, so a home-screen icon made that way opened asking for the key. Now the whole link is
kept.

## 81 — Set up "use BRAVO anywhere" right on the PC
The PC's BRAVO page now has a "🌍 Use BRAVO away from home" box: it walks you through Tailscale
(free, private — only your own devices) on the PC and iPhone, and once both are signed in it shows
a QR code for a home-screen icon that works on 5G, anywhere. No phone access to BRAVO needed first.

## 80 — Ask about your car in Chat
Type "is my car locked?", "car battery?", "how's my car?" or "where's my truck?" in Chat and get
the answer straight from the car (miles/°F/psi), with "as of N min ago" if the reading is old.
Chat only looks — "unlock my car" points you to the Car tab, where it asks first.

## 79 — Car tab: retry works after a failed send
Fixed: if the car didn't answer (asleep, no signal), tapping the button again within 15 seconds
wrongly said "Already sent". Now only a command the car actually accepted blocks a repeat.

## 78 — A link that doesn't break: bravo.local
Your phone link used the PC's number (192.168.…), which the router can change — and then the
home-screen icon goes white. BRAVO now also answers at http://bravo.local:8765 on your home Wi-Fi.
The PC's BRAVO page shows a second QR code, "Best link for the home-screen icon" — use that one.

## 77 — "Turn off the TV in 5 minutes" no longer turns it off right now
Fixed: a TV command with a time in it ("in 5 minutes", "at 10", "tonight", "later") ran
immediately. Now BRAVO does nothing and says it can't time TV commands yet. Also fixed: "turn the
TV back on" (was ignored) and "put Netflix on the TV" (now opens Netflix).

## 76 — Asking about the TV no longer switches it
Fixed a real bug: typing "is the TV off?" or "how do I turn off the TV?" in Chat could turn the TV
off. Questions now only look; stories go to BRAVO as normal chat. Also new: "turn the TV up",
"turn the TV down 3", "put the TV on mute", "turn on Netflix on the TV", "living room TV on".

## 75 — Phone can't connect? BRAVO now tells you why
Typing just the PC address (http://192.168.x.y, without :8765) now opens BRAVO on home Wi-Fi.
The PC's BRAVO page lists the reasons a phone gets a white page — phone on 5G instead of home
Wi-Fi, missing :8765, Windows calling your Wi-Fi "Public", or a firewall block — and checks the
last two for you (look-only; it changes nothing).

## 74 — 🚗 Car tab (OMNILINK Automotive, stage 1)
New 🚗 Car tab: add a pretend test car and try everything — battery, range, locks, climate,
charging — with per-car switches for what BRAVO may see and do. Location and all controls start
OFF. Every command asks first and only says ✓ when the car confirms it. BRAVO never drives or
moves a car. Real brands connect once we know your car.

## 73 — Open apps on the TV
"open Netflix on the TV", "watch YouTube on the TV", "switch the TV to HDMI 1" in Chat — or tap
📱 Apps on the TV remote for one-tap buttons for every installed app. BRAVO checks the TV really
switched before saying ✓.

## 72 — Talk to your TV in chat
Type "pause the TV", "TV volume up 3", "turn off the TV" or "what's on the TV?" in Chat and it just
happens — no AI in between, so it's instant, works even without a brain set up, and nothing the AI
reads can ever touch your devices. Longer or unclear messages go to BRAVO as normal.

## 71 — BRAVO tests your devices itself (Roku + PlayStation)
"🧪 Test all my devices" on the PC tab checks every device: is your Roku answering, is it on, what's
it showing, is there a Roku you haven't added, is your PlayStation on or resting and what's
playing. BRAVO also runs this look-only check by itself every 6 hours and alerts you once if a
device stops answering. "🧪 Wiggle test" on a TV proves control works (volume up, then back down).
PlayStation is look-only — Sony offers no way for other apps to control it.

## 70 — BRAVO may talk any time (your call)
You said talking is fine whenever — so "any time" is now the default (a "mornings only" switch is
in the Brief tab if you ever want it). A pop-up still shows first, and when the PC asks today's
question out loud it now tells you where to answer it.

## 69 — The PC stops talking at you out of nowhere
Fixed: the morning brief could play late at night (the first time the PC was on after the set
time) with nothing on screen, and the spoken version ended with a question you couldn't answer.
Now it's only read aloud within 3 hours of your chosen time, always with a pop-up first, and it
never asks a question out loud. The day's question sits in the Brief tab with an optional answer
box — answers are saved to your private About me so BRAVO understands you better.

## 68 — Find my Roku (one-tap TV setup)
Tap "🔎 Find my Roku automatically" and BRAVO lists the Roku TVs on your Wi-Fi by name; tap ＋ Add
and the remote is ready — no digging through TV menus for an address.

## 67 — OMNILINK: Home Assistant bridge
Connect BRAVO to Home Assistant once and control your lights, plugs, speakers, locks and more
from your phone. Every device starts view-only; you tick which ones BRAVO may control. Locks and
garage doors ask "are you sure?" every time, and BRAVO checks the device really changed before
saying it's done. The access token is kept only in the encrypted vault.

## 66 — Model lab: "Can my PC run this model?"
Paste a Hugging Face model name; BRAVO reads only its small config file (no weights, no code) and
shows how it's built, its estimated size, the memory it needs at 16/8/4-bit, and whether it fits
your graphics card. It flags models that need "remote code" or have had safety training removed.

## 65 — My devices: control your own TV and smart gear
A phone remote for your Roku / Roku TV (on/off, home, arrows, OK, play, volume, mute) and a
"Turn it on" button for PCs/devices that support Wake-on-LAN. You add each device yourself
(or tap ＋ Add from the Wi-Fi list); BRAVO only accepts home-network addresses and speaks each
device's own documented remote protocol. Every press is your tap, and logged.

## 64 — weekly pipeline recap
A one-tap "This week's pipeline" on the Money tab: what moved this week (new leads, leads that
advanced, wins), who replied and needs a follow-up, and the single most valuable thing to do next.

## 63 — "What's on my Wi-Fi?"
A read-only list of the devices your PC has already seen on the network (phones, TVs, smart plugs),
with best-effort maker names. BRAVO only *looks* — it never controls these devices.

## 62 — safe file inspector
Point BRAVO at a download and it tells you what the file really is (from its bytes, not its name),
and flags the classic disguises — a program wearing a `.pdf` name, or `invoice.pdf.exe`.

## 60 — daily morning money nudge
A short "To chase today" line (leads that replied, new leads, open to-dos) in the morning brief,
and a morning pop-up on the PC screen so you chase the money without opening the phone.

## 57–58 — Leads & pipeline
Add a business that needs a website; BRAVO writes the pitch and tracks it new→contacted→replied→won,
with a summary that flags who replied (hottest leads).

## 52–55 — Money tab + sleek redesign
Estimates, invoices, ads, proposals, client pitches and authorized bug-bounty reports from a few
details; auto-filled from your saved business info; saved as files on the PC. Full visual refresh.

## 45–51 — Talk to the PC + to-do task-completer
Pop messages on the PC screen; a to-do list where "BRAVO do it" completes a task, pops the answer
on the PC and ticks it off. One-click `BRAVO-Update.bat`. Installer confirms on screen.

## ≤44
Agent team, memory, personality, council, mind, frontier scan, PC control, fleet, shared brain,
security watch, encryption/vault, cyber lab, marathon, morning brief, voice, self-update.
See docs/DEVLOG.md.

## Known limitations (not verified on real Windows hardware from the build environment)
- PC pop-up balloons, text-to-speech, open-folder, and the `.bat` updater are Windows-only paths
  exercised by tests with stubs, not on live hardware here.
- The quality of AI-written money documents depends on the connected brain (local vs Claude).
