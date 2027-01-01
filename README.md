# my-mail

One tool for the mail of a handful of machines: every host's warnings reach
you through one relay, and one host keeps your mailboxes -- fetched, filed,
archived, searched.
Stdlib Python: the launcher `my-mail` and the modules `my_mail.py` and
`triage_rules.py`, deployed into `lib/my-mail/` beside `bin/`. `my-mail -h` has every command.
What it needs and how to install it: INSTALL.

The examples use four hosts: `hub` is the mailbox host, `vps` the relay (a
server with a public address), `laptop` and `desktop` only send warnings.

## What it does

- **Mailboxes** (`mailbox merge`, `convert`, `duplicates`, `diff`) -- maildir
  and mbox alike, the archive's one rule, the mail's ID and sum (MAILBOX).
- **Accounts** (`password`, `password set`, `password publish`) -- the passwords in the root-only
  record, a copy per user, `--install-host` writing the copies (ACCOUNTS).
- **Search** (`find`, `show`, `save`) -- the mails matching every filter, one
  mail printed, its attachments saved (FIND, SHOW, SAVE).
- **Diagnostics** (`diag dovecot-import`) -- what dovecot runs, printed as
  the `[dovecot]` section to merge (DOVECOT).
- **Sieve** (`sieve`, `sieve edit`, `push`, `pull`) -- the filters of this
  host's dovecot and of mailbox.org, each a record committed in
  a git work tree (SIEVE).
- **Warnings** (`warn`, `warn -t`, `warn --prio` (priority mail straight to `PASS_FOLDER` marked important, per-sender limited), `warn --must-send` (exit 75 when it could only be queued -- for a
  caller's `--test-mail`), `warn --no-queue` (send now or exit 75 without queueing), `flush`, `heartbeat`, `status`, `probe`,
  `watch`; on the relay `accept`) -- to the relay
  through the relay transport (`[warn] REMOTE_ACCESS run mail`, its profile
  `REMOTE`; CONTRACTS; no ssh of my-mail's own reaches it), queued while it
  cannot go out -- rc 255 unreachable, 127 no handler for mail yet, 124 no
  answer, 126 the transport could not start -- and sent later marked late
  (`queued 14:02, sent 14:47 [3 retries]`), a flood guard per subject
  pattern, one heartbeat a day. With no relay transport (REMOTE_ACCESS
  empty), a mailbox host whose local postfix is proven sends every warning
  that way; any other host keeps them queued. The relay takes at most
  `[relay] MAX_PER_HOUR` (30) mails an hour from one host -- heartbeats and
  watch's mails not counted: past it `accept` exits 75, the host keeps the
  mail queued and sends it as the hour frees up, and one warning an hour says
  so (a script in a loop floods nobody). The relay's own warnings run its
  `accept` locally, as `[relay] ACCEPT_USER` (through `RUNUSER` when root);
  another user's wait in the queue for root's `flush`.
- **Send** (`send`, `--test-mail --from`) -- the one mail call for scripts:
  a plain mail to you takes the warning path, anything else goes by SMTP as
  the account its From names (SEND).
- **The relay's record** -- `accept` (started by the relay transport as
  `INSTALL_BIN accept <host>`)
  ends EVERY answer with it: one line per host's last heartbeat, `<host>
  <age> <ok|STALE> [<time>]`, then one per host's last watch run, `watch
  <host> <verdict> <interval s> <time>`, then the copy line, `copy
  <same|lags|self|none> <handler version> <jobs version>`: slot mail's
  handler (`INSTALL_BIN`) against the copy root's jobs last ran (`none`:
  they recorded none; `self`: they run `INSTALL_BIN` itself). A time is local with its offset
  (`2026-11-14_134005+0100`): a log that masks long numbers hides any run of 8
  or more digits, so an epoch would be lost there. The transport keeps the
  newest answer (`last mail`), so whichever call came last -- a mail,
  `status`, a watch line -- `last mail` holds the record. With
  `SSH_ORIGINAL_COMMAND=watch` it stores the one line on stdin as
  `watch.<host>` -- only a well-formed line naming the calling host.
- **The relay's DNS** (`dns`, on the relay): its address from `MYHOSTNAME`'s
  A record, then its A, PTR, the sender domain's
  SPF, the DKIM key and its DMARC record with `p=reject` (the tag itself:
  `sp=reject` is not it), each asked of the zone's own nameserver (a resolver
  may still cache "no record"); exit 0 when all five are in place. At a
  terminal it shows what to set where, waits for Return (Q: later), and
  checks again.
- **The installs** -- the plain run CHECKS and reports each item `[ ok ]`,
  `[FIX]` or `[ERR]` (only you can fix it); `go`, as root, applies:
  - `--install-host` -- every host that sends warnings: that the relay
    transport answers `REMOTE` (`last REMOTE` not FAIL or STALE; else
    `[ERR]`, its line beside it -- its own setup gives it the profile) and
    that slot mail is registered on `REMOTE` every `WATCH_INTERVAL` (`slot
    add mail --profile <REMOTE> --every <WATCH_INTERVAL>`, or `slot set ...
    go` when it is there with another value) -- neither on the relay itself;
    with REMOTE_ACCESS empty one `[ERR]` and nothing else; the flush,
    heartbeat and watch jobs (launchd on macOS, cron.d elsewhere: watch every `WATCH_INTERVAL`, which must be minutes that
    divide 60 or hours that divide 24) and watch's state directory
    (MONITORING), the users' password copies (ACCOUNTS), and the Little
    Snitch rule (macOS) for my-mail's python3 to each account's
    `SMTP_HOST:SMTP_PORT`, before the first `send` (SEND). The jobs start
    the my-mail found on the PATH (the deployed copy), on the
    relay checked not to be `INSTALL_BIN`. The jobs run with
    `JOB_PATH`, and the install checks that a python3 of 3.10 or later is the
    one found there (launchd's own PATH would find Apple's). Changing an
    existing heartbeat job's hour also sends a heartbeat immediately through
    the usual queue, refreshing the recorded time when delivered.
  - `--install-server` -- the relay (Fedora + SELinux): postfix,
    opendkim and its key, accept's state directory `SERVER_STATE_DIR` owned
    by `ACCEPT_USER`, this build as `INSTALL_BIN` (its module in
    `../lib/my-mail/`, compiled) and as slot mail's handler (`slot add mail
    --handler <INSTALL_BIN>`; REMOTE_ACCESS empty: `[ERR]`),
    `/etc/my-mail.conf` (the config in effect), then `dns`. The login the
    transport arrives as, its keys and their trust are the transport's.
    After it, root's `flush` (every 5 min) keeps `INSTALL_BIN` and
    `/etc/my-mail.conf` at its own build and config, and records its copy
    for the record's copy line: a release reaches slot mail's handler
    within 5 min, with no `--install-server go`.
  - `--install-mailhost` -- the mailbox host (see POSTFIX below), the
    job that runs `--test-mail` every `TEST_INTERVAL`, the newsyslog rules
    that rotate the mail logs and dovecot's own (its master reopens them on
    SIGUSR1), the Little Snitch rules `watch`'s
    `dovecot` and `dns` rows need (MONITORING) and the ones each
    `[sieve:*] PORT` needs (SIEVE), what `[account:*]`
    generates: getmail's rc files and job, dovecot's `passwd` (ACCOUNTS),
    and dovecot's config from `[dovecot]` (DOVECOT).

## SEND

`my-mail send` is the one mail call for scripts: 1 to 4 parameters,
`[[[<FROM>] <TO>] <SUBJECT>] <BODY>` (1: the subject,
the body read from stdin -- none at a terminal; 2: subject and body; 3: to,
subject, body; 4: from, to, subject, body). The mail options go before or
after them: `--from`, `--to`, `--cc`, `--bcc` (repeatable, comma
lists), `--attach <FILE>` (repeatable; a missing or unreadable file stops the
run); `--` ends them. A field given as a parameter and as an option is
refused. `<TO>` defaults to `[send] TO`, `<FROM>` to `[send] FROM`; a footer
(host, user, time) is added while `[send] FOOTER = yes`. Exit 0 sent or
queued, 1 refused, 2 misuse.

The mail decides its own way out:
- **No From, or one inside `[relay] ALLOWED_ADDRESSES`, and nothing the relay
  cannot carry** -> the warning path, as `warn -t`: local on the mailbox host
  while its local test is proven, else the relay; queued while it cannot go
  out; the relay puts `[<host>]` in front of the subject. ` >>> sent via
  <way>`.
- **Anything else** (an attachment, Cc, Bcc, a second To, another From) ->
  SMTP as the FIRST `[account:*]` with `SMTP_HOST`, in config order, whose
  `FROM` globs match the From: `SMTP_HOST:SMTP_PORT`, STARTTLS (a server that
  offers none is refused -- the password never goes in clear), the chain and
  the name verified with the system's CAs, the login as `LOGIN`. The envelope
  sender is the From; the Bcc -- `--bcc` and `[mailhost] OUTBOUND_BCC`, your
  OUTGOING archive, on every SMTP mail -- is in the envelope only.
  ` >>> sent via SMTP <host>:<port> as <login> (account <NAME>) to ..., Bcc
  ... [<the server's answer>]`; `-V` adds the account and the glob that chose
  it, the attachments, the TLS version and the login's answer.
- A From no account matches is refused, naming the senders you may use; an
  attachment, Cc, Bcc or second To without a From is refused too (exit 2):
  the relay cannot carry them. `--no-bcc` is gone: the refusal points at
  `--bcc`.

The password: as root from the record, as a user listed in the account's
`USERS` from their copy (ACCOUNTS); anyone else is refused before anything is
sent or queued. Never on argv, never in an output line.

**When the server cannot take it** -- no connection, a timeout, a 4xx answer
(mailbox.org's `471 4.7.1 The limits for your account are exceeded` is one)
-- the mail is built in full, attachments included, and queued in the
caller's queue (`[warn] QUEUE_DIR`, the file 0600). The flush job (root,
every 5 minutes) sends it later through the same account, oldest first,
only for a user the account's `USERS` name; a server that failed holds back
its other mails for that run. A late mail keeps its `Date:` and carries
`X-My-Mail-Late: queued 14:02, sent 14:47 [3 retries]`; its text is not
changed. The flood guard does not apply to it. A 5xx answer, a refused login,
a missing STARTTLS, a certificate refused: an error at once, nothing queued.
A queued mail its server later refuses for good is moved to the queue's
`failed/` -- never tried again (a login refused again and again can lock
the account), said on stderr and in a warning; `status`'s queue row WARNs
while it is there. `warn` and the other warning runs never touch a queued
SMTP mail: they never wait on an SMTP server.

**The ceiling**: at most `[send] MAX_PER_HOUR` (30) SMTP mails an hour
from this host, counted in the sender's queue (`sent.<host>`, under a lock
from the count to the record). Past it a mail waits in the queue and the
flush job sends it as the hour frees up, marked late; stderr says so each
time, and ONE warning an hour (`ceiling.<host>`) goes out by the warning
path, under the flood guard. The warning path itself is counted by the
relay (`[relay] MAX_PER_HOUR`).

`my-mail --test-mail --from <ADDR>` sends one test mail to `[send] TO`
through the SMTP path of the account that matches `<ADDR>` -- exactly as
`send` takes it; exit 0 only when sent (queued: 1). The first one on each
host proves that its python3 verifies the server's certificate.

## POSTFIX

Mail for the mailbox host's own domains never leaves it. `--install-mailhost`
writes `/etc/postfix/virtual` from `[mailhost] LOCAL_DOMAINS` (every address
of each domain to `LOCAL_USER`), aliases `root` to `LOCAL_USER` so postmaster
notices arrive, and applies every key of `[postfix]` with `postconf -e`:
`default_transport = error:...` refuses every other address at once,
`notify_classes` adds `2bounce`. Edit the
config, not `main.cf` or the virtual file: the plain run shows a value changed
behind its back as `[FIX]`, and `go` sets it again. The master starts on demand
(launchd) and reads the new config then; `go` reloads it, and runs
`postqueue -f`, only while it runs.
What arrives goes to `deliver` through my-mail's own pipe service `mymail` in
`master.cf` (`mailbox_transport = mymail`; `mailbox_command` emptied), as
`LOCAL_USER` with the group `[mailhost] DELIVER_GROUP` (`mail`): postfix
gives a command one group only, and deliver's state lies under the site's
`{{data}}` and `{{log}}` (`root:<the site's group> 0770`) -- with `LOCAL_USER`'s own group it
could not enter them, and every mail deferred. These keys and the service are
my-mail's: setting one in `[postfix]` is an error, refused before anything
changes. `deliver` runs from `INSTALL_BIN` (`/usr/local/bin/my-mail` +
`/usr/local/lib/my-mail/`) with `--config ETC_CONFIG` (`/etc/my-mail.conf`, the
config in effect, `{{data}}` and `{{log}}` filled in; the copy world-readable,
the config `LOCAL_USER`'s and 0600), which `--install-mailhost` writes and every
local `--test-mail` brings to the running build and config first. A test mail
is not archived, but `deliver` checks it could write what makes a real mail
defer -- the archive's index and queue, triage's state -- so each test
proves what postfix runs, and the user and group it runs as. A `|| exit 75` behind the command defers a mail on any crash
instead of bouncing it.
- **Local delivery on the mailbox host:** on a host named in
  `[warn] LOCAL_MAILBOX_HOSTS`, a warning goes to the LOCAL sendmail -- no
  DNS, no network -- formatted as the relay would (`[hub] subject`), as long
  as the local path is PROVEN: `my-mail --test-mail` there sends a mail
  through it, waits for it in the maildir, removes it -- with every earlier
  test mail that arrived after its own test gave up on it (a deferred
  delivery), found by its `X-My-Mail-Test:` header. If the mail sits in
  postfix's `maildrop` queue (macOS's on-demand `com.apple.postfix.master`
  `-e 60` missing a wakeup, or `pickup` waiting on its 60 s scan), the test
  wakes it (`launchctl kickstart system/<POSTFIX_MASTER>` and
  `postkick public pickup W`) before giving up, and `watch` does the same for
  any mail sitting in `maildrop` for 15 s or more. A mail not seen in
  time that `[watch] MDA_LOG` names stored (a slow maildir listing) passes
  too, and the next test removes it. One that did not arrive is recorded with
  what postfix says of it then (`postqueue -j`: `postfix: deferred -- <reason>`).
  The test then records the
  result (root's job records it; a user's `--test-mail` runs the same test
  and says "not recorded"); a result older than 2 x `TEST_INTERVAL`, or a failed one, sends
  warnings through the relay again, and the failure itself goes out through
  the relay at once. Heartbeats always take the relay. A maildir the test
  cannot read fails it before any mail is sent, since that mail would stay
  there unseen: macOS keeps a root job from an external disk, and
  `[warn] JOB_PROGRAM` then names the program every root job of my-mail
  starts instead of `my-mail` -- flush, heartbeat and watch
  (`--install-host`), `--test-mail` (`--install-mailhost`) -- a Full Disk
  Access launcher (`my-fda create $(command -v my-mail)` builds
  `/Library/PrivilegedHelperTools/my-fda-my-mail`; both installs refuse a
  path that is no executable file, ERROR 299).
- **`--cpu-budget`** -- before the verb: the run first waits in my-load's
  CPU budget, as `my-load run --cores 0 --priority 9 "my-mail <VERB>" --
  my-mail <the same command line>`, the same pid (a Full Disk Access
  launcher that started it still holds it): it waits only while the budget
  is overrun or a run of priority 9 or more is ahead. `[warn] MY_LOAD` names
  my-load; when its `budget` does not answer, the verb runs at once with a
  WARNING. The macOS jobs of both installs -- flush, heartbeat, watch,
  `--test-mail`, triage -- run as `-Q --cpu-budget <VERB>` while `MY_LOAD`
  is set; empty, they are written without it. cron (Linux) never carries it.
  getmail's job and dovecot are no my-mail run and stay outside it.
  launchd hands a job no terminal: each my-mail job's stderr, that WARNING
  included, is appended to `[watch] JOBS_ERR` (default
  `{{log}}/{{user}}/my-mail/jobs.err`, `{{user}}` the job's: root's, and
  LOCAL_USER's for triage), whose directory the install makes (root's own
  `0700`, rotated `0600` under `ROOT_GROUP`); the `jobs` row WARNs on its new
  WARNING, ERROR and Traceback lines, and when a user cannot read a file
  (`status` as `LOCAL_USER`), says so beside watch's last verdict (WARN until
  watch has one). Empty, the jobs are written without a stderr file.
