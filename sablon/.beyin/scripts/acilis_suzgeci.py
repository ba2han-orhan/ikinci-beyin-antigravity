#!/usr/bin/env python3
"""Açılış hatırlatmalarını takvim etiketleriyle süzer; bozuk etiketlerde kayıp yerine gürültü."""
import argparse
from collections import Counter
from datetime import date, datetime
import json
from pathlib import Path
import re
import sys

ETIKET = re.compile(r'\[(başla|geçerli|günler|önem|tarih):\s*([^\]]*)\]')
GUNLER = ('pzt', 'sal', 'çar', 'per', 'cum', 'cmt', 'paz')
NEDENLER = ('doldu', 'henüz', 'gün değil', 'uzak')
# Satır içi kod ve çitli bloklardaki örnek etiketler etiket sayılmaz.
KOD = re.compile(r'```.*?```|~~~.*?~~~|`[^`\n]*`', re.S)
CIT = re.compile(r'^\s*(```|~~~)')
ILGILI = re.compile(r'^## İlgili[ \t]*$')


def kodsuz(metin):
    return KOD.sub(' ', metin)


def tarih(deger):
    if not re.fullmatch(r'\d{2}\.\d{2}\.\d{4}', deger):
        raise ValueError('GG.AA.YYYY bekleniyor')
    return datetime.strptime(deger, '%d.%m.%Y').date()


def parcalar(metin):
    """Üst düzey maddeleri devamlarıyla (girintili satır, girintili satırdan önceki boş
    satırlar, girintili çit bloğu), diğer satırları tek tek döndürür. Sütun 0'daki çit
    bloğunun içi madde sayılmaz."""
    satirlar = metin.splitlines(keepends=True)
    girintili = lambda s: s.strip() != '' and s[0] in ' \t'
    out, i, cit = [], 0, False
    while i < len(satirlar):
        line = satirlar[i]
        if cit or not line.startswith('- '):
            out.append([i + 1, False, line])
            if CIT.match(line):
                cit = not cit
            i += 1
            continue
        out.append([i + 1, True, line])
        i += 1
        ic_cit = False
        while i < len(satirlar):
            s = satirlar[i]
            if ic_cit or girintili(s):
                out[-1][2] += s
                if CIT.match(s):
                    ic_cit = not ic_cit
                i += 1
                continue
            if not s.strip():
                j = i
                while j < len(satirlar) and not satirlar[j].strip():
                    j += 1
                if j < len(satirlar) and girintili(satirlar[j]):
                    out[-1][2] += ''.join(satirlar[i:j])
                    i = j
                    continue
            break
    return out


def ilgili_satirlar(metin):
    """`## İlgili` başlığının ve bir sonraki `## ` başlığına (ya da metin sonuna) kadar olan
    bölümün satır numaralarını (1 tabanlı) döndürür. Açılışta bağlantı listesi gereksizdir."""
    atilacak = set()
    satirlar = metin.splitlines()
    i = 0
    while i < len(satirlar):
        if ILGILI.match(satirlar[i]):
            atilacak.add(i + 1)
            i += 1
            while i < len(satirlar) and not satirlar[i].startswith('## '):
                atilacak.add(i + 1)
                i += 1
            continue
        i += 1
    return atilacak


def degerlendir(metin, no, bugun):
    basla, bitis, olay, gunler = [], [], [], []
    onem, bozuk = 'normal', False
    for m in ETIKET.finditer(kodsuz(metin)):
        ad, deger = m.group(1), m.group(2).strip()
        try:
            if ad == 'başla':
                basla.append(tarih(deger))
            elif ad == 'tarih':
                olay.append(tarih(deger))
            elif ad == 'geçerli':
                prefix = re.match(r'^\d{2}\.\d{2}\.\d{4}', deger)
                if prefix:
                    bitis.append(tarih(prefix.group()))
                elif not deger or re.match(r'^\d+[./-]\d', deger):
                    raise ValueError('geçersiz bitiş tarihi')
            elif ad == 'günler':
                liste = [g.strip().lower() for g in deger.split(',')]
                if any(g not in GUNLER for g in liste):
                    raise ValueError('bilinmeyen gün')
                gunler.append(liste)
            elif ad == 'önem':
                if deger not in ('yüksek', 'normal', 'düşük'):
                    raise ValueError('bilinmeyen önem')
                onem = deger
        except ValueError as exc:
            bozuk = True
            print(f'UYARI satır {no}: {m.group()} — {exc}', file=sys.stderr)
    neden = None
    if not bozuk:
        if any(bugun > gun for gun in bitis):
            neden = 'doldu'
        elif any(bugun < gun for gun in basla):
            neden = 'henüz'
        elif any(GUNLER[bugun.weekday()] not in liste for liste in gunler):
            neden = 'gün değil'
        elif onem == 'düşük' and any((gun - bugun).days > 3 for gun in olay):
            neden = 'uzak'
    return {'satir': no, 'ozet': metin.rstrip()[:80], 'gorunur': neden is None,
            'neden': neden, 'onem': onem}


def ilk_kelimeler(text, n=5):
    temiz = text.strip()
    if temiz.startswith('- '):
        temiz = temiz[2:].strip()
    return ' '.join(temiz.split()[:n])


