"""POSTAVLJANJE.md, part 1, on one virtual computer: the stick Rufus makes, with autoinstall.yaml copied onto it, turns an empty computer
into Ubuntu; the double click on Jure's laptop turns that into the server; then the power goes, and it has to work again by itself.
Nobody helps but the keys he presses, on the keyboard he has, and the screen is read the way he reads it.

    python tests/e2e/usb_stick.py <folder>       Linux with KVM (GitHub's machines have it), qemu, OVMF, tesseract, sshpass, pwsh and
                                                 pexpect; 20 minutes

What a virtual computer cannot show: the key that opens the choice of the drive on that laptop, its Wi-Fi and its battery. Stand ins, as in
the whole path: the login to Tailscale, Gmail and Nebius.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASES = "https://releases.ubuntu.com/24.04/"
PASSWORD = "mama-zagreb-2026"           # y, z and - lie elsewhere on a Croatian keyboard than on an American one
SHIFT = {"?": "shift-minus", "_": "shift-slash", "@": "altgr-v", "/": "shift-7"}


def run(*cmd, **kw) -> str:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit(f"{' '.join(map(str, cmd))[:200]} ended with {r.returncode}: {(r.stdout + r.stderr)[-800:]}")
    return r.stdout


def image(work: Path) -> Path:
    """The newest live server image of 24.04, checked against Ubuntu's own list."""
    rows = re.findall(r"(\w{64}) \*(ubuntu-24\.04[\d.]*-live-server-amd64\.iso)", urllib.request.urlopen(RELEASES + "SHA256SUMS").read().decode())
    want, name = max(rows, key=lambda r: [int(x) for x in re.findall(r"\d+", r[1])])
    iso = work / name
    if not iso.exists():
        run("curl", "-fsSL", "-o", iso, RELEASES + name)
    h = hashlib.sha256()
    with open(iso, "rb") as f:
        while part := f.read(1 << 22):
            h.update(part)
    assert h.hexdigest() == want, f"{name} is not what Ubuntu published"
    print(name)
    return iso


def stick(work: Path, iso: Path) -> Path:
    """What Rufus writes in ISO mode: one FAT32 partition with the files of the image on it. Then Jure's one copy."""
    img, a, b = work / "stick.img", work / "iso", work / "usb"
    a.mkdir(exist_ok=True), b.mkdir(exist_ok=True)
    run("truncate", "-s", "8G", img)
    run("sfdisk", img, input="label: dos\nstart=2048, type=c, bootable\n")
    loop = run("sudo", "losetup", "--find", "--show", "--partscan", img).strip()
    run("sudo", "mkfs.vfat", "-F", "32", "-n", "UBUNTU", loop + "p1")
    run("sudo", "mount", "-o", "loop,ro", iso, a)
    run("sudo", "mount", "-o", f"uid={run('id', '-u').strip()}", loop + "p1", b)
    run("rsync", "-r", "--no-links", f"{a}/", f"{b}/")
    shutil.copyfile(ROOT / "server/deploy/autoinstall.yaml", b / "autoinstall.yaml")
    assert (b / "casper").is_dir(), "autoinstall.yaml must lie next to the folder casper"
    run("sudo", "umount", a), run("sudo", "umount", b), run("sudo", "losetup", "-d", loop)
    return img


