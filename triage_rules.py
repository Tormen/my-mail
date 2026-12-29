"""my-mail's triage rules: which warning needs you, which a rule proves harmless.

Each rule is a short function with a code; the FIRST rule that answers
decides. A rule that raises, or no rule at all, is PASS: doubt means the
attention folder (PASS_FOLDER). Every rule has its adversarial test in TESTS
under its own code (a guard in my-mail's suite fails a rule without one):
teaching triage something is a new rule plus its test, released through the
suite like any code.

A PROBLEM is known by its KEY (problem_key): the sender, and -- for a pair
in PAIRS -- what failed, else its subject with the digits taken out. A
problem PASSed is OPEN until its recovery arrives or REPEAT_WINDOW passes;
while it is held or open, the same problem again is no news (R007).

Pure logic: the engine in my_mail.py reads the mail, keeps the state and
files the mail; nothing here touches a file.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Callable, Final, Literal


@dataclass(frozen=True)
class WarnMail:
    """One warning as triage sees it."""
    key: str       # its file name in the warn folder: the handle a HOLD is released by
    host: str      # the sending host (X-My-Warn-Host)
    subject: str   # without the '[host] ' the relay puts in front
    proven: bool   # its origin is proven (the relay's DKIM, or only the mailbox host received it)
    at: int        # arrived, epoch
    prio: bool = False  # sender asked for --prio (X-My-Warn-Prio: 1)


@dataclass(frozen=True)
class Held:
    """A warning waiting for its recovery until `until`."""
    key: str
    host: str
    subject: str
    code: str
    since: int
    until: int
    problem: str = ""   # its problem_key


@dataclass(frozen=True)
class Open:
    """A problem passed to you, not yet recovered: its copy in PASS_FOLDER."""
    problem: str   # problem_key
    copy: str      # the copy's file name in PASS_FOLDER ('' when there is none)
    since: int     # passed, epoch


@dataclass(frozen=True)
class PrioSender:
    """One sender's --prio history within PRIO_WINDOW."""
    passed: tuple[int, ...] = ()
    held: int = 0
    first_held: int = 0
    last_held: int = 0
    alerted: int = 0
    alerted_held: int = 0
    subjects: tuple[str, ...] = ()


@dataclass(frozen=True)
class Known:
    """What triage already has: the warnings held, the problems open, and per-sender --prio history."""
    held: tuple[Held, ...] = ()
    open: tuple[Open, ...] = ()
    prio: tuple[tuple[str, PrioSender], ...] = ()


@dataclass(frozen=True)
class Settings:
    heartbeat_hosts: frozenset[str]
    flap_window: int     # seconds a problem waits for its recovery
    repeat_window: int = 86400   # seconds a problem passed stays open: the same again is no news
    prio_max: int = 1            # max --prio mails per sender within prio_window
    prio_window: int = 3600      # seconds a sender's --prio limit window lasts


@dataclass(frozen=True)
class Verdict:
    kind: Literal["ACK", "HOLD", "PASS"]
    code: str
    reason: str
    until: int = 0                 # HOLD: when it becomes PASS
    acks: tuple[str, ...] = ()     # ACK: held warnings acknowledged with it (by key)
    problem: str = ""              # HOLD/PASS: the problem it opens; ACK by R005: the problem it closes

    def __post_init__(self) -> None:
        assert re.fullmatch(r"R\d{3}", self.code), self.code
        assert (self.kind == "HOLD") == (self.until > 0), (self.kind, self.until)
        assert not self.acks or self.kind == "ACK", self.kind


Rule = Callable[[WarnMail, Known, Settings], "Verdict | None"]

HEARTBEAT: Final = "[heartbeat]"
TEST_MAIL: Final = re.compile(r"my-mail test mail\b")

