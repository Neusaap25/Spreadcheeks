import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cijfermannetje as c  # noqa: E402

SERIES = ["iPhone 6", "iPhone 8", "iPhone 8 Plus", "iPhone X", "iPhone XS", "iPhone XS Max", "iPhone 11",
          "iPhone 11 Pro", "iPhone 11 Pro Max", "iPhone 13", "iPhone 13 mini", "iPhone 13 Pro", "iPhone 13 Pro Max",
          "iPhone 14", "iPhone 14 Pro", "iPhone 16e", "Combinatie / onderdelen", "PlayStation 5"]
VANDAAG = dt.date(2026, 12, 21)


def rij(datum, model, serie, soort, gebrek, inkoop, ond="", verkocht=""):
    r = [""] * 17
    r[0] = c.serienummer(datum) if datum else ""
    r[2], r[3], r[4], r[5], r[6], r[7], r[9] = model, serie, soort, gebrek, inkoop, ond, verkocht
    return r


def rijen():
    kop = ["Inkoopdatum"] + [""] * 16
    return [kop,
            rij(dt.date(2026, 1, 5), "IPhone 13 pro max", "iPhone 13 Pro Max", "Alleen batterij", "Batterij", 220, 16.89),
            rij(dt.date(2026, 2, 5), "IPhone 13 pro max", "iPhone 13 Pro Max", "Alleen batterij", "Batterij", 230, 13.97),
            rij(dt.date(2026, 3, 5), "IPhone 14 pro", "iPhone 14 Pro", "Geen gebreken", "Geen gebreken", 400, "", 480),
            rij(dt.date(2026, 4, 5), "IPhone 14 pro 128 GB", "iPhone 14 Pro", "Geen gebreken", "Geen gebreken", 410),
            rij(dt.date(2026, 5, 5), "IPhone 14 pro 256 GB", "iPhone 14 Pro", "Geen gebreken", "Geen gebreken", 430),
            rij(dt.date(2026, 6, 5), "IPhone 14", "iPhone 14", "Alleen scherm", "Scherm", 200, 40)]


def ctx(**extra):
    d = {"vandaag": VANDAAG, "series": SERIES, "rijen": rijen(), "wie": "Anna"}
    d.update(extra)
    return d


LAATSTE = {"type": "inkoop", "rij": 7, "model": "IPhone 14",
           "vinger": [float(c.serienummer(dt.date(2026, 6, 5))), "IPhone 14", "Alleen scherm", 200.0]}


def gesprek(*berichten, cx=None):
    cx = cx or ctx()
    conv, antwoorden, actie = None, [], None
    for b in berichten:
        antw, conv, actie = c.verwerk(b, conv, cx)
        antwoorden.append(antw)
    return antwoorden, conv, actie


class Herkennen(unittest.TestCase):
    def test_langste_serie_wint(self):
        self.assertEqual(c.vind_serie("iphone 13 pro max 128gb", SERIES)[0], "iPhone 13 Pro Max")
        self.assertEqual(c.vind_serie("iphone 13 pro", SERIES)[0], "iPhone 13 Pro")
        self.assertEqual(c.vind_serie("iphone 13", SERIES)[0], "iPhone 13")
        self.assertEqual(c.vind_serie("iphone xs max", SERIES)[0], "iPhone XS Max")
        self.assertEqual(c.vind_serie("iphone 16e", SERIES)[0], "iPhone 16e")

    def test_iphone_woord_mag_ontbreken_bij_toevoeging(self):
        self.assertEqual(c.vind_serie("een 13 pro max gekocht", SERIES)[0], "iPhone 13 Pro Max")
        self.assertIsNone(c.vind_serie("gekocht voor 13 euro", SERIES)[0])
        self.assertEqual(c.vind_serie("ps5 gekocht", SERIES)[0], "PlayStation 5")

    def test_bedragen(self):
        self.assertEqual(c.bedragen("1.250,50 euro"), [(1250.5, True)])
        self.assertEqual(c.bedragen("13.97"), [(13.97, False)])
        self.assertEqual(c.bedragen("€225,-"), [(225.0, True)])
        self.assertEqual(c.bedrag_uit("225 en 30")[1], True)
        self.assertEqual(c.bedrag_uit("225 en €30"), (30.0, False))

    def test_datums(self):
        self.assertEqual(c.vind_datum("gisteren gekocht", VANDAAG)[0], dt.date(2026, 12, 20))
        self.assertEqual(c.vind_datum("op 15-12", VANDAAG)[0], dt.date(2026, 12, 15))
        self.assertEqual(c.vind_datum("15 december", VANDAAG)[0], dt.date(2026, 12, 15))
        self.assertEqual(c.vind_datum("op 30-12", VANDAAG)[0], dt.date(2025, 12, 30))
        self.assertEqual(c.vind_datum("1-2-2026", VANDAAG)[0], dt.date(2026, 2, 1))
        self.assertIsNone(c.vind_datum("225 euro", VANDAAG)[0])

    def test_soort(self):
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("alleen batterij")), ("Alleen batterij", "Batterij"))
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("scherm en achterkant kapot"))[0], "Meerdere reparaties")
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("camera kapot")), ("Overig gebrek", "Camera"))
        self.assertEqual(c.bepaal_soort(*c.herken_gebreken("geen gebreken"))[0], "Geen gebreken")

    def test_serienummer_rondrit(self):
        self.assertEqual(c.van_serienummer(c.serienummer(VANDAAG)), VANDAAG)
        self.assertEqual(c.serienummer(dt.date(2025, 1, 16)), 45673)


class Inkoop(unittest.TestCase):
    def test_alles_in_een_bericht_zonder_gebreken(self):
        antw, conv, actie = gesprek("gekocht iPhone 13 Pro 128GB zwart geen gebreken 450")
        self.assertIn("Inkoop noteren?", antw[0])
        self.assertIn("iPhone 13 Pro 128 GB zwart", antw[0])
        self.assertIn("€ 450,00", antw[0])
        antw, conv, actie = gesprek("gekocht iPhone 13 Pro 128GB zwart geen gebreken 450", "ja")
        self.assertEqual(actie["type"], "inkoop")
        self.assertEqual(actie["serie"], "iPhone 13 Pro")
        self.assertEqual(actie["model"], "iPhone 13 Pro 128 GB zwart")
        self.assertEqual(actie["soort"], "Geen gebreken")
        self.assertEqual(actie["prijs"], 450.0)
        self.assertEqual(actie["datum"], "2026-12-21")
        self.assertEqual(actie["onderdelen"], 0.0)
        self.assertIsNone(conv)

    def test_onderdelenprijs_uit_historie(self):
        antw, conv, _ = gesprek("gekocht iphone 13 pro max zwart 128gb alleen batterij 225")
        self.assertIn("€ 13,97", antw[0])           # laatste keer
        self.assertIn("2x eerder", antw[0])
        self.assertIn("€ 16,89", antw[0])           # hoogste
        antw, conv, actie = gesprek("gekocht iphone 13 pro max zwart 128gb alleen batterij 225", "ja", "ja")
        self.assertEqual(actie["onderdelen"], 13.97)

    def test_andere_onderdelenprijs_of_geen(self):
        _, _, actie = gesprek("gekocht iphone 13 pro max zwart 128gb alleen batterij 225", "12,50", "ja")
        self.assertEqual(actie["onderdelen"], 12.5)
        _, _, actie = gesprek("gekocht iphone 13 pro max zwart 128gb alleen batterij 225", "geen", "ja")
        self.assertEqual(actie["onderdelen"], 0.0)

    def test_onderdelen_in_hetzelfde_bericht(self):
        antw, _, _ = gesprek("gekocht iphone 13 pro max zwart 128gb alleen batterij 225 onderdelen 15")
        self.assertIn("Inkoop noteren?", antw[0])
        self.assertIn("€ 225,00", antw[0])
        self.assertIn("Onderdelen: € 15,00", antw[0])

    def test_indicatie_van_andere_modellen(self):
        antw, _, _ = gesprek("gekocht iphone 14 pro zwart 128gb alleen scherm 300")   # scherm alleen bij iPhone 14 bekend
        self.assertIn("gemiddeld", antw[0])
        self.assertIn("€ 40,00", antw[0])

    def test_vraagt_door(self):
        antw, conv, _ = gesprek("gekocht iphone 13 pro max zwart 128gb")
        self.assertIn("gebreken", antw[0])
        antw, conv, _ = gesprek("gekocht iphone 13 pro max zwart 128gb", "scherm en batterij")
        self.assertIn("inkoopprijs", antw[1])
        antw, conv, _ = gesprek("gekocht iphone 13 pro max zwart 128gb", "scherm en batterij", "310")
        self.assertIn("onderdelen", antw[2])
        antw, conv, _ = gesprek("gekocht iphone 13 pro max zwart 128gb", "scherm en batterij", "310", "40")
        self.assertEqual(antw[3].splitlines()[0], "Inkoop noteren?")
        self.assertIn("Meerdere reparaties (Batterij, scherm)", antw[3])

    def test_geen_model(self):
        antw, conv, _ = gesprek("gekocht alleen batterij 225")
        self.assertIn("Welk model", antw[0])
        antw, conv, _ = gesprek("gekocht alleen batterij 225", "13 pro max zwart 128gb")
        self.assertIn("Onderdelen", antw[1])

    def test_onbekend_model_blijft_vragen(self):
        antw, conv, _ = gesprek("gekocht alleen batterij 225", "samsung")
        self.assertIn("ken ik niet", antw[1])
        self.assertEqual(conv["wacht"], "serie")

    def test_nee_stopt(self):
        antw, conv, actie = gesprek("gekocht iphone 14 zwart 128gb geen gebreken 250", "nee")
        self.assertIsNone(conv)
        self.assertIsNone(actie)

    def test_datum_gisteren(self):
        _, _, actie = gesprek("gisteren gekocht iphone 14 zwart 128gb geen gebreken 250", "ja")
        self.assertEqual(actie["datum"], "2026-12-20")

    def test_onduidelijke_bedragen_vragen_door(self):
        antw, conv, _ = gesprek("gekocht iphone 14 zwart 128gb geen gebreken 250 of 260")
        self.assertIn("welke is de inkoopprijs", antw[0])