class Laptop:
    """A used computer: UEFI, an SSD, a larger old hard disk with somebody's files, a network cable, a Croatian keyboard."""

    def __init__(self, work: Path, usb: Path):
        self.work, self.n, self.t0, self.said = work, 0, time.monotonic(), ""
        run("qemu-img", "create", "-q", "-f", "qcow2", work / "disk.qcow2", "120G")
        run("truncate", "-s", "500G", work / "old.img")
        run("sfdisk", work / "old.img", input="label: gpt\nsize=400G, name=slike\n")
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", work / "vars.fd")
        self.sock = work / "monitor"
        self.proc = subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35,accel=kvm:tcg", "-cpu", "max", "-smp", "4", "-m", "8192", "-display", "none", "-vga", "std",
            "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd", "-drive", f"if=pflash,format=raw,file={work / 'vars.fd'}",
            "-drive", f"if=none,id=disk,format=qcow2,file={work / 'disk.qcow2'}", "-device", "nvme,drive=disk,serial=laptop",
            "-drive", f"if=none,id=old,format=raw,file={work / 'old.img'}", "-device", "ide-hd,drive=old,rotation_rate=7200",
            "-device", "qemu-xhci", "-drive", f"if=none,id=usb,format=raw,file={usb}", "-device", "usb-storage,drive=usb,id=stick,removable=on",
            "-device", "usb-kbd", "-nic", "user,model=e1000e,hostfwd=tcp:127.0.0.1:2222-:22", "-monitor", f"unix:{self.sock},server,nowait"])
        while not self.sock.exists():
            time.sleep(0.2)

    def tell(self, line: str) -> str:
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(str(self.sock))
            s.settimeout(5)
            got = b""
            while not got.endswith(b"(qemu) "):
                got += s.recv(65536)
            s.sendall(line.encode() + b"\n")
            got = b""
            while not got.endswith(b"(qemu) "):
                got += s.recv(65536)
        return got.decode("utf-8", "replace")

    def screen(self) -> str:
        """What stands on the screen; a picture of every new one stays in <folder>/shots."""
        ppm = self.work / "now.ppm"
        self.tell(f"screendump {ppm}")
        time.sleep(0.3)
        run("convert", ppm, "-resize", "200%", "-colorspace", "Gray", self.work / "now.png")
        text = subprocess.run(["tesseract", str(self.work / "now.png"), "-", "--psm", "6"], capture_output=True, text=True).stdout
        words = re.sub(r"[^A-Za-z0-9]", "", text)              # a cursor that blinks is not a new screen
        if words != self.said:
            self.said, self.n = words, self.n + 1
            (self.work / "shots").mkdir(exist_ok=True)
            run("convert", ppm, self.work / "shots" / f"{self.n:03d}-{time.monotonic() - self.t0:05.0f}s.png")
        return text

    def until(self, what: str, seconds: float, *others: str) -> str:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            text = self.screen()
            for w in (what, *others):
                if re.search(w, text, re.I | re.S):
                    print(f"[{time.monotonic() - self.t0:5.0f} s] {w}", flush=True)
                    return w
            time.sleep(3)
        raise SystemExit(f"waited {seconds:.0f} s for: {what}\n--- the screen says\n{text}")

    def press(self, *keys: str) -> None:
        for k in keys:
            self.tell(f"sendkey {k}")
            time.sleep(0.15)

    def type(self, text: str) -> None:
        swap = {"z": "y", "y": "z", "-": "slash", " ": "spc", ".": "dot"}
        self.press(*(SHIFT.get(c) or swap.get(c.lower(), c.lower()) if not c.isupper() else "shift-" + swap.get(c.lower(), c.lower()) for c in text))


HOST = ["-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=10", "-o", "LogLevel=ERROR"]


def ssh(line: str, seconds: int = 300, **kw) -> str:
    try:
        return subprocess.run(["sshpass", "-p", PASSWORD, "ssh", "-p", "2222", *HOST, "jure@127.0.0.1", line], capture_output=True, text=not kw, timeout=seconds, **kw).stdout
    except subprocess.TimeoutExpired:
        return ""


def wait(what: str, ask, seconds: float):
    end = time.monotonic() + seconds
    while not (got := ask()):
        if time.monotonic() > end:
            raise SystemExit(f"waited {seconds:.0f} s for: {what}")
        time.sleep(5)
    print(what, flush=True)
    return got


COMPANIES = """setsid nohup python3 ~/mama-video-pipeline/tests/e2e/world.py ~/companies > ~/companies.log 2>&1 < /dev/null &
for _ in $(seq 20); do grep -q ready ~/companies.log && break; sleep 1; done"""
SETTINGS = {"SMTP_HOST": "localhost", "SMTP_PORT": "2525", "SMTP_USER": "jure@example.com", "SMTP_APP_PASSWORD": "abcd efgh ijkl mnop", "MAIL_JURE": "jure@example.com",
            "MAIL_MOM": "mama@example.com", "NEBIUS_BASE_URL": "http://127.0.0.1:9999/v1/", "NEBIUS_API_KEY": "test-key",
            "LLM_TEXT_MODEL": "deepseek-ai/DeepSeek-V4.1-Flash-1017", "LLM_VISION_MODEL": "deepseek-ai/DeepSeek-V4.1-Flash-1017"}


