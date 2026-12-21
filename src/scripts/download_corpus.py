from __future__ import annotations

import argparse
import csv
import html
import re
import shutil
import time
import webbrowser
from pathlib import Path
from urllib.parse import unquote

import requests

EURLEX = "https://eur-lex.europa.eu/legal-content/FR/TXT/PDF/?uri=CELEX:"
ACPR = "https://acpr.banque-france.fr/system/files/"
BDF = "https://www.banque-france.fr/system/files/"
LMA = "https://www.mediation-assurance.org/wp-content/uploads/"


CORPUS = [
    # 1. Cadre européen
    ("UE01", "1_ue", "solvabilite2_directive_2009-138.pdf", "Directive 2009/138/CE Solvabilité II", EURLEX + "32009L0138", True),
    ("UE02", "1_ue", "solvabilite2_reglement_delegue_2015-35.pdf", "Règlement délégué (UE) 2015/35 (mesures d'exécution Solvabilité II)", EURLEX + "32015R0035", False),
    ("UE03", "1_ue", "solvabilite2_revision_directive_2025-2.pdf", "Directive (UE) 2025/2 modifiant Solvabilité II", EURLEX + "32025L0002", True),
    ("UE04", "1_ue", "irrd_directive_2025-1.pdf", "Directive (UE) 2025/1 redressement et résolution des assureurs (IRRD)", EURLEX + "32025L0001", False),
    ("UE05", "1_ue", "dda_directive_2016-97.pdf", "Directive (UE) 2016/97 sur la distribution d'assurances (DDA)", EURLEX + "32016L0097", True),
    ("UE06", "1_ue", "dda_reglement_delegue_2017-2358_pog.pdf", "Règlement délégué (UE) 2017/2358 gouvernance produit (POG)", EURLEX + "32017R2358", False),
    ("UE07", "1_ue", "dda_reglement_delegue_2017-2359_ibip.pdf", "Règlement délégué (UE) 2017/2359 produits d'investissement fondés sur l'assurance", EURLEX + "32017R2359", False),
    ("UE08", "1_ue", "priips_reglement_1286-2014.pdf", "Règlement (UE) 1286/2014 PRIIPs (document d'informations clés)", EURLEX + "32014R1286", True),
    ("UE09", "1_ue", "priips_reglement_delegue_2017-653.pdf", "Règlement délégué (UE) 2017/653 PRIIPs (contenu du DIC)", EURLEX + "32017R0653", False),
    ("UE10", "1_ue", "assurance_auto_directive_2009-103.pdf", "Directive 2009/103/CE assurance automobile", EURLEX + "32009L0103", False),
    ("UE11", "1_ue", "dora_reglement_2022-2554.pdf", "Règlement (UE) 2022/2554 résilience opérationnelle numérique (DORA)", EURLEX + "32022R2554", False),
    ("UE12", "1_ue", "ai_act_reglement_2024-1689.pdf", "Règlement (UE) 2024/1689 sur l'intelligence artificielle (AI Act)", EURLEX + "32024R1689", True),
    # 2. Solvabilité II vue par l'ACPR
    ("S201", "2_acpr_solvabilite2", "notice_s2_provisions_techniques.pdf", "Notice ACPR Solvabilité II : provisions techniques", ACPR + "import/acpr/media/2020/08/07/9._notice-solvabilite2-provisions-techniques.pdf", True),
    ("S202", "2_acpr_solvabilite2", "notice_s2_modeles_internes.pdf", "Notice ACPR Solvabilité II : modèles internes", ACPR + "import/acpr/media/2020/08/07/4._notice-solvabilite2-modeles-internes.pdf", False),
    ("S203", "2_acpr_solvabilite2", "notice_s2_note_de_couverture.pdf", "Notices ACPR Solvabilité II : note de couverture", ACPR + "import/acpr/media/2020/08/07/10._notice-solvabilite2-note-de-couverture.pdf", False),
    ("S204", "2_acpr_solvabilite2", "notice_sfcr_rsr_2025.pdf", "Notice ACPR rapports SFCR et RSR (2025)", ACPR + "2025-02/20250220_Notice_SFCR-RSR.pdf", True),
    # 3. Protection de la clientèle (ACPR)
    ("PC01", "3_acpr_clientele", "acpr_2024-R-01_dda.pdf", "Recommandation ACPR 2024-R-01 sur la mise en œuvre de la DDA", ACPR + "import/acpr/media/2024/06/28/20241906_2024-r-01.pdf", True),
    ("PC02", "3_acpr_clientele", "acpr_2024-R-02_reclamations.pdf", "Recommandation ACPR 2024-R-02 sur le traitement des réclamations", ACPR + "2024-12/20240702_Recommandation_2024-R-02.pdf", True),
    ("PC03", "3_acpr_clientele", "acpr_2024-R-03_devoir_de_conseil.pdf", "Recommandation ACPR 2024-R-03 devoir de conseil et recommandation personnalisée", ACPR + "2024-12/20241022_recommandation_2024-R-03_0.pdf", True),
    ("PC04", "3_acpr_clientele", "acpr_2024-R-03_guidance_eiopa.pdf", "Orientations EIOPA reprises par la recommandation 2024-R-03 (FR)", ACPR + "2024-12/20241212_2024-R-03_Guidance%20EIOPA_FR.pdf", False),
    ("PC05", "3_acpr_clientele", "acpr_position_2026-P-01_loi_lemoine.pdf", "Position ACPR 2026-P-01 exclusions liées aux pathologies (loi Lemoine)", ACPR + "2026-12/20261217_Position_ACPR_2026-P-01_Loi_Lemoine.pdf", True),
    # 4. IA et numérique
    ("IA01", "4_ia_numerique", "acpr_ia_gouvernance_synthese_2020.pdf", "ACPR : gouvernance des algorithmes d'IA, synthèse de la consultation (2020)", ACPR + "import/acpr/medias/documents/20201215_synthese_gouvernance_evaluation_ia.pdf", True),
    ("IA02", "4_ia_numerique", "acpr_ia_gouvernance_analyse_2020.pdf", "ACPR : gouvernance des algorithmes d'IA, analyse des réponses (2020)", ACPR + "import/acpr/medias/documents/20201215_analyse_gouvernance_evaluation_ia.pdf", False),
    ("IA03", "4_ia_numerique", "acpr_equite_algorithmique_2026.pdf", "ACPR : document de réflexion sur l'équité algorithmique (juillet 2026)", ACPR + "2026-07/20260701_document_reflexion_equite_FR.pdf", True),
    ("IA04", "4_ia_numerique", "acpr_as87_revolution_numerique_assurance.pdf", "ACPR Analyses et synthèses n°87 : révolution numérique dans l'assurance (2018)", ACPR + "import/acpr/medias/documents/as_87_etude_revolution_numerique_secteur_assurance_francais.pdf", False),
    # 5. Marché et chiffres
    ("MA01", "5_marche_chiffres", "acpr_chiffres_marche_2024.pdf", "ACPR : les chiffres du marché français de la banque et de l'assurance 2024", ACPR + "2025-10/20251023_ACPR_Rapport_chiffres_2024_VF.pdf", True),
    ("MA02", "5_marche_chiffres", "acpr_rapport_annuel_2025.pdf", "ACPR : rapport annuel 2025", ACPR + "2026-05/20260521_ACPR_Rapport_Annuel_2025.pdf", False),
    ("MA03", "5_marche_chiffres", "acpr_as_sante_prevoyance_2024.pdf", "ACPR Analyses et synthèses : santé et prévoyance 2024", ACPR + "2025-12/20251217_AS_sante_prevoyance_2024.pdf", True),
    ("MA04", "5_marche_chiffres", "acpr_as181_assureurs_s2_2025.pdf", "ACPR Analyses et synthèses n°181 : situation des assureurs fin 2025", ACPR + "2026-06/20260630_AS181_assureurs_S2_2025.pdf", False),
    ("MA05", "5_marche_chiffres", "pole_commun_acpr_amf_rapport_2025.pdf", "Pôle commun ACPR-AMF : rapport annuel 2025", ACPR + "2026-06/20260624_Rapport_annuel_2025_P%C3%B4le_commun_ACPR-AMF.pdf", False),
    ("MA06", "5_marche_chiffres", "bdf_bulletin_266-3_placements_assurances.pdf", "Bulletin de la Banque de France 266-3 : placements des assureurs", BDF + "2026-09/BDF266-3_placements_assurances_web.pdf", False),
    ("MA07", "5_marche_chiffres", "france_assureurs_finance_durable_2025.pdf", "France Assureurs : assurance et finance durable, chiffres clés 2025", "https://www.franceassureurs.fr/wp-content/uploads/france-assureurs-assurance-finance-durable-2025.pdf", False),
    # 6. Médiation et litiges consommateurs
    ("ME01", "6_mediation_conso", "lma_rapport_annuel_2025.pdf", "La Médiation de l'Assurance : rapport annuel 2025", LMA + "2026/09/Rapport_annuel_2025_LMA_page-simple.pdf", True),
    ("ME02", "6_mediation_conso", "lma_cahier_001_resiliation.pdf", "Cahier LMA n°1 : résiliation du contrat d'assurance", LMA + "2022/10/Cahier_LMA_001_2022.10_Resiliation-contrat-assurance.pdf", True),
    ("ME03", "6_mediation_conso", "lma_cahier_002_exclusion_garantie.pdf", "Cahier LMA n°2 : exclusion de garantie", LMA + "2023/02/Cahier_LMA_002_2023.02_Exclusion-de-garantie.pdf", True),
    ("ME04", "6_mediation_conso", "lma_cahier_003_redaction_clause_beneficiaire.pdf", "Cahier LMA n°3 : rédaction de la clause bénéficiaire", LMA + "2023/11/Cahier_LMA_003_2023.11_Redaction-clause-beneficiaire.pdf", False),
    ("ME05", "6_mediation_conso", "lma_cahier_004_acceptation_clause_beneficiaire.pdf", "Cahier LMA n°4 : acceptation de la clause bénéficiaire", LMA + "2024/02/Cahier_LMA_004_2024.02_Acceptation-clause-beneficiaire.pdf", False),
    ("ME06", "6_mediation_conso", "lma_cahier_005_prescription_biennale.pdf", "Cahier LMA n°5 : prescription biennale", LMA + "2025/11/Cahier_LMA_005_2024.11_Prescription-biennale.pdf", True),
    ("ME07", "6_mediation_conso", "lma_cahier_006_accident_assurance_personnes.pdf", "Cahier LMA n°6 : la notion d'accident en assurance de personnes", LMA + "2025/06/Cahier_LMA_006_2025.06_Accident-assurance-personnes.pdf", False),
    ("ME08", "6_mediation_conso", "lma_cahier_007_decheance_garantie.pdf", "Cahier LMA n°7 : déchéance de garantie", LMA + "2025/11/Cahier_LMA_007_2025.11_Decheance-garantie.pdf", True),
    ("ME09", "6_mediation_conso", "lma_cahier_008_fausse_declaration.pdf", "Cahier LMA n°8 : fausse déclaration intentionnelle", LMA + "2026/08/Cahier_LMA_008_2026.07_Fausse-declaration-intentionnelle.pdf", False),
    ("ME10", "6_mediation_conso", "lma_charte_mediateur.pdf", "Charte du Médiateur de l'assurance", LMA + "2026/07/2022.06.24-Charte-du-Mediateur-et-donnees-personnelles.pdf", False),
    ("ME11", "6_mediation_conso", "ccsf_avis_assurance_emprunteur_2026.pdf", "CCSF : avis sur la substitution d'assurance emprunteur (mai 2026)", BDF + "2026-06/CCSF_Avis_ADE_1_adopte_260526.pdf", False),
    ("ME12", "6_mediation_conso", "ccsf_recommandation_information_garanties_ae.pdf", "CCSF : recommandation sur l'information sur les garanties d'assurance emprunteur", BDF + "import/ccsf/medias/documents/ccsf_recommandation_information_garantie_ae.pdf", False),
]

