"""Özetleyiciye giden metinde ve günlüğe yazılan özette sırları `[SIR]` ile değiştirir.

`.env` yolu sır sayılmaz.
Commit kimliği gibi düz hex dizileri bilerek dokunulmaz.
"""
from __future__ import annotations

import re

SIR = "[SIR]"
# Ayraç: `:`, `=`, `:=`, `=>`; Markdown vurgusu araya girebilir (`**Parola:** x`).
_AYRAC = r"[*_]{0,3}[ \t]*(?::=|=>|[:=])[*_]{0,3}[ \t]*"
# Anahtar adı görünür kalır, yalnız değer silinir.
_ATAMA = re.compile(
    r"(?i)((?<![A-Za-z0-9_])[A-Za-z0-9_]{0,64}(?:api[_-]?key|secret|passw(?:or)?d|token|account[_-]?key|access[_-]?key)"
    r"[A-Za-z0-9_]{0,64}[\"']?" + _AYRAC + r"[\"'`]?)(?=[A-Za-z0-9_\-/+=]*\d)[A-Za-z0-9_\-/+=]{12,}")
# "şifre: değer" düz yazıda da geçer ("parola: değiştirilecek"); değer rakam ya da iç simge taşımalı.
_PAROLA_DEGER = r"(?![/\[])(?=[^\s\"'`|]*(?:\d|[!@#$%^&*+=?~][^\s\"'`|]))[^\s\"'`|]{4,}"
_PAROLA_AD = (r"(?:(?:şifre|sifre|parola|password|passwd)(?:m|n|si|sı|niz|nız)?"
              r"|(?:api|erişim|gizli|özel)[ _-]anahtar(?:ı|ım|ımız)?)")
_PAROLA = re.compile(r"(?i)(\b" + _PAROLA_AD + r"[\"']?" + _AYRAC + r"[\"'`]?)" + _PAROLA_DEGER)
_TABLO = re.compile(r"(?i)(\|[ \t]*[*_`]{0,3}" + _PAROLA_AD + r"[*_`]{0,3}[ \t]*\|[ \t]*`?)" + _PAROLA_DEGER)
# DB_PASSWORD=k7!mP@x9: ortam değişkeni adında değer simge taşıyabilir. `$DEGISKEN` ve `<yer>` sır değildir.
_ENV_PAROLA = re.compile(
    r"((?<![A-Za-z0-9_])[A-Z0-9_]{0,64}(?:PASSWORD|PASSWD|_PASS|_PWD|SECRET)[A-Z0-9_]{0,64}=[\"']?)"
    r"(?![$<{\[/])(?=[^\s\"'`]*\d)[^\s\"'`]{8,}")
# "şifresi Abc123xyz": ayraç yok; yalnız büyük, küçük harf ve rakamı birlikte taşıyan değer.
_AYRACSIZ = re.compile(
    r"(\b(?:[Şş]ifre|[Ss]ifre|[Pp]arola)(?:m|n|si|sı|niz|nız)?[ \t]+[\"'`]?)"
    r"(?=[^\s\"'`]*[a-z])(?=[^\s\"'`]*[A-Z])(?=[^\s\"'`]*\d)(?![/\[])[A-Za-z0-9!@#$%^&*+=?~_\-]{8,}")
# Biçim listesi avenoxbeyin'in (MIT) sır süzgecinden uyarlandı, 24.12.2026.
BILINEN_ONEK = (
    r"(?:AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|xox[abprs]-[A-Za-z0-9\-]{10,}|AIza[0-9A-Za-z_\-]{30,}|\d{8,10}:[A-Za-z0-9_\-]{35}"
    r"|gsk_[A-Za-z0-9]{40,}|xai-[A-Za-z0-9]{40,}|hf_[A-Za-z0-9]{30,}|npm_[A-Za-z0-9]{30,}|r8_[A-Za-z0-9]{30,}"
    r"|glpat-[A-Za-z0-9_\-]{20,}|sntry[su]_[A-Za-z0-9_\-+/=]{20,}|sbp_[a-f0-9]{40}|nvapi-[A-Za-z0-9_\-]{40,}"
    r"|dckr_pat_[A-Za-z0-9_\-]{20,}|ya29\.[A-Za-z0-9_\-]{20,}|[sr]k_(?:live|test)_[A-Za-z0-9]{16,}"
    r"|whsec_[A-Za-z0-9+/=]{20,}|eyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{10,})")
_TAM = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:(?:\s*[A-Za-z0-9+/=]{16,})*(?:\s*-----END [A-Z ]*PRIVATE KEY-----)?)"),
    re.compile(r"\b" + BILINEN_ONEK),
)
_URL = re.compile(r"(\b[a-z][a-z0-9+.\-]*://[^\s/:@]+:)[^\s/@]+(?=@)", re.I)
_BEARER = re.compile(r"(?i)(\bbearer[ \t]+)(?=[\w.~+/=\-]*\d)[\w.~+/=\-]{20,}")
_CURL = re.compile(r"(\bcurl\b[^\n;|&]{0,300}?[ \t](?:-u|--user)[ \t=]+[\"']?[^\s:\"'$]{1,80}:)(?!\$)[^\s\"']+")
_BAYRAK = re.compile(
    r"((?<![\w-])--(?:password|passwd|token|secret|api-key)(?:[ \t]+|=)[\"']?|\bsshpass[ \t]+-p[ \t]*[\"']?"
    r"|\b(?:mysql|mariadb)(?:dump|admin)?\b[^\n;|&]{0,200}?[ \t]-p[\"']?)"
    r"(?![$<{\[/\-])(?=[^\s\"'`]*\d)[^\s\"'`]{6,}")
_XML = re.compile(r"(?i)(<(password|passwd|secret|token|api[_-]?key)>[ \t]*)[^<>\s]{6,}(?=[ \t]*</\2>)")
_IMZA = re.compile(r"([?&]sig=)[A-Za-z0-9%+/=_\-]{20,}")
_OZEL_HEX = re.compile(r"(?i)(\b(?:private[ _-]?key|özel[ _-]?anahtar)\w{0,3}[\"']?[ \t]{0,8}(?:[:=][ \t]{0,8})?[\"'`]?)(?:0x)?[0-9a-f]{64}\b")
_DEGERLI = (_URL, _BEARER, _CURL, _BAYRAK, _XML, _IMZA, _OZEL_HEX, _ENV_PAROLA, _ATAMA, _PAROLA, _TABLO, _AYRACSIZ)


def sir_maskele(metin: str) -> tuple[str, int]:
    """Metni maskele; (metin, adet) döner."""
    toplam = 0
    for desen in _TAM:
        metin, adet = desen.subn(SIR, metin)
        toplam += adet
    for desen in _DEGERLI:
        metin, adet = desen.subn(lambda m: m.group(1) + SIR, metin)
        toplam += adet
    return metin, toplam