def double_click(work: Path) -> None:
    """tools/novi_server.cmd as it is, with his settings and his answers. Its server gets this code as the newest version on "GitHub"."""
    import pexpect
    run("git", "-C", ROOT, "bundle", "create", "-q", work / "code.bundle", "HEAD")
    ssh("cat > code.bundle", input=(work / "code.bundle").read_bytes())
    print(ssh(f"""git init -q --bare origin.git && git -C origin.git fetch -q ~/code.bundle HEAD:refs/heads/main && git -C origin.git tag server-v99.0.0 main
        git -C origin.git symbolic-ref HEAD refs/heads/main && git clone -q origin.git mama-video-pipeline && rm code.bundle
        echo '{PASSWORD}' | sudo -S install -m 0755 mama-video-pipeline/tests/e2e/stand_ins/tailscale /usr/bin/tailscale 2>/dev/null
        {COMPANIES}
        sudo cp companies/mail.crt /usr/local/share/ca-certificates/mama-mail.crt && sudo update-ca-certificates 2>&1 | tail -1; sudo -k; git -C mama-video-pipeline log --oneline -1"""))
    his = work / "laptop"
    (his / "mama-pipeline" / "data").mkdir(parents=True), (his / ".ssh").mkdir()
    (his / "leva.mp3").write_bytes(b"glazba")
    (his / "model").mkdir(), (his / "model" / "model.bin").write_bytes(b"model")
    (his / "mama-pipeline" / "data" / "known_words.txt").write_text("psilijum\n", encoding="utf-8")
    (his / "mama-pipeline" / ".env").write_text("".join(f"{k}={v}\n" for k, v in {**SETTINGS, "MAMA_MUSIC": his / "leva.mp3", "WHISPER_MODEL": his / "model"}.items()), encoding="utf-8")
    run("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", his / ".ssh" / "id_ed25519")
    config = Path.home() / ".ssh" / "config"                 # his server answers on port 22, the virtual one behind 2222
    config.parent.mkdir(mode=0o700, exist_ok=True)
    config.write_text("Host novi-server\n  HostName 127.0.0.1\n  Port 2222\n", encoding="utf-8")
    p = pexpect.spawn("pwsh", ["-NoProfile", "-File", str(ROOT / "server/deploy/novi_server.ps1")], encoding="utf-8", timeout=1800, dimensions=(50, 160),
                      env={**os.environ, "LOCALAPPDATA": str(his), "USERPROFILE": str(his), "TERM": "xterm"})
    p.logfile_read = open(work / "shots" / "double-click.txt", "w", encoding="utf-8")
    p.expect("Korisnik i adresa servera")
    p.sendline("jure@novi-server")
    p.expect("password:")                                    # the server's, to get in at all
    p.sendline(PASSWORD)
    p.expect("Lozinka za jure:")                             # once more, to install
    p.sendline(PASSWORD)
    if p.expect([r"Gotovo\. Ovaj server je spreman", "nije spreman", "Stalo je", pexpect.EOF]):
        raise SystemExit(f"the double click did not end with a server: {p.before[-3000:]}")
    p.expect("Enter zatvara prozor")
    p.sendline("")
    p.expect(pexpect.EOF, timeout=30)
    print("the double click ended with: Ovaj server je spreman", flush=True)


ALIVE = "systemctl is-active mama-inbox mama-worker; curl -fsS -m 5 http://video-server.tail-test.ts.net:8787/v1/health"


def main() -> int:
    work = Path(sys.argv[1]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    pc = Laptop(work, stick(work, image(work)))
    try:
        pc.until("Try or Install Ubuntu Server", 180)
        pc.press("ret")
        pc.until("Pick a username", 600)
        time.sleep(3)
        for word in ("Jure", "video-server", "jure", PASSWORD, PASSWORD):
            pc.type(word)
            pc.press("tab")
        pc.screen()
        pc.press("ret")
        pc.until("Confirm destructive action", 300)             # nothing was written so far, and No is chosen
        pc.press("down", "ret")
        pc.until("Reboot Now", 2400)                            # "Installation complete!" stands above it, white on orange
        pc.press("down", "ret")                                 # after a question on the way it does not restart by itself
        while pc.until("server login", 600, "remove the installation medium") != "server login":
            pc.tell("device_del stick")
            pc.press("ret")
            time.sleep(20)
        print(pc.screen())
        got = wait("he gets in over SSH with the password he typed", lambda: ssh("cloud-init status --wait >/dev/null; hostname; id -Gn; lsblk -o NAME,ROTA,SIZE,FSTYPE,PARTLABEL,MOUNTPOINT; command -v tmux git; grep LAYOUT /etc/default/keyboard"), 240)
        print(got)
        assert got.startswith("video-server\n") and "sudo" in got and "crypto_LUKS" not in got and "LVM" not in got
        assert re.search(r"nvme0n1p\d .*ext4.* /\n", got) and "slike" in got, "it did not take the SSD, or it touched the other disk"
        assert "/usr/bin/tmux" in got and "/usr/bin/git" in got and 'XKBLAYOUT="hr"' in got
        assert re.search(r"Adresa: *10\.0\.2\.15", pc.screen()), "the login screen does not show the address"
        double_click(work)
        pc.tell("system_reset")                                 # the power goes, and comes back
        time.sleep(15)
        wait("after a power cut it works again, and nobody touched it", lambda: (lambda x: x.startswith("active\nactive\n") and '"ok":true' in x)(ssh(ALIVE, 60)), 420)
        said = ssh(COMPANIES + "\nmamactl check; systemctl list-timers 'mama-*' --no-pager; timedatectl show -p Timezone")
        print(said)
        assert "Server je spreman." in said and said.count("mama-") >= 8 and "Europe/Zagreb" in said
    finally:
        pc.screen()
        pc.proc.kill()
    print("PASS: from the stick to a server that is ready, also after a power cut")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