- **`deliver --account <NAME>`** -- the mailbox host's one delivery
  program (getmail's destination, postfix's `mymail` service): one mail on
  stdin is stamped `My-Mail-Account:`, `My-Mail-ID:` (which mail: the
  Message-ID's hash) and `My-Mail-Sum:` (the normalised content's hash: are
  two copies identical), its archive copy written into the archive's
  `.INCOMING` or `.OUTGOING` (OUTGOING when any `Delivered-To:` is one of the
  `OUTBOUND_BCC` addresses), and handed to the MDA -- a warning
  (`X-My-Warn-Host:`) is triaged instead (TRIAGE below). The MDA's stderr,
  even with rc 0, goes into `DELIVER_LOG` with the mail's ID: `deliver`
  itself writes nothing to stderr when it succeeds, or getmail would count
  the mail as failed and fetch it again. A fetched mail keeps the time its
  provider received it: the `Received:` line below the fetch's own (the
  newest one reading `from <a POP3_HOST>`) dates the stored file -- IMAP's
  received date, what Mail shows -- and dovecot's cached date of it is
  dropped (`doveadm mailbox cache remove`); a mail fetched hours late still
  sorts where it arrived. When that fails the mail stays delivered, dated
  when it was stored, and the reason goes into `DELIVER_LOG`. When the archive is not
  there (`/backup` not mounted), refuses the write or is being written by
  another process (`archive flush`, another `deliver`), the copy is queued
  (owner-only: `0700` folder, `0600` `.mail` files) and
  the next delivery the archive takes writes it first -- the mail is never
  held back. With `ARCHIVE_JOB_PROGRAM` set (macOS) every copy is queued and
  the archive's job writes it (the jobs, below); `status`'s `space` row
  WARNs past `QUEUE_WARN`. The maildir is: while `MAILDIR`'s parent is not
  there (its disk not mounted) every mail waits (ERROR 298), so the MDA never
  files one onto the disk below the mount point. When `[mailhost] COPY_FROM`
  and `COPY_TO_FOLDER` are both set (empty by default: off), every `deliver`
  run (whatever `--account`, test mails included) atomically refreshes
  `.copy-until` in `COPY_TO_FOLDER` (expiry `now + 3 * TEST_INTERVAL` on line
  1, then the 16-hex SHA-256 mark of each fetched `[account:*]` with
  `POP3_HOST` and `LOGIN`; a failure to write `.copy-until` logs one line in
  `DELIVER_LOG` and never defers). Any mail whose `From` address matches
  `COPY_FROM` is atomically copied (exact received bytes before stamping or
  triage, mode 0600, no extra ACLs, synced with `F_FULLFSYNC`, exclusive
  rename, then `F_FULLFSYNC` on the 0700 folder, created if missing inside an
  existing parent) under a unique header-independent name ending in the
  account's 16-hex mark (or `none` for non-fetch/local delivery); any copy or
  post-rename folder sync failure defers delivery with exit 75 (ERROR 363)
  before the MDA. While copying is enabled, `watch` and `status` also check
  `.scan-until` in `COPY_TO_FOLDER` (`copy-consumer`, MONITORING). Every failure exits 75:
  postfix keeps the mail queued, getmail keeps it on the server, and the
  failure's reason is a `deferred: ...` line in `DELIVER_LOG` -- postfix's queue forgets it once a
  retry delivers the mail.

## TRIAGE (the mailbox host)

Every tool mails through `my-mail warn`, and triage has the last word on what
reaches you. A sender may ask for a priority mail with `my-mail warn --prio`
(`X-My-Warn-Prio: 1`, `Importance: high`, `X-Priority: 1`): a proven `--prio`
mail bypasses `WARN_IN` and `HOLD` and goes straight into `PASS_FOLDER` at
once, marked important -- up to `[triage] PRIO_MAX` (1) per sender within
`[triage] PRIO_WINDOW` (1h), whatever the subject. Further `--prio` mails from
that sender (or repeats of an open problem) are never lost: they stay read in
`WARN_FOLDER` with the reason in `TRIAGE_LOG`, and one alert into
`PASS_FOLDER` names the broken sender and how many were held while other
senders still get through. Everything without `--prio` is judged by triage
alone.

- `[triage] WARN_FOLDER` (`.warn`) keeps every warning, read once judged --
  the folder for information: kept, never your attention.
- `[triage] PASS_FOLDER` (`Mine`, a folder name as `mailbox put` takes it,
  made and subscribed when missing) is the last resort: a warning naming an
  action only you can take, after its tool did everything it could itself.
  At most `[triage] PASS_BUDGET` (5) a day, whatever writes them: a warning,
  a `--prio` one, a test mail, my-mail's own alerts, watch's copy of a FAIL.
  The sixth that day stays unread in `.warn` (`KEPT`), and is not moved to
  `Mine` the next day. Each mail written there --
  a warning's copy, my-mail's own alert -- is stamped as `mailbox put`
  stamps (`My-Mail-ID`, `My-Mail-Sum`; deliver's `My-Mail-Account` kept).
- A report, a pace, a summary or a "still fine" is never mailed: it is shown
  when asked (`status`, a report verb). What never needs you is not sent.

Nothing goes into INBOX -- it is the mail sieve files nowhere else;
`PASS_FOLDER = INBOX` is refused (ERROR 290).
`deliver` files every mail carrying `X-My-Warn-Host:` into the warn folder
first and hands it to `[triage] WARN_IN` on its stdin, as deliver's user (e.g.
`my-ai warn-in`, on its SESSION_HOST: an item for the session of the tool
that warned -- my-ai's README, "A warn-mail becomes its tool's item:
warn-in"; empty: none) -- unless it is a pair's recovery (below), which
needs nobody and goes straight to triage. Exit 0 is `TAKEN`; exit 3 (not taken: my-ai's own
warnings, a heartbeat, a tool with no session) and any failure (said in
`DELIVER_LOG`) leave it to triage. Then the rules in `triage_rules.py`
judge it -- the first that answers decides:

| Verdict | Means | The mail |
|---|---|---|
| `TAKEN` | `WARN_IN` took it: its tool's session handles it | read in `.warn`; not counted in `triage status` |
| `ACK`  | a rule proves it harmless, or you have it already | read in `.warn` |
| `HOLD` | it waits for its recovery until a deadline | unread in `.warn`; at the deadline -> `PASS` |
| `PASS` | it needs you | read in `.warn`, a copy in `Mine`: `X-My-Mail-Triage: PASS <code> <reason>` |
| `KEPT` | it needs you, and today's `PASS_BUDGET` is used up (or `TRIAGE_LOG` cannot be read or updated) | unread in `.warn`; its problem not open, so the same again is judged anew |

Unread in `.warn` means held or kept. The budget is counted from
`TRIAGE_LOG`'s `PASS` lines of the day; a log that cannot be read or updated
keeps the mail unread in `.warn` so `Mine` stays within the budget, said in
`DELIVER_LOG`. No rule, a rule that fails, an unreadable
state, an unproven sender: `PASS`.
A warning's origin is proven by the receiving server's own (topmost)
`Authentication-Results:` -- its id `AUTHSERV_ID`, `dkim=pass` for
`[relay] DKIM_DOMAIN` -- or, delivered locally, by every `Received:` being
the mailbox host's.

| Code | Matches | Verdict |
|---|---|---|
| R001 | origin not proven | PASS |
| R002 | `[<host>] [heartbeat]`, the host in `HEARTBEAT_HOSTS` | ACK; counted for the day it was queued |
| R003 | a heartbeat from a host not in `HEARTBEAT_HOSTS` | PASS |
| R006 | a test mail | PASS, every one (it must be seen to arrive), within `PASS_BUDGET` |
| R009 | a proven `--prio` mail (`X-My-Warn-Prio: 1`) | PASS at once (marked important) up to `PRIO_MAX` per sender in `PRIO_WINDOW` and not an open repeat; else ACK (kept in `WARN_FOLDER`, one broken-sender alert) |
| R008 | a state documented: dnf-automatic's `update report`, aide's `now in the baseline` | ACK |
| R005 | a pair's RECOVERY (below), from the same sender | ACK; its problem, held: ACK too; passed: its copy in `Mine` marked read |
| R007 | the same PROBLEM again while it is held, or passed less than `REPEAT_WINDOW` ago | ACK -- you have it |
| R004 | a pair's PROBLEM | HOLD `FLAP_WINDOW` for its recovery |
| R999 | anything else | PASS |

A problem is known by its sender and what failed -- for a pair, what its
pattern names; else its subject with the digits and the flood guard's `(+N
more)` taken out. One PASSed is OPEN until its recovery arrives; after
`REPEAT_WINDOW` (24h) the same again is shown again, once. The pairs
(`PAIRS`):

| Problem | Recovery |
|---|---|
| `<t> unreachable since HH:MM` (my-send-ip) | `<t> back, down ...` |
| `my-rollout <h>: the <x>[ of <dir>] failed`, `... STILL failing` | `my-rollout <h>: the <x> works again` |
| `my-mail: <piece> FAIL`, `WARN`, `still ...`, `flapping`, `calm again, FAIL` | `my-mail: <piece> ok again`, `calm again, ok` |
| `<h>: <x> -- ...` | `<h>: RESOLVED: <x>` |

Teaching triage something is a new rule in `triage_rules.py` plus its test
(`my-mail --run-tests R005`; a guard fails a rule without one), released
through the suite like any code. The job `my-mail triage` (every
`TRIAGE_INTERVAL`, as `LOCAL_USER`, installed by `--install-mailhost`)
releases held warnings at their deadline into `Mine` (one gone from `.warn`:
its hold just ends) and, after `HEARTBEAT_DEADLINE`,
writes one alert into `Mine` naming the hosts with no heartbeat that day
("any host": getmail may be down) -- straight into the maildir, past
postfix and the relay. `my-mail triage status` shows the days:

    DAY         VERDICT        hub    laptop vps    ack hold kept pass/budget  LAST RUN
    2026-10-31  WAIT           09:00  --     09:01    3    1    0         0/5  10:05
    2026-10-29  MISSING laptop 09:00  --     09:00    4    0    3         5/5  23:55

A host cell is when its heartbeat arrived (`late`: queued that day, arrived
later); the verdict is derived from the cells, and one they contradict is
refused. `PARTIAL`: triage began after that day's `HEARTBEAT_HOUR`, so it
cannot know whose heartbeat came -- nothing missing is alerted for it. Every decision is one line in `TRIAGE_LOG`.

`my-mail status`'s `triage` row counts the `PASS` and `KEPT` lines of `TRIAGE_LOG`,
today and yesterday, by the day the mail reached `Mine` (a held warning
released after midnight counts there; `triage status` counts it for the day
it arrived). A day with mails kept over `PASS_BUDGET` WARNs, ranking the three
senders with the most passed and kept on such days. A sender is
identified by the host and the subject's first word.

    triage WARN today 4/5, yesterday 5/5 (+5 kept) into Mine [.../triage.log]
      -- over PASS_BUDGET, kept unread in .warn; most: host my-ai 7, host cellar 2, relay aide 1

The fix is in those senders: a rule that ACKs what is harmless, or the tool
not sending it -- never a digest mail.

## SIEVE (the mailbox host)

Your mail is filed by Sieve on two servers: hub's dovecot (mail that
`my-mail deliver` hands to dovecot-lda) and mailbox.org (mail before hub
fetches it -- the fwd@site.example forward lives there).
Each server's script has a RECORD, `<SERVER>.sieve` in `[sieve] RECORDS`
(`{{data}}/<you>/my-mail/sieve-records` by default), committed in its git work
tree: every version a server ran is in git.

    my-mail sieve                 every server: its record, the active script,
                                  and whether record and server agree
    my-mail sieve cat [<SERVER>]  the record on stdout, as it is
    my-mail sieve edit [<SERVER>] your $EDITOR on the record; saved only when
                                  the server's check passes (CHECKSCRIPT; sievec for a FILE)
    my-mail sieve push [<SERVER>] the record -> the server; asks first
    my-mail sieve pull [<SERVER>] the server's script -> the record; asks first

In `[d]iff` the server's script is on the left, read-only, and the record on
the right, each under a first line saying which it is (`#### my-mail diff --
LEFT: ...`; never saved, taken out again) and each window's status line naming
its file (`<SERVER>.SERVER-<SCRIPT>`, `<SERVER>.RECORD`). In push, what you
write on the record side is kept:
checked and saved as an edit (a check that refuses it leaves it for `sieve
edit`); in pull, the record side is read-only too.

Without `<SERVER>`: `[sieve] DEFAULT_SERVER`. Runs as you, never as root,
on the mailbox host (the records are there); on another host the
same command runs there through `ssh -t`, as `find -i` does (FIND, SHOW,
SAVE), so `my-mail sieve edit hub` on laptop opens your editor on hub. Exit: the table
0 all in sync, 1 one differs, 2 a server not reached; push and pull 0 done
or nothing to do, 1 refused or not done; cat 0 shown, 1 no record; 2 a near-miss -- `sieve get`
(fetch, refresh, load, dl, download) is answered with `sieve pull`, `sieve
upload` (put, send, up) with `sieve push`, a server where the verb goes
(`sieve mailbox.org`) with `sieve cat mailbox.org`, nothing done -- or misuse; Ctrl-C
130, its one line naming the phase (`at the push question, nothing uploaded`).

    $ my-mail sieve
    SERVER       RECORD                                               ACTIVE     STATUS
    hub          /var/db/you/my-mail/sieve-records/hub.sieve          hub.sieve  in sync
    mailbox.org  /var/db/you/my-mail/sieve-records/mailbox.org.sieve  kp         server changed [+3 -0 lines] -- my-mail sieve pull mailbox.org

What the table says. my-mail remembers each script's sum at the last push
or pull (`[warn] QUEUE_DIR`'s `sieve.state`), so it tells WHICH side
changed: `in sync`, `record changed` (push it), `server changed` (pull it --
someone edited it in the web interface), `both changed` (push: [d]iff,
[e]dit to merge, [y]es), `no record` (pull), `not on the server` (push);
`[not committed]` while a saved record waits for its commit; `cannot ask:`
and why, for a server not reached. One script per server: `SCRIPT`, else
the active one; `-V` names the others, which are never touched.

push and pull ask with my-term's keys: push `[y]es [d]iff [e]dit
[w]rite send [b]ack [Q] cancel`, pull the same without [e]dit; [d]iff is
vimdiff, [Q] in an [e]dit ends the push too. [w]rite, here and at `dns`'s
question, takes a note and asks again; send [b]ack returns the question with
your words and ends it as [Q] does (`[questions]`: where they go). A pull
with no record yet just saves.
Without a terminal both show the difference and change nothing (exit 1);
--force acts without asking. One rule protects the server: push never
replaces a server script you have not seen -- it must be the one last
pulled or pushed, or shown by [d]iff in this run; --force included: it
is refused there, naming `my-mail sieve pull <SERVER>`. So the first push to a
server needs a pull first. push checks the record on the server again,
uploads only while the server still holds the script it showed you, makes
it active and reads it back: `[OK, read back: same sum]`, else an error.

    $ my-mail sieve push mailbox.org
    mailbox.org: the record differs from the server's 'kp' [+4 -1 lines]
    mailbox.org: push the record to the server's 'kp'?
    [y]es [d]iff [e]dit [w]rite send [b]ack [Q] cancel: y
     >>> CHECKSCRIPT kp (2 188 bytes) on imap.mailbox.org:4190 [OK]
     >>> PUTSCRIPT kp, SETACTIVE kp
    mailbox.org: kp uploaded and active [OK, read back: same sum]

edit checks on the script's own server, never another's (a local sievec
accepts `vnd.dovecot.*`, which mailbox.org lacks): CHECKSCRIPT there, or for
a FILE this host's sievec (`[sieve] SIEVEC`) with the dovecot config you can
read, `dovecot-my-mail-user.conf`. A failing check saves nothing; your edit
stays in the stage (`<SERVER>.sieve.edit`) and the next edit goes on from it.

Saving a record (edit, pull) commits it into RECORDS, a git work tree.
With `[sieve] HELPER_INPUT` empty (the default) RECORDS is yours: my-mail
writes the record there and commits it, that file alone, as you -- a
RECORDS that does not exist yet it makes (0700) and `git init`s, saying
so; an existing folder that is no work tree of its own it leaves alone
(ERROR 346). With HELPER_INPUT set, RECORDS is the helper's (root's, say)
and the helper commits it (CONTRACTS, the sieve commit helper); my-mail
waits up to `[sieve] COMMIT_WAIT` for its answer, and `my-mail sieve` shows
`not committed` while none came. my-mail never pushes RECORDS: its tree's
own publishing does.

A ManageSieve server is always reached over TLS: STARTTLS (a server that
offers none is refused before any login), the certificate's chain verified
with the system's CAs and its name checked against `TLS_NAME` (`HOST` when
the key is not there; set empty: the chain only), then AUTHENTICATE PLAIN as
the `ACCOUNT`'s `LOGIN` with the password of your copy (ACCOUNTS) -- held in
memory, never on a command line, in an output or in a file of sieve's.
`--install-mailhost` writes the Little Snitch rules for each `PORT`: my-mail's
python3 to any host on it, for anyone -- not to the `HOST`, since Little
Snitch names a connection by its own lookup (posteo.de's as posteo.org)
and a host rule would leave the login at an alert. A FILE needs none.

Every rule my-mail writes for its python3 (sieve, send, the `dovecot` row)
comes as a pair: python3's own, for a job or a login shell, and one for any
program via python3, for a run in Terminal (`my-rollout go`), which Little
Snitch calls "Terminal via Python": python3 is unsigned, so Terminal's own
rule for any via-program does not cover it.

Rules that must hold, whatever you write:
- mailbox.org's script holds only what must happen THERE, before hub
  fetches (the fwd@site.example forward); all filing is hub.sieve's. Nothing in it
  moves mail out of INBOX: hub fetches only INBOX by POP3, and a heartbeat
  filed away is reported missing by triage the same day;
- pipe/filter/execute (DOVECOT, extprograms) work in hub.sieve only.

Config:

    [sieve]
    DEFAULT_SERVER = hub
    RECORDS        = {{data}}/{{user}}/my-mail/sieve-records
    COMMIT_WAIT    = 30s
    HELPER_INPUT   =                   # empty: my-mail commits RECORDS itself
    SIEVEC         = /opt/homebrew/bin/sievec
    SIEVE_TEST     = /opt/homebrew/bin/sieve-test   # mailbox merge --sieve
    [sieve:hub]                   # one section per server
    FILE     = ~/sieve/hub.sieve  # no HOST: this host's dovecot reads the file
                                  # ([dovecot] points its sieve plugin at it);
                                  # checked by its own sievec -- no listener, no login
    [sieve:mailbox.org]
    HOST     = imap.mailbox.org
    PORT     = 4190
    ACCOUNT  = MAIN               # the mailbox.org login ([account:MAIN])
    SCRIPT   =                    # empty: the active one
    TLS_NAME =                    # (not set: HOST)

A FILE section takes no other key; a server section's keys are exactly
`HOST`, `PORT`, `ACCOUNT`, `SCRIPT`, `TLS_NAME` -- anything else is an error
naming the section.

IDEA, not built -- hub.sieve from any machine on the LAN (198.51.100.0/24),
with any ManageSieve client (Thunderbird's sieve add-on, say), not only
from a Mac with my-mail:
- dovecot serves ManageSieve: `protocols = imap sieve`, port 4190 on
  198.51.100.252 (the LAN address IMAP listens on), the IMAP login `me`
  and the same certificate;
- Little Snitch on hub: an incoming rule for dovecot (unsigned) on tcp/4190
  from 198.51.100.0/24, written by `--install-mailhost`;
- `[sieve:hub]` becomes `HOST = 198.51.100.252`, `PORT = 4190` instead of
  `FILE` -- the path mailbox.org's server already takes;
- an edit made in another client bypasses the record: `my-mail sieve` shows
  hub as differing and `sieve pull hub` records it, as for an edit in
  mailbox.org's web interface.

hub's MDA. `[mailhost] MDA` names what deliver hands mail to. With
dovecot-lda, hub.sieve files it; its log is `[watch] MDA_LOG`, whose error
lines (dovecot-lda's `: Error:`, `: Fatal:`, `: Panic:`) the `fetch log`
row reports as it reported procmail's.

## MONITORING

`my-mail status` shows every piece of this host's mail path, one line each with
the raw value its verdict was read from, the worst first; it exits 1 when one
FAILs. `my-mail watch` -- the job, run as root every `WATCH_INTERVAL` (a
LaunchDaemon on a Mac, a cron.d line elsewhere, `--install-host`; 1 h, 1 min
on the mailbox host in its local config) -- judges the same pieces and mails a change of state once 2
runs agree, again daily while it lasts, and once when it is ok again, with
how long it lasted:

    [hub] my-mail: fetch FAIL -- MAIN: not fetched in getmail's last 2 runs -- getmail.err 12:48: ...
    [hub] my-mail: fetch ok again [FAIL 12:48-19:53, 7h5m]

Two pieces judge only what is new since the last run -- `fetch log` and
`duplicates`: what one run shows may never show again, so their fault is
mailed at first sight, and its end is not mailed. A loop goes on being seen,
counted from its first fetch:

    [hub] my-mail: fetch log FAIL -- refetch loop: 13 message(s) fetched again, UID58734 x1892 since 12:48 [getmail.log]

A change taken without a mail (another host reports it, or the relay was
down) stays unmailed, and so does its end. A piece that changes more than 4
times a day sends one "flapping" mail, then none until its level has held
for an hour -- then that level, once; while it flaps at WARN or FAIL it is
said again once a day, while it is ok nothing is. Watch's mails skip the flood guard --
these rules are their damping; a run that breaks warns about itself under the
flood guard, one subject, so a fault on every run is one mail. On the mailbox
host a FAIL goes through the relay only (`X-My-Warn-Via: relay`, kept on
every retry, holding back only other such mails while the relay is down) AND
straight into `[triage] PASS_FOLDER` (over `PASS_BUDGET`: unread in
`WARN_FOLDER`), given to `LOCAL_USER`: the broken path never carries
the only copy. Its state is one file per host, `WATCH_STATE` (0640, group
`STATE_GROUP`), written before anything is sent; `status` as a user shows the
rows only root can judge from it, with their time (`[watch 14:02]`). The
relay's rows read what the relay transport recorded, and nothing
connects: `relay` its last tick of `REMOTE` (`last REMOTE`: ok, WARN, FAIL or
STALE, the line as the raw value; a FAIL the relay's answer in `last mail` is
newer than reads ok, by that answer's time), `heartbeats` and `watchers` slot mail's
last answer (`last mail`), each age taken again from its time -- `watchers` opens
with that answer's age and says each host's line as how much older it was (`the
relay's last mail answer, 1h46m ago: hub 0m before it, its own watch FAIL`); `probe` is the
one call that asks now (`run mail status`). Each run of `watch` ends by
leaving the relay its line -- host, worst verdict, interval, time -- with
`put mail watch`, carried by the next tick (on the relay written straight
into `SERVER_STATE_DIR`). Each fault is mailed by one host only, the one in
"Alerted by"; the others show it.