class KleurEnGeheugen(unittest.TestCase):
    """Bij een inkoop wordt standaard gevraagd naar model, kleur, geheugen en gebreken."""

    def test_volgorde_van_de_vragen(self):
        antw, conv, actie = gesprek("gekocht", "iphone 13 pro", "blauw", "256", "geen gebreken", "450", "ja")
        self.assertIn("Welk model", antw[0])
        self.assertIn("Welke kleur", antw[1])
        self.assertIn("Hoeveel geheugen", antw[2])
        self.assertIn("Welke gebreken", antw[3])
        self.assertIn("inkoopprijs", antw[4])
        self.assertIn("Model: iPhone 13 Pro 256 GB blauw", antw[5])
        self.assertEqual(actie["model"], "iPhone 13 Pro 256 GB blauw")
        self.assertEqual(actie["serie"], "iPhone 13 Pro")

    def test_bevestiging_toont_altijd_de_onderdelen(self):
        antw, _, _ = gesprek("gekocht iphone 13 pro max zwart 128gb alleen batterij 225", "ja")
        self.assertIn("• Onderdelen: € 13,97", antw[1])
        self.assertIn("• Totale kosten: € 238,97", antw[1])
        antw, _, _ = gesprek("gekocht iphone 13 pro max zwart 128gb alleen batterij 225", "geen")
        self.assertIn("• Onderdelen: geen", antw[1])
        antw, _, _ = gesprek("gekocht iphone 14 zwart 128gb geen " + "gebreken 250")
        self.assertIn("• Onderdelen: geen", antw[0])
        self.assertIn("• Totale kosten: € 250,00", antw[0])

    def test_wat_al_genoemd_is_wordt_niet_nog_eens_gevraagd(self):
        antw, conv, _ = gesprek("gekocht iphone 14 zwart geen gebreken 250")
        self.assertIn("Hoeveel geheugen", antw[0])
        antw, conv, _ = gesprek("gekocht iphone 14 128gb geen gebreken 250")
        self.assertIn("Welke kleur", antw[0])
        antw, conv, _ = gesprek("gekocht iphone 14 128gb geen gebreken 250", "rood")
        self.assertIn("Model: iPhone 14 128 GB rood", antw[1])

    def test_kleur_en_geheugen_in_een_antwoord(self):
        antw, conv, _ = gesprek("gekocht iphone 14 geen " + "gebreken 250", "wit 512gb")
        self.assertIn("Model: iPhone 14 512 GB wit", antw[1])

    def test_onbekend_slaat_over(self):
        antw, conv, actie = gesprek("gekocht iphone 14 geen " + "gebreken 250", "onbekend", "weet ik niet", "ja")
        self.assertIn("Hoeveel geheugen", antw[1])
        self.assertIn("Model: iPhone 14\n", antw[2])
        self.assertEqual(actie["model"], "iPhone 14")

    def test_kleur_buiten_de_lijst_en_onzin(self):
        antw, conv, _ = gesprek("gekocht iphone 14 128gb geen gebreken 250", "sierra blue")
        self.assertIn("Model: iPhone 14 128 GB sierra blue", antw[1])
        antw, conv, _ = gesprek("gekocht iphone 14 128gb geen gebreken 250", "12345")
        self.assertIn("snap ik niet als kleur", antw[1])
        self.assertEqual(conv["wacht"], "kleur")
        antw, conv, _ = gesprek("gekocht iphone 14 zwart geen gebreken 250", "veel")
        self.assertIn("snap ik niet als geheugen", antw[1])
        self.assertEqual(conv["wacht"], "opslag")

    def test_los_getal_naast_de_prijs_is_het_geheugen(self):
        antw, conv, _ = gesprek("gekocht iphone 14 zwart 256 geen gebreken 250")
        self.assertIn("Model: iPhone 14 256 GB zwart", antw[0])
        self.assertIn("Inkoopprijs: € 250,00", antw[0])
        antw, conv, _ = gesprek("gekocht iphone 14 zwart geen gebreken voor 256")     # hier is 256 de prijs
        self.assertIn("Hoeveel geheugen", antw[0])
        self.assertEqual(conv["data"]["prijs"], 256.0)

    def test_niet_bij_restpartij_of_andere_spullen(self):
        antw, conv, _ = gesprek("gekocht playstation 5 geen gebreken 200")
        self.assertIn("Inkoop noteren?", antw[0])
        antw, conv, _ = gesprek("gekocht iphone 11 restpartij gratis")
        self.assertIn("Inkoop noteren?", antw[0])


class Verkoop(unittest.TestCase):
    def test_een_kandidaat(self):
        antw, conv, _ = gesprek("verkocht iphone 14 voor 250")
        self.assertIn("Verkoop noteren?", antw[0])
        self.assertIn("Winst: € 10,00", antw[0])    # 250 - (200 + 40)
        antw, conv, actie = gesprek("verkocht iphone 14 voor 250", "ja")
        self.assertEqual(actie, {"type": "verkoop", "rij": 7, "datum": "2026-12-21", "prijs": 250.0,
                                 "vinger": LAATSTE["vinger"]})        # het toestel zelf, niet alleen het rijnummer

    def test_meerdere_kandidaten_kiezen(self):
        antw, conv, _ = gesprek("verkocht iphone 14 pro voor 500")
        self.assertIn("Welke bedoel je", antw[0])
        self.assertIn("1.", antw[0])
        self.assertIn("2.", antw[0])
        antw, conv, actie = gesprek("verkocht iphone 14 pro voor 500", "2", "ja")
        self.assertEqual(actie["rij"], 6)    # de 256 GB

    def test_opslag_verkleint_keuze(self):
        antw, conv, _ = gesprek("verkocht iphone 14 pro 128gb voor 500")
        self.assertIn("Verkoop noteren?", antw[0])
        self.assertIn("128 GB", antw[0])

    def test_niet_op_voorraad(self):
        antw, conv, _ = gesprek("verkocht iphone 11 voor 300")
        self.assertIn("geen iPhone 11 op voorraad", antw[0])
        self.assertEqual(conv["wacht"], "serie")

    def test_prijs_ontbreekt(self):
        antw, conv, actie = gesprek("verkocht iphone 14", "250", "ja")
        self.assertIn("hoeveel", antw[0].lower())
        self.assertEqual(actie["prijs"], 250.0)

    def test_ongeldige_keuze(self):
        antw, _, _ = gesprek("verkocht iphone 14 pro voor 500", "9")
        self.assertIn("nummer", antw[1])


