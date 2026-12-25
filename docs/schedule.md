# Weekly review on this computer

A weekly run reads one writer's `edits.jsonl`, refreshes pending suggestions in `weekly.json` and saves a short receipt in `weekly-status.json`. It does not collect edits from other apps, change the active rules, rewrite drafts or send messages. You decide which changes to accept. A week with no new edits can produce the same pending suggestions.

## Prepare one review folder

Choose a stable, trusted checkout and a Python 3.10 or newer installation. Use a separate folder per writer and register. Keep it private. The generated plan contains absolute paths. Keep it on that machine. Rebuild it if you move the checkout, Python installation or review folder.

From the project root, the following commands create a new folder for a customer writing demo and generate a plan for Monday at 9 a.m. local time. Skip the first two commands if you already have a review folder with your own edits. Keep the fictional examples separate from real editing history.

```sh
mkdir -p -m 700 private/desk
cp -n examples/edits.jsonl private/desk/edits.jsonl
python3 -m voiceid schedule private/desk --register customer --day monday --hour 9 --out private/weekly.plist
```

The folder must already exist and be owned by the current user. Group or public write access, symlinks in the folder path and linked state files are refused. Use the physical location, such as `/private/tmp` instead of the macOS alias `/tmp`. Avoid temporary directories for actual schedules. A plan is a file only. Choose one scheduler per review folder.

## macOS

Inspect the generated property list first. The program arguments should identify your Python interpreter, the isolated local runner, the intended folder and the register. Weekday 1 is Monday. Weekday 0 is Sunday.

```sh
plutil -lint private/weekly.plist
plutil -p private/weekly.plist
```

For a new per-user installation, run the following in one shell after reviewing the plan. It refuses to replace a preexisting file. If an entry already exists, inspect its label and location before changing it.

```sh
label="$(plutil -extract Label raw -o - private/weekly.plist)"
domain="gui/$(id -u)"
target="$HOME/Library/LaunchAgents/$label.plist"
if [ -n "$label" ] && [ ! -e "$target" ] && [ ! -L "$target" ]
then
  mkdir -p "$HOME/Library/LaunchAgents" &&
  cp -n private/weekly.plist "$target" &&
  chmod 600 "$target" &&
  launchctl bootstrap "$domain" "$target"
fi
```

To exercise the loaded job once, use the same shell. This runs the real review immediately. Wait for the process to exit before reading the receipt. Confirm that its UTC timestamp advanced and that `ok` is true.

```sh
launchctl kickstart "$domain/$label"
launchctl print "$domain/$label"
cat private/desk/weekly-status.json
```

A successful manual launch verifies that invocation only. Check the receipt again after the next scheduled time. A per-user agent needs a logged-in session. If the machine sleeps through multiple calendar events, launchd may coalesce them into one run on wake. A Mac can deny background access to protected folders even when a command works in Terminal. Check the service state and use a permitted local location.

To stop a verified job in the current session, run `launchctl bootout "$domain/$label"` with the same variables. Move the matching plist out of `~/Library/LaunchAgents` to keep it out of subsequent login sessions. Preserve the private review folder. For command details see `man launchd.plist` and `man launchctl`.

## Linux with cron

Generate on the target machine so the interpreter and checkout paths match.

```sh
python3 -m voiceid schedule private/desk --register customer --format cron --out private/weekly.cron
cat private/weekly.cron
```

Review the generated line. Use `crontab -e` to add it once alongside your existing entries. Confirm the line is present with `crontab -l`. Remove only that line to stop the schedule. The cron daemon must be active. Timing follows the host's cron configuration and missed runs can be skipped. Check the receipt after a scheduled run. No cron email is expected.

## Read the receipt

- `timestamp` is the time of the most recent recorded attempt in UTC.
- `ok` indicates whether that review ran successfully.
- `checked_finals` counts distinct edit pairs checked for the register.
- `pending` counts suggestions awaiting a decision. `active_conflicts` counts approved rules that clash with later examples.
- `revision` is the policy history revision. Running a review alone does not advance it.

When the review fails, counts are null. If the interpreter, script or review directory cannot be opened safely, the receipt can be absent or stale. Check its timestamp before trusting the result. For troubleshooting, run the weekly command in a private terminal where you can inspect the detailed output. The scheduled runner writes no wording from your edits to the receipt.
