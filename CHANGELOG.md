# Changelog

## Known gaps
- Quit closing the tab (0.7.1) has not been tried in Chrome itself. A browser refuses when the tab has been used to visit other pages first.
- The page has been checked in a desktop browser on a copy of a real log. It is not built for a phone.
- Music tracks in the passive file (0.8.0) have been tried with made-up tracks only, not with a file written from a real music library. A track is never matched against your own entries: listening you also log by hand is counted twice.
- Passive immersion from a file has only been tried with a made-up file. Logbook does not make that file; the minutes in it are whatever its writer estimated.
- The Passive tick box has been tried in a trial copy with an empty data folder, not on a real log.
- A YouTube video in the passive file that you also log by hand with Passive ticked is counted once, from your entry, only if its link is on the entry or in its note.
- A video counts as logged by you only if its YouTube link is on the entry, on the item, or in a note. One logged by title alone is not recognised.
- Find show or film has been run against TMDB itself for one film and a handful of series, from a trial copy with an empty data folder. A found film was saved both ways in that trial copy; it has not been tried on a real log.
- Quick log takes the first film TMDB offers for a title. The note under the form names the film and its year; if it is the wrong one, use Find show or film and choose, or type the minutes.
- TMDB answers in English, so a series comes back under its English name ("Money Heist") with the original beneath it. A film is filled in under its original title.
- A title written the way a media file is named ("Show_S01E01_Episode title") is not read as an episode. Write "Show S01E01".
- Bringing an older log forward guesses the show or course from the title. "Blade Runner 2049" is left alone, but a course called "French 101" would become part "101" of "French". The file as it was is kept, and a part or title can be renamed afterwards.
- A show found on TMDB is capped at 500 episodes.
- The order of parts cannot be changed by dragging. Edit the list of parts still to do instead.
- A podcast lookup reaches only a show's latest hundred or so episodes. An audiobook lookup by title searches Audible's US catalogue; for a book from another country's site, paste its link.

## 0.8.0 - 2026-12-29 (not released)
Added
- **Music in Passive Immersion.** The passive file may now carry a `tracks` list beside `videos`: music you played, with the date, an id, a title and the minutes for that day. Their time is counted with the videos', and each day's line says how many tracks counted.
- A track listed twice on one day counts once. A track is never left out for having been logged by hand; only YouTube videos are matched that way.

Unchanged
- A file with no `tracks` reads exactly as before, and the file's `format` is still 1. Logbook still only reads the file. The summary file carries the same passive numbers, now with track time in them.

## 0.7.1 - 2026-12-25 (not released)
Changed
- **Quit** now closes the tab as well as stopping Logbook. If the browser will not let a page close its own tab, the "has stopped" message stays, as before.

## 0.7.0 - 2026-12-24
Added
- **Passive tick box.** Tick Passive in Quick log, or beside the minutes on an episode, lesson or chapter, when it was only on in the background. The entry keeps its real type (Show, Film, Podcast) and is listed in History marked Passive.
- Passive time you log goes under Passive Immersion, together with anything from the passive file. It is not in your hours, your streak or your milestones.
- Passive time against an episode leaves it unticked and does not start the show. Done is switched off while Passive is ticked.
- Untick Passive on an entry in History and its time moves into your hours; tick it and it moves out.
- **Films.** Logbook asked TMDB about series only, so a film's title was refused in both places a lookup can be made.
- **Film is a type**, second in the Type list after Show, with its own line in the totals. Films you logged earlier as Show stay as they are; change the type on an entry if you want it moved.
- Quick log: type a film's title and press Look up. The length fills in, the type is set to Film, and the note names the film and its year so you can see which one was found.
- Find show is now **Find show or film**. Films are listed after series and marked "film". Choosing one fills in its original title, the type Film, its TMDB link and a single part, "Film (110 min)".

Changed
- The Passive Immersion section now appears when there is a passive file or anything logged as passive. Its day-by-day list has a "Logged by you" column.
- With a damaged passive file, the passive time you logged yourself is still shown, with the note about the file.
- The summary file's `passive` numbers include passive time you logged. Its entry lists and `by_type` hold active time only, as before.
- With no TMDB key, Look up on a plain title now says a key is needed, instead of saying the title can't be looked up.

