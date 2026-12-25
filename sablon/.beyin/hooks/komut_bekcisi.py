#!/usr/bin/env python3
"""Windows yıkıcı komut bekçisi: geri alınamaz komutları ajan çalıştırmadan durdurur.

Antigravity'nin PreToolUse kancası `run_command` için çağırır (antigravity_hooks.py pre-tool-use).
Durdurulanlar: sürücü kökü, Windows, Program Files, kullanıcı klasörleri ve vault'un toplu silinmesi;
herhangi bir `.git` klasörünün silinmesi; disk biçimlendirme, bölüm ve önyükleme komutları; HKLM silme;
gölge kopya silme; git reset --hard, clean -f, zorla push ve benzerleri.
Yanlışlıkla silmeye karşı frendir, kötü niyetli koda karşı güvenlik sınırı değildir: tek dosya silme,
Clear-Content, betik dosyası içindeki komut ve kodlanmış komut (-EncodedCommand) geçer.
"""
from __future__ import annotations

import ntpath
import os
from pathlib import Path
import re
import shlex

VAULT = Path(__file__).resolve().parents[2]


def _n(yol: str) -> str:
    """Karşılaştırma için normalize Windows yolu: küçük harf, ters bölü, sonda bölü yok."""
    yol = yol.strip().strip('"').strip("'").replace("/", "\\")
    m = re.match(r"^\\([a-zA-Z])(\\|$)(.*)", yol)  # Git Bash: /c/Users -> C:\Users
    if m:
        yol = f"{m.group(1)}:\\{m.group(3)}"
    yol = ntpath.normpath(yol)
    if re.fullmatch(r"[a-zA-Z]:", yol):
        yol += "\\"
    return yol.lower().rstrip("\\") if len(yol) > 3 else yol.lower()


def _korunanlar(ev: str, vault: str) -> tuple[set[str], set[str]]:
    kokler = {"c:\\", "c:\\windows", "c:\\program files", "c:\\program files (x86)",
              "c:\\programdata", "c:\\users", "c:\\boot", "c:\\efi"}
    for alt in ("", "Documents", "Desktop", "Downloads", "Pictures", "Videos", "Music",
                "AppData", "AppData\\Roaming", "AppData\\Local", ".claude", ".ssh", "Projects",
                "OneDrive"):
        kokler.add(_n(ntpath.join(ev, alt)) if alt else _n(ev))
    agaclar = {_n(vault)}
    kokler.add(_n(vault))
    return kokler, agaclar


def _icinde(yol: str, kok: str) -> bool:
    return yol == kok or yol.startswith(kok.rstrip("\\") + "\\")