CODE_ASSURANCES = (
    "CODE", "7_code_assurances", "code_assurances_articles.parquet",
    "Code des assurances, partie législative, un article par ligne (Hugging Face, Apache-2.0)",
    "https://huggingface.co/datasets/louisbrulenaudet/code-assurances/resolve/main/data/train-00000-of-00001.parquet",
)


CELLAR_BASE = "https://publications.europa.eu/resource/cellar/"
CELLAR = {
    "UE01": "b11ac130-fd92-46f8-a63a-940b0663bd79.0010.02/DOC_1",
    "UE02": "e0c803af-9e0f-11e4-872e-01aa75ed71a1.0009.01/DOC_1",
    "UE03": "083c5c55-cd61-11ef-be2a-01aa75ed71a1.0009.01/DOC_1",
    "UE04": "097810a7-cd61-11ef-be2a-01aa75ed71a1.0009.01/DOC_1",
    "UE05": "71ac60f7-c97f-11e5-a4b5-01aa75ed71a1.0009.01/DOC_1",
    "UE06": "00f4f787-e55e-11e7-9749-01aa75ed71a1.0009.01/DOC_1",
    "UE07": "cee6f0e4-e55d-11e7-9749-01aa75ed71a1.0009.01/DOC_1",
    "UE08": "cdc2a6c0-abba-11e4-b5b2-01aa75ed71a1.0009.01/DOC_1",
    "UE09": "44e07416-1f73-11e7-84e2-01aa75ed71a1.0009.01/DOC_1",
    "UE10": "510d4015-9752-4295-8a7f-774575a1396d.0010.01/DOC_1",
    "UE11": "0caf473a-85bd-11ed-9887-01aa75ed71a1.0009.01/DOC_1",
    "UE12": "dc8116a1-3fe6-11ef-865a-01aa75ed71a1.0009.01/DOC_1",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept": "application/pdf,application/octet-stream;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9",
}