# (problem, recovery): their groups name WHAT failed -- with the sender, the
# problem's key. Matched at the subject's start, the '[host] ' taken off.
PAIRS: Final[list[tuple[re.Pattern[str], re.Pattern[str]]]] = [
    # my-send-ip: '<target> unreachable since 09:38 [ssh rc 255]' / '<target> back, down 09:38-09:44 [6 min]'
    (re.compile(r"(\S+) unreachable since \d\d:\d\d\b"), re.compile(r"(\S+) back, down \d\d:\d\d-\d\d:\d\d\b")),
    # my-rollout: 'my-rollout laptop: the fetch of src/ failed [rc 1]', '... the auto run STILL failing ...'
    #             / 'my-rollout laptop: the fetch works again'
    (re.compile(r"my-rollout (\S+): the (\w+(?: run)?)(?: of \S+)? (?:failed|STILL failing)\b"),
     re.compile(r"my-rollout (\S+): the (\w+(?: run)?) works again\b")),
    # my-mail watch: 'my-mail: postfix FAIL -- ...', '... still FAIL since', '... flapping --',
    #                '... calm again, FAIL since' / 'my-mail: postfix ok again', '... calm again, ok since'
    (re.compile(r"my-mail: ([\w-]+(?: log| guard)?) (?:FAIL|WARN|still|flapping|calm again, (?:FAIL|WARN))\b"),
     re.compile(r"my-mail: ([\w-]+(?: log| guard)?) (?:ok again|calm again, ok)\b")),
    # 'hub: upload -- 1 upload(s) failed ...' / 'hub: RESOLVED: upload'
    (re.compile(r"(\w+): (\w+) -- "), re.compile(r"(\w+): RESOLVED: (\w+)\b")),
]
# a state documented, nothing wrong: acknowledged, readable in the warn folder
INFO: Final[list[re.Pattern[str]]] = [
    re.compile(r"\[dnf-automatic\] .* update report\b"),       # what dnf installed
    re.compile(r"\[aide\] .* now in the baseline\b"),          # what aide took into its baseline
]
MORE: Final = re.compile(r" \(\+\d+ more\)$")  # the flood guard's summary of repeats


def pair_of(subject: str) -> tuple[str, int, str] | None:
    """('problem' or 'recovery', the pair's index, what failed) -- or None."""
    for i, (problem, recovery) in enumerate(PAIRS):
        for side, rx in (("recovery", recovery), ("problem", problem)):
            m = rx.match(subject)
            if m is not None:
                return side, i, "|".join(m.groups())
    return None


def warn_sender(host: str, subject: str) -> str:
    """The sender of a warning: the host and the subject's first word
    ('hub my-ai', 'vps aide'; the word after the host's own name in
    'hub: upload ...'); triage's own alerts ('-') are 'triage'."""
    if host == "-":
        return "triage"
    words = [w for w in (x.strip("[]:") for x in subject.split()) if w]
    if words[:1] == [host]:
        words = words[1:]
    return f"{host} {words[0] if words else '?'}"


def problem_key(w: WarnMail) -> str:
    """The sender and what failed: a pair's groups, else the subject with
    its digits (times, counts, rc) and the flood guard's '(+N more)' taken out."""
    p = pair_of(w.subject)
    if p is not None:
        return f"{w.host}|P{p[1]}|{p[2]}"
    return f"{w.host}|{re.sub(r'[0-9]+', '#', MORE.sub('', w.subject))}"