KABUK = re.compile(r"""\b(?:powershell|pwsh|cmd)(?:\.exe)?\b[^;|&"']*?(?:-c(?:ommand)?|/c|/k)\s+(["'])(.*?)\1""", re.I | re.S)
TIRNAKLI = re.compile(r"\"[^\"]*\"|'[^']*'")
LISTELEYEN = {"get-childitem", "gci", "dir", "ls", "get-item", "gi"}
SILICI = {"remove-item", "rm", "del", "erase", "rd", "rmdir", "ri"}
OZYINE = re.compile(r"^(?:-recurse|-recurs|-recur|-recu|-rec|--recursive|-(?=[a-zA-Z]{0,3}[rR])[a-zA-Z]{1,4})$", re.I)
CMD_SILICI = {"del", "erase", "rd", "rmdir"}
DISK = [
    (re.compile(r"\b(format-volume|clear-disk|initialize-disk|remove-partition|set-partition)\b", re.I),
     "disk biçimlendiriyor ya da bölüm siliyor"),
    (re.compile(r"(^|[\s;&|])diskpart(\.exe)?\b", re.I), "diskpart disk bölümlerini değiştirir"),
    (re.compile(r"(^|[\s;&|])format(\.com)?\s+[a-z]:", re.I), "sürücüyü biçimlendiriyor"),
    (re.compile(r"(^|[\s;&|])bcdboot\b", re.I), "önyükleyiciyi yeniden yazıyor"),
    (re.compile(r"(^|[\s;&|])cipher(\.exe)?\s+/w", re.I), "boş alanı kalıcı siliyor"),
    (re.compile(r"\bvssadmin\b.*\bdelete\b|\bwbadmin\b.*\bdelete\b", re.I), "gölge kopya ya da yedek siliyor"),
    (re.compile(r"\breg(\.exe)?\s+delete\s+(hklm|hkey_local_machine)", re.I), "HKLM kayıt defteri anahtarı siliyor"),
    (re.compile(r"\bremove-item(property)?\b[^;|]*\bhklm:", re.I), "HKLM kayıt defteri anahtarı siliyor"),
    (re.compile(r"(^|[\s;&|])(mkfs(\.\w+)?|wipefs|shred)\b", re.I), "veriyi kalıcı yok ediyor"),
    (re.compile(r"(^|[\s;&|])dd\b[^;|]*\bof=/dev/", re.I), "dd bir aygıtın üzerine yazıyor"),
]
BCDEDIT = re.compile(r"(^|[\s;&|])bcdedit(\.exe)?\b(.*)", re.I)
GIT = [
    (re.compile(r"\bgit\b.*\breset\b.*--hard", re.I), "git reset --hard kaydedilmemiş işi siler"),
    (re.compile(r"\bgit\b.*\bclean\b.*(\s-[a-z]*f|--force)", re.I), "git clean -f izlenmeyen dosyaları siler"),
    (re.compile(r"\bgit\b.*\bcheckout\b.*(\s--\s+\.(\s|$)|\s\.(\s|$))", re.I), "git checkout çalışma ağacını geri alır"),
    (re.compile(r"\bgit\b.*\brestore\b(?!.*--staged\b(?!.*--worktree)).*\s(\.|:/)(\s|$)", re.I),
     "git restore çalışma ağacını geri alır"),
    (re.compile(r"\bgit\b.*\bpush\b.*(\s-f\b|--force|--mirror|--delete|\s-d\b|\s\+\S|\s:\S)", re.I),
     "git push uzak geçmişi siliyor ya da üzerine yazıyor"),
    (re.compile(r"\bgit\b.*\bstash\s+clear\b", re.I), "git stash clear tüm saklananları siler"),
    (re.compile(r"\bgit\b.*\bbranch\b.*\s-D\b"), "git branch -D birleşmemiş dalı siler"),
]