On the mailbox host `watch` also cleans up after getmail: a run killed while it
writes its list of fetched mails leaves `oldmail-*.tmp.<pid>` beside
`GETMAIL_RCS`, and a later run given the same pid cannot create its own
(`operation error during quit ... File exists`). Each such file whose pid runs no more
goes to `LOCAL_USER`'s Trash (`[watch] TRASH`), named on stderr; a move that
fails is a WARNING, which the `jobs` row shows.

| Piece | Alerted by | FAIL / WARN when |
|---|---|---|
| `relay` | the mailbox host | the relay transport's last tick of `REMOTE` is FAIL with no newer answer of the relay, or STALE (WARN: a message failed) |
| `queue` | every host, while the relay answers | warnings waiting longer than `QUEUE_WARN` (WARN) |
| `flood guard` | nobody (shown) | repeats held back (WARN) |
| `jobs` | every host | a my-mail job, a `JOBS_EXTRA` job or the postfix master not loaded; a job whose run counter has not moved within max(2 x its interval, 2 x `WATCH_INTERVAL`); the non-zero exit code of getmail's job, the archive's or a `:exit` one (getmail's 127 is shown only: a run failed for an account or a message, which `fetch` and `fetch log` judge); WARN: a WARNING, ERROR or Traceback line a my-mail job wrote to `JOBS_ERR` since the last watch (except transient relay-unreachable lines kept in the queue, rc 255 / 124, which `relay` and `queue` judge); as a user who cannot read a `JOBS_ERR` file, it is named beside watch's last verdict (WARN until watch has one) |
| `accounts` | every host with the secrets repository and `[account:*]` | a program account with no password in the record (FAIL); a copy on this host that differs from what the record makes of it, missing, not its user's or not 0600 (WARN) -- root only, as you watch's verdict (ACCOUNTS) |
| `heartbeats` | the mailbox host | a host's heartbeat older than `HEARTBEAT_MAX_AGE` |
| `watchers` | the mailbox host; the relay for the mailbox host's | a `WATCHED_HOSTS` host with no watch line, or one older than 3 x the interval it states (its line rides the next tick); this host's own missing line on its first watch run is none yet, no fault (a run reports after it judges); another host's own FAIL is shown, never this row's level |
| `handler` | the mailbox host | the relay's copy line: slot mail's handler at another build than root's jobs' copy, or root's jobs running the handler itself (FAIL, both versions); no copy recorded, or a record with no copy line (WARN) |
| `relay-postfix` | the relay | mail deferred longer than `DEFER_WARN` (`postqueue -j`; `accept` exits 0 once postfix has it); mail bounced since the last watch (`JOURNALCTL -u postfix`) |
| `fetch` | the mailbox host | getmail's last run older than `FETCH_MAX_AGE`; an account not fetched in getmail's last 2 runs (the last may still be going; judged once getmail.out holds 2 runs): no `retrieved` line, or `0 retrieved, 0 skipped` while `GETMAIL_ERR`, written within `FETCH_MAX_AGE` of the last run, names it; WARN: an rc file that differs from what `--install-mailhost` writes from `[account:*]` (as a user who cannot read them, watch's verdict) |
| `fetch log` | the mailbox host | since the last watch: a getmail `Delivery error` naming no message, a refetch loop (a message failing again, or delivered twice; one deferred and delivered on getmail's next run is ok); WARN: an account retrieving more than `FETCH_MAX_BATCH` in one run, a `Retrieval error` or `Filter error` in `GETMAIL_ERR`, the MDA's error lines in `MDA_LOG` (procmail's own; dovecot-lda's `: Error:`, `: Fatal:`, `: Panic:` -- none from a delivery whose session logged its mail stored), new `DELIVER_LOG` lines except successful duplicate read-mark changes and `deferred:` lines (mail that stays put off is the `postfix` row's) |
| `duplicates` | the mailbox host | among the files new since the last watch (by the arrival time their name starts with: `deliver` dates a file back), more than `DUP_MAX` copies of one mail (its ID: `My-Mail-ID`, else the `Message-ID`'s hash, else of its date, sender, subject and body -- MAILBOX) in one folder |
| `maildir` | the mailbox host | procmail's `msg.*` files in a folder's root, where no client shows them; `MAIL_SPOOL` not empty |
| `postfix` | the mailbox host | a `[postfix]` key differs from `postconf -h`, or the virtual file from `LOCAL_DOMAINS`; `postfix check` fails; mail in the deferred or maildrop queue longer than `DEFER_WARN` (held or active mail is counted apart) |
| `local` | the mailbox host | the last `--test-mail` failed, or no successful test is within 2 x `TEST_INTERVAL` and the scheduled test is not waiting in my-load |
| `dovecot` | the mailbox host | FAIL on a refused TLS greeting, login, `SELECT INBOX` (`EXAMINE` for a read-only account) or flag STORE, and on no reply within 5 s. WARN on new error lines in dovecot's own logs, and when mailbox access cannot be checked, the served certificate ends within 14 days, the effective config differs from `[dovecot]`, or the password file differs from the record. See DOVECOT for the check and its accounts. |
| `dns` | the mailbox host | an account's server (from getmail's rc files) does not resolve |
| `space` | the mailbox host | the maildir's or the archive's volume over `SPACE_WARN` % (WARN) / `SPACE_FAIL` % (FAIL); WARN: the archive queue waiting longer than `QUEUE_WARN` while the archive is there |
| `logs` | the mailbox host | a mail log grew in a day more than `LOG_GROWTH` x its mean of the last 7 days, and more than 1 MB (WARN; learning while fewer than 3 days are known); `--install-mailhost` has newsyslog rotate them |
| `triage` | nobody (shown) | today or yesterday more mails needed you than `[triage] PASS_BUDGET` (WARN, naming the senders with most -- TRIAGE) |
| `copy-consumer` | the mailbox host | when `[mailhost] COPY_FROM` and `COPY_TO_FOLDER` are both set: `.scan-until` in `COPY_TO_FOLDER` (read as `LOCAL_USER` via `as_user`, private regular file, at most 64 bytes, no symlinks) is missing, invalid or expired (observer stopped completing scans) |

With no relay transport (`REMOTE_ACCESS` empty), relay, heartbeats,
watchers and handler read `ok no relay` and alert nobody.

Thresholds and paths are `[watch]` keys (`my-mail --create-config`); the
mailbox host's local config sets `DOVECONF`, `DOVECOT_NAME` and `JOBS_EXTRA`.
A failed `--test-mail` on the mailbox host mails nothing itself while watch
runs there (its `local` row is the one alert); with watch stopped, the
failure goes through the relay.

## MAILBOX

`my-mail mailbox <VERB>` works on mailboxes in both formats, recognised by
what they are: a maildir (`cur/` and `new/`), a maildir++ root (a maildir
holding `.Name` maildirs, as `~/.maildir`), an archive, an mbox (a file,
empty or starting `From `), or a directory of mbox files (Thunderbird's,
with its `X.sbd/` subfolders). MH is read, never written: an MH folder
(`.mh_sequences`, or numbered message files and nothing else) and an MH tree
(nmh's `~/Mail`: directories that are all MH folders) -- `convert` reads
them, `merge` takes an MH folder as a source, `find --in` searches them;
`duplicates` and `diff` refuse MH and name `convert`. Nothing needs root;
nothing leaves the host.

- **Where a mail starts in an mbox** -- at the file's first `From ` line, then
  at each one that is bare (Thunderbird's) or holds a date, AND has a header
  field on the next line. Any other line `From ...` is a body's (`From what I
  know, ...`, left unquoted by the program that wrote the file) and stays in
  its mail. The mail's date: the `From_` line's, else its Date header's, else
  the file's mtime.
- **The archive's one rule** (`archive_folder`, the same for `deliver`): the
  archive is a directory holding the maildirs `.INCOMING` and `.OUTGOING` (a
  stray non-dot `INCOMING/` beside them is no part of it). A mail goes to
  `.OUTGOING` when ANY of its `Delivered-To:` lines is one of the
  `[mailhost] OUTBOUND_BCC` addresses, else to
  `.INCOMING`. A merge into an archive is refused while no `OUTBOUND_BCC`
  is set -- every mail would land in `.INCOMING`.
- **The ID** -- which mail: `My-Mail-ID` when my-mail stamped it (`deliver`,
  `mailbox put`, a `PASS_FOLDER` mail, `mailbox stamp`), else
  12 hex of the lower-cased Message-ID's hash, read from the header alone;
  a mail with neither: of its Date, From, Subject and body as they are --
  the basis `deliver` stamps with, so the archive's stamps keep matching
  (an mbox copy whose body gained `>From ` quoting gets another ID; its sum
  still matches) -- the only case that reads the whole file.
  Never salted and never shorter: copies my-mail never writes (the
  provider's, an mbox backup, a client's IMAP copy) derive it again, and
  must agree. At 433k archived mails, 8 hex would give ~22 clashing pairs.
  Printed whole -- 12 hex, exactly the `My-Mail-ID` header, so it greps 1:1
  in the files -- and typed as any prefix of 4 hex or more. A mail is named
  by its file, `<ID>` (looked up in `LOCAL_USER`'s `MAILDIR`, every folder)
  or `<ID>:<MAILBOX>`; a prefix two mails (or two copies) share is an error
  listing each with its day, sender, subject and folder -- never a guess.
- **Folder names** -- a maildir++ folder is named without its leading dot,
  as dovecot names it (`.Mine.ich` is `Mine.ich`), the root `INBOX` -- in
  every verb.
- **The sum** -- are two copies IDENTICAL: 12 hex of the hash of the
  content normalised (LF line ends, no mbox `From_` line, one level of
  `>From ` quoting undone, without `My-Mail-*`, `Status`, `X-Status`,
  `X-UID`, `Content-Length`). Identical = the same ID and the same sum; it
  is computed only for a same-ID candidate. An mbox file written CRLF
  reads the same as an LF one.
- **`mailbox merge [--by-id] [--sieve] <SOURCE>... <TARGET> [go]`** -- copies into TARGET what
  it lacks: a mail already there identical is skipped, a same-ID one that
  differs is copied and named. `--by-id`: the ID alone is enough -- for an
  old getmail copy holding a mail fetched again and again, each fetch with
  its own `Received:` line, which would otherwise all differ and all be
  copied. An archive target gets each mail sorted by
  the rule, any other mailbox all of them (an absent one is created: a
  maildir with a trailing `/`, else an mbox). `--sieve` (a maildir++ root,
  a live `~/.maildir`): each mail goes where `[sieve] DEFAULT_SERVER`'s
  FILE script stores it -- `[sieve] SIEVE_TEST` asked, with the same dovecot
  config as `SIEVEC` -- its `addflag`s added; a mail the script discards
  is copied nowhere and counted as such. Each copy is dated when its
  provider received it (the `Received:` line below getmail's, as `deliver`
  dates late mail), else by its newest `Received:` line -- without one, its
  `Date:` -- where the source's date is later, else by the source's date: a
  file time is often a later fetch's or an import's, not the mail's own.
  Maildir copies go into `cur/`
  with their `:2,<flags>` and that date as mtime -- dovecot's received date,
  the one a mail client shows; mbox copies carry
  `Status:`/`X-Status:` and the date in the `From_` line; an mbox target is
  locked (fcntl + dotlock) while written. The plain run counts; `go`, the
  last word, copies. Copies into the configured `ARCHIVE` are added to
  `deliver`'s `archived-ids` index. For an archive, "already there" means
  anywhere in it; for a maildir++ root or a `.Name` folder of one (a live
  `~/.maildir`), anywhere in that root, its `.Trash` too -- so a mail triage
  filed away is not copied back. A `.Name` folder merge makes is made as
  dovecot's (`maildirfolder`) and subscribed, as `put` does; `-V` names each
  copy (`copied <ID> -> <folder>`). The sources are never touched; an interrupted run is run
  again: nothing is doubled. A source is offered for trash only when merge
  read all of it: a maildir++ root's `.Name` folders, and whatever an
  archive holds besides `.INCOMING`/`.OUTGOING` (a stray `INCOMING/`, a
  `.INCOMING.Trash`), are named as left out -- merge each on its own. A
  source that is, or holds, the target is refused.

      $ my-mail mailbox merge ~/.maildir_backup.MAIN ~/.maildir_backup.bob /backup/mail/archive
      /backup/mail/archive: an archive (.INCOMING + .OUTGOING) -- sorted by the rule
      ~/.maildir_backup.MAIN    45 823 mails: 45 811 -> INCOMING, 12 -> OUTGOING; 19 374 already in the archive; 2 differ -- to copy: 7c01aa3e5d10, e93f10b2c447
      ~/.maildir_backup.bob   2 936 mails: 2 936 -> INCOMING; 0 already in the archive
      nothing copied -- my-mail mailbox merge ... go copies 29 385

      $ my-mail mailbox merge ~/.maildir_backup.MAIN ~/.maildir_backup.bob /backup/mail/archive go
      ...
       >>> 29 385 copied [INCOMING +29 373, OUTGOING +12]; archive now 422 412 [= 393 027 + 29 385]
      the sources are untouched -- when you are sure: trash ~/.maildir_backup.MAIN ~/.maildir_backup.bob

      $ my-mail mailbox merge --by-id --sieve ~/.maildir_backup.MAIN ~/.maildir
      ~/.maildir: a maildir++ root -- filed as ~/sieve/hub.sieve files it; already there: anywhere in the root
      ~/.maildir_backup.MAIN    2 000 mails; 1 795 already there; to copy: 120 -> INBOX, 60 -> Mine.abos, 20 -> Junk; 5 kept nowhere by the sieve
      nothing copied -- my-mail mailbox merge ... go copies 200

- **`mailbox merge --restore <SOURCE>... [go]`** -- on the mailbox host, as
  `LOCAL_USER`: each SOURCE's mails into the archive AND the live maildir
  (`MAILDIR`), each given what it lacks by ID, as `locate` counts it: already
  there is anywhere in it, `.Trash` too. There is no TARGET. A received mail
  goes to the archive folder the rule gives it and into the live folders
  `--sieve` files it in; a mail the script discards goes into the archive
  only. A mail of a Sent folder (`Sent`, `Sent Items`, `Sent Messages`,
  `Sent Mail`, `sent-mail`, `Gesendet`, `Envoyés`, an archive's `.OUTGOING`,
  and subfolders beneath them, in any case) goes to
  `.OUTGOING` and to the one live folder dovecot marks `\Sent` -- none, or
  more than one, is refused. The same ID in two sources is copied once, from
  the first source given. Each copy is stamped (`My-Mail-ID`, `My-Mail-Sum`),
  its flags kept, dated as `merge` dates it; a copy in the live
  maildir is marked read besides, whatever the source says, so that old mail
  never shows among the new -- the archive's copy stays unread where the source
  is. Spam an earlier server marked goes to the folder your Sieve script gives
  it: test that server's own header there (`X-Spam-My-Flag`, say, beside
  `X-Spam-Flag`), before the restore. A source in the archive or the live
  maildir is refused: a source is an old store, never a destination. The plain
  run counts, `go` streams copies in batches of 500
  (never holding mail headers in memory; one compact integer ID table uses
  ~80-120 MB for a million unique IDs across archive, live and sources,
  keeping a large restore well under 500 MB resident); a run stopped halfway --
  even between a mail's archive copy and its live one -- is finished by the
  same command again. The sources are never touched, and no trash is
  offered.

      $ my-mail mailbox merge --restore /scratch/old/Inbox /scratch/old/Sent
      archive: 45 to copy [INCOMING 20, OUTGOING 25], 115 already there
      live: 35 to copy [Mine.commercial 12, INBOX 3, Sent 20], 120 already there, 2 discarded by Sieve (archive only)
      same ID in two sources: 3, copied once, from /scratch/old/Inbox
      nothing copied -- my-mail mailbox merge --restore ... go copies 80
      $ my-mail mailbox merge --restore /scratch/old/Inbox /scratch/old/Sent go
      ...
       >>> archive: 45 copied [INCOMING +20, OUTGOING +25]; archive now 10 045 [= 10 000 + 45]
       >>> live: 35 copied [Mine.commercial +12, INBOX +3, Sent +20]
      the sources are untouched

- **`mailbox convert [-R] <SOURCE> <TARGET>`** -- mbox to maildir, maildir
  to mbox, or an MH folder to either (an mbox by default), 1:1 (no sorting,
  no de-duplication), flags and dates kept (the stdlib's mapping: maildir
  `S R F T` <-> mbox `R A F D`; MH: not in the `unseen` sequence is seen,
  `replied` answered, `flagged` flagged; the date is the Date header, else
  the file's mtime). TARGET is new -- it takes the other format, a trailing
  `/` names a maildir -- or empty; written as a temp sibling and renamed at
  the end. A target holding mail, or the same format on both sides, is
  refused with the `merge` to use. An MH folder's messages are its numbered
  files in number order; `,3` (removed by MH) is not converted.
  `-R` converts a whole MH tree into a NEW tree: Thunderbird's layout
  (`Name` an mbox file per folder -- an empty one for a folder without
  mail -- and its subfolders in `Name.sbd/`) or, with a trailing `/`, a
  maildir++ root (`.a.b` folders). The root's own mail is `INBOX` (the
  maildir++ root itself). The target is absent or an empty directory, and
  not inside the source; a folder name with a `.` is refused for maildir++,
  as is root mail beside a folder `inbox` for the mbox tree (one file where
  case is ignored). This replaces my-mh2mbox: no nmh, no `packf`.

      $ my-mail mailbox convert /var/mail/old.mbox ~/Mail/old/
      /var/mail/old.mbox: mbox, 1 204 mails -> ~/Mail/old/: new maildir
      converted 1 204 [= 1 204 read; flags kept: 1 180 seen, 37 answered, 5 flagged]
      $ my-mail mailbox convert -R ~/Mail ~/mbox
      ~/Mail: mh-dir, 12 folders, 8 311 mails -> ~/mbox: new mbox-dir
      converted 8 311 in 12 folders [= 8 311 read; flags kept: 8 290 seen, 412 answered, 9 flagged]

- **`mailbox move <STORE> <TARGET>`** -- on the mailbox host, as STORE's
  owner: a mail store that is a directory (a maildir, a maildir++ root, an
  archive, an mbox or MH tree) to a new place, on another volume too. It is
  copied into a temp sibling of TARGET (modes, dates, hard links and symlinks
  kept; the group and any ACL are the new place's), compared with the store
  by name, mode, size and date, and renamed; a store written to meanwhile is
  not moved (353). The old copy is kept as `,<name>.old` beside its old
  place (`.maildir` -> `,maildir.old`), and **its removal is filed**: `[move]
  REMOVAL_TASK` adds a task naming the path, the host, the user and the
  `trash` command (CONTRACTS). Without a REMOVAL_TASK, or when it fails
  (exit 1), a warning says that no task removes the copy. The same command
  again goes on where a stopped run ended and files a removal not filed yet,
  never a second one: `,my-mail-moved` in the old copy holds the answer.
  For the store in use -- `[mailhost] MAILDIR` or `ARCHIVE` -- in this order:
  hold delivery and dovecot, set the key to TARGET, `mailbox move`,
  `--install-mailhost go`, release them; while the key names STORE it is
  refused (351). Within one volume a plain `mv` copies nothing.

      $ my-mail mailbox move ~/.maildir /Volumes/Data/.maildir
      ~/.maildir: maildir++, 194 000 files -> /Volumes/Data/.maildir
      moved: /Volumes/Data/.maildir [= ~/.maildir, compared: every name, mode, size and date]
      old copy: ~/,maildir.old (194 000 files, 19.0G) -- its removal is filed: >>> task Q added [rc 0]

- **`mailbox duplicates [-R] [--by-id] [--rm] <FOLDER>...`** -- the same
  mail more than once WITHIN a folder, each folder on its own. `-R`: in
  maildir++ a root means every folder, a `.Name` folder itself and its
  `.Name.*` siblings; an archive its folders; an mbox its `X.sbd/` tree.
  Same-ID copies that differ are counted in COPIES and kept; `--by-id`
  takes the ID alone. `--rm` keeps the OLDEST copy (maildir: the delivery
  time in the file name, else the mtime; mbox: the first) and moves the
  others -- never deleted -- to the root's `.Trash` (maildir++), a sibling
  `<name>.Trash` maildir, or `<name>.removed` beside an mbox; those are not
  looked into by `-R`, and `--rm` named on one says so and leaves it.

      $ my-mail mailbox duplicates -R ~/.maildir
      ID             DATE              FROM                  SUBJECT               FOLDER    COPIES
      3fa9c2e81b04   2026-10-03 09:12  noreply@mailbox.org   Your invoice 2026-10  Mine.ich  3 (1 differ)
      41 mails with extra copies [44 extra copies in 6 of 37 folders; 1 same-ID copy differs, kept] -- --rm removes the 44
      $ my-mail mailbox duplicates -R --rm ~/.maildir
      ...
       >>> 44 removed -> ~/.maildir/.Trash [6 folders]

- **`mailbox diff [-R] [--by-id] [--rm-duplicates source|target] <A> <B>`**
  -- two mails: header and text lines, then each attachment by name, after
  normalising; two folders: paired by ID (`-R`: subfolders paired by name, a
  folder on one side reported). `--rm-duplicates` moves the identical mails
  of that side away, as `--rm` does (refused for a folder against itself).
  Exit 0 the same, 1 they differ, 2 trouble; the config is read only for an
  `<ID>`.

      $ my-mail mailbox diff ~/.maildir_backup.MAIN /backup/mail/archive/INCOMING
      identical: 19 374
      only in ~/.maildir_backup.MAIN: 26 447
      only in /backup/mail/archive/INCOMING: 0
      differ: 2   -- 7c01aa3e5d10, e93f10b2c447 (my-mail mailbox diff <ID>:~/.maildir_backup.MAIN <ID>:/backup/mail/archive/INCOMING for each)

      $ my-mail mailbox diff 7c01aa:~/.maildir_backup.MAIN 7c01aa:/backup/mail/archive/INCOMING
      --- headers/body: +1 -0 ±0
      +X-Spam-Flag: NO
      attachment Rechnung.pdf  size 48 211 / 48 211  diff=no
      differ [sum 1d0e3a77c2b9 / 5c80f4e1a6d3]

- **`mailbox put <FOLDER>`** -- on the mailbox host, as `LOCAL_USER`: one
  mail on stdin into that folder of `MAILDIR` -- its full name, `/` between
  the levels (`ai`, `Mine/ai`: the maildir++ folders `.ai`, `.Mine.ai`). The
  mail is stamped `My-Mail-ID` and `My-Mail-Sum` (no `My-Mail-Account`: it
  came from no account), written into `tmp/` and renamed into `new/`, so it
  arrives unread. A missing folder is made (`cur/ new/ tmp/`,
  `maildirfolder`) and added to dovecot's `subscriptions` file, so a mail
  client shows it -- under dovecot's own lock, only when its line is
  missing. A mail put into the folder before is not stored again: its ID
  is in the file name `put` gives it, so the check lists the folder and
  reads no mail -- seconds on a loaded disk, whatever the folder's size (a
  same-ID mail that reached the folder another way, an IMAP copy, is not
  seen). Never archived, never triaged. Elsewhere it is refused with the
  ssh line that runs it on the mailbox host; as another user too (what root
  writes would be root's in your maildir). Exit 0 stored or already there,
  2 refused (an empty stdin, one without a header block). It only adds, so
  it takes no `go`.

      $ my-mail mailbox put Mine/ai < item.eml
      stored in Mine/ai: 3fa9c2e81b04
      $ my-mail mailbox put Mine/ai < item.eml
      already in Mine/ai: 3fa9c2e81b04

- **`mailbox seen <FOLDER> <ID>...`** and **`mailbox rm <FOLDER> <ID>...`**
  -- on the mailbox host, as `LOCAL_USER`, mark mail read or move it to
  Trash through dovecot. An ID is the ID `find` prints (at least four hex
  digits), or the mail's Message-ID in angle brackets. Already read or absent
  is done; exit 0, or 2 on trouble. Removal keeps the mail in Trash and
  takes no `go`. One call asks dovecot once, for the headers it keeps cached
  (My-Mail-ID, Message-ID; Message-IDs alone: by search), never every mail's
  whole header; calls run one at a time, a further one says that it waits. A
  running `merge --restore` holds none up.
- **`mailbox seen-duplicates [go]`** lists unread copies that have a read
  twin in the same live Dovecot folder. `go` marks those copies read by UID
  and logs the count in `DELIVER_LOG`. Dovecot supplies the read marks and
  cached Message-IDs. The command reads full content only for IDs shared
  by read and unread copies. It ignores my-mail stamps and getmail's
  outer transport headers when checking content. `--install-mailhost go`
  installs the daily 19:00 check. The same check runs for the new copy
  when `deliver` refetches a mail, after the usual filing, and logs each
  read-mark change.
- **`mailbox redate [--since <D>] [go]`** -- on the mailbox host, as
  `LOCAL_USER`: the mails stored later than their provider received them
  (fetched late, before `deliver` kept that time) are listed per folder;
  `go` dates them as `deliver` does now. `--since D` reads only the mails
  that arrived from D on (D: `2026-12-14`, `2026-12-14_1012` or `1012`,
  today); without it every mail is read. A client that cached the old date
  shows the new one once it reads the folder again (Mail: Mailbox >
  Rebuild). A second run finds nothing.

      $ my-mail mailbox redate --since 2026-12-14
      Mine.commercial: 1 mail(s) stored later than received (received 2026-12-10 22:12 .. 2026-12-10 22:12)
      1 of 2 mail(s) read stored later than received -- 'go' (the last word) dates them

- **`mailbox stamp [--in archive|maildir] [--since <D>|last] [--max-time <DURATION>] [go]`** -- on the mailbox host, as
  `LOCAL_USER`: the mails of `MAILDIR` and of the archive (`[account:archive]
  DOVECOT_MAIL`) without a My-Mail-ID are listed per folder; `go` writes
  each again with the ID `find` derives for it and its My-Mail-Sum on top,
  its flags, keywords and received date kept, and expunges the old one
  through dovecot, each one a line in `STAMP_LOG`. From then on every mail
  carries its ID, and dovecot answers it from its cache. A client sees each
  stamped mail as a new one (a new UID). A mail changed meanwhile (a draft
  saved again), or that arrived less than `STAMP_SETTLE` ago (a draft its
  client may still save), is left for a later run; a run stopped midway is
  run again, and a copy it wrote is used, never a second one. Use
  `--in archive` or `--in maildir` to stamp just that store. An explicit
  store must be configured and present. A line says how far a folder got each minute of reading and
  every 200 mails stamped (a long run is never silent). `--since D` works as in `redate`.
  The combined run's `--since last` reads from where the last
  `--since last go` that left nothing behind stopped (`QUEUE_DIR/stamp.state`;
  none yet: `STAMP_INTERVAL` + `STAMP_SETTLE` back). A second run finds
  nothing. A run that makes no progress for `STAMP_STUCK_AFTER` (10m, reset
  by each folder listed, mail read or copy written), or whose call into a
  hung volume is broken off once the hang is cleared, ends itself, exit 1
  (ERROR 362), leaving `stamp.state` untouched so the next run picks up
  where it stopped. Copies outside my-mail -- an mbox on another disk, a
  backup -- stay unstamped, and `find` derives the same ID for them.

  For a historical backfill, run `mailbox stamp --in archive --max-time 25m go`
  on the mailbox host. A time limit from 1 second to 30 minutes requires
  `--in` and `go` and scans the whole selected store across runs. Each run
  reports the active folder every minute during a slow operation and
  saves its place after each completed batch. At the deadline it reports
  the last checkpoint and the same command continues from there. After a
  pass that stamps mail, repeat until a complete pass reports no eligible
  unstamped mail. A mail changed during a pass can be found on the next pass.

      $ my-mail mailbox stamp
      INBOX: 2 mail(s) without My-Mail-ID
      archive:INCOMING: 1 mail(s) without My-Mail-ID
      3 of 7 mail(s) read lack a My-Mail-ID -- 'go' (the last word) stamps them

- **`mailbox locate [<PATH>...]`** -- on the mailbox host, as `LOCAL_USER`,
  only reads: the old mail stores below each PATH, in the order given (none:
  `LOCAL_USER`'s home) -- maildir, mbox (Thunderbird's tree too), MH, Apple
  Mail's `.emlx` -- each with its format, its mail count, the days its
  provider received them (else the source's own dates; where the `Date:` headers differ
  from that by more than a day, their range too), and, for the archive and
  for the live maildir each, how many are already there (by ID, anywhere in
  it, `.Trash` too) and how many are missing; a mail held twice in a source
  is missing once and repeated once, so read = already + missing + repeated.
  A Sent folder is marked, as `merge --restore` files it. Paths hard-linked
  to each other are read once and named together; a maildir++ tree missing
  nothing of the archive or the live maildir is one `copy` line. The archive
  and the live maildir are named as references, by real path, never read as
  sources. Named, never read: a PST (`needs conversion`), a disk image
  (`needs mount`), a `.zip` or other packed file (`needs unpacking`), a path
  below `[locate] PROTECT` (absolute paths, one per line), a symlink, and
  another volume not given as a PATH. A volume below `[locate] VOLUMES` that
  is not mounted is `unavailable`, never an empty folder; a folder
  `LOCAL_USER` may not read is named with its owner and mode and the root
  `ditto` that copies it into `QUEUE_DIR/locate-staging` for `locate`, one
  macOS privacy refuses (`Operation not permitted`) with the Full Disk
  Access its program needs. Mails without a
  `My-Mail-ID` are counted, and other headers that look like an older mail
  ID are named, without their values. It runs at low priority and keeps what
  it read in `QUEUE_DIR/locate` (`LOCAL_USER`'s only, the report in
  `report.txt`): the same command again -- after Ctrl-C, a kill or a power cut
  -- goes on, reading again only a store that changed since (its device,
  inode, size or time); the archive and the live maildir are read anew each
  run. Exit 0 all read, 1 something left out, 2 not started, 130 interrupted.

      $ my-mail mailbox locate /Volumes/OldDisk ~
      locate: /Volumes/OldDisk, ~
      mbox /Volumes/OldDisk/old/Inbox
        120 mail, 1999-02-13 .. 2001-06-02
        archive: 100 already, 20 missing
        live: 105 already, 15 missing
      maildir ~/old/.Sent (Sent folder)
        4 mail, 2004-01-05 .. 2004-01-08 [Date: 1998-11-02 .. 1999-01-30]
        archive: 1 already, 2 missing, 1 repeated
        live: 3 missing, 1 repeated
      copy ~/backup-md (of the live maildir: 14 folders, 9 120 mail, nothing missing)
      reference ~/.maildir (the live maildir)
      needs conversion ~/old.pst (PST) -- export it to mbox, then locate the export
      unreadable /Volumes/OldDisk/old (root 700)
        as root: ditto /Volumes/OldDisk/old <QUEUE_DIR>/locate-staging/Volumes_OldDisk_old && chown -R me <...> -- then my-mail mailbox locate <...>
      IDs: 3 without My-Mail-ID; older ID header X-Legacy-Mail-ID in 2
      locate incomplete [1]: 2 sources, 1 copy, 2 left out
      report: <QUEUE_DIR>/locate/report.txt
      $ my-mail mailbox locate /Volumes/OldDisk ~
      locate: goes on [7 folders read, 1 changed since: read again]
      ...

Synonyms are answered with the verb, never run: `import`/`copy`/`cp` ->
`mailbox merge`, `mv` -> `mailbox move`, `dedup`/`dups` -> `mailbox duplicates`, `compare`/`cmp`
-> `mailbox diff`, `search` -> `find`.

## FIND, SHOW, SAVE

`my-mail find [<TEXT>] [FILTER...]` lists the mails that match every filter
given -- oldest first, one line each, the ID first. Every text match is a
case-insensitive "contains". `<TEXT>` alone matches the subject, From, To,
Cc or the body (two words are two TEXTs, both must match). A filter may be
given twice, and both must match. `--folder` and `--in` say WHERE to look
rather than what to match, so repeating them adds places to look. At least
one TEXT or filter is needed.

| filter | a mail matches when ... |
|---|---|
| `--subject:X` | its subject contains X |
| `--body:X` | its body contains X (HTML read as text: a tag never matches) |
| `--header:X` | any header VALUE contains X |
| `--header:NAME:X` | a header whose name contains NAME (any case) has a value containing X (X may hold `:`) |
| `--attachment` | it has one attachment or more |
| `--attachment:COUNT[:NAME[:CONTENT]]` | the attachments whose name contains NAME and whose text contains CONTENT number COUNT: `N` / `+N` / `-N` (exactly / more than / fewer than N; empty means 1 or more). The text is read from text, HTML, PDF (`PDFTOTEXT`), Word/Excel/PowerPoint .docx/.xlsx/.pptx and OpenDocument. The rest of the option is CONTENT, so it may hold `:` |
| `--size:+N` / `--size:-N` | it is larger / smaller than N (bytes; `500k`, `10M`, `1G`, 1024-based, as dovecot counts: line ends as CRLF) |
| `--date:+D` / `--date:-D` / `--date:D` | its `Date:` (without one: its arrival) is from D on / before D / within D. D is `2026-10-31_0028` (that minute), `2026-10-31` (that day) or `0028` (today, that minute), in local time; `+D` and `-D` split time with no gap and no overlap |
| `--folder:X [-R]` | it is in a folder whose OWN name (after the last `.` or `/`) contains X, any case (`ich` matches `Mine.ich`, `mine` does not); `-R` adds those folders' subfolders. An X no folder holds is an error, never 0 mails |
| `--folder:X/ [-R]` | a trailing `/`: it is in the folder whose FULL name (its levels joined by `/`) is X, any case -- `ai/` is the folder `ai` alone, never `mail` or `Mine/ai`; `Mine/ai/` is the nested one. `-R` adds its subfolders |
| `--in <MAILBOX>` | search this mailbox instead of yours: a maildir, a maildir++ root (all its folders, its `.Trash` too, as dovecot searches yours), an mbox (and its `X.sbd/` tree), a directory of mbox files, an MH folder or tree (every folder, `a/b` by its path), or `archive` |

The sign is part of the value (`--size:+10M`) because a bare `>` would be a
redirection in the shell. An attachment is a part with a file name; an
image embedded in the HTML (inline, with a Content-ID) does not count. An
attachment whose text cannot be read (an old binary .doc or .xls, an
encrypted PDF, anything over `READ_MAX`) is counted in the summary with its
reason (`content not read in 2: 1 .doc, 1 encrypted .pdf`) -- never quietly
treated as "no match". A near-miss is answered with the filter meant
(`--sbuject:x` -> `you mean: --subject:x`).

**Where it looks.** By default `find`, `show` and `save` search your live
mailbox on the mailbox host (`[mailhost] MAILDIR`) through its word and ID
index, `maildir-words.sqlite` beside `ARCHIVE_QUEUE`, and `--in archive`
searches `archive-words.sqlite` the same way (SQLite FTS5, the stdlib's;
run as `LOCAL_USER`, whose files they are -- `root` drops to `LOCAL_USER`,
other users get ERROR 300). Each run first brings the index
level: a folder whose `cur/` and `new/` kept their times since it was last
read whole is not even listed; in another the mails gone are dropped and the
new ones read once each (a first build reads the whole store; Ctrl-C keeps
what was read). A folder that changed while it was read is read again, in at
most three attempts including the first; one still changing stops `show` and
`save` (ERROR 361), and `find` ends with rc 2, not 1, when it found nothing,
as it does while a copy in scope is unreadable. Every filter's words, dates and sizes narrow the mails to
read, and each one left is judged as with `--in` a path, so the index never
loses a match: `[mailbox index, 2 candidates of 220 803 mails]`, `[archive
index, 2 candidates of 412 307 mails, indexed 3 new]`. A broken index is
ERROR 302: trash it, the next run builds it anew. On another host `find` and
`show` run on the mailbox host instead: ssh to the first `LOCAL_MAILBOX_HOSTS`
(`[warn] SSH`; no prompt, no input sent), the far my-mail as `[warn]
MY_MAIL_COMMAND`, your `-Q`/`-V`/`-D` along, marked `MY_MAIL_HOP=1` as `-i`
is below; the exit is that run's (255: ssh failed). A `--in` of a path on
this host is searched here. `save` stays here -- over ssh its files would
land on the mailbox host: it refuses and names the ssh line (quoted for the
far shell) or `--in`. `--in` a path reads the files through the mailbox layer
(MAILBOX).

Each mail is shown by its ID (MAILBOX), whole. A mail found with `--in` is
keyed `<ID>:<MAILBOX>`, and that key is what `show` and `save` take. The
summary carries its raw value: `[mailbox index, 2 candidates of 220 803 mails]`,
`[read 45 823 mails in ~/.maildir_backup.MAIN, 0 unreadable]`. SUBJECT is cut
at 48 characters; `-V` prints it whole and adds each mail's file and its
attachments.

    $ my-mail find invoice --folder:ich --date:+2026-10-01
    ID            DATE              FROM                 SUBJECT        FOLDER
    e81b04a7c3d2  2026-10-29 17:40  billing@example.com  Invoice #4411  Mine.ich  [1 attachment, 48K]
    1 mail [mailbox index, 2 candidates of 220 803 mails]

`my-mail show <ID>` prints the mail: From, To, Cc, Date and Subject, its
text (HTML read as text when there is no plain part), and its attachments.
`-V` adds every header and the mail's file. Copies of one mail in two
folders are one mail: show prints it once and names every folder.

    $ my-mail show 3fa9c2
    ID:      3fa9c2e81b04  (Mine.ich)
    From:    mailbox.org <noreply@mailbox.org>
    To:      owner@site.example
    Date:    2026-10-03 09:12  (Fri, 3 Oct 2026 09:12:44 +0200)
    Subject: Your invoice 2026-10

    Dear customer, your invoice for October is attached ...

    attachments: Rechnung_2026-10.pdf (48K)  -- my-mail save 3fa9c2e81b04

`my-mail save <ID> [<DIR>]` writes its attachments into DIR (the current
directory when omitted); with `--mail` the whole mail as one `.eml` named
`<date> <subject> [<ID>].eml` (in the subject `/`, `\` and `:` made `-`). Nothing is
overwritten: a name already there gets ` (2)` before its extension, said
beside it. Every file is written to a temporary name, marked as downloaded
as Mail marks a saved attachment (the quarantine attribute, `[find]
XATTR`; a file that cannot be marked is not saved), then linked into place.
An attachment whose name is nothing once made safe is `part-<n>.<ext>`; a
name too long for a file is shortened, its extension kept, said beside it.
When one file cannot be saved, the ones saved before it are named
(`saved 1 of 2 attachments ...`) above the error.

    $ my-mail save 7c01aa ~/Downloads
    saved 2 attachments of 7c01aa into ~/Downloads:
       > Mietvertrag_2025.pdf (1.2M)
       > Grundriss (2).pdf (0.6M)   (Grundriss.pdf was there already)

`show` and `save` take an ID of 4 hex or more, `<ID>:<MAILBOX>` (the same
as `<ID> --in <MAILBOX>`), and `--folder:X [-R]` to narrow. In your mailbox
and in `archive`, the ID is looked up in the `0600` word+ID index
(`maildir-words.sqlite` / `archive-words.sqlite`) by its indexed `mid` column
(covering stamped, `Message-ID`-hashed and headerless mails in one range
lookup). Each candidate's bytes are checked against the asked ID before
anything is printed or written (re-levelling once if a file changed or
vanished), and any unreadable mail in scope stops `show` and `save` with
ERROR 360 rather than resolving an ambiguous prefix or claiming `no mail`. A
prefix shared by several mails is answered with the list of candidates.

`my-mail find --folder:X/ -i` (`--interactive`) opens that one folder in
mutt instead of listing: `[find] MUTT -f <its maildir++ directory>`,
replacing my-mail, so mutt owns the terminal. Only one exact folder, with
nothing else (no TEXT, filter, `--in` or `-R`), and only at a terminal. On
another host it runs the same command on the mailbox host through `ssh -t`
(`[warn] SSH`; the far my-mail started as `[warn] MY_MAIL_COMMAND`, since a
non-login ssh on a Mac finds Apple's python3), marked `MY_MAIL_HOP=1`: a
host reached that way that is not in `LOCAL_MAILBOX_HOSTS` either refuses
(its own short name differs from the config's) instead of hopping on.

Exit status: 0 = something was found or done, 1 = nothing found (save: no
attachments), 2 = trouble (a bad filter, an unknown ID, doveadm refused).

Config `[find]`: `DOVEADM` (the doveadm command line with the config you
can read; empty: `[mailhost] DOVEADM_BIN -c <DOVECOT_CONF_DIR>/dovecot-my-mail-user.conf`,
your copy of `[dovecot]` -- DOVECOT), `PDFTOTEXT` (Homebrew's poppler), `READ_MAX` (50M; a larger
attachment's text is not read, nor a zip that inflates past it), `XATTR`
(marks a saved file; empty: no mark), `MUTT`, `SSH` (`-i`; its far command:
`[warn] MY_MAIL_COMMAND`). One real use:
`my-mail find --header:delivered-to:outb@ --header:from:noreply@mailbox.org`.

## MACROS

`[macros]` in the config holds your own commands, `KEYWORD = a my-mail
command line` (shell words). `my-mail KEYWORD [ARGS]` runs that line with
ARGS appended -- the first word after the global options is replaced:

    [macros]
    ai = find --folder:ai/

    $ my-mail ai -i          # = my-mail find --folder:ai/ -i
    $ my-mail ai invoice     # = my-mail find --folder:ai/ invoice

A keyword is never one of my-mail's own words (a verb, a synonym, an
install), never starts with `-`, and its line never starts with another
keyword, so nothing is expanded twice. Macros are read only where they are
used -- an unknown first word, and `-h`, which lists those in effect -- and
a bad one is refused there, naming the key; no other verb (deliver, watch,
flush, ...) is stopped by it.

## ACCOUNTS (logins)

An account is one login: a user name and its password at one server. Its
keys say where my-mail uses it, and one account may have several uses:
- fetched by getmail on the mailbox host (`POP3_*`);
- used by `my-mail send` for SMTP submission (`SMTP_*`);
- an IMAP login that the mailbox host's dovecot serves (`DOVECOT`);
- used by `my-mail sieve` to log in to a server (`[sieve:<SERVER>] ACCOUNT`).

    [account:MAIN]               # the name is stamped as My-Mail-Account
    LOGIN        = alice@mailbox.org
    POP3_HOST    = pop3.mailbox.org     # getmail fetches it (TLS); no key: not fetched
    POP3_PORT    = 995
    SMTP_HOST    = smtp.mailbox.org     # send submits through it (STARTTLS)
    SMTP_PORT    = 587
    FROM         = alice@mailbox.org owner@site.example *@site.example *@firm.example
                                        # the senders send uses it for
    USERS        = me                   # who gets a copy of its password

    [account:hub]                # your IMAP login on hub
    LOGIN        = me
    DOVECOT      = yes                  # hub's dovecot serves it

The keys are exactly these: `LOGIN`, `POP3_HOST`, `POP3_PORT` (995),
`POP3_DELETE_AFTER` (days, getmail's `delete_after`; 0: never by age),
`SMTP_HOST`, `SMTP_PORT` (587), `FROM`, `USERS`, `DOVECOT`, `DOVECOT_USER`
(`LOGIN`), `DOVECOT_MAIL` (`[dovecot] mail_location`), `DOVECOT_READ_ONLY`;
any other key, or none for `LOGIN`, is an error naming the section. The
`[account:*]` sections are in the GLOBAL my-mail.conf: every host sends.

Passwords are never in my-mail.conf, and never on a command line:
- the RECORD, `my-mail/accounts.conf` in the secrets repository
  (`[accounts] SECRETS`, `/usr/local/etc/secrets`: root 0400 in a 500
  folder, travelling with that repository), holds one section per account:
  `[MAIN]` `password = ...` -- a password only where a program logs in with
  it (getmail, send, sieve, or the `[watch] DOVECOT_CHECK_ACCOUNTS` probe).
  Dovecot logins that no program uses have a hash. Every other line, comment and section is
  kept byte for byte by a write.
- a COPY, `[accounts] COPY` (`{{data}}/<user>/my-mail/accounts`: that user,
  0600), holds only the accounts whose `USERS` name that user -- the copy of
  a user no `USERS` name any more holds none; a `USERS` name with no such
  user on a host owes no copy there. `--install-host go` writes it -- as
  that user, temp file + rename -- on every host where the secrets
  repository is checked out (not the relay, nor a host that leaves the
  submodule out), and removes nothing else; the plain run shows each copy
  `[ ok ]` or `[FIX]` with what differs, by account name. Root reads the
  record itself.

    my-mail password <ACCOUNT>        prints the password (no newline) for a
                                      program -- getmail's password_command.
                                      Root reads the record, a user their
                                      copy (an account whose USERS name
                                      them). Refused at a terminal.
    my-mail password set <ACCOUNT> [--hash] [--change]
                                      ROOT: asks for it twice at the terminal
                                      (echo off; two that differ are asked
                                      again; stdin not a terminal: one line
                                      from stdin), writes the record,
                                      commits it in the secrets repository
                                      (the record alone) and pushes it, then
                                      commits global's gitlink (it alone;
                                      `my-rollout go` pushes global), and
                                      refreshes this host's copies with the
                                      writer --install-host go uses -- also
                                      when git fails after the write; on the
                                      mailbox host dovecot's passwd too, with
                                      the writer --install-mailhost go uses,
                                      so the new password works at the next
                                      login. An
                                      account only Dovecot checks keeps a
                                      {PBKDF2} hash. --hash imports one
                                      '{SCHEME}...' line. --change allows
                                      replacing a Dovecot credential.
    my-mail password publish          ROOT: the record as it is on disk
                                      committed, pushed and global's gitlink
                                      committed, under the same checks --
                                      finishes a password set stopped (Ctrl-C,
                                      a crash) between its write and its commit

For an existing Dovecot login, `password set` asks for the current IMAP
password and names the account, server and use. It verifies the input
against the stored password or hash before writing: a {PBKDF2} hash itself,
any other scheme by dovecot (`[mailhost] DOVEADM_BIN -O pw -t <hash>`, the
password on its stdin). A mismatch, or a hash with no doveadm to verify it,
leaves the record untouched.
Use `--change` to replace the credential deliberately -- also to RESET a
password nobody knows any more (`password set archive --change`): the new
one goes into the record and, on the mailbox host, into dovecot's passwd;
every mail app logging in with the old one then needs the new one. With
`--hash`, importing a different hash also requires `--change`.

`password set` asks nothing before it has checked what it writes into: the
secrets repository on its branch (detached -- every host but the one that
writes -- it is refused: run it there), global on a branch, no forced push
configured, neither diverged from its origin, nothing ahead of the origins
but the record and the gitlink, the record with no change not committed
(`password publish` finishes such a change). A repository only behind its
origin -- nothing of its own ahead, whatever the origin's commits change --
it fast-forwards and says so, as my-rollout does before it writes into
global: a fast-forward loses nothing. At a terminal the echo is off from the start, so a
password typed before the prompt never shows. Ctrl+W takes a note and asks
again. Esc takes your words to send the question back and cancels the
credential change. See `[questions] NOTE_COMMAND` for where your words go. The
password itself is refused when it is empty, not UTF-8, holds a control
character or a line break (U+0085, U+2028, U+2029 too), or starts or ends
with a space.

`status` has a row `accounts`: each program account's password in the
record (missing: FAIL) and each copy on this host what the record makes of
it (drifted: WARN -- `my-mail --install-host go`). The record is root's: as
you, status shows watch's last verdict with its time.

### The mailbox host's generated files (`--install-mailhost`)

- getmail's rc file per account with `POP3_HOST`, where `[watch]
  GETMAIL_RCS` points (its `*` the account's name; `LOCAL_USER` 0400): the
  password from `my-mail password <ACCOUNT>` (`[warn] MY_MAIL_COMMAND`, as
  `LOCAL_USER`: their copy, so the account's `USERS` name that user), each
  mail to `my-mail deliver --account <ACCOUNT>`, `[options]` a fixed
  template (`delete_after`: `POP3_DELETE_AFTER`); `port` only when
  `POP3_PORT` is set (none: getmail's 995). A live file is compared
  by its keys, comments ignored: equal, it stays; different in its password
  lines alone, it is rewritten; different in anything else, `[ERR]` names
  the keys and nothing is written -- that would change what getmail
  fetches.
- getmail's job `<LAUNCHD_PREFIX>_getmail`: `[mailhost] GETMAIL --verbose
  --new --rcfile <file>...` as `LOCAL_USER` every `FETCH_INTERVAL`,
  KeepAlive off, its output into `GETMAIL_OUT` / `GETMAIL_ERR`. On macOS it
  starts `GETMAIL_JOB_PROGRAM`, getmail's Full Disk Access launcher
  (`my-fda create --user LOCAL_USER getmail <GETMAIL>`, granted by `my-fda
  add`, attended), which drops to `LOCAL_USER` with its groups: getmail,
  `deliver` and dovecot-lda run under Homebrew's python, a general tool
  that gets no grant of its own. The job is switched to the launcher only
  once my-fda reports it running GETMAIL as `LOCAL_USER`, granted; empty:
  getmail itself, launchd dropping to `LOCAL_USER` (`InitGroups`). Refused
  while a `[watch] JOBS_EXTRA` job that runs getmail is loaded: two getmails
  never run at once (a rollout step retires the old one).
- the archive's job `<LAUNCHD_PREFIX>_archive`: `my-mail archive flush` as
  `LOCAL_USER` whenever `ARCHIVE_QUEUE` changes (`WatchPaths`) and every
  `ARCHIVE_INTERVAL` for a change launchd missed, its stderr in the jobs'
  log. `deliver` queues the archive copy when the archive is not there or
  refuses it -- on macOS postfix's pipe holds no privacy grant for a
  removable volume ("Operation not permitted" on `/Volumes/...`) -- and the
  job writes the queue, oldest first, holding its lock: one writer at a time.
  A `deliver` never waits for that lock, it queues its copy: a job stuck on
  the archive's volume holds up no mail. On macOS the job starts
  `ARCHIVE_JOB_PROGRAM`, the my-fda launcher (`my-fda create
  my-mail-archive <INSTALL_BIN> --user LOCAL_USER --group DELIVER_GROUP`)
  that holds the volume's grant (Removable Volumes: one click at the screen,
  in a rollout step) -- set, `deliver` queues every copy without trying the
  archive, so no delivery leaves a refusal in macOS's privacy log; empty:
  `INSTALL_BIN` itself, launchd dropping to `LOCAL_USER` (`InitGroups`). With nothing queued, `archive flush` still
  writes a temp file into the archive and removes it at once, so a job
  without its grant fails at its first run (and macOS asks for the grant
  then); it exits 1 (ERROR 313) while the archive refuses, the copies kept
  queued. A flush the archive's volume gives no answer for
  `ARCHIVE_FLUSH_STUCK_AFTER` (10m, started again by each copy written; not
  while it waits for the lock), or whose call into it is broken off once the
  hang is cleared, ends itself, exit 1 (ERROR 356): launchd starts no other
  while one runs. The next run writes the copies, none twice.
  `watch`'s `jobs` row FAILs while the job's last exit code is not 0.
- the stamp job `<LAUNCHD_PREFIX>_stamp`: `my-mail mailbox stamp --since
  last go` as `LOCAL_USER` every `STAMP_INTERVAL`, started as the archive's
  job is (`ARCHIVE_JOB_PROGRAM`: it reads the archive too), its stderr in
  the jobs' log -- a mail a client saved itself (Sent, Drafts: no `deliver`
  saw it) gets its My-Mail-ID, each one a line in `STAMP_LOG`. A run that
  makes no progress for `STAMP_STUCK_AFTER` (10m, reset on each folder, read
  or stamped copy), or whose call into a hung volume is broken off, ends
  itself, exit 1 (ERROR 362): launchd starts no other while one runs, and the next run picks up safely where it stopped.
  `watch`'s `jobs` row FAILs while the job's last exit code is not 0. `[ERR]`
  while the archive's launcher is not ready.
- dovecot's `[mailhost] DOVECOT_PASSWD` (`DOVECOT_PASSWD_OWNER`, 0440): one
  line per `DOVECOT` account, `<LOGIN>:<hash>:<uid>:<gid>::<home>::<extra>`
  -- `DOVECOT_USER`'s uid and home (or with its own `DOVECOT_MAIL` that
  maildir as home and `userdb_mail=` in extra), the gid `[mailhost]
  DOVECOT_GROUP`'s (empty: that user's primary group); the hash the record's `hash
  =`, else a `{PBKDF2}` of its password. A line is kept while its hash
  verifies; an account with neither in the record stops the write.
  `DOVECOT_READ_ONLY` is dovecot's acl plugin, rendered with its config
  (DOVECOT).
- dovecot's config from `[dovecot]`, into `[mailhost] DOVECOT_CONF_DIR`
  (DOVECOT).
- Dovecot's existing macOS LaunchDaemon, when `[mailhost] DOVECOT_JOB_LABEL`
  names it. The installer ensures it runs through its my-fda launcher and
  verifies the loaded program; without the label, that no Full Disk Access
  grant names dovecot. See DOVECOT.

## APPLE MAIL (this Mac)

`my-mail apple-mail` lists the Apple Mail accounts of the user running it,
read-only and with no config. `--home DIR` selects the home whose `Library`
is read, subject to the caller's file permissions. The default output is the table of
sh/mac-tools' `mac.mail.app_list-accounts.sh`. `--json` prints one object per
account, for another program (sh/my-mobileconfig):

    UUID                                   SIZE     STATE      USERNAME                  DESCRIPTION
    B2000000-0000-4000-8000-000000000002   4.0K     enabled    -                         On My Mac

    [{"uuid": "B2000000-...", "size_kib": 4, "enabled": true, "user": null,
      "description": "On My Mac", "type": "On My Device", "address": null,
      "full_name": null, "aliases": null, "imap": null, "smtp": []}]

- A row is an account of `~/Library/Accounts/Accounts4.sqlite` that has a
  folder in Apple Mail's folder, the highest `~/Library/Mail/V<N>`.
- SIZE is `du -sh` of that folder (`size_kib`: `du -sk`). Whatever du cannot
  read is reported as a WARNING on stderr.
- STATE is the account's Mail switch in Internet Accounts.
- USERNAME and DESCRIPTION are the account's own. When empty, the parent
  account's (an iCloud account's IMAP child) are used, and for the
  description the account type's after that. `-` (JSON null) means none.
- JSON includes `address` and `full_name` from the account's identity, and
  for an IMAP or POP account `aliases`: one object per address record of its
  `EmailAliases` (`address`, `display_name`, `enabled` and `primary` of the
  alias entry, `default` and `address_enabled` of the record; null for the
  other accounts).
  `imap` holds the IMAP or POP server (`host`, `port`, `ssl`, `ssl_direct`,
  `auth`). `smtp` lists the configured outgoing server first, followed by
  other SMTP accounts whose identity matches the address or an enabled alias
  (`enabled` and `address_enabled` both true). Each server in
  `smtp` adds `user` and `identity`. Missing values are null.
- The database is read from a copy of it and its `-wal` and `-shm`: its
  newest rows sit in the `-wal`, and a connection to the live file could
  checkpoint it.
- STATE can differ from the reference script, and then my-mail is right. The
  script tests the dataclass at Z_PK 17, while my-mail finds Mail's by its
  name, `com.apple.Dataclass.Mail` (see Learned, 2026-12-19 13:20).

## INSTALL

- **Needs** `python3` 3.10 or later (the stdlib only) -- on macOS for every
  host that sends warnings and for the mailbox host, on Fedora for the relay;
  and `my_term.py` of [my-term](https://github.com/Tormen/my-term) beside
  `my-mail`, or in `../lib/my-mail/` of where it is installed, for every key
  prompt. The mailbox host adds postfix, dovecot (with Pigeonhole's sieve) and
  getmail; the relay postfix and opendkim.
- **Works with** -- each by its config key, empty or absent where it is not
  installed: [my-fda](https://github.com/Tormen/my-fda) (`[warn] MY_FDA`, the
  macOS jobs' Full Disk Access launchers),
  [my-little-snitch](https://github.com/Tormen/my-little-snitch) (`[warn]
  LITTLE_SNITCH`, the firewall rules), [my-load](https://github.com/Tormen/my-load)
  (`[warn] MY_LOAD`, the jobs' CPU budget); and any program that keeps one
  of the contracts in CONTRACTS: the relay transport (`[warn]
  REMOTE_ACCESS`; without it this host has no relay), the sieve commit
  helper (`[sieve] HELPER_INPUT`; without it my-mail commits RECORDS
  itself) and dovecot's job target (`[mailhost] DOVECOT_JOB_TARGET`;
  dovecot itself by default).
- **Install.** Clone my-term and my-mail into one folder -- here `my_term.py`
  is a link to `../my-term/my_term.py` -- and link `my-mail` into a folder on
  PATH (`ln -s "$PWD/my-mail/my-mail" ~/bin/`): it finds `my_mail.py` and
  `my_term.py` through the link. `my-mail --create-config` prints the config
  (Config); then `my-mail --install-host` (as root: `go`) on each host.

## Config

INI, one section per role (`[warn]`, `[relay]`, `[send]`, `[watch]`, `[mailhost]`, `[triage]`,
`[find]`, `[locate]`, `[move]`, `[sieve]`, `[sieve:<SERVER>]`, `[questions]`, `[macros]`, `[dovecot]`, `[accounts]`, `[account:<name>]`); `my-mail --create-config` prints it with a comment per
key. Found as `$MY_MAIL_CONFIG`, `--config FILE`, else
`$CONFIG_SEARCH_DIR/my-mail.conf` (or the bare `my-mail`) -- the global file
first, then the machine's, a key in the local one wins -- else
`~/.my-mail.conf`, `/etc/my-mail.conf`, `/usr/local/etc/my-mail.conf`.
The first one there wins; one there but unreadable -- its mode, a folder on the
way, a link to nothing -- stops every run with ERROR 321 naming the file, the
user and the file's owner and mode, never a run on the defaults alone; `status`
shows it as its one FAIL row, `config`.
`{{user}}`, `{{host}}`, `{{home}}`, `{{data}}`, `{{log}}` in a value are replaced,
in one pass (a value filled in is not searched again), in every section but
`[dovecot]` and `[macros]`, taken as written. The old form, `{user}`, stops every
run (ERROR 357, naming the file, the key and the new form), and so does an
unknown name, `{{usr}}` (ERROR 358); any other brace, `$` or `%u` stays as written.

`/LINKS/default/site.conf`, when it exists, is read first (parsed, never run):
its `CONFIG_SEARCH_DIR` is the search directory above, `CONFIG_OFFER_DIR` and
`CONFIG_OFFER_NOTE` are where "no config found" offers one, and
`DATA_BASE_DIR` / `LOG_BASE_DIR` are `{{data}}` / `{{log}}` -- the bases of every
state and log path in the defaults (`{{data}}/{{user}}/my-mail`; state the users
share: `{{data}}/my-mail/...`). Without it: `/var/db`, `/var/log`, no search
directory, no site offer. There but unreadable, a link to nothing, or behind a
folder this user cannot search: an error (069), never the neutral values.

## CONTRACTS

What my-mail needs from another program is one config key and the
contract below; any program that keeps it will do.

### The relay transport: `[warn] REMOTE_ACCESS`

A command, by its absolute path or found on PATH. Empty (the default): no
relay (What it does, MONITORING). my-mail starts it with exactly these
words and acts on its exit status:

| words | stdin | stdout | exit |
|---|---|---|---|
| `run mail` | the mail | the relay's answer, its record last | accept's own (0 taken, 75 over the hour's ceiling, other: refused); 255 relay unreachable, 127 no handler for mail on the relay, 124 no answer in time |
| `run mail status` | -- | the relay's answer about this host, its record last | as `run mail` |
| `put mail watch` | one line | -- | 0: kept for the next tick |
| `last <REMOTE>` | -- | the last tick's line (below) | 0; non-zero with `cannot check as <user>` on stderr when that user may not read it |
| `last mail` | -- | the newest answer accept gave, of a `run` or a tick | that answer's |
| `slot mail` | -- | `profile = <REMOTE>` and `every = <interval>` on a host, `handler = <path>` on the relay | 0 registered, else not |
| `slot add\|set mail --profile <REMOTE> --every <WATCH_INTERVAL> [go]` | -- | -- | 0 registered |
| `slot add\|set mail --handler <INSTALL_BIN> [go]` | -- | -- | 0 registered |

**The tick.** The transport connects to `<REMOTE>` every `every` of slot
mail. Each line put since the last tick is handed to accept at the next
one -- `watch` as its words, the line on stdin -- each line at least once,
in order. The tick's outcome is the line `last <REMOTE>` prints, five
words then free text: `<REMOTE> <ok|WARN|FAIL|STALE> <age> [rc <N>]
<YYYY-MM-DD_HH:MM:SS> <text>` -- `[rc <N>]` literally, the time this
host's local time with no offset, STALE when no tick came within its
interval. A transport that ticks by other means (a cron job, say) still
answers `slot mail` with the profile and interval it ticks at, and `slot
add|set` with 0.

**On the relay** the transport starts `<INSTALL_BIN> accept <host>` as
`[relay] ACCEPT_USER` -- as sshd starts a forced command: `<host>` the
caller's short name as the transport authenticated it (never a word the
caller chose), the words after `mail` in `SSH_ORIGINAL_COMMAND`, the mail
on stdin, its stdout the answer. my-mail bounds every call at 120 s itself
(rc 124) and treats a command that cannot start as rc 126. One
implementation: my-unattended-remote-access (`run`, `put`, `last` and
`slot` are its own verbs; slot mail is what `--install-host` and
`--install-server` register).

### The sieve commit helper: `[sieve] HELPER_INPUT`

A file a helper running as RECORDS' owner reads. Empty (the default): no
helper, my-mail commits RECORDS itself. To save SERVER's record, my-mail
writes it to `<QUEUE_DIR>/sieve-stage/<SERVER>.sieve` (temp + rename), the
commit message as one line in `sieve-commit.request` beside it, then
appends the line `my-mail.sieve-commit` to HELPER_INPUT. The line names
nothing else: the helper's own configuration names the user who saves
records and that user's `[warn] QUEUE_DIR`. The helper, for each staged
file: renames it `<SERVER>.sieve.taken`, reads it as that user (a regular
file only), copies it into RECORDS (temp + rename), commits those paths
there with the request's message, removes the `.taken` files and writes
`sieve-commit.answer` beside them, one line: `committed <sha> <work
tree>`, `unchanged <sha> <work tree>` or `ERROR <code> <text>`. An answer
older than the request is no answer; a staged or taken file is a record
saved, its commit not done yet. One implementation: my-sudo-helper's
command `my-mail.sieve-commit` (its config's `MY_MAIL_SIEVE_USER` names
the user, whose QUEUE_DIR is my-mail's default place; its
`SUPPORTED_COMMANDS` lists the command).

### Dovecot's job target: `[mailhost] DOVECOT_JOB_TARGET`

Read only with `DOVECOT_JOB_LABEL` set: the program the adopted job runs
today, its first argument, by its absolute path. `--install-mailhost go`
puts the my-fda launcher `DOVECOT_JOB_PROGRAM` in its place, and the
launcher runs it with the job's other arguments. The default is
Homebrew's dovecot (`/opt/homebrew/sbin/dovecot`); a wrapper that waits
for something and then runs dovecot is set here instead, beside the
label. One implementation of such a wrapper: my-launch-wait-for (`-DD
--network /opt/homebrew/sbin/dovecot`: it waits for the network, then
runs dovecot in the foreground).

### The old copy's removal task: `[move] REMOVAL_TASK`

A command and its first arguments, quoted as in a shell. Empty (the
default): no task, `mailbox move` warns instead. It runs as the user who
moves the store, nothing on stdin, one argument appended: the task's text, a
single line starting with the `trash` command, then the host, the user, the
new place to check first, and the copy's size. Exit 0: filed, its last
stdout line shown and kept as the answer; any other exit, or none within
120 s: not filed, its last stderr line in the warning. One implementation:
my-ai (`my-ai w add <project> --wait you ...`).

### Your words at a question: `[questions] NOTE_COMMAND`

A command and its first arguments, quoted as in a shell. Empty (the
default): your words stay a file in `[questions] NOTES`, and a warning names
it. It runs as the user who was asked, nothing on stdin, the text appended as
one argument: a first line saying whether it is a note or a question sent
back, at which command, host and user, then the question, an empty line and
your words, each picture in them as `[image N]` -- the Nth `--file <path>` after
the text. Exit 0: sent, its last stdout line shown; any other exit, or none
within 120 s: a warning with its last stderr line and the kept file. One
implementation: my-ai (`my-ai send <project> --by you --type misc --why-misc
"a note written in my-mail"`).

## zsh completion

Every run at a terminal keeps `~/.zsh/completions/_my-mail` current (and
gives `~/.zshrc` its fpath line once); jobs, forced commands and deliveries
never write it. The macro names are offered beside the verbs, asked of
`my-mail -h` at Tab time.

## Tests

`my-mail --run-tests [FILTER]` -- TAP, one test per area, each in a world of
its own (a fake relay transport -- one that runs `accept` itself for the
end-to-end tests -- a fake sieve commit helper, fake sendmails, MDA and
notifier), run side by side;
nothing leaves the machine. Each triage rule's test runs by its code
(`--run-tests R004`).

A commit of this folder runs only the tests its change needs: my-rollout's
commit gate (`my-rollout gate py/my-mail`; py/my-rollout's README, "A tool
adopts the commit gate") reads the run list from `my-mail --run-tests --list`
-- `<title> TAB <its function>` per test -- picks each test whose function
names a definition the change touched, each `my-mail.tests.links` ties to
one, and every `the suite:` test (the run list's guard, reading the source
only), and runs exactly those by `my-mail --run-tests --titles <FILE>`. A
title FILE names that no test has fails the run.

`the suite: private-terms` checks every file the public repository carries
(each plain file here that is no `*.local` one) for a term listed in a
`private-terms.local` beside the source (one a line, `#` a comment); without
that file it checks nothing, said.

## DOVECOT

### Mailbox access

Set `[watch] DOVECOT_CHECK_ACCOUNTS` to the `[account:*]` names (`DOVECOT =
yes`) whose mailboxes to probe -- each logs in as its own `LOGIN`, so an
account on another maildir or volume (`DOVECOT_MAIL`) is probed where it
lies. Set `DOVECOT_NAME` to the server's certificate name. As root, `my-mail
status` and `my-mail watch` use each account's password from the root-owned
secrets record and show the result of `SELECT INBOX` with its message count,
then set and clear the keyword `$MyMailProbe` on INBOX's newest mail, as a
client marks a mail read; a `DOVECOT_READ_ONLY` account gets `EXAMINE INBOX`
and no flag. As a regular user, status shows watch's verdict with its time.
If an account has only a hash in the record, name it in
`DOVECOT_CHECK_ACCOUNTS` first, then run `my-mail password set <ACCOUNT>` as
root with the current IMAP password: `password set` keeps the password only
for an account a program uses, and this setting is that use. Without it,
`password set` stores only a hash. The password stays in the record when
`USERS` is empty.

### Dovecot logs

Dovecot's own log files are
root's. watch reads their new `Error:`, `Fatal:` and `Panic:` lines, and
status as a user shows that verdict with its time.

On macOS, set `[mailhost] DOVECOT_JOB_LABEL` to the existing system
LaunchDaemon's label. `--install-mailhost go` uses `my-fda` (`[warn]
MY_FDA`, its absolute path) to create the job's launcher if missing. It asks
for no grant: the launcher needs the one its maildirs' place asks for (Removable
Volumes on an external volume, Full Disk Access in a protected folder), given at
the screen, in a rollout step; the `DOVECOT_CHECK_ACCOUNTS` probes show whether
it is there. The launcher path is `DOVECOT_JOB_PROGRAM`. The job must already
run as root `DOVECOT_JOB_TARGET` (CONTRACTS) or the launcher; the launcher then
runs that program. The installer keeps its arguments, logs and limits, and
reloads the job when the loaded program differs.
With `DOVECOT_JOB_LABEL` empty no launcher runs dovecot, so `--install-mailhost`
is an error while a Full Disk Access grant names dovecot itself (`my-fda
list`): a Homebrew binary's grant breaks on upgrade. It names the row; take
it away (`my-fda remove <ID> go`) once the `DOVECOT_CHECK_ACCOUNTS` probes pass
without it, else set `DOVECOT_JOB_LABEL`: the launcher then holds the access.
Set Dovecot's `mail_access_groups` in `[dovecot]` when IMAP workers need a
supplementary group to traverse the Maildir's parent directories.

### `[dovecot]` is dovecot's config in INI

The mailbox host's dovecot config lives in my-mail.conf, as `[dovecot]` in
the mailbox host's local file. A plain key is a dovecot setting. A block is
a key whose value lines follow it, indented, in dovecot's own syntax; a block
that occurs twice carries its number (`passdb[1]`, `passdb[2]`), since INI
would keep only the last of two equal keys:

    [dovecot]
    listen = 192.0.2.10
    mail_location = maildir:~/.maildir
    ssl_key = </etc/ssl/private/mail.key
    passdb =
        args = scheme=bcrypt username_format=%n /etc/dovecot/passwd
        driver = passwd-file
    namespace inbox =
        inbox = yes
        mailbox Drafts {
          special_use = \Drafts
        }

The values are read as written (dovecot's `%{...}` stays).

`my-mail diag dovecot-import` (root, the mailbox host) prints what dovecot
runs as such a section, for the first merge: `doveconf -n` of
`DOVECOT_CONF_DIR/dovecot.conf`, with `-P` for the values doveconf hides. A
hidden value is kept only as a file reference (`</path`); a hidden value of
any other kind, or a key naming a password or a secret, stops it with an
error that names the key, never the value. The section is read back as the
config reads it and must give the same settings.

`--install-mailhost` writes into `[mailhost] DOVECOT_CONF_DIR`
(`/opt/homebrew/etc/dovecot`, which must be a git work tree):

- `dovecot-my-mail.conf` (`DOVECOT_CONF_OWNER`, 0640): `[dovecot]`
  rendered; with a `DOVECOT_READ_ONLY` account also dovecot's acl plugin --
  `acl` added to `mail_plugins` (`$mail_plugins acl` when `[dovecot]` sets
  none) and `acl = vfile:<DOVECOT_ACL>` in its `plugin` block;
- `dovecot-my-mail-user.conf` (0640): the same without its `ssl_*` keys and
  with `ssl = no`, for processes running as you: find's doveadm and sievec.
  Its copy goes OUTSIDE the tree, to `[mailhost] DOVECOT_USER_COPY`
  (`/etc/dovecot-my-mail-user.conf`, 0644, never committed): dovecot-lda as
  `[mailhost] MDA` reads it (`-c`), since postfix's deliver runs as you
  without supplementary groups and cannot read the LINKS trees;
- `dovecot.conf` gets `!include dovecot-my-mail.conf` in place of its
  `!include local.conf` (owner and mode kept). local.conf then goes to the
  Trash, by a rollout step.

With such an account it also writes `[mailhost] DOVECOT_ACL`
(`/etc/dovecot-acl`, 0644, never committed: the accounts are its
record), the global ACL file -- `* owner lrwstipekxa` (each mailbox's owner
keeps all rights), then `* user=<LOGIN> lr` for each read-only account
(lookup and read). Every mail process reads it as its login's
`DOVECOT_USER`, with `DOVECOT_GROUP` and no supplementary groups -- so it
is neither in `DOVECOT_CONF_DIR` (the LINKS trees' `etc/` is 0750) nor in
`/etc/dovecot` (`root:mail 0550`, which keeps `passwd` to dovecot's login
check). A folder above it that does not let one of them through, judged as
the kernel does (owner, else group, else others), is one `[ERR]` and
nothing is switched.

A switch is proven before anything is written: `doveconf -n` of
`dovecot.conf` as it would be (in a temp folder, its other relative includes
made absolute) must equal what dovecot runs now, or differ only where the
render changes -- against the render installed, or before the first switch
against `[dovecot]` alone, so only what my-mail adds (the acl). doveconf
must also read the user's copy. Otherwise one `[ERR]` names the settings
and nothing is switched. What was written is committed in
`DOVECOT_CONF_DIR`'s repository (those files alone; never pushed), and
when something dovecot reads changed and its master runs (its `master.pid`
names a live process), `[mailhost] DOVEADM_BIN reload` runs; a stopped dovecot
reads the new config when it starts, and the run says so.
`[dovecot]` empty while `dovecot.conf` is there is an `[ERR]` (merge the
import first); no `[dovecot]` and no `dovecot.conf`: no item.

### Sieve

hub's dovecot (Homebrew, `/opt/homebrew/opt/dovecot@2.3.21.1`, arm64) comes
with Pigeonhole: Sieve, ManageSieve and `sievec`. Sieve filters mail as
dovecot DELIVERS it (dovecot-lda or LMTP); mail written into the maildir by
another program (procmail, while it is `[mailhost] MDA`) never passes
through it. hub's script is `hub.sieve`, kept by `my-mail sieve` (SIEVE).

**Piping to local commands -- the extprograms plugin.** Standard Sieve
cannot run programs; this build has dovecot's extprograms plugin
(`lib/dovecot/sieve/lib90_sieve_extprograms_plugin.so`), which adds three
extensions:

- `vnd.dovecot.pipe` -- hand the mail to a program, like procmail's `|`
  (`pipe :copy "<program>" ["<argument>"];` keeps the mail and gives a copy
  to the program);
- `vnd.dovecot.filter` -- pipe the mail THROUGH a program and continue with
  its output (rewrite headers, strip attachments, ...);
- `vnd.dovecot.execute` -- run a program and use its output or exit status
  in a test or a variable.

Limits, by design: only programs in the directories dovecot's config names
(`sieve_pipe_bin_dir`, `sieve_filter_bin_dir`, `sieve_execute_bin_dir`),
called by name, running as the mailbox's user; the plugin and each
extension must be enabled in the config (`sieve_plugins =
sieve_extprograms`, `sieve_extensions` / `sieve_global_extensions`). Only on
hub: mailbox.org's Sieve does not offer them, so such rules belong in
`hub.sieve`.

Together, Sieve on hub has procmail's flexibility -- any program as an
action, a filter or a test -- plus what procmail lacks: IMAP flags and
keywords, `:copy`, `duplicate`, `vacation`, actions on mails you MOVE
(imapsieve), and one language on hub and mailbox.org.

## License

GPL-3.0 -- see `LICENSE`.

## Learned

What outside sources taught, one entry per source, newest first. A source can change: each entry is what
it said when it was read.

### 2027-01-01 03:38  #FROM:getmail6 6.22.00 installed getmail and getmailcore/_retrieverbases.py

- Getmail logs `deleted` after POP3 `DELE` succeeds. It sends `QUIT` later.
  Getmail drops an old UID from its local state when it is absent from the
  server's message list after the state retention period. If the server
  later lists that UID again, getmail can retrieve it as new.

### 2026-12-30 03:05  #FROM:macOS com.apple.postfix.master.plist, master(8), postkick(1), pickup(8) (observed on hub)

- Apple's SIP-protected `/System/Library/LaunchDaemons/com.apple.postfix.master.plist`
  runs `/usr/libexec/postfix/master -e 60` on `QueueDirectories: [/var/spool/postfix/maildrop]`:
  `master` exits 60 s after startup, while stock `master.cf` sets `pickup`'s fallback scan
  wakeup to 60 s. Under load, `master` can exit with a newly dropped file still in `maildrop`,
  leaving launchd's `QueueDirectories` idle until another write or explicit wakeup.
- `postqueue -f` flushes `deferred` via `qmgr` and fails when `master` is stopped; it does not
  wake `maildrop`. `launchctl kickstart system/com.apple.postfix.master` starts a stopped `master`
  (harmless no-op if already running), and `postkick public pickup W` wakes a running `pickup`
  immediately over `/var/spool/postfix/public/pickup`.

### 2026-12-26 10:10  #FROM:doveadm 2.3.21.1 (observed on hub: a scratch maildir, and the dovecot-uidlist of a folder in use)

- `storageid` is a maildir mail's file name before `:2,`, `,S=..,W=..`
  included. Its `guid` is the same only until dovecot copies the mail: when
  the copy gets a new file name (its old one is taken in that folder), it
  keeps the original's guid, as a `G<guid>` record in `dovecot-uidlist`.
- `expunge guid X` removes every mail of the folder that has the guid X, a
  mail and its copy together. `expunge mailbox <F> uid 1,2` and `mailbox
  cache remove mailbox <F> uid 1,2` reach exactly the mails named.
- `fetch "uid storageid" mailbox <F> all` over 100 000 mails: 1.6-2.9 s.

### 2026-12-25 18:10  #FROM:dovecot 2.3.21.1 on hub, dovecot-info.log (Dec 17-25, 16,503 sessions, step f89f14)

- Keeping pre-spawned `imap` workers (`service imap { process_min_avail = 5 }`)
  avoids the macOS `SCM_RIGHTS` socket hand-over drop (2026-12-24 06:11) on TLS
  logins because `imap-login` hands the fd to an already-waiting worker instead
  of spawning one while the fd sits in flight.
- Measured over 16,503 ended IMAP sessions (Dec 17 00:00 through Dec 25 18:10,
  split at Dec 24 06:50 when `process_min_avail = 5` took effect):
  `Disconnected: Connection closed (No commands sent) in=0` dropped from 7.2%
  (695/9,718 self) and 7.9% (183/2,328 remote) before to 0.2% (5/2,451 self,
  0 in the last 25 h) and 0.4% (8/2,004 remote) after.

### 2026-12-24 06:11  #FROM:a socket passed between processes (SCM_RIGHTS; macOS 27.0, Darwin 27.0.0, measured on hub)

- A socket sent over a unix socket whose sender closes its own copy before
  the receiver has taken it may arrive shut down for reading: the first read
  is EOF, writes still work. It never happened (0 of 40) while the sender
  kept its copy open.
- The likelier the longer it is under way, EOF per 100 tries:

  | under way | 0 ms | 0.1 | 0.5 | 1 | 3 | 10 | 30 | 50 |
  |---|---|---|---|---|---|---|---|---|
  | unix socketpair | 0 | 3 | 13 | 7 | 36 | 45 | 85 | 96 |
  | TCP | 0 | 0 | 2 | 5 | 24 | 30 | 67 | 94 |

### 2026-12-24 05:50  #FROM:getmail 6.21.04 (its script `libexec/getmail`, and its logs of an outage)

- Exit 127 is getmail's own "this run failed for an account or a message"
  (`raise SystemExit(127)` after `go()`), not the shell's "command not found";
  a failed import at start gives 127 too, with no run in getmail.out.
- An account that fails (a timeout, a refused connection or login) still gets
  its result line, `0 messages (0 bytes) retrieved, 0 skipped`, as an empty
  mailbox does; only stderr says why: `<rc file>: timeout (...)`, no time in it.
- A refused login (`getmailLoginRefusedError`) writes its stderr line and
  leaves the exit code 0.
- `Retrieval error: ...` and `Filter error (...)` name one message, on stderr,
  without the account's rc file.

### 2026-12-24 05:45  #FROM:getmailcore/utilities.py of getmail 6.21.04, and `/usr/bin/trash` (macOS 27.0, observed)

- getmail writes an oldmail list to `<list>.tmp.<pid>`, opened
  `O_CREAT|O_EXCL`, and renames it over the list: a file of that name left by
  an earlier run is `[Errno 17] File exists`. A run that ends by an exception
  removes its own; one killed outright cannot.
- `trash <missing> <file>` moves the file and exits 5; with `-s` it stops at
  the missing one.

### 2026-12-20 00:30  #FROM:doveadm 2.3.21.1 (observed on the mailbox host, a scratch maildir, no -u)

- A mail file written to `tmp/`, given the old one's mtime and moved into
  `cur/` with its `:2,<flags>`, then `doveadm expunge mailbox <F> guid
  <old>`: dovecot gives the new file a new UID, the flags, keywords and
  received date (the mtime) of the old.
- Once fetched, `hdr.my-mail-id` is answered from dovecot's cache: with the
  file at mode 000 `doveadm fetch hdr.my-mail-id` still gives it.
- `expunge` or `fetch` of a guid not there: `[]`, rc 0. With NO search
  term both act on the whole folder.
- `doveadm -c <conf> save -m <F>` without `-u` stores the mail (rc 0);
  with `-u <you>` it wants the auth socket (rc 75).
- The archive is reached with `-o mail_location=maildir:<ARCHIVE>`.

### 2026-12-19 21:30  #FROM:sieve-test (Pigeonhole for Dovecot 2.3.21.1, observed on hub, as me)

- `sieve-test <script> <mail>` alone dies `Fatal` [rc 89]: it needs the dovecot
  config readable by you, `-c dovecot-my-mail-user.conf`.
- It prints `Performed actions:` then `Implicit keep:`, one ` * store message in
  folder: <name>` per fileinto/keep (an implicit keep names INBOX under the
  second), `        + add IMAP flags: \seen` under the store it applies to,
  ` * discard` for a discard, `(none)` for an empty list; then `final result:
  success` [rc 0] for every one of these.

### 2026-12-19 18:40  #FROM:hub's maildir_backup.MAIN and .bob (getmail copies, a scan of mtime vs Received)

- 20 154 of 46 528 MAIN files and 1 316 of 2 951 bob files have an mtime more
  than a day from the date of the `Received:` line below getmail's; 25 881 and
  1 575 agree within a minute. The file time is a later fetch's, not the mail's.

### 2026-12-19 17:15  #FROM:,rollout/,laptop/2026-12-19_120412.log@38f751090c (laptop, macOS 26.5.1, as me)

- An IMAP account's `EmailAliases` property is a keyed-archive array of
  dicts `{DisplayName?, EmailAddresses: [{EmailAddress, IsDefault, IsEnabled}],
  IsEnabled, IsPrimary}` (5 of 6 IMAP accounts; one holds 29 entries, 33
  address records in all). `SendingAccountIdentifier` sits at account level and
  matches an SMTP account's ZIDENTIFIER.

### 2026-12-19 16:55  #FROM:py/my-load/my-load@65ff7164a3 (my-load 0.10)

- `run --cores 0` starts immediately. A one-core request can wait for
  admission. `budget` returns the live `waiting` tickets as JSON, including
  their process ID, owner, job name, core request and request time.

### 2026-12-19 16:43  #FROM:~/Library/Accounts/Accounts4.sqlite (macOS, account property probe)

- `ZACCOUNTPROPERTY` links `ZOWNER` to `ZACCOUNT.Z_PK`. The `ZVALUE`
  roots for authentication, identity, port and direct TLS were keyed plist
  strings, integers or booleans. `SendingAccountIdentifier` matched the
  SMTP account's `ZIDENTIFIER` (1 match in 1 incoming account).

### 2026-12-19 13:47  #FROM:my-mobileconfig account schema probe 497e7f@0eee0f4fff

- SMTP accounts can lack `IdentityEmailAddress`. The incoming account's
  `SendingAccountIdentifier` identifies the selected SMTP account even then.

### 2026-12-19 13:20  #FROM:~/Library/Accounts/Accounts4.sqlite on hub (macOS 27.0, sqlite3 3.55.0)

- It is a Core Data store in WAL mode; on hub its `-wal` was 3 MB.
- The tables apple-mail reads:
  - `ZACCOUNT`: `ZIDENTIFIER`, `ZUSERNAME`, `ZACCOUNTDESCRIPTION`,
    `ZACCOUNTTYPE`, `ZPARENTACCOUNT`.
  - `ZACCOUNTTYPE`: `ZACCOUNTTYPEDESCRIPTION`.
  - `ZDATACLASS`: `ZNAME`, a BLOB that is an NSKeyedArchiver plist whose root
    is the name, e.g. `com.apple.Dataclass.Mail`.
  - The join table `Z_2ENABLEDDATACLASSES (Z_2ENABLEDACCOUNTS,
    Z_7ENABLEDDATACLASSES)`, named for the entity numbers that
    `Z_PRIMARYKEY` gives `Account` (2) and `Dataclass` (7).
- On hub, Z_PK 17 is `com.apple.Dataclass.NetworkVPN` and 18 is
  `com.apple.Dataclass.Mail`. The "On My Mac" account has 18 enabled, so
  `mac.mail.app_list-accounts.sh`, which tests 17, prints it `disabled`.
  Z_PKs belong to one database, not to macOS.
- hub's `~/Library/Mail` holds `V10/` and `PersistenceInfo.plist`.

### 2026-12-19 11:55  #FROM:doveconf -c <DOVECOT_CONF_DIR>/dovecot.conf -a (Dovecot 2.3.21.1)

- Dovecot checks anvil's client limit against the configured service process
  limits. With 40 imap-login processes, it warned that 50 was below the
  required 53. A scratch override of `service anvil { client_limit = 53 }`
  cleared the warning and kept `default_client_limit = 50`.

### 2026-12-19 07:51  #FROM:my-rollout steps 8a8c3b (Dovecot 2.3.21.1)

- At 05:27:00 and 05:27:23, the Dovecot master logged that imap-login hit
  its process limit (10) and was dropping client connections.
- At 07:38:45 and 07:39:46, the probe's TLS login succeeded, then Dovecot
  logged `No commands sent` (`in=0 out=420`). The current error log had
  no matching process-limit warning for either disconnect.

### 2026-12-17 20:57  #FROM:man launchd.plist (macOS 27.0, hub)

- `WatchPaths` starts the job when a listed path is modified; the page calls it race-prone and says
  modifications can be missed -- a job that must not miss one also needs `StartInterval`.
- `QueueDirectories` keeps the job running for as long as a listed directory is not empty: a job that
  cannot empty it (a refused archive) would be started again and again.

### 2026-12-17 20:45  #FROM:dovecot 2.3.21.1 on hub, dovecot-info.log (step 2026-12-17_201627, as root)

- A TLS session that dies after login, before its first command, is logged by the imap process as
  `Disconnected: Connection closed (No commands sent) in=0 out=420`; imap-login logs only the `Login:` line.
  With `verbose_ssl = no`, nothing says why its TLS proxy closed.
- A reached `process_limit` is a Warning in `log_path` (dovecot.log), not in `info_log_path`.

### 2026-12-17 20:20  #FROM:imaplib.py of Python 3.15.3 (read, and observed in the probe's tests)

- `IMAP4.__exit__` sends LOGOUT whenever the `with` block ends, even on an exception; on a dead socket that
  LOGOUT raises `IMAP4.abort: command: LOGOUT => socket error: EOF`, which replaces the block's own exception.
  my-mail's dovecot probe therefore closes a broken session without LOGOUT.

### 2026-12-17 09:16  #FROM:doveadm 2.3.21.1 pw (observed on hub, a dummy password)

- Without `-O`, `doveadm pw` dies (rc 75): it reads
  `/opt/homebrew/etc/dovecot/dovecot.conf`, which hub does not have.
- `doveadm -O pw -t <hash>` with no terminal of its own reads the password
  from stdin: a match prints `<hash> (verified)`, rc 0; a mismatch
  `Fatal: reverse password verification check failed: Password mismatch`,
  rc 75. A `{BLF-CRYPT}` hash verifies this way.

### 2026-12-14 12:30  #FROM:dovecot-lda, doveadm 2.3.21.1 (observed on hub, a scratch maildir)

- A maildir mail's received date (IMAP INTERNALDATE) is its file's mtime,
  but dovecot-lda caches it (`date.received`) when it stores the mail: a
  later `touch` changes nothing `doveadm fetch date.received` shows.
- `doveadm force-resync` keeps the cached date; `doveadm mailbox cache
  remove mailbox <F> ( guid X OR guid Y )` drops it (`[{"mailbox": ...,
  "result":"ok"}]`, rc 0; no match: `[]`, rc 0), and the next read takes
  the mtime.
- getmail writes its own `Received: from <POP3 host> ... with POP3-SSL
  getmail6 ...; <fetch time>` on top: the provider's time is the line
  below it.
- `email.utils.parsedate_to_datetime` returns `-0000` as a naive datetime;
  `mktime_tz(parsedate_tz(s))` gives the epoch.

### 2026-12-13 17:59  #FROM:doveadm help pw (Dovecot 2.3)

Dovecot’s standalone `pw -t` verifier requires the stored hash as a
command-line argument. `password set` verifies a {PBKDF2} hash inside
the process; any other scheme only doveadm can verify, so that hash is on
doveadm's argv while it runs (the password never is).

### 2026-11-18 11:40  #FROM:https://kb.mailbox.org/de/privat/e-mail/den-mailbox-org-spamfilter-konfigurieren/

- No sender whitelist or allow list. The one per-sender control is a blacklist (Alle Einstellungen >
  Spam und Papierkorb > E-Mail-Blacklist): mailbox.org's servers then reject that sender's mail.
- The content filter's verdict either rejects the mail or files it into a folder you choose (Junk, say);
  the technical filters (greylisting, SMTP plausibility, RBL) always reject, even where the content filter
  would only file the mail. Settings: Alle Einstellungen > Spam und Papierkorb > Spam-Einstellungen.

### 2026-11-18 11:40  #FROM:https://kb.mailbox.org/de/privat/e-mail/spam-und-virenschutz-bei-mailbox/

- Mail is checked in real time on receipt; clear spam is rejected at SMTP, with a bounce to the sender.
- The spam, junk and ham folders are off by default.

### 2026-11-18 11:40  #FROM:https://kb.mailbox.org/de/privat/e-mail/serverseitig-e-mails-filtern-mit-sieve-regeln/

- Sieve rules act only in INBOX -- your own rules and the spam and virus filters alike; external accounts
  are not filtered. Filters influence each other; no order between them is given.

### 2026-11-18 11:40  #FROM:https://kb.mailbox.org/de/privat/faq/warum-bekomme-ich-spam/

- Names no whitelist and no order of the filters.

What it means for the warnings (`[relay] MAIL_TO` at mailbox.org): no setting exempts warn-mail@site.example,
and a Sieve `keep` cannot undo a rejection on receipt. A rejected warning bounces to the relay, where
`watch`'s `relay-postfix` row FAILs on it; one filed into a spam folder never reaches getmail (POP3, INBOX
only), so triage reports that day's heartbeat missing. On 2026-11-18 rspamd scored the warnings -2.2 to
-11.1 (`X-Rspamd-Score`, spam at 15).