def is_valid(path: Path, expect_pdf: bool) -> bool:
    if not path.exists() or path.stat().st_size < 1024:
        return False
    if not expect_pdf:
        return True
    with path.open("rb") as f:
        return f.read(5) == b"%PDF-"


def download(session: requests.Session, url: str, dest: Path, expect_pdf: bool, retries: int = 3) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            with session.get(url, headers=HEADERS, timeout=90, stream=True) as r:
                if r.status_code == 429:
                    time.sleep(15 * attempt)
                    continue
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(chunk_size=1 << 16):
                        f.write(chunk)
            if is_valid(tmp, expect_pdf):
                tmp.replace(dest)
                return True
            print(f"    contenu inattendu (page de contrôle anti-robot ?), essai {attempt}/{retries}")
        except requests.RequestException as e:
            print(f"    erreur : {e} (essai {attempt}/{retries})")
        time.sleep(3 * attempt)
    tmp.unlink(missing_ok=True)
    return False


SIZES = {
    "UE01": 3835771, "UE02": 9388944, "UE03": 2137821, "UE04": 2105201, "UE05": 1387180,
    "UE06": 414874, "UE07": 559074, "UE08": 980133, "UE09": 2973151, "UE10": 957657,
    "UE11": 1549644, "UE12": 2669245,
    "S201": 735011, "S202": 400870, "S203": 216081, "S204": 755081,
    "PC01": 1021373, "PC02": 653365, "PC03": 895713, "PC04": 1502743, "PC05": 155678,
    "IA01": 960439, "IA02": 1268735, "IA03": 1180473, "IA04": 737883,
    "MA01": 6291596, "MA02": 9879493, "MA03": 1235240, "MA04": 2123722, "MA05": 3354167,
    "MA06": 591184, "MA07": 1494688,
    "ME01": 6343334, "ME02": 606490, "ME03": 563707, "ME04": 1280758, "ME05": 1206565,
    "ME06": 1366953, "ME07": 1287565, "ME08": 1380913, "ME09": 1614014, "ME10": 258980,
    "ME11": 633947, "ME12": 358194,
}