class Kosten(unittest.TestCase):
    def test_benzine(self):
        antw, conv, _ = gesprek("50 euro getankt")
        self.assertIn("Kosten noteren?", antw[0])
        self.assertIn("Categorie: Benzine", antw[0])
        self.assertIn("€ 50,00", antw[0])
        _, _, actie = gesprek("50 euro getankt", "ja")
        self.assertEqual(actie["type"], "kosten")
        self.assertEqual(actie["categorie"], "Benzine")
        self.assertEqual(actie["prijs"], 50.0)
        self.assertEqual(actie["wie"], "Anna")

    def test_omschrijving_blijft_kort(self):
        antw, _, _ = gesprek("ik was vandaag 35 euro kwijt aan postnl")
        self.assertIn("Categorie: Verzending", antw[0])
        self.assertIn("Omschrijving: Postnl", antw[0])
        antw, _, _ = gesprek("vandaag bij de pompen 50 euro aan benzine betaald omdat de tank leeg was en ik moest rijden")
        self.assertIn("Omschrijving: Benzine", antw[0])      # te lang: valt terug op de categorie

    def test_kale_opslag_is_geen_prijs(self):
        antw, _, _ = gesprek("heb een 14 pro max 256 opgehaald met kapotte achterkant voor 380")
        self.assertNotIn("meerdere bedragen", antw[0])
        self.assertEqual(c.bedrag_uit("256 380"), (380.0, False))
        self.assertEqual(c.bedrag_uit("128"), (128.0, False))          # enig bedrag blijft gewoon een bedrag
        self.assertEqual(c.bedrag_uit("256 euro en 380"), (256.0, False))

    def test_vraagt_categorie(self):
        antw, conv, _ = gesprek("kosten 12,50")
        self.assertIn("Welke categorie", antw[0])
        antw, conv, actie = gesprek("kosten 12,50", "verzending", "ja")
        self.assertEqual(actie["categorie"], "Verzending")

    def test_vraagt_bedrag(self):
        antw, _, _ = gesprek("getankt")
        self.assertIn("Hoeveel", antw[0])


class Overig(unittest.TestCase):
    def test_los_bedrag_vraagt_soort(self):
        antw, conv, _ = gesprek("225")
        self.assertIn("inkoop", antw[0])
        antw, conv, _ = gesprek("iphone 14 zwart 128gb 225", "inkoop")
        self.assertIn("gebreken", antw[1])

    def test_onzin(self):
        antw, conv, _ = gesprek("hallo hoe gaat het")
        self.assertIn("/hulp", antw[0])
        self.assertIsNone(conv)

    def test_nieuwe_invoer_vervangt_oude(self):
        antw, conv, _ = gesprek("gekocht iphone 14", "verkocht iphone 14 voor 250")
        self.assertIn("laat ik vallen", antw[1])
        self.assertEqual(conv["soort"], "verkoop")

    def test_verwijderen_tijdens_open_vraag_stopt_alleen_die_invoer(self):
        for zin in ("haal het laatste toestel eruit de 14 pro 200 euro met batterij", "verwijder de laatste",
                    "kun je dat weghalen", "haal die er maar weer uit weg", "ongedaan maken"):
            antw, conv, actie = gesprek("gekocht iphone 14", zin, cx=ctx(laatste=LAATSTE))
            self.assertIsNone(actie, zin)                 # er wordt niets uit de sheet gehaald
            self.assertIsNone(conv, zin)                  # de openstaande vraag vervalt
            self.assertIn("niets genoteerd", antw[1], zin)

    def test_opgehaald_blijft_een_inkoop(self):
        antw, conv, actie = gesprek("opgehaald iphone 14 zwart 128gb geen gebreken 250")
        self.assertIn("Inkoop noteren?", antw[0])

    def test_commandos(self):
        self.assertIn("Voorbeelden", gesprek("/start")[0][0])
        self.assertIn("Er stond niets open", gesprek("/annuleer")[0][0])
        self.assertIn("iPhone 14 Pro: 2", gesprek("/voorraad")[0][0])

    def test_voorraad_en_vrije_rij(self):
        self.assertEqual([nr for nr, _ in c.voorraad(rijen())], [2, 3, 5, 6, 7])
        self.assertEqual(c.eerste_vrije_rij(rijen()), 8)

    def test_geld_opmaak(self):
        self.assertEqual(c.eur(1234.5), "€ 1.234,50")
        self.assertEqual(c.eur(0), "€ 0,00")

    def test_toegestane_chats(self):
        import os
        os.environ["TOEGESTANE_CHATS"] = "123:Anna, 456:Piet"
        self.assertEqual(c.toegestane_chats(), {"123": "Anna", "456": "Piet"})


class Vangnet(unittest.TestCase):
    def test_uitkomst_wordt_gecontroleerd(self):
        k = c.llm_naar_gevonden
        self.assertIsNone(k({"soort": "onbekend"}, ctx()))
        self.assertIsNone(k("onzin", ctx()))
        self.assertIsNone(k({"soort": "wissen"}, ctx()))
        u = k({"soort": "verkoop", "serie": "iPhone 99", "prijs": -5, "datum": "2099-01-01", "categorie": "Alcohol",
               "gebreken": ["Hologram"], "extra": "x" * 50}, ctx())
        self.assertEqual(u, {"intent": "verkoop"})     # alles ongeldige is genegeerd
        u = k({"soort": "inkoop", "serie": "iPhone 13 Pro", "prijs": 450, "datum": "2026-12-20",
               "gebreken": ["Batterij"], "extra": "128 GB zwart"}, ctx())
        self.assertEqual(u["serie"], "iPhone 13 Pro")
        self.assertEqual(u["soort"], "Alleen batterij")
        self.assertEqual(u["prijs"], 450.0)
        self.assertEqual(u["datum"], "2026-12-20")

    def test_vangnet_gaat_nog_steeds_via_bevestiging(self):
        def nep(tekst):
            return c.llm_naar_gevonden({"soort": "verkoop", "serie": "iPhone 14", "prijs": 250}, ctx())
        antw, conv, actie = gesprek("die 14 is weg voor 250", cx=ctx(llm=nep))
        self.assertIn("Verkoop noteren?", antw[0])
        self.assertIsNone(actie)                       # nog niets geschreven
        antw, conv, actie = gesprek("die 14 is weg voor 250", "ja", cx=ctx(llm=nep))
        self.assertEqual(actie["type"], "verkoop")

    def test_zonder_vangnet_of_bij_falen_blijft_het_oude_gedrag(self):
        antw, _, _ = gesprek("hallo hoe gaat het", cx=ctx(llm=lambda t: None))
        self.assertIn("/hulp", antw[0])

    def test_werkwoord_herkend_dan_geen_llm_nodig(self):
        aangeroepen = []
        gesprek("gekocht iphone 14 zwart 128gb geen gebreken 250", cx=ctx(llm=lambda t: aangeroepen.append(t)))
        self.assertEqual(aangeroepen, [])

    def test_dagmaximum(self):
        import os
        os.environ["GEMINI_API_KEY"] = "test"
        orig = c.llm_lees
        n = []
        c.llm_lees = lambda t, cx: n.append(1)
        try:
            status = {}
            for _ in range(c.LLM_MAX_PER_DAG + 5):
                c.llm_beperkt(status, "tekst", ctx())
            self.assertEqual(len(n), c.LLM_MAX_PER_DAG)
            c.llm_beperkt(status, "tekst", ctx(vandaag=VANDAAG + dt.timedelta(days=1)))   # nieuwe dag, teller reset
            self.assertEqual(len(n), c.LLM_MAX_PER_DAG + 1)
        finally:
            c.llm_lees = orig
            del os.environ["GEMINI_API_KEY"]

    def test_geen_sleutel_geen_aanroep(self):
        import os
        os.environ.pop("GEMINI_API_KEY", None)
        self.assertIsNone(c.llm_beperkt({}, "tekst", ctx()))
        self.assertIsNone(c.llm_lees("tekst", ctx()))


