"""Passerelle avec l'annuaire : une table sans coordonnées qui pointe vers une structure placée prend sa position
(deux colonnes calculées). Seule, sans table Structures placée, la carte ne propose rien.
Lancer un serveur à la racine du dépôt (python3 -m http.server PORT), puis : PORT=… python3 tests/test_passerelles.py"""
import os, json
from playwright.sync_api import sync_playwright
ok = ko = 0
def verifier(nom, cond):
    global ok, ko
    print(('OK   ' if cond else 'ÉCHEC ') + nom); ok += bool(cond); ko += (not cond)
def ouvrir(b, mock, erreurs):
    pg = b.new_page(viewport={'width': 1280, 'height': 860})
    pg.on('pageerror', lambda e: erreurs.append(str(e)))
    mockjs = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grist-mock.js')).read()
    pg.route('https://docs.getgrist.com/grist-plugin-api.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body=mockjs))
    pg.route('https://data.geopf.fr/wmts**', lambda r: r.fulfill(status=204))
    pg.goto(f'http://localhost:{os.environ.get("PORT", 8783)}/tests/hote.html')
    pg.evaluate('m => { window.MOCK = m; charger(); }', mock)
    pg.wait_for_timeout(2000)
    return pg, pg.frame_locator('#w')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--no-sandbox'])
    erreurs = []
    projets = {'colonnes': {'Titre': {'type': 'Text'}, 'Structure_porteuse': {'type': 'Ref:Structures'}}, 'lignes': [{'id': 1, 'Titre': 'Projet A', 'Structure_porteuse': 1}]}
    base = {'table': 'Projets', 'mapping': {'Nom': 'Titre'}, 'utilisateur': {'email': 'a@b.fr', 'nom': 'A'}}
    # Seul : structures sans coordonnées.
    pg, f = ouvrir(b, dict(base, tables={'Projets': json.loads(json.dumps(projets)), 'Structures': {'colonnes': {'Nom': {'type': 'Text'}}, 'lignes': [{'id': 1, 'Nom': 'Lycée B'}]}}), erreurs)
    verifier('seul : rien proposé sans structures placées', f.locator('[data-position-structure]').count() == 0)
    pg.close()
    # Relié : structures placées.
    st = {'colonnes': {'Nom': {'type': 'Text'}, 'Latitude': {'type': 'Numeric'}, 'Longitude': {'type': 'Numeric'}}, 'lignes': [{'id': 1, 'Nom': 'Lycée B', 'Latitude': 48.95, 'Longitude': 4.36}]}
    pg, f = ouvrir(b, dict(base, tables={'Projets': projets, 'Structures': st}), erreurs)
    bt = f.locator('[data-position-structure="Structure_porteuse"]')
    verifier('relié : reprise de la position proposée', bt.count() == 1)
    bt.click(); pg.wait_for_timeout(1200)
    c = pg.evaluate('window.MOCK')['tables']['Projets']['colonnes']
    verifier('colonnes calculées ajoutées', c.get('Latitude', {}).get('formula') == '$Structure_porteuse.Latitude or None' and c.get('Longitude', {}).get('isFormula') is True)
    verifier('message : associer les colonnes', 'Associez-les' in f.locator('body').inner_text())
    verifier('aucune erreur JavaScript', not erreurs)
    if erreurs: print(erreurs)
    b.close()
print(f'\n{ok} réussis, {ko} échoués')
