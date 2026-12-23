"""Carte : une adresse par fiche.
Lancer un serveur à la racine (python3 -m http.server 8849), puis : python3 tests/test_reajustements.py"""
import os, json
from playwright.sync_api import sync_playwright
ok = ko = 0
def verifier(nom, cond):
    global ok, ko
    print(('OK   ' if cond else 'ÉCHEC ') + nom); ok += bool(cond); ko += (not cond)
PORT = os.environ.get('PORT', 8849); BASE = f'http://localhost:{PORT}/'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--no-sandbox'])
    erreurs = []
    def page(suite='index.html?demo', l=1200, prep=None):
        pg = b.new_page(viewport={'width': l, 'height': 900}, locale='fr-FR'); pg.on('pageerror', lambda e: erreurs.append(str(e)))
        pg.route('https://**', lambda r: r.fulfill(status=200, body='', content_type='application/javascript'))
        if prep: prep(pg)
        pg.goto(BASE + suite); pg.wait_for_timeout(1800); return pg
    actif = lambda pg, k='id': pg.evaluate('k => document.activeElement[k]', k)
    pg = page(); pg.locator('[data-point]').first.click(); pg.wait_for_timeout(500); u = pg.url; nom = pg.locator('#gc-fiche-titre').inner_text()
    verifier('fiche : adresse, titre de niveau 1', '#/point/' in u and pg.locator('h1#gc-fiche-titre').count() == 1)
    pg.go_back(); pg.wait_for_timeout(300)
    verifier('bouton Retour : liste', pg.locator('#gc-fiche-titre').count() == 0)
    pg.goto(u); pg.reload(); pg.wait_for_timeout(1800)
    verifier('adresse ouverte directement', pg.locator('#gc-fiche-titre').inner_text() == nom)
    pg = page('index.html?demo#/point/99999')
    verifier('point inconnu : liste', pg.locator('#gc-fiche-titre').count() == 0 and pg.locator('[data-point]').count() > 0)
    verifier('aucune erreur JavaScript', not erreurs)
    if erreurs: print(erreurs[:3])
    b.close()
print(f'{ok} OK, {ko} échec(s)'); raise SystemExit(1 if ko else 0)