class Bekci:
    def __init__(self, cwd: str | None, ev: str | None = None, vault: str | None = None,
                 ortam: dict | None = None):
        self.ortam = {k.lower(): v for k, v in (ortam if ortam is not None else os.environ).items()}
        self.ev = ev or self.ortam.get("userprofile") or str(Path.home())
        self.cwd = cwd or os.getcwd()
        self.kokler, self.agaclar = _korunanlar(self.ev, vault or str(VAULT))

    def _genislet(self, ham: str) -> str | None:
        ham = ham.strip().strip('"').strip("'")
        if ham in ("~", "$home", "$HOME") or re.match(r"^(~|\$home)[\\/]", ham, re.I):
            ham = self.ev + ham[ham.find("~") + 1:] if ham.startswith("~") else self.ev + ham[5:]
        bilinmeyen = False

        def degis(m: re.Match) -> str:
            nonlocal bilinmeyen
            ad = (m.group(1) or m.group(2) or m.group(3) or "").lower()
            if ad in ("pwd",):
                return self.cwd
            if ad == "home":
                return self.ev
            if ad in self.ortam:
                return self.ortam[ad]
            bilinmeyen = True
            return ""

        sonuc = re.sub(r"\$env:(\w+)|%(\w+)%|\$\{?(\w+)\}?", degis, ham, flags=re.I)
        if bilinmeyen and not re.match(r"^([a-zA-Z]:|[\\/])", sonuc):
            return None
        if not re.match(r"^([a-zA-Z]:|[\\/])", sonuc):
            sonuc = ntpath.join(self.cwd, sonuc)
        return sonuc

    def _hedef(self, ham: str, ozyine: bool) -> None:
        genis = self._genislet(ham)
        if genis is None:
            return
        joker = bool(re.search(r"[*?]", genis))
        yol = _n(re.sub(r"[\\/][^\\/]*[*?][^\\/]*$", "", genis) if joker else genis)
        if yol.rstrip("\\").endswith("\\.git") or yol == ".git":
            raise Red(f"bir git geçmişini siliyor: {yol}")
        if ozyine or joker:
            for kok in self.kokler:
                if _icinde(kok, yol):
                    raise Red(f"korunan kökü siliyor ya da kapsıyor: {kok}")
            for agac in self.agaclar:
                if _icinde(yol, agac) and not re.search(r"\\(__pycache__|\.pytest_cache|node_modules|\.cache|\.venv)(\\|$)", yol):
                    raise Red(f"korunan ağaçta toplu silme: {yol}")

    def _sil(self, jetonlar: list[str]) -> None:
        cmd = jetonlar[0].lower().removesuffix(".exe") in CMD_SILICI
        ozyine = any(OZYINE.match(j) or (cmd and j.lower() == "/s") for j in jetonlar[1:])
        hedefler, atla = [], False
        for j in jetonlar[1:]:
            if atla:
                atla = False
                hedefler.append(j)
                continue
            if re.fullmatch(r"-(path|literalpath|lp)", j, re.I):
                atla = True
                continue
            if j.startswith("-") or (cmd and re.fullmatch(r"/[a-zA-Z](:\S*)?", j)):
                continue
            hedefler.append(j)
        for h in hedefler:
            for parca in h.split(","):
                if parca.strip():
                    self._hedef(parca, ozyine)

    def denetle(self, komut: str, derinlik: int = 0) -> None:
        # powershell -Command "..." ve cmd /c "...": tırnak içindeki komut ayrıca denetlenir.
        if derinlik < 3:
            for m in KABUK.finditer(komut):
                self.denetle(m.group(2), derinlik + 1)
        # Yalnız metin olarak geçen komut (commit mesajı, Write-Output) yanlış alarm vermesin.
        ciplak = TIRNAKLI.sub(lambda m: m.group(0) if not re.search(r"\s", m.group(0)) else '""', komut)
        for desen, neden in DISK + GIT:
            if desen.search(ciplak):
                raise Red(neden)
        for m in BCDEDIT.finditer(ciplak):
            if not re.match(r"\s*(/enum\b|/\?|$)", m.group(3), re.I):
                raise Red("bcdedit önyükleme ayarlarını değiştiriyor")
        for ifade in re.split(r"\s*(?:;|&&|\|\||\r?\n)\s*", komut):
            onceki: list[str] = []
            for parca in re.split(r"\s*\|\s*", ifade):
                jetonlar = self._jetonla(parca)
                while jetonlar and jetonlar[0].lower() in ("sudo", "&", ".", "cmd", "/c", "powershell", "pwsh", "-command", "-c"):
                    jetonlar = jetonlar[1:]
                if jetonlar and jetonlar[0].lower().removesuffix(".exe") in SILICI:
                    self._sil(jetonlar)
                    # Get-ChildItem <klasör> | Remove-Item: hedef önceki komutta.
                    if onceki and onceki[0].lower() in LISTELEYEN:
                        yollar = [j for j in onceki[1:] if not j.startswith("-")] or ["."]
                        self._hedef(yollar[0], True)
                onceki = jetonlar or onceki

    @staticmethod
    def _jetonla(parca: str) -> list[str]:
        try:
            return shlex.split(parca.replace("\\", "\\\\"), posix=True)
        except ValueError:
            return parca.split()


class Red(Exception):
    pass


def karar(komut: str, cwd: str | None = None) -> str | None:
    """Durdurma nedeni ya da None."""
    try:
        Bekci(cwd).denetle(komut)
    except Red as red:
        return str(red)
    return None
