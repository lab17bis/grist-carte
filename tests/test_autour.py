"""Chercher autour d'un lieu : rayon, distances, plusieurs lieux possibles, lieu introuvable, service en panne.
PORT=… python3 tests/test_autour.py ; le service de l'IGN est simulé."""
import os, json
from playwright.sync_api import sync_playwright
ok = ko = 0
def verifier(nom, cond, detail=''):
    global ok, ko
    print(('OK   ' if cond else 'ÉCHEC ') + nom + ('' if cond else ' — ' + str(detail))); ok += bool(cond); ko += (not cond)
U = f'http://localhost:{os.environ.get("PORT", 8782)}/'
def f(nom, dep, lon, lat, score=.9): return {'geometry': {'coordinates': [lon, lat]}, 'properties': {'score': score, 'type': 'municipality', 'city': nom, 'label': nom, 'context': f'00, {dep}, Région'}}
REP = {'reims': [f('Reims', 'Marne', 4.0317, 49.2583), f('Reims-la-Brûlée', 'Marne', 4.61, 48.76)], 'mer': [f('Brest', 'Finistère', -4.49, 48.39)], 'rien': [f('X', 'Y', 1, 45, .1)]}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--no-sandbox']); erreurs, vus = [], []
    pg = b.new_page(viewport={'width': 1280, 'height': 900}); pg.on('pageerror', lambda e: erreurs.append(str(e)))
    pg.route('https://data.geopf.fr/wmts**', lambda r: r.fulfill(status=204))
    def geo(r):
        q = r.request.url.split('q=')[1]; vus.append(q)
        r.fulfill(status=500) if q == 'panne' else r.fulfill(status=200, content_type='application/json', body=json.dumps({'features': REP.get(q, [])}))
    pg.route('https://data.geopf.fr/geocodage/**', geo)
    pg.goto(U); pg.wait_for_selector('.gc-liste')
    verifier('fermé au départ, aucun appel', pg.locator('.gc-autour').count() == 0 and not vus)
    pg.locator('[data-action=autour]').click(); verifier('foyer dans le champ', pg.evaluate('document.activeElement.id') == 'gc-lieu')
    def cherche(t): pg.fill('#gc-lieu', t); pg.press('#gc-lieu', 'Enter'); pg.wait_for_timeout(500)
    cherche(''); verifier('champ vide refusé sans appel', not vus and pg.locator('.gc-autour .fr-error-text, .gc-autour .fr-message--error').count() >= 1)
    cherche('reims'); d = pg.locator('.gc-liste__distance').all_inner_texts()
    km = [0 if 'moins' in x else float(x.replace(' km', '').replace(',', '.')) for x in d]
    verifier('points triés du plus proche au plus éloigné, tous dans le rayon', len(km) > 1 and km == sorted(km) and km[-1] <= 30, d)
    n30 = len(km); t = pg.locator('#gc-panneau').inner_text()
    verifier('les autres points sont comptés, distance à vol d\'oiseau dite', f'{14 - n30} autres points au-delà de 30 km' in t and "vol d'oiseau" in t, t[-200:])
    verifier('cercle et centre sur la carte, tous les points gardés', pg.locator('.leaflet-overlay-pane path').count() >= 2 and pg.evaluate('gcEtat().marqueurs') == 14)
    pg.select_option('#gc-rayon', '100'); pg.wait_for_timeout(200); verifier('rayon plus grand sans nouvel appel', pg.locator('.gc-liste li').count() > n30 and vus == ['reims'])
    pg.select_option('#gc-lieu-choix', '1'); pg.wait_for_timeout(200); verifier('autre lieu possible', 'Reims-la-Brûlée (Marne)' in pg.locator('#gc-autour-resume').inner_text())
    pg.locator('.gc-liste__bouton').first.click(); pg.locator('[data-action=retour]').click(); verifier('fiche puis retour : la recherche est gardée', pg.locator('#gc-autour-resume').count() == 1)
    pg.select_option('#gc-rayon', '5'); cherche('mer'); verifier('aucun point : le plus proche est donné', 'Le plus proche' in pg.locator('#gc-panneau').inner_text())
    cherche('rien'); verifier('lieu introuvable', 'introuvable' in pg.locator('#gc-lieu-err').inner_text())
    cherche('panne'); verifier('service en panne : message clair', 'ne répond pas' in pg.locator('#gc-lieu-err').inner_text())
    pg.locator('[data-action=fermer-autour]').click(); verifier('fermer rend la liste entière', pg.locator('.gc-liste li').count() == 14 and pg.locator('.leaflet-overlay-pane path').count() <= 20)
    pg.set_viewport_size({'width': 360, 'height': 800}); pg.locator('[data-action=autour]').click(); verifier('téléphone sans débordement', pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    verifier('aucune erreur JavaScript', not erreurs, erreurs); b.close()
print(f'\n{ok} réussis, {ko} échecs')
raise SystemExit(1 if ko else 0)