GRID = [
    [], ["", "Telefoons — overzicht"], ["", "Alles rekent automatisch mee"], [],
    ["", "Gerealiseerde winst", "", "", "Rendement op inkoop", "", "", "Op voorraad"],
    ["", "€ 8.822", "", "", "41%", "", "", "26"], [],
    ["", "Verkoop", "", "", "Voorraad", "", "", "Maand", "Verkocht", "Winst"],
    ["", "Aantal verkocht", "102", "", "Aantal op voorraad", "26", "", "jul 2025", "-", "-"],
    ["", "Omzet", "€ 30.432", "", "Geïnvesteerd in voorraad", "€ 4.292", "", "aug 2025", "9", "€ 852"],
    ["", "Kosten verkochte toestellen", "€ 21.610", "", "Langer dan 90 dagen", "11", "", "sep 2025", "24", "€ 1.832"],
    ["", "Gerealiseerde winst", "€ 8.822", "", "Waarde daarvan", "€ 1.237", "", "nov 2026", "2", "€ 348"],
    ["", "Gemiddelde winst per toestel", "€ 86", "", "", "", "", "dec 2026", "6", "€ 467"],
    ["", "Gemiddelde marge", "29%", "", "", "", "", "okt 2026", "-", "-"],
    ["", "Gem. dagen tot verkoop", "150"], [],
    ["", "Resultaat", "", "", "Crediet"],
    ["", "Gerealiseerde winst", "€ 8.822", "", "Crediet Piet", "€ 1.385,00"],
    ["", "Overige kosten (fotoshoot)", "€ 100", "", "Crediet Anna", "-€ 280,00"],
    ["", "Winst na overige kosten", "€ 8.722"],
    ["", "Kasresultaat (na voorraadinkoop)", "€ 4.430"],
]


class Overzichten(unittest.TestCase):
    def test_overzicht(self):
        t = c.overzicht_tekst(GRID)
        self.assertIn("102 toestellen, omzet € 30.432", t)
        self.assertIn("Winst € 8.822 (gemiddeld € 86 per toestel, marge 29%)", t)
        self.assertIn("Rendement op inkoop 41%", t)
        self.assertIn("26 toestellen, € 4.292 geïnvesteerd", t)
        self.assertIn("11 al langer dan 90 dagen (€ 1.237)", t)
        self.assertIn("Winst na overige kosten € 8.722", t)
        self.assertIn("Kasresultaat (na voorraadinkoop) € 4.430", t)
        self.assertIn("Crediet Piet: € 1.385,00", t)
        self.assertIn("Crediet Anna: -€ 280,00", t)
        self.assertNotIn("Crediet:", t)           # de kopregel zelf telt niet als saldo

    def test_ontbrekende_labels_geven_geen_foutmelding(self):
        self.assertIn("kan het blad Overzicht niet lezen", c.overzicht_tekst([[""], ["iets anders"]]))

    def test_maand(self):
        t = c.maand_tekst(GRID, VANDAAG)
        self.assertIn("dec 2026: 6 verkocht, winst € 467", t)
        self.assertIn("nov 2026: 2 verkocht, winst € 348", t)
        t = c.maand_tekst(GRID, dt.date(2026, 10, 3))
        self.assertIn("okt 2026: nog niets verkocht", t)

    def test_kosten(self):
        rijen_ = [["Datum", "Wie", "Omschrijving", "Categorie", "Bedrag"],
                  [c.serienummer(dt.date(2026, 11, 3)), "Anna", "Verzenden", "Verzending", 7.5],
                  [c.serienummer(dt.date(2026, 12, 20)), "Piet", "Getankt", "Benzine", 50]]
        t = c.kosten_tekst(rijen_, VANDAAG)
        self.assertIn("totaal € 57,50, deze maand € 50,00", t)
        self.assertIn("• Piet: € 50,00", t)
        self.assertIn("20-12 · Benzine · € 50,00 · Piet", t)
        self.assertIn("nog geen kosten", c.kosten_tekst(rijen_[:1], VANDAAG))

    def test_laatste(self):
        t = c.laatste_tekst(rijen())
        self.assertIn("IPhone 14 · inkoop € 200,00 · op voorraad", t)
        self.assertIn("verkocht voor € 480,00", t)
        self.assertEqual(t.splitlines()[1].split(" · ")[1], "IPhone 14")      # nieuwste bovenaan

    def test_opdrachten_geven_info_actie(self):
        for cmd, wat in (("/overzicht", "overzicht"), ("/maand", "maand"), ("/kosten", "kosten"), ("/laatste", "laatste"),
                         ("overzicht", "overzicht")):
            self.assertEqual(gesprek(cmd)[2], {"type": "info", "wat": wat}, cmd)

    def test_kosten_opdracht_is_geen_nieuwe_kostenpost(self):
        self.assertIsNone(gesprek("/kosten")[1])           # geen openstaand gesprek

    def test_menu_en_hulp(self):
        self.assertTrue(all(c_ == c_.lower() and len(d) <= 256 for c_, d in c.MENU))
        for opdracht in ("overzicht", "maand", "voorraad", "kosten", "laatste"):
            self.assertIn("/" + opdracht, c.HULP)


