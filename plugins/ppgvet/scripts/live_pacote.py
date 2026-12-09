#!/usr/bin/env python3
"""Zip da live para jogar na pasta do vMix: os nomes são os que o projeto LIVE.vmix usa (substitui tudo).
uso: live_pacote.py --pasta <pasta da live> --pos <sigla>[,<sigla 2>] --conteudo <slug>
     live_pacote.py --teste
Com 2 pós: QR CRONOGRAMA.png e QR CRONOGRAMA 2.png, e o título do topo com as duas lado a lado.
A ementa de cada pós vem do site dela (/ementas/ementa-pos-<sigla>.pdf) e vai solta no zip (EMENTA <SIGLA>.pdf)."""
import argparse, glob, os, re, sys, urllib.request, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import acervo  # noqa: E402
from live_qr import SITE, marcas  # noqa: E402
from live_titulos import overlay_junto  # noqa: E402


def link_ementa(s):
    return f'https://{SITE[marcas()[s.upper()]]}/ementas/ementa-pos-{s}.pdf'


def baixar_ementa(s, pasta):
    """ementa-pos-<sigla>.pdf na pasta da live (baixa só se ainda não tem); None se o site não tem a ementa"""
    arq = f'{pasta}/ementa-pos-{s}.pdf'
    if not os.path.exists(arq):
        try:
            dado = urllib.request.urlopen(link_ementa(s), timeout=60).read()
        except OSError as e:
            print(f'aviso: sem ementa da pós {s} no site ({e})')
            return None
        if not dado.startswith(b'%PDF'):
            print(f'aviso: {link_ementa(s)} não é PDF')
            return None
        open(arq, 'wb').write(dado)
    return arq


def nome_zip(pasta, c):
    """<aaaa-mm-dd>-live-<slug>.zip, com a data da pasta live-<aaaa-mm-dd>-<slug>; pasta sem data: live-<slug>.zip"""
    data = re.match(r'live-(\d{4}-\d{2}-\d{2})-', os.path.basename(os.path.normpath(pasta)))
    return f'{data[1]}-live-{c}.zip' if data else f'live-{c}.zip'


if sys.argv[1:] == ['--teste']:
    assert nome_zip('/x/live-2027-02-02-tema-y/', 'tema-y') == '2027-02-02-live-tema-y.zip'
    assert nome_zip('/x/outra', 'tema-y') == 'live-tema-y.zip'
    assert link_ementa('cbea') == 'https://site.ppgvet.com.br/ementas/ementa-pos-cbea.pdf'
    assert link_ementa('gcc') == 'https://site.ppgeducacao.com.br/ementas/ementa-pos-gcc.pdf'
    print('ok')
    sys.exit()

a = argparse.ArgumentParser()
a.add_argument('--pasta', required=True); a.add_argument('--pos', required=True); a.add_argument('--conteudo', required=True)
o = a.parse_args()
p, siglas, c = os.path.expanduser(o.pasta), o.pos.lower().split(','), o.conteudo

assert 1 <= len(siglas) <= 2, 'uma ou duas pós por live'
if len(siglas) == 1:
    qrs = {'QR/QR CRONOGRAMA.png': f'{p}/qr-live-cronograma-{c}.png'}
    titulo = acervo('live', 'titulos-overlay', f'titulo-live-{siglas[0]}.png')
else:
    qrs = {f'QR/QR CRONOGRAMA{"" if i == 0 else " 2"}.png': f'{p}/qr-live-cronograma-{c}-{s}.png' for i, s in enumerate(siglas)}
    titulo = overlay_junto(siglas, f'{p}/titulo-live-{c}.png')
ARQUIVOS = {**qrs,  # nome no zip : arquivo gerado
            'OVERLAYS/QR CERTIFICADO.png': f'{p}/qr-live-certificado-{c}.png',
            # moldura: a versão mais nova (-v2, -v3...), já que ajuste nunca sobrescreve
            'OVERLAYS/MOLDURA INSTA.png': max(glob.glob(f'{p}/moldura-insta-{c}*.png'), key=os.path.getmtime,
                                              default=f'{p}/moldura-insta-{c}.png'),
            'OVERLAYS/TITULO.png': titulo,
            'LINKS IMPORTANTES.txt': f'{p}/links-{c}.txt'}
for s in siglas:
    ementa = baixar_ementa(s, p)
    if ementa:
        ARQUIVOS[f'EMENTA {s.upper()}.pdf'] = ementa
faltam = [k for k, v in ARQUIVOS.items() if not os.path.exists(v)]
assert not faltam, f'faltam: {faltam}'
z = f'{p}/{nome_zip(p, c)}'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for nome, arq in ARQUIVOS.items():
        f.write(arq, nome)
print('ok', z)