def _norm(text: str) -> str:
    """Minuscules, sans accents gênants ni ponctuation : pour comparer des noms de fichiers."""
    return re.sub(r"[^a-z0-9]", "", unquote(text).lower())


def name_keys(doc_id: str, url: str) -> list[str]:
    """Morceaux de nom qui identifient le PDF d'origine dans un dossier Téléchargements."""
    if "CELEX:" in url:
        return [_norm(url.split("CELEX:")[1])]  # ex. CELEX_32009L0138_FR_TXT.pdf
    return [_norm(Path(unquote(url)).stem)]


def selected_items(args) -> list[tuple]:
    items = [(i, t, f, ti, u) for (i, t, f, ti, u, core) in CORPUS if core or not args.core]
    if args.with_code:
        items.append(CODE_ASSURANCES)
    return items


def write_manifest(out: Path, items: list[tuple]) -> int:
    rows, ready = [], 0
    for doc_id, theme, fname, title, url in items:
        dest = out / theme / fname
        ok = is_valid(dest, fname.endswith(".pdf"))
        ready += ok
        rows.append({"id": doc_id, "theme": theme, "fichier": f"{theme}/{fname}", "titre": title,
                     "url": url, "octets": dest.stat().st_size if ok else 0})
    out.mkdir(parents=True, exist_ok=True)
    with (out / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return ready


def cmd_download(out: Path, items: list[tuple]) -> list[tuple]:
    session = requests.Session()
    failed = []
    for doc_id, theme, fname, title, url in items:
        dest = out / theme / fname
        expect_pdf = fname.endswith(".pdf")
        if is_valid(dest, expect_pdf):
            print(f"[ok]   {doc_id} déjà présent")
            continue
        print(f"[get]  {doc_id} {title}")
        auto_url = CELLAR_BASE + CELLAR[doc_id] if doc_id in CELLAR else url
        if not download(session, auto_url, dest, expect_pdf):
            failed.append((doc_id, title, url, dest))
        time.sleep(2)  # l'ACPR renvoie des 429 si on va trop vite
    return failed


def cmd_manual(out: Path, items: list[tuple]) -> None:
    missing = [(i, t, f, ti, u) for (i, t, f, ti, u) in items
               if not is_valid(out / t / f, f.endswith(".pdf"))]
    if not missing:
        print("Rien à télécharger : tous les fichiers sont déjà dans", out)
        return
    rows = "\n".join(
        f'<tr><td>{html.escape(i)}</td><td><a href="{html.escape(u)}" target="_blank">'
        f"{html.escape(ti)}</a></td><td><code>{html.escape(t)}/{html.escape(f)}</code></td></tr>"
        for (i, t, f, ti, u) in missing
    )
    page = out / "liens_a_telecharger.html"
    out.mkdir(parents=True, exist_ok=True)
    page.write_text(f"""<!DOCTYPE html><html lang="fr"><meta charset="utf-8">
<title>Corpus RAG assurance : {len(missing)} fichiers à télécharger</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;max-width:1100px}}td{{padding:.35rem .6rem;border-bottom:1px solid #ddd}}
a:visited{{color:#888}}code{{font-size:.85em;color:#555}}</style>
<h1>{len(missing)} fichiers à télécharger</h1>
<ol><li>Clique chaque lien (les liens visités deviennent gris).</li>
<li>Le PDF s'ouvre : enregistre-le (Ctrl+S) dans ton dossier Téléchargements, sans changer son nom.</li>
<li>Quand c'est fini, lance <code>python download_corpus.py --import</code> : le script range tout dans <code>data/</code>.</li></ol>
<table><tr><th>ID</th><th>Document</th><th>Destination</th></tr>
{rows}
</table></html>""", encoding="utf-8")
    print(f"{len(missing)} fichiers manquants. Page de liens : {page.resolve()}")
    webbrowser.open(page.resolve().as_uri())


def cmd_import(out: Path, items: list[tuple], src: Path) -> None:
    if not src.is_dir():
        raise SystemExit(f"Dossier introuvable : {src}")
    pdfs = [p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"]
    by_size: dict[int, list[Path]] = {}
    for p in pdfs:
        by_size.setdefault(p.stat().st_size, []).append(p)
    imported, missing = 0, []
    for doc_id, theme, fname, title, url in items:
        dest = out / theme / fname
        if not fname.endswith(".pdf") or is_valid(dest, True):
            continue
        keys = name_keys(doc_id, url)
        candidates = [p for p in pdfs if any(k and k in _norm(p.name) for k in keys)]
        candidates += by_size.get(SIZES.get(doc_id, -1), [])
        found = next((p for p in candidates if is_valid(p, True)), None)
        if found:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(found, dest)
            imported += 1
            print(f"[ok]   {doc_id} <- {found.name}")
        else:
            missing.append((doc_id, title))
    print(f"\n{imported} fichier(s) rangé(s) depuis {src}.")
    if missing:
        print("Toujours manquants (relance --manual pour avoir leurs liens) :")
        for doc_id, title in missing:
            print(f"  {doc_id}  {title}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default="data", help="dossier de destination (défaut : data)")
    parser.add_argument("--core", action="store_true", help="seulement le noyau de 20 documents")
    parser.add_argument("--with-code", action="store_true", help="ajoute le Code des assurances (parquet)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--manual", action="store_true",
                      help="ouvre une page HTML avec les liens des fichiers manquants")
    mode.add_argument("--import", dest="import_dir", nargs="?", const=str(Path.home() / "Downloads"),
                      metavar="DOSSIER", help="range les PDF téléchargés à la main (défaut : ~/Downloads)")
    args = parser.parse_args()

    out = Path(args.out)
    items = selected_items(args)

    if args.manual:
        cmd_manual(out, items)
        return
    if args.import_dir:
        cmd_import(out, items, Path(args.import_dir).expanduser())
    else:
        failed = cmd_download(out, items)
        if failed:
            print("\nCertains sites ont bloqué le script. Lance : python download_corpus.py --manual")

    ready = write_manifest(out, items)
    print(f"{ready}/{len(items)} fichiers prêts dans {out}/ (manifest.csv à jour).")


if __name__ == "__main__":
    main()