def butce_satiri(dusen):
    ilkler = '; '.join(ilk_kelimeler(b[2]) for b in dusen)
    return (f'[Bütçe] {len(dusen)} kural sığmadı, ilk kelimeleri: {ilkler}; '
            'hepsi: python .beyin/scripts/acilis_suzgeci.py --hepsi\n')


def birlestir(bloklar, ozet, butce):
    """Blokları sırayla birleştirir. `butce` verildiğinde çıktıyı o karaktere sığdırır:
    önce `düşük`, sonra `normal` önemli maddeler sondan düşer; `yüksek` maddeler ve madde
    dışı satırlar hiç düşmez. Düşen madde varsa `[Bütçe]` satırı eklenir (bütçeye dahil)."""
    def kur(aktif, dusen=None):
        metin = ''.join(b[2] for b, a in zip(bloklar, aktif) if a)
        for ek in (ozet, butce_satiri(dusen) if dusen else None):
            if ek:
                if metin and not metin.endswith('\n'):
                    metin += '\n'
                metin += ek
        return metin

    aktif = [True] * len(bloklar)
    if butce is None or len(kur(aktif)) <= butce:
        return kur(aktif), []
    dusukler = [i for i, b in enumerate(bloklar) if b[0] == 'dusuk']
    normaller = [i for i, b in enumerate(bloklar) if b[0] == 'normal']
    dusen = []
    for idx in dusukler[::-1] + normaller[::-1]:
        aktif[idx] = False
        dusen.append(bloklar[idx])
        metin = kur(aktif, dusen)
        if len(metin) <= butce:
            return metin, dusen
    print(f'UYARI --butce {butce}: yüksek önemli ve madde dışı içerik bütçeyi aşıyor, kesme yapılmadı',
          file=sys.stderr)
    return kur([True] * len(bloklar)), []


def suz(metin: str, bugun: date, butce=None) -> tuple[str, list[dict]]:
    parca = parcalar(metin)
    kayitlar = [degerlendir(text, no, bugun) for no, madde, text in parca if madde]
    bilgi = {k['satir']: k for k in kayitlar}
    yuksek = {k['satir'] for k in kayitlar if k['gorunur'] and k['onem'] == 'yüksek'}
    atilacak = ilgili_satirlar(metin)
    one = ''.join(text if text.endswith('\n') else text + '\n'
                  for no, _, text in parca if no in yuksek and no not in atilacak)
    # Öncelikli maddeler başlığın hemen altında; başlıksız girdide ilk maddeden önce.
    hedef = next((i + 1 for i, (_, madde, text) in enumerate(parca)
                  if not madde and text.rstrip('\r\n') == '## Kurallar'), None)
    if hedef is None:
        hedef = next((i for i, (_, madde, _) in enumerate(parca) if madde), len(parca))
    bloklar = []
    for i, (no, madde, text) in enumerate(parca):
        if no in atilacak:
            continue
        if i == hedef:
            bloklar.append(('tut', None, one))
        if not madde:
            bloklar.append(('tut', None, text))
        elif bilgi[no]['gorunur'] and no not in yuksek:
            onem = 'dusuk' if bilgi[no]['onem'] == 'düşük' else 'normal'
            bloklar.append((onem, no, text))
    if hedef == len(parca):
        if bloklar and one and not bloklar[-1][2].endswith('\n'):
            bloklar.append(('tut', None, '\n'))
        bloklar.append(('tut', None, one))
    sayilar = Counter(k['neden'] for k in kayitlar if not k['gorunur'])
    ozet = None
    if sayilar:
        nedenler = ', '.join(f'{sayilar[n]} {n}' for n in NEDENLER if sayilar[n])
        ozet = (f'[Süzgeç] {sum(sayilar.values())} hatırlatma gizli ({nedenler}); '
                'hepsi: python .beyin/scripts/acilis_suzgeci.py --hepsi\n')
    sonuc, _ = birlestir(bloklar, ozet, butce)
    return sonuc, kayitlar


def main(argv=None):
    for akis in (sys.stdin, sys.stdout, sys.stderr):  # Windows konsolu cp1254
        akis.reconfigure(encoding='utf-8', errors='replace')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bugun', type=tarih, default=date.today())
    p.add_argument('--butce', type=int, default=None)
    p.add_argument('--hepsi', action='store_true')
    p.add_argument('--json', action='store_true')
    p.add_argument('dosya', nargs='?')
    a = p.parse_args(argv)
    metin = Path(a.dosya).read_text(encoding='utf-8') if a.dosya else sys.stdin.read()
    cikti, kayitlar = suz(metin, a.bugun, a.butce)
    if a.json:
        print(json.dumps(kayitlar, ensure_ascii=False, indent=2))
    elif a.hepsi:
        bilgi = {k['satir']: k for k in kayitlar}
        for no, madde, text in parcalar(metin):
            if madde:
                k = bilgi[no]
                text = ('[görünür] ' if k['gorunur'] else f"[gizli: {k['neden']}] ") + text
            sys.stdout.write(text)
    else:
        sys.stdout.write(cikti)
    return 0


if __name__ == '__main__':
    sys.exit(main())