def r001(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """Origin not proven: anyone can write 'X-My-Warn-Host:' into a mail."""
    return None if w.proven else Verdict("PASS", "R001", "origin not proven", problem=problem_key(w))


def r002(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """A heartbeat from a host whose heartbeat is expected."""
    if w.subject == HEARTBEAT and w.host in s.heartbeat_hosts:
        return Verdict("ACK", "R002", "heartbeat")
    return None


def r003(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """A heartbeat from a host nobody expects: a new host, or a renamed one."""
    if w.subject == HEARTBEAT:
        return Verdict("PASS", "R003", f"heartbeat from {w.host}, not in HEARTBEAT_HOSTS", problem=problem_key(w))
    return None


def r006(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """A test mail must be SEEN to arrive -- every one of them."""
    return Verdict("PASS", "R006", "a test mail") if TEST_MAIL.match(w.subject) else None


def r009(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """A --prio warning: straight into PASS_FOLDER at once, unless its sender
    already reached PRIO_MAX within PRIO_WINDOW or repeated an open problem."""
    if not w.prio:
        return None
    sender = warn_sender(w.host, w.subject)
    ps = next((p for name, p in k.prio if name == sender), PrioSender())
    recent = [t for t in ps.passed if w.at - t < s.prio_window]
    if len(recent) >= s.prio_max:
        win = (f"{s.prio_window // 3600}h" if s.prio_window and s.prio_window % 3600 == 0
               else f"{s.prio_window // 60}m" if s.prio_window and s.prio_window % 60 == 0
               else f"{s.prio_window}s")
        return Verdict("ACK", "R009", f"prio limit ({len(recent)}/{s.prio_max} per {win}) for {sender}")
    key = problem_key(w)
    if any(h.problem == key for h in k.held) or any(o.problem == key and w.at - o.since < s.repeat_window for o in k.open):
        return Verdict("ACK", "R009", f"prio repeat for {sender}, still open")
    return Verdict("PASS", "R009", f"prio from {sender}", problem=key)


def r008(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """A state documented (INFO): nothing is wrong, it needs nobody."""
    return Verdict("ACK", "R008", "informational") if any(rx.match(w.subject) for rx in INFO) else None


def r005(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """A recovery: its problem, held or open, from the same sender, is over."""
    p = pair_of(w.subject)
    if p is None or p[0] != "recovery":
        return None
    key = problem_key(w)
    held = tuple(h.key for h in k.held if h.problem == key)
    opened = any(o.problem == key for o in k.open)
    why = (f"recovery of {p[2]}" + (" -- its problem held" if held else " -- its problem was passed" if opened
                                    else " -- no problem known"))
    return Verdict("ACK", "R005", why, acks=held, problem=key)


def r007(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """The same problem again while it is held, or open within REPEAT_WINDOW: you have it."""
    key = problem_key(w)
    if any(h.problem == key for h in k.held):
        return Verdict("ACK", "R007", "the same problem is held")
    for o in k.open:
        if o.problem == key and w.at - o.since < s.repeat_window:
            return Verdict("ACK", "R007", f"passed {time.strftime('%Y-%m-%d %H:%M', time.localtime(o.since))}, still open")
    return None


def r004(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    """A problem of a pair: held until FLAP_WINDOW for its recovery."""
    p = pair_of(w.subject)
    if p is None or p[0] != "problem":
        return None
    return Verdict("HOLD", "R004", f"{p[2]}: waits {s.flap_window // 60} min for its recovery",
                   until=w.at + s.flap_window, problem=problem_key(w))


def r999(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
    return Verdict("PASS", "R999", "no rule", problem=problem_key(w))


RULES: Final[list[tuple[str, Rule]]] = [
    ("R001", r001), ("R002", r002), ("R003", r003), ("R006", r006), ("R009", r009), ("R008", r008), ("R005", r005),
    ("R007", r007), ("R004", r004), ("R999", r999),
]


def decide(w: WarnMail, k: Known, s: Settings) -> Verdict:
    """The first rule that answers; a rule that raises is PASS with its code."""
    for code, rule in RULES:
        try:
            v = rule(w, k, s)
        except Exception as e:  # a broken rule must not lose a warning: it needs you
            return Verdict("PASS", code, f"rule failed: {type(e).__name__}: {e}")
        if v is not None:
            return v
    return Verdict("PASS", "R999", "no rule")


# =========================================================================
# each rule's adversarial test -- `my-mail --run-tests R002`
# =========================================================================

Check = Callable[[str, bool], None]
S: Final = Settings(frozenset({"hub", "laptop"}), 900, 86400)
NONE: Final = Known()


def wn(subject: str, host: str = "laptop", proven: bool = True, at: int = 1_000_000, key: str = "k1",
       prio: bool = False) -> WarnMail:
    return WarnMail(key, host, subject, proven, at, prio)


def held_for(subject: str, host: str = "laptop", key: str = "k0") -> Held:
    return Held(key, host, subject, "R004", 0, 2_000_000, problem_key(wn(subject, host)))


UNREACH: Final = "vps unreachable since 09:38 [ssh rc 255]"
BACK: Final = "vps back, down 09:38-09:44 [6 min]"


def t_r001(check: Check) -> None:
    v = decide(wn(HEARTBEAT, proven=False), NONE, S)
    check("R001: a forged heartbeat (origin not proven) is PASS, not ACK", (v.kind, v.code) == ("PASS", "R001"))
    v = decide(wn(BACK, proven=False), Known((held_for(UNREACH),)), S)
    check("R001: ...nor can a forged 'back' acknowledge a held warning", v.kind == "PASS" and not v.acks)


def t_r002(check: Check) -> None:
    v = decide(wn(HEARTBEAT, host="hub"), NONE, S)
    check("R002: a proven heartbeat from a listed host is ACK", (v.kind, v.code) == ("ACK", "R002"))
    v = decide(wn(HEARTBEAT + " extra"), NONE, S)
    check("R002: a subject that only STARTS with [heartbeat] is not one", v.code != "R002")


def t_r003(check: Check) -> None:
    v = decide(wn(HEARTBEAT, host="newhost"), NONE, S)
    check("R003: a heartbeat from a host not in HEARTBEAT_HOSTS is PASS", (v.kind, v.code) == ("PASS", "R003"))


def t_r004(check: Check) -> None:
    v = decide(wn(UNREACH, at=5000), NONE, S)
    check("R004: 'unreachable since' is HOLD until arrival + FLAP_WINDOW",
          (v.kind, v.code, v.until) == ("HOLD", "R004", 5900))
    v = decide(wn("disk vps unreachable soon"), NONE, S)
    check("R004: 'unreachable' without 'since HH:MM' is not held", v.kind == "PASS")
    for subj in ("my-rollout laptop: the fetch of src/ failed [rc 1]", "my-rollout hub: the auto run failed [rc 1]",
                 "my-mail: postfix FAIL -- 1 deferred", "my-mail: fetch log WARN -- 2 new error line(s)",
                 "hub: upload -- 1 upload(s) failed on 20261117 (UTC)"):
        v = decide(wn(subj), NONE, S)
        check(f"R004: a known pair's problem is held for its recovery: {subj[:40]}", (v.kind, v.code) == ("HOLD", "R004"))
    v = decide(wn("my-mail: dovecot calm again, ok since 12:00 -- * OK"), NONE, S)
    check("R004: 'calm again, ok' is a recovery, never held", v.kind == "ACK")
    v = decide(wn("my-mail: dovecot calm again, FAIL since 12:00 -- TLS fails"), NONE, S)
    check("R004: 'calm again, FAIL' is a problem -- calm, but not ok", (v.kind, v.code) == ("HOLD", "R004"))
    v = decide(wn("my-rollout laptop: the read of denied checks (my-fda denied)"), NONE, S)
    check("R004: a my-rollout subject that names no failure is no pair problem", v.code == "R999")


def t_r005(check: Check) -> None:
    h = held_for(UNREACH)
    v = decide(wn(BACK), Known((h,)), S)
    check("R005: 'back' with its 'unreachable' held is ACK, acknowledging the held one",
          (v.kind, v.code, v.acks) == ("ACK", "R005", ("k0",)))
    v = decide(wn(BACK, host="hub"), Known((h,)), S)
    check("R005: another sender's 'back' does not acknowledge laptop's 'unreachable'", not v.acks)
    v = decide(wn("pdns back, down 09:38-09:44 [6 min]"), Known((h,)), S)
    check("R005: a 'back' of another target does not either", not v.acks)
    fetch = held_for("my-rollout laptop: the fetch of src/ failed [rc 1]")
    v = decide(wn("my-rollout laptop: the fetch works again"), Known((fetch,)), S)
    check("R005: my-rollout's 'works again' acknowledges its held 'failed'", (v.kind, v.acks) == ("ACK", ("k0",)))
    v = decide(wn("my-rollout laptop: the auto run works again"), Known((fetch,)), S)
    check("R005: ...but the auto run's recovery not the fetch's problem", v.kind == "ACK" and not v.acks)
    key = problem_key(wn("hub: upload -- 1 upload(s) failed", host="hub"))
    v = decide(wn("hub: RESOLVED: upload", host="hub"), Known(open=(Open(key, "c1", 0),)), S)
    check("R005: a recovery of a problem already passed closes it (ACK, its key)",
          (v.kind, v.code, v.problem) == ("ACK", "R005", key) and not v.acks)


def t_r006(check: Check) -> None:
    v = decide(wn("my-mail test mail"), NONE, S)
    check("R006: a test mail is PASS (it must be seen)", (v.kind, v.code) == ("PASS", "R006"))
    v = decide(wn("my-mail test mail"), Known(open=(Open(problem_key(wn("my-mail test mail")), "c", 999_000),)), S)
    check("R006: ...every one -- a second within REPEAT_WINDOW is PASS too", (v.kind, v.code) == ("PASS", "R006"))
    v = decide(wn("my-warn test mail"), NONE, S)
    check("R006: my-warn's test mail is no test mail of ours any more -- my-warn is gone", v.code != "R006")


def t_r007(check: Check) -> None:
    subj = "my-ai: py/my-plex unknown for 30m03s on hub"
    o = Open(problem_key(wn(subj, host="hub")), "c", 1_000_000)
    v = decide(wn("my-ai: py/my-plex unknown for 30m05s on hub", host="hub", at=1_000_000 + 3600), Known(open=(o,)), S)
    check("R007: the same problem (digits aside) passed an hour ago and open is ACK", (v.kind, v.code) == ("ACK", "R007"))
    v = decide(wn("my-ai: py/my-plex unknown for 30m05s on hub", host="hub", at=1_000_000 + 86400), Known(open=(o,)), S)
    check("R007: ...after REPEAT_WINDOW it is shown again", v.kind == "PASS")
    v = decide(wn("my-ai: py/my-docs unknown for 30m05s on hub", host="hub", at=1_000_100), Known(open=(o,)), S)
    check("R007: another project's 'unknown' is another problem", v.kind == "PASS")
    v = decide(wn(subj, host="laptop", at=1_000_100), Known(open=(o,)), S)
    check("R007: the same subject from another host is another problem", v.kind == "PASS")
    v = decide(wn("os-update: FAILED [rc 1] on laptop (+2 more)", at=1_000_100),
               Known(open=(Open(problem_key(wn("os-update: FAILED [rc 1] on laptop")), "c", 1_000_000),)), S)
    check("R007: the flood guard's '(+N more)' is the same problem", v.code == "R007")
    still = "my-rollout hub: the auto run STILL failing [rc 1] -- since 2026-11-17 01:05:02, 17 ticks"
    v = decide(wn(still, host="hub"), Known((held_for("my-rollout hub: the auto run failed [rc 1]", host="hub"),)), S)
    check("R007: 'STILL failing' while its 'failed' is held is ACK, not a second hold", (v.kind, v.code) == ("ACK", "R007"))


def t_r008(check: Check) -> None:
    v = decide(wn("[dnf-automatic] vps-0000 update report (+1 more)", host="vps"), NONE, S)
    check("R008: dnf-automatic's update report documents a state: ACK", (v.kind, v.code) == ("ACK", "R008"))
    v = decide(wn("[aide] vps after dnf: 66 changed path(s) no package owns -- now in the baseline", host="vps"), NONE, S)
    check("R008: aide's 'now in the baseline' too", (v.kind, v.code) == ("ACK", "R008"))
    v = decide(wn("[aide] vps-0000 file integrity check (exit 7)", host="vps"), NONE, S)
    check("R008: aide's integrity check (exit 7: changes found) is NOT informational -- PASS", v.kind == "PASS")
    v = decide(wn("[dnf-automatic] vps-0000 update report", host="vps", proven=False), NONE, S)
    check("R008: ...and an unproven one is PASS (R001 first)", (v.kind, v.code) == ("PASS", "R001"))


def t_r009(check: Check) -> None:
    v = decide(wn(UNREACH, prio=True), NONE, S)
    check("R009: a proven --prio warning passes at once, even for a pair problem that R004 would hold",
          (v.kind, v.code) == ("PASS", "R009"))
    v = decide(wn("[dnf-automatic] vps-0000 update report", host="vps", prio=True), NONE, S)
    check("R009: a proven --prio warning bypasses R008 (informational)", (v.kind, v.code) == ("PASS", "R009"))
    v = decide(wn("my-ai: urgent", proven=False, prio=True), NONE, S)
    check("R009: an unproven --prio warning still hits R001 first (never trusted)", (v.kind, v.code) == ("PASS", "R001"))
    k = Known(prio=(("laptop tool-a", PrioSender(passed=(1_000_000,))),))
    v = decide(wn("tool-a: brand new subject", at=1_000_002, prio=True), k, S)
    check("R009: same sender over PRIO_MAX within PRIO_WINDOW -> ACK R009 even with a brand-new subject",
          (v.kind, v.code) == ("ACK", "R009") and "laptop tool-a" in v.reason)
    v = decide(wn("tool-b: healthy alert", at=1_000_002, prio=True), k, S)
    check("R009: a second healthy sender on the same host still passes", (v.kind, v.code) == ("PASS", "R009"))
    v = decide(wn("tool-a: brand new subject", at=1_000_000 + S.prio_window, prio=True), k, S)
    check("R009: after PRIO_WINDOW expires, the sender passes again", (v.kind, v.code) == ("PASS", "R009"))
    s2 = Settings(S.heartbeat_hosts, S.flap_window, S.repeat_window, prio_max=3, prio_window=3600)
    o = Open(problem_key(wn("tool-a: same problem")), "c1", 1_000_000)
    v = decide(wn("tool-a: same problem", at=1_000_002, prio=True),
               Known(open=(o,), prio=(("laptop tool-a", PrioSender(passed=(1_000_000,))),)), s2)
    check("R009: repeating an open problem still hits ACK R009 even when PRIO_MAX > 1",
          (v.kind, v.code) == ("ACK", "R009") and "repeat" in v.reason)


def t_r999(check: Check) -> None:
    v = decide(wn("RAID degraded disk5"), NONE, S)
    check("R999: anything else is PASS, opening its problem",
          (v.kind, v.code) == ("PASS", "R999") and v.problem == "laptop|RAID degraded disk#")

    def boom(w: WarnMail, k: Known, s: Settings) -> Verdict | None:
        raise ValueError("bug")
    RULES.insert(0, ("R000", boom))
    try:
        v = decide(wn(HEARTBEAT, host="hub"), NONE, S)
    finally:
        RULES.pop(0)
    check("R999: a rule that raises is PASS, naming the rule -- never a lost warning",
          (v.kind, v.code) == ("PASS", "R000") and "bug" in v.reason)


TESTS: Final[dict[str, Callable[[Check], None]]] = {
    "R001": t_r001, "R002": t_r002, "R003": t_r003, "R004": t_r004, "R005": t_r005, "R006": t_r006,
    "R007": t_r007, "R008": t_r008, "R009": t_r009, "R999": t_r999,
}