Typing a title never starts a film lookup; only the Look up button does. Episodes written "Show name S01E02" behave as before.

## 0.6.0 - 2026-12-23
Added
- **Passive Immersion.** If a file called `passive_immersion-<language>.json` is in your data folder, Logbook shows background listening in a section of its own: this week, this month, all time, and a line per day.
- Passive time is kept apart. It is not added to your hours and does not count toward the streak or the milestones.
- A video you logged yourself, with its YouTube link on the entry, on the item or in a note, is left out of passive time. Remove the entry and it counts again.
- The summary file has a new `passive` key with the same numbers. Everything else in it is unchanged.

Changed
- The Totals section is now headed "Active Immersion". Its numbers are the same.

Without the file, nothing else looks different. Logbook only reads it; see the README for its shape.

## 0.5.0 - 2026-12-20
Rebuilt around a simpler idea: a show, course or book with its parts as a checklist.

**Your log is brought forward automatically.** The first time 0.5.0 opens a log from 0.4.x, each session whose title names a part ("Lesson 4", "S01E01") becomes a ticked part of its course or show, with its minutes, date and note kept. Everything else stays a single entry. The file as it was is saved as `backups/logbook-<language>-before-0.5.0.json`.

Added
- Shows, courses and books are added with a number of parts and what one is called, or with the names typed one per line.
- Done ticks a part with the minutes spent. Log records time against a part without ticking it, so an unfinished lesson still counts on the day you worked on it.
- Each stretch of time logged against a part can be changed or removed by itself.
- Find show fills in a show's episodes and their lengths from TMDB (your own key). Find audiobook fills in a book's chapters from Audible.
- An Apple Podcasts episode link in Quick log fills in the title and length.
- Languages can be added in Settings, and the page opens in the one used last.
- A History list of everything logged.
- The summary file also lists what is in progress, not started and recently finished, and each entry carries its part. Everything it held before is still there under the same names.

Changed
- The log file's `format` is now 2: `items` with `parts` and their `sessions`, `oneoffs`, `milestones`. The summary file keeps `format` 1.
- Unticking a part keeps its time. Time is taken off by removing the stretch itself.
- An hours milestone can be removed once your hours are back below it. A finished milestone is removed by reopening its item.

Removed
- The Next up buttons and the "Mark a show or course as finished" box. An item offers its own next part and is finished by ticking its last one, or with Mark finished.

## 0.4.1 - 2026-11-26
- Milestone and "last used" time stamps are now in UTC, so a summary marked as used from another machine compares correctly.

## 0.4.0 - 2026-11-26
- Milestones for hours, known words, and shows or courses you mark as finished, with a Milestones section showing how far the next ones are.
- A summary file (`logbook_summary-<language>.json`) kept up to date for scripts and assistants.
- `--summary` and `--mark-used` commands to refresh the summary and note that it was used.

## 0.3.0 - 2026-11-26
- Cards section: known words with their 7- and 30-day change, words being learned, cards studied and cards waiting, read from PathToFluent Waypoint's `waypoint_stats.json`.
- Settings: choose another folder for that file if it isn't in the data folder.
- Without the file, or with a damaged one, Logbook shows time only.

## 0.2.1 - 2026-11-26
- Clear button empties the form.
- Look up button next to Minutes, so a lookup can be asked for directly and always says what happened.
- Secure lookups now try the system's certificates when Python has none of its own (common on macOS), and a failed lookup says why.
- Episode titles can also be written 1x02. Pressing Enter waits for a lookup that is still running.

## 0.2.0 - 2026-11-26
- Next up buttons for the next lesson or episode in a series.
- Remembered titles offered as you type.
- Durations filled in from a YouTube link, or from TMDB for "Show S01E02" titles (optional key).
- Settings dialog: data folder, lookups on or off, TMDB key.

## 0.1.0 - 2026-11-26
- First version: log sessions, see totals by week, month and all time, edit and delete entries.
- One log file per language, a backup before every save, and a damaged log is never overwritten.
