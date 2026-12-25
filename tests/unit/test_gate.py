"""The gate's rules (Block 3.2): it must catch what Hermes could get wrong, without the video."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from pipeline import db, gate  # noqa: E402

WORDS = [
    ("Popiješ", 1.3, 1.6), ("samo", 1.6, 1.9), ("jednu", 1.9, 2.2), ("čašu", 2.2, 2.5),
    ("vina", 2.5, 2.9), ("i", 2.9, 3.0), ("zaboli", 3.0, 3.3), ("te", 3.3, 3.4),
    ("glava.", 3.4, 3.8), ("Možda", 4.0, 4.3), ("nije", 4.3, 4.6), ("mamurluk.", 4.6, 5.2),
]


@pytest.fixture()
def job(tmp_path: Path) -> Path:
    (tmp_path / "work").mkdir()
    tr = [{"text": "x", "words": [{"w": w, "s": s, "e": e, "p": 0.95} for w, s, e in WORDS]}]
    (tmp_path / "work" / "tr.json").write_text(json.dumps(tr), encoding="utf-8")
    (tmp_path / "work" / "regions.json").write_text(json.dumps(
        {"regions": [[0.8, 3.8], [4.0, 6.2]], "duration": 6.4}), encoding="utf-8")
    return tmp_path


def cfg(**kw) -> dict:
    base = {"src": "src.mp4", "start": 0.8, "end": 6.2, "title": "OVO NIJE MAMURLUK!",
            "subtitle": "Histaminska intolerancija", "fixes": [], "keep_pauses": [], "card_from_word": ""}
    base.update(kw)
    return base


def dec(**kw) -> dict:
    base = {"hold": False, "title": "OVO NIJE MAMURLUK!", "subtitle": "Histaminska intolerancija",
            "credentials": "", "start": 0.8, "end": 6.2, "until_word": "glava.", "intro_y": 1080,
            "card_from_word": "", "fixes": [], "keep_pauses": [], "segments": [],
            "notes_for_jure": "ok"}
    base.update(kw)
    return base


def test_a_valid_decision_passes_every_rule_and_only_misses_the_video(job: Path):
    reasons = gate.check(job, cfg(), dec(), {"MAX_MAIL_MB": "17", "scripts": []})
    assert reasons == ["out.mp4 ne postoji"]


def test_hold_stops_immediately(job: Path):
    reasons = gate.check(job, cfg(), dec(hold=True, hold_reason="nema smijeha"), {"scripts": []})
    assert len(reasons) == 1 and "nema smijeha" in reasons[0]


def test_title_that_differs_between_decision_and_config_is_refused(job: Path):
    reasons = gate.check(job, cfg(title="DRUGI NASLOV"), dec(), {"scripts": []})
    assert any("ne slažu" in r for r in reasons)


def test_an_uncertain_word_on_screen_must_be_fixed_or_checked(job: Path):
    tr = json.loads((job / "work" / "tr.json").read_text())
    tr[0]["words"][3]["p"] = 0.3  # "čašu"
    (job / "work" / "tr.json").write_text(json.dumps(tr))
    reasons = gate.check(job, cfg(), dec(), {"scripts": []})
    assert any("nesigurna riječ" in r and "čašu" in r for r in reasons)
    ok = gate.check(job, cfg(), dec(checked_words=["čašu"]), {"scripts": []})
    assert not any("nesigurna" in r for r in ok)


def test_script_cut_below_seventy_percent_is_held(job: Path):
    long_script = "Popiješ samo jednu čašu vina i zaboli te glava. Ovo je cijela rečenica koju mama nije rekla."
    reasons = gate.check(job, cfg(), dec(), {"scripts": [long_script]})
    assert any("pokrivenost skripte" in r for r in reasons)


def test_words_after_the_last_speech_are_invented(job: Path):
    tr = json.loads((job / "work" / "tr.json").read_text())
    tr[0]["words"].append({"w": "Hvala", "s": 6.3, "e": 6.4, "p": 0.9})
    tr[0]["words"].append({"w": "što", "s": 6.4, "e": 6.5, "p": 0.9})
    (job / "work" / "tr.json").write_text(json.dumps(tr))
    reasons = gate.check(job, cfg(end=6.6), dec(end=6.6), {"scripts": []})
    assert any("poslije zadnjeg govora" in r for r in reasons)


def test_invented_tail_that_a_fix_deletes_is_not_a_reason(job: Path):
    tr = json.loads((job / "work" / "tr.json").read_text())
    tr[0]["words"] += [{"w": "Hvala", "s": 6.3, "e": 6.4, "p": 0.9},
                       {"w": "što", "s": 6.4, "e": 6.5, "p": 0.9},
                       {"w": "pratite", "s": 6.5, "e": 6.6, "p": 0.9},
                       {"w": "kanal.", "s": 6.6, "e": 6.7, "p": 0.9}]
    (job / "work" / "tr.json").write_text(json.dumps(tr))
    fix = [{"from": ["Hvala", "što", "pratite", "kanal."], "to": []}]
    reasons = gate.check(job, cfg(end=6.8, fixes=fix), dec(end=6.8, fixes=fix), {"scripts": []})
    assert not any("poslije zadnjeg govora" in r for r in reasons)


def test_a_provisional_config_from_candidates_is_refused(job: Path):
    reasons = gate.check(job, cfg(provisional=True), dec(), {"scripts": []})
    assert any("privremen" in r for r in reasons)


def test_mail_refuses_without_smtp_instead_of_sending_nothing(job: Path):
    (job / "out.mp4").write_bytes(b"x")
    with pytest.raises(RuntimeError, match="SMTP"):
        gate.mail(job, cfg(), {"PIPELINE_MODE": "shadow"})


def test_the_mail_carries_a_one_time_review_link(job: Path, tmp_path: Path, monkeypatch):
    """Decision D16 with no app: she opens the link from the mail and pins the correction on the video."""
    (job / "out.mp4").write_bytes(b"x")
    con = db.connect(tmp_path)
    body = {}

    def fake_send(env, subject, text, to, attachment=None):
        body["text"] = text
        return to

    monkeypatch.setattr(gate, "send_message", fake_send)
    env = {"PIPELINE_MODE": "shadow", "MAIL_JURE": "jure@example.com", "INBOX_BIND": "10.0.0.5", "INBOX_PORT": "8787"}
    gate.mail(job, cfg(), env, con)
    assert "/review/login?code=" in body["text"], "a mail without the link leaves her no way to ask for a change"
    assert "http://10.0.0.5:8787" in body["text"]


def test_the_weekly_self_test_mails_a_line_and_no_video(job: Path, monkeypatch):
    (job / "package").mkdir(exist_ok=True)
    (job / "package/manifest.json").write_text(json.dumps({"device": "selftest"}), encoding="utf-8")
    sent = []
    monkeypatch.setattr(gate, "send_message", lambda env, subject, text, to, attachment=None: sent.append((subject, attachment)) or to)
    assert gate.mail(job, cfg(), {"PIPELINE_MODE": "auto", "MAIL_JURE": "j@example.com", "MAIL_MOM": "m@example.com"}, None, to="j@example.com") == "j@example.com"
    assert sent == [("mama-pipeline: samotest je napravio video", None)]


def test_a_cut_of_many_minutes_is_refused_before_the_render(job: Path):
    (job / "work").mkdir(exist_ok=True)
    (job / "work" / "plan.json").write_text(json.dumps({"duration": 170.0}), encoding="utf-8")
    assert gate.too_long(job, cfg()) == [], "a recipe of almost three minutes is fine"
    (job / "work" / "plan.json").write_text(json.dumps({"duration": 1260.0}), encoding="utf-8")
    assert "21 min" in gate.too_long(job, cfg())[0]


class FakeSMTP:
    """smtplib.SMTP stand in: advertises a SIZE limit like smtp.gmail.com and records what was sent."""
    limit = 35882577
    sent: list = []

    def __init__(self, host, port, timeout):
        self.timeout = timeout
        self.esmtp_features = {"size": str(self.limit)}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context):
        assert context.check_hostname, "the app password only goes to a server that proves who it is"
        pass

    def login(self, user, password):
        pass

    def send_message(self, msg):
        FakeSMTP.sent.append((msg, self.timeout))


SMTP_ENV = {"SMTP_USER": "jure@example.com", "SMTP_APP_PASSWORD": "x"}


def test_a_25_mb_video_fits_gmails_smtp_limit_and_gets_time_to_upload(tmp_path, monkeypatch):
    monkeypatch.setattr(gate.smtplib, "SMTP", FakeSMTP)
    FakeSMTP.sent = []
    video = tmp_path / "out.mp4"
    video.write_bytes(b"\0" * 25_000_000)
    gate.send_message(SMTP_ENV, "Tvoj video je gotov: TEST", "tekst", "mama@example.com", attachment=video)
    msg, timeout = FakeSMTP.sent[0]
    assert len(msg.as_bytes()) < FakeSMTP.limit, "base64 makes 25 MB about 34.2 MB, under 35,882,577 bytes"
    assert timeout >= 250, "at least 1 Mbit/s, not a fixed 60 s for the whole upload"


def test_the_app_password_works_the_way_google_shows_it_and_a_wrong_one_is_explained(monkeypatch):
    """Copied from Google it has non breaking spaces, and smtplib died on them with a UnicodeEncodeError."""
    from pipeline import doctor
    used = []

    class Asks(FakeSMTP):
        def login(self, user, password):
            used.append(password)
            if password == "kriva":
                raise gate.smtplib.SMTPAuthenticationError(535, b"5.7.8 Username and Password not accepted")
    monkeypatch.setattr(gate.smtplib, "SMTP", Asks)
    env = {"SMTP_USER": "a@gmail.com", "MAIL_JURE": "j@example.com", "MAIL_MOM": "m@example.com"}
    assert doctor.mail({**env, "SMTP_APP_PASSWORD": "abcd\u00a0efgh\u00a0ijkl mnop"})[0] == doctor.OK and used == ["abcdefghijklmnop"]
    mark, text = doctor.mail({**env, "SMTP_APP_PASSWORD": "kriva"})
    assert mark == doctor.BAD and "lozinka za aplikacije od 16 slova" in text


def test_a_message_over_the_servers_limit_is_refused_with_a_clear_reason(tmp_path, monkeypatch):
    monkeypatch.setattr(gate.smtplib, "SMTP", FakeSMTP)
    FakeSMTP.sent = []
    video = tmp_path / "out.mp4"
    video.write_bytes(b"\0" * 27_000_000)
    with pytest.raises(RuntimeError, match="server prima najviše 35.9 MB"):
        gate.send_message(SMTP_ENV, "s", "t", "mama@example.com", attachment=video)
    assert FakeSMTP.sent == []


def test_mamactl_test_mail_can_attach_the_largest_video(tmp_path, monkeypatch, capsys):
    import mamactl
    monkeypatch.setattr(gate.smtplib, "SMTP", FakeSMTP)
    FakeSMTP.sent = []
    env = tmp_path / "mama.env"
    env.write_text("SMTP_USER=jure@example.com\nSMTP_APP_PASSWORD=x\nMAIL_JURE=jure@example.com\n", encoding="utf-8")
    monkeypatch.setenv("MAMA_ENV", str(env))
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    video = tmp_path / "big.mp4"
    video.write_bytes(b"\0" * 1_000_000)
    mamactl.main(["test-mail", "--attach", str(video)])
    assert "s privitkom 1.0 MB" in capsys.readouterr().out
    assert any(p.get_filename() == "video.mp4" for p in FakeSMTP.sent[0][0].iter_attachments())


def test_a_voice_that_runs_away_from_the_lips_is_refused(job: Path):
    """E15 in the pipeline: the acne video ran 560 ms ahead before the fix, and nobody measured it."""
    (job / "work" / "sync.json").write_text(json.dumps({"median_ms": 240, "offsets_ms": [200, 240, 260]}),
                                           encoding="utf-8")
    reasons = gate.sync_reasons(job)
    assert reasons and "240 ms" in reasons[0] and "voice_advance" in reasons[0]


def test_a_synced_video_passes_and_an_unmeasured_one_is_not_a_reason(job: Path):
    assert gate.sync_reasons(job) == [], "a render from an editor without sync is not a defect"
    (job / "work" / "sync.json").write_text(json.dumps({"median_ms": 5, "offsets_ms": [5, 5, 5, 10]}),
                                           encoding="utf-8")
    assert gate.sync_reasons(job) == []


def test_a_broken_sync_file_is_a_reason_not_a_crash(job: Path):
    (job / "work" / "sync.json").write_text("{ne json", encoding="utf-8")
    assert "ne može pročitati" in gate.sync_reasons(job)[0]


def test_a_single_interval_of_twenty_ms_is_a_sample_not_a_drift(job: Path):
    """The srce second pass measured 20 ms on one interval: that is not a median worth a re-render."""
    (job / "work" / "sync.json").write_text(json.dumps({"median_ms": 20, "offsets_ms": [20]}), encoding="utf-8")
    assert gate.sync_reasons(job) == []
    (job / "work" / "sync.json").write_text(json.dumps({"median_ms": 20, "offsets_ms": [18, 20, 22]}),
                                           encoding="utf-8")
    assert gate.sync_reasons(job) == ["usne i glas se razilaze 20 ms (po intervalima [18, 20, 22]); "
                                      "postavi voice_advance i pusti render s mix_only"]


def test_a_wish_in_the_text_field_is_not_a_script_she_skipped(job: Path):
    wish = "Redoslijed: 194411, 193835, 171213. Izbaciti dio gdje tata kašlje."
    assert not [r for r in gate.check(job, cfg(), dec(), {"scripts": [wish]}) if "pokrivenost" in r]
    half = "Popiješ samo jednu čašu vina i zaboli te glava. " + "Histamin nastaje fermentacijom hrane pa ga ima sir kobasica riba."
    assert [r for r in gate.check(job, cfg(), dec(), {"scripts": [half]}) if "pokrivenost" in r]