class Luisteren(unittest.TestCase):
    """De luisterlus van draai(): blijft na een bericht luisteren en stopt bij stilte, nooit eindeloos."""

    def opzet(self, antwoorden):
        klok = {"t": 0.0}
        aanroepen = []

        class NepTijd:
            @staticmethod
            def monotonic():
                return klok["t"]

        class NepSheet:
            def status_laden(self):
                return {"offset": 0}

            def lijsten(self):
                return SERIES

        def nep_telegram(methode, **velden):
            aanroepen.append(velden.get("timeout"))
            klok["t"] += velden.get("timeout") or 0       # een lange poll kost echt tijd
            return antwoorden(len(aanroepen))

        self.orig = (c.time, c.Sheet, c.telegram, c.verwerk_updates, c.toegestane_chats)
        c.time, c.Sheet, c.telegram = NepTijd, NepSheet, nep_telegram
        c.verwerk_updates = lambda updates, *a: len(updates)
        c.toegestane_chats = lambda: {"1": "Anna"}
        return aanroepen

    def tearDown(self):
        c.time, c.Sheet, c.telegram, c.verwerk_updates, c.toegestane_chats = self.orig

    def test_zonder_berichten_stopt_hij_meteen(self):
        aanroepen = self.opzet(lambda n: [])
        c.draai()
        self.assertEqual(aanroepen, [0])

    def test_na_een_bericht_blijft_hij_luisteren_en_stopt_bij_stilte(self):
        aanroepen = self.opzet(lambda n: [{"update_id": 1}] if n == 1 else [])
        c.draai()
        self.assertEqual(aanroepen[0], 0)
        self.assertTrue(all(w == c.LUISTER_SECONDEN for w in aanroepen[1:]))
        totaal = sum(w or 0 for w in aanroepen)
        self.assertGreater(totaal, c.STIL_NA_SECONDEN)
        self.assertLess(totaal, c.STIL_NA_SECONDEN + 2 * c.LUISTER_SECONDEN)

    def test_nieuw_bericht_verlengt_het_luisteren(self):
        aanroepen = self.opzet(lambda n: [{"update_id": n}] if n in (1, 5) else [])
        c.draai()
        self.assertGreater(len(aanroepen), 5 + c.STIL_NA_SECONDEN // c.LUISTER_SECONDEN - 1)

    def test_nooit_langer_dan_het_maximum(self):
        aanroepen = self.opzet(lambda n: [{"update_id": n}])        # er komt altijd een bericht
        c.draai()
        totaal = sum(w or 0 for w in aanroepen)
        self.assertLessEqual(totaal, c.MAX_RUN_SECONDEN + c.LUISTER_SECONDEN)

    def test_eenmalig_blijft_niet_hangen(self):
        aanroepen = self.opzet(lambda n: [{"update_id": 1}])
        c.draai(blijf=False)
        self.assertEqual(aanroepen, [0])


class Weghalen(unittest.TestCase):
    """Verwijderen gebeurt nooit direct: eerst zien wat er weg gaat, dan 'ja'."""

    def test_gewone_taal_vraagt_eerst_bevestiging(self):
        for zin in ("verwijder de iphone 13 van vorige week", "haal het laatste toestel eruit", "ongedaan maken",
                    "/ongedaan"):
            antw, conv, actie = gesprek(zin, cx=ctx(laatste=LAATSTE))
            self.assertIsNone(actie, zin)
            self.assertEqual(conv["wacht"], "bevestig_weg", zin)
            self.assertIn("de inkoop van IPhone 14 voor € 200,00 (rij 7)", antw[0], zin)   # wat er echt weg zou gaan

    def test_ja_haalt_weg_en_nee_niet(self):
        _, conv, actie = gesprek("verwijder de laatste", "ja", cx=ctx(laatste=LAATSTE))
        self.assertEqual(actie, {"type": "ongedaan"})
        self.assertIsNone(conv)
        antw, conv, actie = gesprek("verwijder de laatste", "nee", cx=ctx(laatste=LAATSTE))
        self.assertIsNone(actie)
        self.assertIn("niets weggehaald", antw[1])
        antw, conv, actie = gesprek("verwijder de laatste", "misschien", cx=ctx(laatste=LAATSTE))
        self.assertIsNone(actie)
        self.assertEqual(conv["wacht"], "bevestig_weg")

    def test_zonder_laatste_invoer_gebeurt_er_niets(self):
        for zin in ("verwijder de iphone 13 van vorige week", "/ongedaan"):
            antw, conv, actie = gesprek(zin)
            self.assertIsNone(actie, zin)
            self.assertIsNone(conv, zin)
            self.assertIn("alleen je laatste invoer", antw[0], zin)

    def test_haal_en_weg_ver_uit_elkaar_is_geen_verwijderen(self):
        for zin in ("ik haal hem morgen op, hij is weg voor 300", "die 14 is weg voor 250",
                    "haal morgen de iphone 13 op bij de klant want anders is hij weg"):
            antw, conv, actie = gesprek(zin, cx=ctx(laatste=LAATSTE))
            self.assertIsNone(actie, zin)
            self.assertNotEqual((conv or {}).get("wacht"), "bevestig_weg", zin)


# ------------------------------------------------------------------ nep-sheet
def kop_telefoons():
    return ["Inkoopdatum", "Verkoopdatum", "Telefoonmodel", "Serie", "Soort", "Gebreken/opmerkingen", "Inkoopprijs",
            "Onderdelen", "Totale kosten", "Verkoopprijs", "Winst", "Marge", "Rendement", "Dagen", "Status",
            "Boekdatum", "Wie"]


class NepBlad:
    """Een blad in het geheugen met de paar aanroepen die de bot gebruikt."""

    def __init__(self, rijen=None):
        self.r = [list(x) for x in (rijen or [])]
        self.schrijfacties = 0

    @staticmethod
    def _bereik(tekst):
        m = __import__("re").fullmatch(r"([A-Z])(\d+)(?::([A-Z])(\d+))?", tekst)
        k1, r1 = ord(m.group(1)) - 65, int(m.group(2))
        return r1, k1, (ord(m.group(3)) - 65 if m.group(3) else k1)

    def _zet(self, bereik, waarden):
        r1, k1, k2 = self._bereik(bereik)
        while len(self.r) < r1:
            self.r.append([])
        rij = self.r[r1 - 1]
        rij.extend([""] * (k2 + 1 - len(rij)))
        for i, w in enumerate(waarden):
            rij[k1 + i] = w

    def get(self, bereik=None, value_render_option=None):
        uit = []
        for rij in self.r:
            rij = list(rij)
            while rij and rij[-1] == "":
                rij.pop()                                  # de echte API laat lege cellen achteraan weg
            uit.append(rij)
        while uit and not uit[-1]:
            uit.pop()
        return uit

    def acell(self, cel):
        r1, k1, _ = self._bereik(cel)
        rij = self.r[r1 - 1] if r1 <= len(self.r) else []
        return type("Cel", (), {"value": rij[k1] if k1 < len(rij) else None})()

    def batch_update(self, data, value_input_option=None):
        self.schrijfacties += 1
        for d in data:
            self._zet(d["range"], d["values"][0])

    def update(self, range_name, values, value_input_option=None):
        self.schrijfacties += 1
        self._zet(range_name, values[0])

    def batch_clear(self, bereiken):
        self.schrijfacties += 1
        for b in bereiken:
            r1, k1, k2 = self._bereik(b)
            self._zet(b, [""] * (k2 - k1 + 1))


def nep_sheet(tel=None, kosten=None):
    bladen = {c.BLAD_TEL: NepBlad(tel if tel is not None else [kop_telefoons()] + rijen()[1:]),
              c.BLAD_KOSTEN: NepBlad(kosten if kosten is not None else
                                     [["Datum", "Wie", "Omschrijving", "Categorie", "Bedrag", "", "Totaal kosten"]]),
              c.BLAD_STATUS: NepBlad([["Technisch blad"], [""]])}
    s = c.Sheet.__new__(c.Sheet)
    s.sh = type("Boek", (), {"worksheet": lambda self, naam: bladen[naam]})()
    s.bladen = bladen
    return s


def verkoop_actie(sheet, rijnr, prijs=500):
    r = sheet.rijen()[rijnr - 1]
    return {"type": "verkoop", "rij": rijnr, "vinger": c.vinger_van(r), "datum": "2026-12-21", "prijs": prijs}


INKOOP = {"type": "inkoop", "datum": "2026-12-21", "model": "iPhone 13", "serie": "iPhone 13", "soort": "Geen gebreken",
          "gebrek": "", "prijs": 300.0, "onderdelen": 0.0, "wie": "Anna"}
KOSTEN = {"type": "kosten", "datum": "2026-12-21", "wie": "Anna", "omschrijving": "Getankt", "categorie": "Benzine",
          "prijs": 50.0}


class ToestelTerugvinden(unittest.TestCase):
    """Een verkoop of 'ongedaan' komt bij het juiste toestel terecht, ook als de rijen verschoven zijn."""

    def test_verkoop_volgt_het_toestel_na_ingevoegde_rij(self):
        s = nep_sheet()
        actie = verkoop_actie(s, 5)                         # IPhone 14 pro 128 GB, inkoop 410
        blad = s.bladen[c.BLAD_TEL]
        blad.r.insert(1, rij(dt.date(2025, 12, 1), "IPhone 11", "iPhone 11", "Geen gebreken", "", 100))
        tekst, laatste = s.schrijf(actie)
        self.assertEqual(laatste["rij"], 6)
        self.assertEqual(blad.r[5][9], 500)                 # verkoopprijs bij het bedoelde toestel
        self.assertEqual(blad.r[5][2], "IPhone 14 pro 128 GB")
        self.assertEqual(blad.r[4][9], 480)                 # de rij die nu op 5 staat is niet aangeraakt
        self.assertIn("IPhone 14 pro 128 GB", tekst)

    def test_verkoop_weigert_als_toestel_weg_of_gewijzigd_is(self):
        for wijzig in (lambda b: b.r[4].__setitem__(9, 450),        # intussen verkocht
                       lambda b: b.r[4].__setitem__(6, 395),        # inkoopprijs aangepast
                       lambda b: b.r.pop(4)):                       # rij verwijderd
            s = nep_sheet()
            actie = verkoop_actie(s, 5)
            blad = s.bladen[c.BLAD_TEL]
            wijzig(blad)
            voor = [list(x) for x in blad.r]
            with self.assertRaises(c.BotFout):
                s.schrijf(actie)
            self.assertEqual(blad.r, voor)                  # niets aangepast

    def test_verkoop_weigert_bij_twee_gelijke_toestellen_die_verschoven_zijn(self):
        s = nep_sheet()
        blad = s.bladen[c.BLAD_TEL]
        blad.r.append(list(blad.r[4]))                      # tweeling van rij 5
        actie = verkoop_actie(s, 5)
        blad.r.insert(1, rij(dt.date(2025, 12, 1), "IPhone 11", "iPhone 11", "Geen gebreken", "", 100))
        blad.r[5], blad.r[6] = blad.r[6], blad.r[5]         # op rij 5 staat nu iets anders
        with self.assertRaises(c.BotFout):
            s.schrijf(actie)

    def test_gesprek_volgt_het_toestel_als_de_sheet_tussendoor_verandert(self):
        cx = ctx()
        _, conv, _ = gesprek("verkocht iphone 14", cx=cx)                  # één kandidaat: rij 7, vraagt nu de prijs
        self.assertEqual(conv["data"]["rij"], 7)
        cx["rijen"].insert(1, rij(dt.date(2025, 12, 1), "IPhone 11", "iPhone 11", "Geen gebreken", "", 100))
        antw, conv, _ = c.verwerk("250", conv, cx)
        self.assertEqual(conv["data"]["rij"], 8)
        self.assertIn("IPhone 14 · Alleen scherm", antw)

    def test_gesprek_kiest_opnieuw_als_het_toestel_intussen_verkocht_is(self):
        cx = ctx()
        _, conv, _ = gesprek("verkocht iphone 14", cx=cx)
        cx["rijen"][6][9] = 240                                             # iemand anders noteerde de verkoop
        antw, conv, actie = c.verwerk("250", conv, cx)
        self.assertIsNone(actie)
        self.assertIn("Ik vind geen", antw)

    def test_ongedaan_volgt_de_rij_en_weigert_na_wijziging(self):
        s = nep_sheet()
        _, laatste = s.schrijf(dict(INKOOP))
        blad = s.bladen[c.BLAD_TEL]
        self.assertEqual(laatste["rij"], 8)
        blad.r.insert(1, rij(dt.date(2025, 12, 1), "IPhone 11", "iPhone 11", "Geen gebreken", "", 100))
        self.assertIn("rij 9", s.maak_ongedaan(laatste))
        self.assertEqual(blad.r[8][2], "")
        self.assertEqual(blad.r[7][2], "IPhone 14")         # de rij die nu op 8 staat is er nog
        s = nep_sheet()
        _, laatste = s.schrijf(dict(INKOOP))
        s.bladen[c.BLAD_TEL].r[7][6] = 310                  # prijs met de hand aangepast
        self.assertIn("Niets weggehaald", s.maak_ongedaan(laatste))
        self.assertEqual(s.bladen[c.BLAD_TEL].r[7][2], "iPhone 13")

    def test_ongedaan_van_verkoop_en_kosten(self):
        s = nep_sheet()
        _, laatste = s.schrijf(verkoop_actie(s, 5))
        self.assertIn("teruggedraaid", s.maak_ongedaan(laatste))
        self.assertEqual(s.bladen[c.BLAD_TEL].r[4][9], "")
        _, laatste = s.schrijf(dict(KOSTEN))
        self.assertEqual(laatste["rij"], 2)
        self.assertIn("Kostenregel 2", s.maak_ongedaan(laatste))
        self.assertIn("Niets weggehaald", s.maak_ongedaan(laatste))        # tweede keer: er is niets meer

    def test_oude_invoer_zonder_vingerafdruk_blijft_werken(self):
        s = nep_sheet()
        self.assertIn("weggehaald", s.maak_ongedaan({"type": "inkoop", "rij": 7, "model": "IPhone 14"}))
        s = nep_sheet()
        self.assertIn("Niets weggehaald", s.maak_ongedaan({"type": "inkoop", "rij": 6, "model": "IPhone 14"}))

    def test_kostenregel_zonder_datum_wordt_niet_overschreven(self):
        kop = ["Datum", "Wie", "Omschrijving", "Categorie", "Bedrag"]
        s = nep_sheet(kosten=[kop, [46000, "Anna", "Getankt", "Benzine", 40], ["", "Piet", "Doos", "Verpakking", 5]])
        _, laatste = s.schrijf(dict(KOSTEN))
        self.assertEqual(laatste["rij"], 4)
        self.assertEqual(s.bladen[c.BLAD_KOSTEN].r[2][2], "Doos")


class Kolomkoppen(unittest.TestCase):
    """Is een blad anders ingedeeld, dan stopt de bot in plaats van in de verkeerde kolom te schrijven."""

    def test_ingevoegde_kolom_houdt_lezen_en_schrijven_tegen(self):
        s = nep_sheet()
        blad = s.bladen[c.BLAD_TEL]
        for r in blad.r:
            r.insert(3, "x")                                # kolom ingevoegd voor 'Serie'
        voor = [list(x) for x in blad.r]
        with self.assertRaises(c.BotFout) as fout:
            s.rijen()
        self.assertIn("kolom D", str(fout.exception))
        for actie in (dict(INKOOP), {"type": "verkoop", "rij": 5, "vinger": None, "datum": "2026-12-21", "prijs": 1}):
            with self.assertRaises(c.BotFout):
                s.schrijf(actie)
        self.assertEqual(blad.r, voor)                      # er is niets geschreven
        self.assertEqual(blad.schrijfacties, 0)

    def test_kosten_met_andere_koppen(self):
        s = nep_sheet(kosten=[["Datum", "Omschrijving", "Wie", "Categorie", "Bedrag"]])
        with self.assertRaises(c.BotFout):
            s.schrijf(dict(KOSTEN))
        self.assertEqual(s.bladen[c.BLAD_KOSTEN].schrijfacties, 0)

    def test_gewone_koppen_worden_geaccepteerd(self):
        s = nep_sheet()
        self.assertEqual(len(s.rijen()), 7)
        self.assertEqual(s.schrijf(dict(INKOOP))[1]["rij"], 8)


class Schrijfvolgorde(unittest.TestCase):
    """Na een geslaagde schrijfactie volgt nooit 'dat lukte niet', en een 'ja' wordt nooit twee keer verwerkt."""

    def setUp(self):
        self.orig = (c.stuur, c.time)
        self.verstuurd = []
        c.stuur = lambda chat, tekst: self.verstuurd.append(tekst)
        c.time = type("NepTijd", (), {"sleep": staticmethod(lambda s: None), "monotonic": staticmethod(lambda: 0.0)})
        self.sheet = nep_sheet()
        self.status = self.sheet.status_laden()
        self.n = 0

    def tearDown(self):
        c.stuur, c.time = self.orig

    def stuur_in(self, *teksten):
        updates = []
        for t in teksten:
            self.n += 1
            updates.append({"update_id": self.n, "message": {"chat": {"id": 1}, "text": t}})
        return c.verwerk_updates(updates, self.sheet, self.status, SERIES, {"1": "Anna"})

    def aantal_inkopen(self):
        return sum(1 for r in self.sheet.bladen[c.BLAD_TEL].r[1:] if len(r) > 2 and str(r[2]).startswith("iPhone 13 "))

    def bewaard(self):
        return self.sheet.status_laden()

    def test_gewone_gang(self):
        self.stuur_in("gekocht iphone 13 zwart 128gb geen gebreken 300", "ja")
        self.assertEqual(self.aantal_inkopen(), 1)
        self.assertIn("✅ Inkoop genoteerd in rij 8", self.verstuurd[-1])
        b = self.bewaard()
        self.assertEqual(b["offset"], 3)
        self.assertEqual(b["laatste"]["1"]["rij"], 8)
        self.assertEqual(b["bezig"], {})
        self.assertEqual(b["gesprekken"], {})

    def test_mislukt_antwoord_na_schrijven_geeft_geen_foutmelding(self):
        self.stuur_in("gekocht iphone 13 zwart 128gb geen gebreken 300")

        def kapot(chat, tekst):
            self.verstuurd.append(tekst)
            raise c.BotFout("Telegram onbereikbaar")
        c.stuur = kapot
        self.verstuurd.clear()
        self.stuur_in("ja")
        self.assertEqual(self.aantal_inkopen(), 1)
        self.assertFalse(any("lukte niet" in t or "ging iets mis" in t for t in self.verstuurd))
        self.assertEqual(self.bewaard()["laatste"]["1"]["rij"], 8)        # /ongedaan kent de invoer nog

    def test_omvallen_na_schrijven_geeft_geen_dubbele_rij(self):
        self.stuur_in("gekocht iphone 13 zwart 128gb geen gebreken 300")
        echt, teller = self.sheet.status_bewaren, {"n": 0}

        def bewaren(status):
            teller["n"] += 1
            if teller["n"] >= 2:                            # het vastleggen vooraf lukt, daarna valt alles om
                raise RuntimeError("verbinding weg")
            echt(status)
        self.sheet.status_bewaren = bewaren
        with self.assertRaises(RuntimeError):
            self.stuur_in("ja")
        self.assertEqual(self.aantal_inkopen(), 1)
        # Volgende run: begint met wat er bewaard is. Het 'ja' is al verwerkt en het gesprek is dicht.
        self.sheet.status_bewaren = echt
        self.status = self.bewaard()
        self.assertEqual(self.status["offset"], 3)
        self.assertEqual(self.status["gesprekken"], {})
        self.verstuurd.clear()
        c.meld_onderbroken(self.sheet, self.status)
        self.assertIn("onderbroken tijdens het noteren van inkoop iPhone 13", self.verstuurd[0])
        self.assertEqual(self.bewaard()["bezig"], {})
        self.n = 1                                          # zelfs als Telegram het 'ja' nog eens zou aanbieden
        self.stuur_in("ja")
        self.assertEqual(self.aantal_inkopen(), 1)

    def test_lukt_vastleggen_vooraf_niet_dan_wordt_er_niets_geschreven(self):
        self.stuur_in("gekocht iphone 13 zwart 128gb geen gebreken 300")
        echt = self.sheet.status_bewaren

        def bewaren(status):
            raise RuntimeError("verbinding weg")
        self.sheet.status_bewaren = bewaren
        with self.assertRaises(RuntimeError):
            self.stuur_in("ja")
        self.assertEqual(self.aantal_inkopen(), 0)
        self.sheet.status_bewaren = echt
        self.status = self.bewaard()                        # het 'ja' is niet verwerkt: gesprek staat nog open
        self.assertEqual(self.status["gesprekken"]["1"]["wacht"], "bevestig")
        self.n = 1
        self.stuur_in("ja")
        self.assertEqual(self.aantal_inkopen(), 1)

    def test_fout_tijdens_schrijven_zegt_eerlijk_dat_het_onzeker_is(self):
        self.stuur_in("gekocht iphone 13 zwart 128gb geen gebreken 300")
        blad = self.sheet.bladen[c.BLAD_TEL]

        def kapot(data, value_input_option=None):
            raise RuntimeError("time-out")
        blad.batch_update = kapot
        self.verstuurd.clear()
        self.stuur_in("ja")
        self.assertIn("Kijk in de sheet of het er staat", self.verstuurd[-1])
        self.assertEqual(self.bewaard()["bezig"], {})

    def test_haperende_verbinding_wordt_opnieuw_geprobeerd(self):
        import urllib.request
        echt, pogingen = urllib.request.urlopen, []

        class Antwoord:
            def __enter__(self):
                return __import__("io").StringIO('{"ok": true, "result": 7}')

            def __exit__(self, *a):
                return False

        def nep(req, timeout=None):
            pogingen.append(1)
            if len(pogingen) < 3:
                raise ConnectionResetError(104, "Connection reset by peer")
            return Antwoord()
        urllib.request.urlopen = nep
        c.os.environ["TELEGRAM_BOT_TOKEN"] = "test"
        try:
            self.assertEqual(c.telegram("sendMessage", chat_id=1, text="x"), 7)
            self.assertEqual(len(pogingen), 3)
            pogingen.clear()
            urllib.request.urlopen = lambda req, timeout=None: (_ for _ in ()).throw(ConnectionResetError(104, "x"))
            with self.assertRaises(c.BotFout):
                c.telegram("sendMessage", chat_id=1, text="x")
        finally:
            urllib.request.urlopen = echt
            c.os.environ.pop("TELEGRAM_BOT_TOKEN", None)

    def test_mislukt_antwoord_laat_het_gesprek_open(self):
        def kapot(chat, tekst):
            raise c.BotFout("Telegram onbereikbaar")
        c.stuur = kapot
        self.stuur_in("gekocht iphone 13 zwart")
        self.assertEqual(self.bewaard()["gesprekken"]["1"]["wacht"], "opslag")     # niets kwijt
        c.stuur = lambda chat, tekst: self.verstuurd.append(tekst)
        self.stuur_in("128")
        self.assertIn("Welke gebreken", self.verstuurd[-1])

    def test_weghalen_via_gesprek(self):
        self.stuur_in("gekocht iphone 13 zwart 128gb geen gebreken 300", "ja", "verwijder de iphone 11 van vorige week")
        self.assertEqual(self.aantal_inkopen(), 1)                          # nog niets weg
        self.assertIn("de inkoop van iPhone 13 128 GB zwart voor € 300,00 (rij 8)", self.verstuurd[-1])
        self.stuur_in("ja")
        self.assertEqual(self.aantal_inkopen(), 0)
        self.assertIn("Inkoop weggehaald", self.verstuurd[-1])
        self.assertNotIn("1", self.bewaard()["laatste"])


def delen_blad():
    return [["Onderdeel", "Serie", "Aantal", "", "Totaal stuks"],
            ["Batterij", "iPhone 13", 3], ["Batterij", "iPhone 14", 0], ["Scherm", "iPhone 13", 1]]


def sheet_met_onderdelen():
    s = nep_sheet()
    s.bladen[c.BLAD_ONDERDELEN] = NepBlad(delen_blad())
    return s


BATTERIJ = dict(INKOOP, soort="Alleen batterij", gebrek="Batterij", delen=["Batterij"])


class Onderdelenvoorraad(unittest.TestCase):
    """Blad Onderdelen: /onderdelen toont de voorraad en een inkoop met reparatie boekt het onderdeel af."""

    def aantal(self, s, rij):
        return s.bladen[c.BLAD_ONDERDELEN].r[rij - 1][2]

    def test_welke_onderdelen_bij_welke_gebreken(self):
        self.assertEqual(c.onderdelen_nodig("Batterij"), ["Batterij"])
        self.assertEqual(c.onderdelen_nodig("Batterij, scherm"), ["Batterij", "Scherm"])
        self.assertEqual(c.onderdelen_nodig("Geen gebreken"), [])
        self.assertEqual(c.onderdelen_nodig("Valschade"), [])
        _, _, actie = gesprek("gekocht iphone 13 zwart 128gb scherm en batterij 200 onderdelen 50", "ja")
        self.assertEqual(actie["delen"], ["Batterij", "Scherm"])

    def test_overzicht(self):
        self.assertEqual(gesprek("/onderdelen")[2], {"type": "info", "wat": "onderdelen"})
        t = sheet_met_onderdelen().info("onderdelen", VANDAAG)
        self.assertIn("4 stuks", t)
        self.assertIn("Batterij (3)", t)
        self.assertIn("• iPhone 13: 3", t)
        self.assertIn("• iPhone 14: 0 ⚠️ op", t)
        self.assertIn("Scherm (1)", t)
        self.assertIn("nog geen blad", nep_sheet().info("onderdelen", VANDAAG))

    def test_bevestiging_laat_zien_wat_er_uit_de_voorraad_gaat(self):
        antw, _, _ = gesprek("gekocht iphone 13 zwart 128gb alleen batterij 200 onderdelen 12",
                             cx=ctx(onderdelen=delen_blad()))
        self.assertIn("• Uit voorraad: batterij iPhone 13 (3 → 2)", antw[0])
        antw, _, _ = gesprek("gekocht iphone 14 zwart 128gb alleen batterij 200 onderdelen 12",
                             cx=ctx(onderdelen=delen_blad()))
        self.assertIn("⚠️ Geen batterij voor iPhone 14 op voorraad", antw[0])
        antw, _, _ = gesprek("gekocht iphone 13 zwart 128gb alleen batterij 200 onderdelen 12")   # geen blad
        self.assertNotIn("voorraad", antw[0])

    def test_inkoop_boekt_af_en_ongedaan_zet_terug(self):
        s = sheet_met_onderdelen()
        tekst, laatste = s.schrijf(dict(BATTERIJ))
        self.assertEqual(self.aantal(s, 2), 2)
        self.assertIn("Batterij iPhone 13 uit voorraad gehaald, nog 2", tekst)
        self.assertEqual(laatste["delen_af"], ["Batterij"])
        self.assertEqual(self.aantal(s, 4), 1)                      # scherm blijft staan
        terug = s.maak_ongedaan(laatste)
        self.assertEqual(self.aantal(s, 2), 3)
        self.assertIn("teruggezet in de voorraad, nu 3", terug)

    def test_meerdere_onderdelen(self):
        s = sheet_met_onderdelen()
        s.schrijf(dict(BATTERIJ, soort="Meerdere reparaties", gebrek="Batterij, scherm", delen=["Batterij", "Scherm"]))
        self.assertEqual((self.aantal(s, 2), self.aantal(s, 4)), (2, 0))

    def test_niet_op_voorraad_gaat_niet_onder_nul(self):
        s = sheet_met_onderdelen()
        tekst, laatste = s.schrijf(dict(BATTERIJ, model="iPhone 14", serie="iPhone 14"))
        self.assertEqual(self.aantal(s, 3), 0)
        self.assertIn("Geen batterij voor iPhone 14 op voorraad", tekst)
        self.assertEqual(laatste["delen_af"], [])
        s.maak_ongedaan(laatste)
        self.assertEqual(self.aantal(s, 3), 0)                      # niets afgeboekt, dus ook niets terug

    def test_zonder_gebrek_of_zonder_blad_gebeurt_er_niets(self):
        s = sheet_met_onderdelen()
        s.schrijf(dict(INKOOP, delen=[]))
        self.assertEqual(self.aantal(s, 2), 3)
        tekst, laatste = nep_sheet().schrijf(dict(BATTERIJ))
        self.assertNotIn("voorraad", tekst)
        self.assertEqual(laatste["rij"], 8)

    def test_fout_bij_afboeken_laat_de_inkoop_staan(self):
        s = sheet_met_onderdelen()
        s.bladen[c.BLAD_ONDERDELEN].r[0] = ["Aantal", "Serie", "Onderdeel"]        # koppen verwisseld
        tekst, laatste = s.schrijf(dict(BATTERIJ))
        self.assertIn("✅ Inkoop genoteerd in rij 8", tekst)
        self.assertIn("kon ik niet bijwerken", tekst)
        self.assertEqual(self.aantal(s, 2), 3)

    def test_een_onderdeel_voor_twee_modellen(self):
        blad = [["Onderdeel", "Serie", "Aantal"], ["Batterij", "iPhone 12 / iPhone 12 Pro", 4],
                ["Batterij", "iPhone 12 Pro Max", 1]]
        self.assertEqual(c.zoek_onderdeel(blad, "Batterij", "iPhone 12"), (2, 4))
        self.assertEqual(c.zoek_onderdeel(blad, "Batterij", "iPhone 12 Pro"), (2, 4))
        self.assertEqual(c.zoek_onderdeel(blad, "Batterij", "iPhone 12 Pro Max"), (3, 1))
        self.assertEqual(c.zoek_onderdeel(blad, "Batterij", "iPhone 12 mini"), (None, 0))
        s = nep_sheet()
        s.bladen[c.BLAD_ONDERDELEN] = NepBlad(blad)
        s.schrijf(dict(BATTERIJ, model="iPhone 12 Pro", serie="iPhone 12 Pro"))
        s.schrijf(dict(BATTERIJ, model="iPhone 12", serie="iPhone 12"))
        self.assertEqual(self.aantal(s, 2), 2)                      # beide uit dezelfde stapel

    def test_voorraad_invullen(self):
        s = sheet_met_onderdelen()
        self.assertEqual(s.zet_onderdeel("Batterij", "iPhone 13", 7), 2)           # bestaande regel bijgewerkt
        self.assertEqual(self.aantal(s, 2), 7)
        self.assertEqual(s.zet_onderdeel("Batterij", "iPhone 11", 4), 5)           # nieuwe regel onderaan
        self.assertEqual(s.bladen[c.BLAD_ONDERDELEN].r[4][:3], ["Batterij", "iPhone 11", 4])

    def test_hele_gesprek_via_telegram(self):
        orig, verstuurd = (c.stuur, c.time), []
        c.stuur = lambda chat, tekst: verstuurd.append(tekst)
        c.time = type("NepTijd", (), {"sleep": staticmethod(lambda s: None)})
        try:
            s = sheet_met_onderdelen()
            status = s.status_laden()
            stuur = lambda n, t: c.verwerk_updates([{"update_id": n, "message": {"chat": {"id": 1}, "text": t}}],
                                                   s, status, SERIES, {"1": "Anna"})
            stuur(1, "gekocht iphone 13 zwart 128gb alleen batterij 200 onderdelen 12")
            self.assertIn("Uit voorraad: batterij iPhone 13 (3 → 2)", verstuurd[-1])
            self.assertEqual(self.aantal(s, 2), 3)                  # pas na 'ja'
            stuur(2, "ja")
            self.assertEqual(self.aantal(s, 2), 2)
            stuur(3, "/onderdelen")
            self.assertIn("• iPhone 13: 2", verstuurd[-1])
            stuur(4, "/ongedaan")
            stuur(5, "ja")
            self.assertEqual(self.aantal(s, 2), 3)
        finally:
            c.stuur, c.time = orig


class Storingsmelding(unittest.TestCase):
    """Bij een mislukte run krijgt de beheerder een bericht: direct, en daarna hooguit ongeveer één per uur."""

    def setUp(self):
        self.orig = (c.stuur, c.vorige_run_mislukt, c.time, dict(c.os.environ))
        self.verstuurd = []
        c.stuur = lambda chat, tekst: self.verstuurd.append((chat, tekst))
        c.time = type("NepTijd", (), {"sleep": staticmethod(lambda s: None)})
        c.os.environ["TOEGESTANE_CHATS"] = "11:Anna,22:Piet"
        c.os.environ["GITHUB_REPOSITORY"], c.os.environ["GITHUB_RUN_ID"] = "iemand/repo", "5"

    def tearDown(self):
        c.stuur, c.vorige_run_mislukt, c.time, omgeving = self.orig
        c.os.environ.clear()
        c.os.environ.update(omgeving)

    def test_wanneer_er_gemeld_wordt(self):
        self.assertTrue(c.moet_melden(False, 30))      # eerste mislukte run
        self.assertTrue(c.moet_melden(None, 30))       # onbekend: liever een keer te veel
        self.assertFalse(c.moet_melden(True, 30))      # storing duurt voort: niet elke twee minuten
        self.assertTrue(c.moet_melden(True, 0))        # maar wel ongeveer één keer per uur
        self.assertEqual(sum(c.moet_melden(True, m) for m in range(0, 60, 2)), 1)

    def test_eerste_melding_gaat_naar_de_beheerder(self):
        c.vorige_run_mislukt = lambda: False
        self.assertEqual(c.meld_storing(), "Storing gemeld")
        chat, tekst = self.verstuurd[0]
        self.assertEqual(chat, "11")                   # alleen de eerste chat, niet iedereen
        self.assertIn("liep vast", tekst)
        self.assertIn("github.com/iemand/repo/actions/runs/5", tekst)

    def test_voortdurende_storing(self):
        c.vorige_run_mislukt = lambda: True
        echt = c.dt.datetime

        class Klok(echt):
            minuut = 30

            @classmethod
            def now(cls, tz=None):
                return echt(2026, 12, 21, 10, cls.minuut, tzinfo=tz)
        c.dt.datetime = Klok
        try:
            self.assertIn("al gemeld", c.meld_storing())
            self.assertEqual(self.verstuurd, [])
            Klok.minuut = 0
            self.assertEqual(c.meld_storing(), "Storing gemeld")
            self.assertIn("nog steeds vast", self.verstuurd[0][1])
        finally:
            c.dt.datetime = echt

    def test_zonder_beheerder_of_bij_mislukt_versturen_geen_crash(self):
        c.vorige_run_mislukt = lambda: False
        c.stuur = lambda chat, tekst: (_ for _ in ()).throw(c.BotFout("onbereikbaar"))
        self.assertEqual(c.meld_storing(), "Melden mislukt")
        c.os.environ["TOEGESTANE_CHATS"] = ""
        self.assertIn("niets gemeld", c.meld_storing())

    def test_lijst_met_chats_overleeft_plakfouten(self):
        goed = {"11": "Anna", "22": "Piet"}
        for waarde in ("11:Anna,22:Piet", "TOEGESTANE_CHATS=11:Anna,22:Piet", ' "11:Anna, 22:Piet" \n',
                       "11:Anna,\n22:Piet,", "11 : Anna ; 22 : Piet"):
            c.os.environ["TOEGESTANE_CHATS"] = waarde
            self.assertEqual(c.toegestane_chats(), goed, waarde)
        c.os.environ["TOEGESTANE_CHATS"] = "Anna"
        self.assertEqual(c.toegestane_chats(), {})

    def test_vorige_run_zonder_github_is_onbekend(self):
        c.os.environ.pop("GITHUB_TOKEN", None)
        self.assertIsNone(c.vorige_run_mislukt())


if __name__ == "__main__":
    unittest.main()
