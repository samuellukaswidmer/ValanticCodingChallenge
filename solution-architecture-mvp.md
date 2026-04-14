# Produktdaten-Extraktion und Validierung: MVP-Architektur

## 1. Executive Summary

Das eigentliche Problem ist nicht nur, Informationen aus einer Produkt-URL "irgendwie" zu lesen, sondern belastbare ERP-Attribute reproduzierbar, nachvollziehbar und evidenzbasiert zu erzeugen. Ein reiner Chat-Ansatz scheitert daran, dass er keine saubere Trennung zwischen Quelle, Kandidat, Normalisierung, Validierung und finaler Entscheidung erzwingt. Für ein MVP sollte das System deshalb als mehrstufige Pipeline gebaut werden:

1. URL abrufen und Inhalte strukturiert extrahieren.
2. Aus priorisierten Quellen feldweise Kandidaten erzeugen.
3. Kandidaten normalisieren und auf kanonische Form bringen.
4. Kandidaten gegen Regeln, Gegenquellen und Plausibilität validieren.
5. Pro Feld einen finalen Wert mit Status, Confidence und Evidence ausgeben.

Der schnellste belastbare MVP ist kein universeller Web-Crawler, sondern ein schema-getriebenes Extraktionssystem für wenige Kategorien und wenige Herstellerseiten mit klarer Source-Priorisierung. Deterministische Extraktion hat Vorrang. LLMs werden nur dort eingesetzt, wo semantische Zuordnung oder Freitextauflösung nötig ist, niemals als unkontrollierte Endausgabe.

## 2. Architekturübersicht

### 2.0 Vier-Domänen-Modell

Das System sollte explizit in vier Domänen gedacht und implementiert werden. Das flache Transfer-DTO ist der feste Übergabevertrag zwischen diesen Domänen.

#### Domäne 1: Crawling / Parsing / Primary Extraction

Input:

- eine Produkt-URL

Output:

- genau ein flaches Produkt-DTO im Format
  - `ID`
  - `url`
  - `seo_titel`
  - `seo_beschreibung`
  - `lieferant`
  - `warengruppe`
  - `mengeneinheit`
  - `masse_lbs_mm`
  - `stueck_pro_gebinde`
  - `stueck_pro_palette`
  - `gewicht_kg`
  - `volumen_m3`
  - `verkaufspreis_chf`

Zweck:

- aus einem Link deterministisch das erste normalisierte Produktbild erzeugen

Wichtig:

- intern darf Domäne 1 reichhaltige Evidence- und Kandidatenmodelle haben
- nach außen gibt sie aber immer das flache Transfer-DTO aus

#### Domäne 2: Source Discovery / Comparative Re-Extraction

Input:

- das Seed-DTO aus Domäne 1

Aufgabe:

- weitere potenziell relevante Quellen finden
  - technische PDFs
  - weitere Herstellerseiten
  - Varianten-/Spezifikationsseiten
  - zusätzliche Produktdatenquellen
- jede gefundene Quelle wieder an Domäne 1 übergeben
- aus jeder Quelle erneut dasselbe flache DTO extrahieren

Output:

- Liste gefundener Quellen
- Liste erneut extrahierter DTOs im identischen Transferformat

#### Domäne 3: Manual Validation / Derivation

Input:

- Seed-DTO
- DTOs aus Domäne 2

Aufgabe:

- lineare Beziehungen zwischen Feldern prüfen
- neue Werte berechnen
  - z. B. Volumen aus L/B/S
  - Plausibilität Gewicht vs. Maße
- Kategorien ableiten oder korrigieren
- partielle abgeleitete DTOs erzeugen

Wichtig:

- diese Domäne erzeugt nicht zwingend vollständige DTOs
- sie darf bewusst partielle oder fachlich angereicherte DTOs erzeugen

#### Domäne 4: Final Validation / Resolution

Input:

- Seed-DTO
- Re-Extraction-DTOs aus Domäne 2
- abgeleitete DTOs aus Domäne 3

Aufgabe:

- alle DTOs vergleichen
- Konflikte erkennen
- robuste Feldentscheidung treffen
- finales Output-DTO erzeugen

Kernidee:

- Domäne 4 ist die einzige Domäne, die den finalen Produktions-Output festlegt
- Domäne 1 extrahiert
- Domäne 2 erweitert die Quelllage
- Domäne 3 leitet fachlich zusätzliche Aussagen ab
- Domäne 4 entscheidet

### 2.1 Zielbild End-to-End

Datenfluss:

1. `Domain 1`
   Produkt-URL -> Primär-DTO
2. `Domain 2`
   Primär-DTO -> weitere Quellen -> erneute Extraktion -> Vergleichs-DTOs
3. `Domain 3`
   Primär-DTO + Vergleichs-DTOs -> fachlich abgeleitete DTOs
4. `Domain 4`
   alle DTOs -> finale Feldentscheidung -> finales Output-DTO
5. `Reporting`
   Ausgabe des finalen DTOs plus Trace der vier Domänen

### 2.2 Systembausteine

#### Input Layer

- API-Endpunkt `POST /extract`
- Input: `product_url`, optional `category_hint`, optional `supplier_hint`
- Output: `job_id`
- Zusätzlich `GET /jobs/{job_id}` für Status und Ergebnis

Aufgaben:

- URL-Validierung
- Domain-Erkennung
- Deduplizierung per URL-Hash
- Konfiguration der Domain-Regeln

#### Parsing / Content Extraction

Artefakte, die erzeugt werden:

- `raw_html`
- `rendered_html` falls JavaScript nötig
- `json_ld_blocks`
- `meta_tags`
- `breadcrumbs`
- `tables`
- `key_value_specs`
- `pdf_documents`
- `pdf_text_blocks`
- `visible_price_blocks`

Wichtige Regel:
Es wird immer die extrahierte Quelle gespeichert, nicht nur der interpretierte Endwert.

#### Candidate Extraction

Feldweise Extractor-Module:

- `title_extractor`
- `supplier_extractor`
- `dimension_extractor`
- `packaging_extractor`
- `weight_extractor`
- `volume_extractor`
- `price_extractor`
- `category_extractor`

Jeder Extractor erzeugt:

- `raw_value`
- `normalized_value` falls direkt möglich
- `source_type`
- `source_url`
- `snippet`
- `locator`
- `source_trust`
- `candidate_confidence`

#### Normalization

Beispiele:

- `2'795.00 CHF` -> `2795.00`, Währung `CHF`
- `2440 x 1220 x 19 mm` -> `L=2440, B=1220, S=19`
- `0,056 m3` -> `0.056`
- `kg / Platte` oder `Gewicht` -> numerischer Feldwert plus Kontexthinweis
- `Stk.`, `Stück`, `pcs` -> `STK`

#### Validation

Prüfung auf drei Ebenen:

1. `Syntaktisch`
   Ist der Wert parsebar und schema-konform?
2. `Semantisch`
   Passt der Wert zum Feld und zur Warengruppe?
3. `Cross-Source`
   Wird der Wert durch weitere Quellen bestätigt oder widersprochen?

#### Reporting

Zwei Zielgruppen:

- Maschinenlesbar: vollständiges JSON
- Demo/Business: Feldübersicht mit Status, Confidence, Belegen, Konflikten

### 2.3 Speicher- und Laufzeitmodell

Für das MVP genügt ein relationales Kernmodell plus JSON-Spalten:

- `jobs`
- `documents`
- `artifacts`
- `field_candidates`
- `field_results`
- `validation_events`

Pragmatische Alternative:

- PostgreSQL für Persistenz
- S3/Blob-Storage für HTML/PDF-Rohdaten
- JSONB für Evidence und Extractor-Outputs

## 3. Datenmodell

### 3.1 Prinzip

Es gibt drei klar getrennte Ebenen:

1. `final_value`
   Der aktuell beste ERP-Wert
2. `candidates`
   Alle feldbezogenen Extraktionskandidaten
3. `evidence`
   Die konkreten Belege aus HTML, JSON-LD, Tabelle oder PDF

### 3.2 Feldstatus

Erlaubte Status:

- `confirmed`
- `probable`
- `conflicting`
- `missing`
- `unverifiable`

Semantik:

- `confirmed`: mindestens eine starke Quelle und kein relevanter Widerspruch
- `probable`: plausibler Kandidat, aber nur eine schwächere oder indirekte Quelle
- `conflicting`: mehrere plausible Kandidaten widersprechen sich
- `missing`: Feld wurde in den Quellen nicht gefunden
- `unverifiable`: Text deutet etwas an, ist aber nicht hinreichend belastbar

### 3.3 Confidence und Source Trust

`source_trust` bewertet die Zuverlässigkeit der Quelle:

- `1.00` Hersteller-PDF-Datenblatt
- `0.95` strukturierte Spezifikation auf Herstellerseite
- `0.90` JSON-LD / Produkt-Metadaten
- `0.85` HTML-Produktdetailblock
- `0.70` SEO-Text / Meta Description
- `0.60` Breadcrumb / Navigation
- `0.50` LLM-ausgedeuteter Freitext ohne harte Struktur

`candidate_confidence` bewertet, wie sauber ein Kandidat aus einer Quelle extrahiert wurde.

`final_confidence` ergibt sich aus:

- Quellvertrauen
- Extraktionssicherheit
- Cross-Source-Bestätigung
- Widersprüchen
- Plausibilität

Beispielhafte Formel für MVP:

`final_confidence = clamp(max_supported_candidate_score + corroboration_bonus - conflict_penalty - plausibility_penalty)`

### 3.4 Kanonisches JSON-Schema

```json
{
  "job_id": "uuid",
  "product_url": "https://example.com/product/123",
  "run_meta": {
    "created_at": "2026-04-14T10:00:00Z",
    "pipeline_version": "mvp-0.1.0",
    "domain": "example.com",
    "category_hint": null
  },
  "documents": [
    {
      "document_id": "doc_html_1",
      "type": "html",
      "url": "https://example.com/product/123",
      "source_role": "product_page",
      "trust": 0.85
    },
    {
      "document_id": "doc_pdf_1",
      "type": "pdf",
      "url": "https://example.com/datasheet.pdf",
      "source_role": "technical_datasheet",
      "trust": 1.0
    }
  ],
  "fields": {
    "bezeichnung": {
      "final_value": "Compactplatte weiss 2800 x 1300 x 12 mm",
      "normalized_value": "Compactplatte weiss 2800 x 1300 x 12 mm",
      "status": "confirmed",
      "final_confidence": 0.94,
      "resolution_reason": "Confirmed by h1 and technical datasheet title",
      "candidates": [
        {
          "candidate_id": "cand_1",
          "value": "Compactplatte weiss 2800 x 1300 x 12 mm",
          "normalized_value": "Compactplatte weiss 2800 x 1300 x 12 mm",
          "source_type": "html_h1",
          "source_document_id": "doc_html_1",
          "source_trust": 0.85,
          "candidate_confidence": 0.93,
          "snippet": "Compactplatte weiss 2800 x 1300 x 12 mm",
          "locator": {
            "css": "h1.product-title"
          }
        }
      ],
      "evidence": [
        {
          "evidence_id": "ev_1",
          "document_id": "doc_html_1",
          "type": "text_snippet",
          "snippet": "Compactplatte weiss 2800 x 1300 x 12 mm",
          "locator": {
            "css": "h1.product-title"
          }
        }
      ],
      "validation": [
        {
          "rule": "cross_source_match",
          "result": "pass",
          "details": "Matches PDF title"
        }
      ]
    }
  }
}
```

## 4. Extraktions- und Validierungslogik je Feld

### 4.1 Produkt-URL

Primärquellen:

- Input-URL
- Canonical Link

Regeln:

- Eingabe-URL ist Primärwert
- Canonical nur als Normalisierungsprüfung

Ambiguitäten:

- Tracking-Parameter
- Sprach- oder Länderpfade

Validierung:

- URL normalisieren
- Query-Parameter entfernen, sofern fachlich irrelevant

### 4.2 Bezeichnung

Primärquellen:

- `h1`
- Produktname in JSON-LD
- PDF-Titel oder Datenblattkopf
- Hauptproduktblock

Heuristiken:

- H1 vor SEO-Titel bevorzugen
- Maße oder Dekor im Namen belassen, wenn produktidentifizierend
- Marketingzusätze entfernen, wenn sie nicht produktspezifisch sind

Typische Ambiguitäten:

- Serienname vs. Vollbezeichnung
- Produktname mit Farbvariante
- Produktfamilie statt Einzelprodukt

Validierung:

- Soll nicht leer oder zu generisch sein
- Cross-Check mit PDF-Titel
- Muss zumindest einen produktartigen Token enthalten

### 4.3 SEO Titel

Primärquellen:

- `<title>`
- `og:title`
- SEO-Metadaten

Heuristiken:

- `<title>` als Hauptquelle
- Marken- oder Shop-Suffix optional abtrennen und als separaten Bestandteil markieren

Ambiguitäten:

- Shop-Titel enthält Navigation oder Kategorie

Validierung:

- Nicht aus H1 ableiten, wenn kein SEO-Titel vorhanden ist
- Bei fehlender Quelle lieber `missing`

### 4.4 SEO Beschreibung

Primärquellen:

- `meta[name="description"]`
- `og:description`

Heuristiken:

- Nur echte Meta-Description verwenden
- Keine Produktbeschreibung aus Body als SEO-Beschreibung umetikettieren

Ambiguitäten:

- Leere oder generische Shop-Beschreibung

Validierung:

- Mindestlänge
- Prüfen, ob produktbezogen oder generisch

### 4.5 Lieferant

Primärquellen:

- Marken-/Herstellerangaben im Produktblock
- JSON-LD `brand`
- PDF-Herstellerkopf
- Domain-Mapping, falls Herstellerseite eindeutig ist

Heuristiken:

- Herstellerdomain darf als starker Hinweis dienen
- Brand-Feld und sichtbarer Hersteller sollten übereinstimmen

Ambiguitäten:

- Shop verkauft Marken anderer Hersteller
- Lieferant vs. Marke vs. Hersteller

Validierung:

- Controlled Vocabulary aus Lieferantenliste
- Fuzzy-Match auf bekannte Lieferanten
- Widerspruch zwischen Domain und visible brand -> `conflicting`

### 4.6 Warengruppe

Primärquellen:

- Breadcrumbs
- Kategorietags
- Produktbeschreibung
- PDF-Klassifikation

Heuristiken:

- Regelbasierte Zuordnung mit Taxonomie-Mapping
- Beispiel: `compact`, `HPL`, `Kompaktplatte` -> `Compactplatten`
- Beispiel: `parkett`, `landhausdiele` -> `Parkett`

LLM sinnvoll:

- Nur zur Klassifikation in vorgegebene Taxonomie auf Basis extrahierter Evidenz

Ambiguitäten:

- Holzwerkstoff vs. Compactplatte
- Klebstoff vs. Pflegeprodukt bei Zubehörseiten

Validierung:

- Muss in Zieltaxonomie vorhanden sein
- Konsistenz mit Dimensionen und Mengeneinheit prüfen

### 4.7 Mengeneinheit

Primärquellen:

- Preisblock
- Bestelleinheit
- Technische Spezifikation
- Verpackungstabelle

Mögliche Werte:

- `STK`
- `M2`
- `LFM`
- `KG`
- `SET`

Heuristiken:

- Preisbezeichner wie `CHF/m2`, `pro Platte`, `pro Stk.`
- Für Plattenware oft `STK` oder `M2`, für Klebstoffe oft `KG`

Ambiguitäten:

- Verkauf in `Stück`, Abrechnung in `m2`
- Anzeige `Preis pro m2` bei logistischer Verpackung pro Paket

Validierung:

- Muss mit Preistext zusammenpassen
- Muss zur Warengruppe passen

### 4.8 L / B / S (mm)

Primärquellen:

- Technische Tabellen
- Datenblätter
- H1 / Produktname
- JSON-LD nur selten

Heuristiken:

- Muster wie `2440 x 1220 x 19 mm`
- Varianten `2440×1220×19`
- Für Latten eher `L x B x S` oder `Länge x Breite x Stärke`

Ambiguitäten:

- Reihenfolge uneinheitlich
- Angaben in cm statt mm
- Stärke vs. Dicke vs. Höhe

Validierung:

- Alle Werte in mm normalisieren
- Plausibilitätsfenster je Warengruppe
- Volumen gegen Maße gegenprüfen

### 4.9 Stück pro Gebinde

Primärquellen:

- Verpackungstabelle
- Bestelleinheit
- PDF-Spezifikation

Heuristiken:

- Keywords: `Gebinde`, `Paket`, `Pack`, `Inhalt`, `Stück pro Paket`

Ambiguitäten:

- `1 Paket = 4 Dielen`, aber Verkaufseinheit `m2`
- Bei Klebstoffen ist Gebinde eher Eimer/Kanister, nicht Stück

Validierung:

- Muss ganzzahlig und > 0 sein
- Nur setzen, wenn Text wirklich Verpackungsmenge beschreibt

### 4.10 Stück pro Palette

Primärquellen:

- Logistiktabellen
- PDF-Verpackungsdaten

Heuristiken:

- Keywords: `Palette`, `Pal`, `Stück/Palette`
- Aus `Pakete pro Palette * Stück pro Paket` nur ableiten, wenn beide Quellen explizit und belastbar sind

Ambiguitäten:

- Pakete pro Palette vs. Stück pro Palette

Validierung:

- Ganze Zahl
- Muss größer oder gleich `Stück pro Gebinde` sein

### 4.11 Gewicht in KG

Primärquellen:

- Technische Daten
- PDF
- Versanddaten

Heuristiken:

- Werte wie `Gewicht`, `Plattengewicht`, `kg/Stk`, `kg/Paket`
- Nur dann als ERP-Feld übernehmen, wenn klar ist, auf welche Einheit sich das Gewicht bezieht

Ambiguitäten:

- Gewicht pro Stück vs. pro Paket vs. pro m2
- Flächengewicht statt Gesamtgewicht

Validierung:

- Einheit explizit erkennen
- Wenn nur `kg/m2`, dann nicht als Gesamtgewicht übernehmen, sondern `unverifiable`, sofern keine Umrechnung robust möglich ist

### 4.12 Volumen in M3

Primärquellen:

- Technische Tabelle
- Logistikdaten
- Ableitung aus Maßen nur als sekundäre Quelle

Heuristiken:

- Direkten Quellenwert vorziehen
- Ableitung aus `L * B * S` nur für massive Stückware und nur wenn Einheit klar `pro Stück`

Ambiguitäten:

- Volumen pro Paket oder pro Palette
- Flächenware mit Zuschnittlogik

Validierung:

- Direkter Quellwert gegen berechneten Wert prüfen
- Starke Abweichung -> `conflicting`

### 4.13 Verkaufspreis in Franken

Primärquellen:

- Sichtbarer Preisblock
- JSON-LD `offers.price`

Heuristiken:

- Nur CHF bzw. Franken akzeptieren
- Währung aus Text oder JSON-LD lesen
- Preis mit Mengeneinheit kontextualisieren

Ambiguitäten:

- Preis pro m2, pro Paket, pro Stück
- Netto/Brutto
- Staffelpreise

Validierung:

- Nur Basispreis übernehmen, wenn eindeutig
- Widersprüchliche Preisanzeigen -> `conflicting`
- Falsche Währung -> `unverifiable`

## 5. Validierungslogik

### 5.1 Interne Konsistenzprüfung

Beispiele:

- `Volumen ~= L * B * S` in m3, falls Einheit pro Stück
- `Stück pro Palette >= Stück pro Gebinde`
- `Preis` ohne `Mengeneinheit` nur `probable`
- `Gewicht` nur bestätigt, wenn Bezugseinheit klar

### 5.2 Cross-Source Validation

Reihenfolge:

1. Hersteller-PDF
2. strukturierte Spezifikation auf Produktseite
3. JSON-LD
4. sichtbarer HTML-Produkttext
5. SEO-Felder

Regeln:

- Höher vertrauenswürdige Quellen überschreiben schwächere nicht blind, sondern liefern stärkere Unterstützung
- Widersprüche werden protokolliert
- Finalwert braucht Resolution-Reason

### 5.3 Plausibilitätschecks je Warengruppe

Beispiele:

- `Compactplatten`: Stärke meist im niedrigen mm- bis cm-Bereich, L/B typischerweise Plattenformate
- `Parkett`: häufig Dielenmaße, Gebinde und m2-Kontext relevant
- `Klebstoffe`: eher Gewicht, Gebinde, kaum L/B/S
- `Kanten`: oft laufender Meter statt Stück

MVP-Ansatz:

- Pro Warengruppe einfache Guardrails statt komplexer Statistikmodelle

### 5.4 Umgang mit Konflikten und Lücken

Wenn Quellen widersprechen:

- Beide Kandidaten speichern
- Finalstatus `conflicting`
- Nicht raten

Wenn Quelle indirekt ist:

- Finalstatus `probable` oder `unverifiable`

Wenn nichts belastbar vorhanden ist:

- `missing`

## 6. LLM-Rolle

### 6.1 Wo ein LLM sinnvoll ist

- Feldweise Extraktion aus unstrukturierten Freitexten oder PDF-Fragmenten
- Taxonomie-Mapping für `Warengruppe`
- Auflösung semantischer Labels in Tabellen
- Erzeugung kurzer Resolution-Begründungen

### 6.2 Wo deterministische Logik Vorrang haben muss

- HTML/Meta/JSON-LD Parsing
- Regex-basierte Maßextraktion
- Einheiten- und Zahlen-Normalisierung
- Quellpriorisierung
- Validierungsregeln
- Statusermittlung

### 6.3 Anti-Halluzinations-Regeln

- LLM sieht nur extrahierte Evidenz, nicht die ganze Website als unkontrollierten Kontext
- LLM darf nur Werte aus den übergebenen Belegen auswählen oder `not_found`
- Antwortformat strikt als JSON
- Jeder Wert muss auf einen Evidence-Block referenzieren
- Fehlende Evidenz führt zu `missing` oder `unverifiable`, nicht zu Schätzung

### 6.4 Prompt-Muster für feldweise Extraktion

System:

```text
You are an extraction component. Extract only the requested field from the provided evidence.
Do not infer values that are not explicitly stated.
Return JSON only.
If the field is not explicitly supported by evidence, return status=not_found.
```

User:

```json
{
  "field": "weight_kg",
  "allowed_output": {
    "value": "number|null",
    "unit": "kg|null",
    "status": "found|not_found|ambiguous",
    "evidence_ids": ["string"],
    "reason": "string"
  },
  "evidence": [
    {
      "evidence_id": "ev_12",
      "source_type": "pdf_table",
      "text": "Plattengewicht ca. 17.4 kg/Stk"
    },
    {
      "evidence_id": "ev_13",
      "source_type": "html_specs",
      "text": "Gewicht: 52 kg/Paket"
    }
  ]
}
```

Erwartetes Verhalten:

- `ambiguous`, wenn Bezugseinheit nicht eindeutig zum Ziel-ERP-Feld passt
- Nie Mittelwert oder Schätzung

## 7. MVP-Roadmap

### 7.1 Kleinster sinnvoller Scope

MVP-Scope:

- 3 Produktkategorien
  - Compactplatten
  - Parkett
  - Klebstoffe
- 6 Kernfelder zuerst
  - Bezeichnung
  - Lieferant
  - Warengruppe
  - Mengeneinheit
  - Maße L/B/S
  - Verkaufspreis in CHF
- 4 Zusatzfelder in Stufe 2
  - Stück pro Gebinde
  - Stück pro Palette
  - Gewicht
  - Volumen

### 7.2 Was zuerst gebaut wird

Phase 1:

- Fetch, HTML parse, JSON-LD parse
- H1, Meta, Breadcrumbs, Tabellen
- Kanonisches JSON
- Deterministische Extractor für 6 Kernfelder
- Feldstatus + Evidence

Phase 2:

- PDF-Fetch und PDF-Text
- Validierungsregeln
- LLM für Warengruppe und unstrukturierte Specs

Phase 3:

- Domain-spezifische Regeln
- UI mit Evidenzansicht

### 7.3 Was später kommt

- Variantenprodukte
- Mehrsprachigkeit
- Preisstaffeln
- OCR für bildbasierte PDFs
- Lernende Konfidenzkalibrierung

## 8. Teamplan

### Rolle 1: Ingestion & Parsing Engineer

Verantwortung:

- URL-Fetching
- HTML/JSON-LD/Breadcrumb/Table Extraction
- PDF-Erkennung und PDF-Text
- Artefaktmodell

Deliverables:

- `fetcher`
- `parser`
- `artifact_extractor`

### Rolle 2: Extraction & Validation Engineer

Verantwortung:

- Feldextractor-Module
- Normalisierung
- Validierungsregeln
- Resolver für finalen Feldstatus

Deliverables:

- `field_extractors`
- `normalizers`
- `validators`
- `resolver`

### Rolle 3: Product/Demo Engineer

Verantwortung:

- API
- Persistenz
- Ergebnis-UI
- Demo-Datensätze
- Logging und Traceability

Deliverables:

- FastAPI-Endpunkte
- PostgreSQL-Schema
- Demo-Frontend
- Run-Detail-Ansicht

### Parallelisierung

Parallel gut möglich:

- Rolle 1 baut Artefakte
- Rolle 2 baut gegen Mock-Artefakte bereits die Extractor-Pipeline
- Rolle 3 baut API/UI gegen Beispiel-JSON

## 9. Umsetzungsplan für 2,5 Stunden

### 0-15 Minuten

- Zielkategorien und 3-5 Demo-URLs festlegen
- JSON-Ausgabeformat finalisieren
- Verantwortlichkeiten verteilen

### 15-45 Minuten

- Basisprojekt aufsetzen
- FastAPI-Endpoint anlegen
- HTML-Fetch + BeautifulSoup/Trafilatura integrieren
- JSON-Schema und Pydantic-Modelle definieren

### 45-90 Minuten

- Extractor für H1, Meta, Breadcrumb, Preisblock, Tabellen
- Feldlogik für Bezeichnung, Lieferant, Warengruppe, Preis, Maße, Mengeneinheit
- Erste Resolver- und Statuslogik

### 90-120 Minuten

- PDF-Link-Erkennung und PDF-Text via pdfplumber/PyMuPDF
- Zusatzfelder Gewicht, Gebinde, Palette, Volumen
- Validation Rules ergänzen

### 120-150 Minuten

- Einfache UI oder Streamlit-Demo
- 2-3 End-to-End Runs
- Konfliktfall und Missing-Fall demonstrierbar machen

## 10. Tech Stack

### Crawler / Rendering

- `httpx` für schnellen Fetch
- `Playwright` nur als Fallback für JS-lastige Seiten

### HTML Parsing

- `BeautifulSoup` oder `lxml`
- optional `readability-lxml` oder `trafilatura` für Content-Blöcke

### Structured Data Parsing

- JSON-LD via `extruct`
- Meta- und OpenGraph Parsing deterministisch

### PDF Extraction

- `pdfplumber` für Tabellen/Freitext
- `PyMuPDF` als robuster Fallback

### LLM-Orchestrierung

- Einfache orchestrierte Feld-Calls
- Striktes JSON-Schema pro Call
- Temperatur `0`

### Data Validation

- `Pydantic` für Schemas
- regelbasierte Validatoren in Python

### Storage / Logging

- `PostgreSQL`
- JSONB für Kandidaten und Evidence
- Dateispeicher für PDFs/HTML
- strukturiertes Logging pro Pipeline-Schritt

### UI / Demo

- `Streamlit` für maximale Geschwindigkeit
- Alternativ kleine React-App, wenn bereits vorhanden

## 11. Abgrenzung gegen einen Chat Wrapper

Diese Architektur ist substanziell, weil sie nicht auf eine singuläre Antwort eines Sprachmodells vertraut, sondern auf einen prüfbaren Entscheidungsprozess.

Robuste Eigenschaften:

- Schema-getriebene Ausgabe statt Freitext
- Feldweise Kandidaten statt einer globalen Antwort
- Explizite Evidence-Objekte mit Source-Lokator
- Deterministische Normalisierung und Validierung
- Statusmodell mit `confirmed/probable/conflicting/missing/unverifiable`
- Reproduzierbarkeit durch feste Parsing- und Regel-Logik
- Traceability durch gespeicherte Zwischenartefakte

Ein Chat Wrapper sagt:
"Das Produkt wiegt wahrscheinlich 17,4 kg."

Dieses System sagt:

- Kandidat A: `17.4 kg`, Quelle PDF, `kg/Stk`, Trust `1.0`
- Kandidat B: `52 kg`, Quelle HTML, `kg/Paket`, Trust `0.85`
- Finalstatus: `unverifiable` oder `conflicting`, weil ERP-Feld "Gewicht in KG" ohne Bezugsobjekt nicht eindeutig ist

Genau diese Nachvollziehbarkeit ist der Kernunterschied.

## 12. Demo-Story

### 12.1 Ablauf

1. Nutzer gibt Produkt-URL ein
2. System zeigt erkannte Quellen:
   - HTML
   - JSON-LD
   - technische Tabelle
   - PDF
3. System zeigt feldweise Kandidaten
4. System zeigt finalen ERP-Output mit Status
5. System zeigt Konflikte oder Lücken explizit

### 12.2 Überzeugendste Outputs

- Feldtabelle mit:
  - Finalwert
  - Status
  - Confidence
  - beste Quelle
- Drilldown pro Feld:
  - alle Kandidaten
  - verwendete Belege
  - Validierungsregeln
- Vergleich zweier Quellen bei Konflikten

### 12.3 Wichtig für die Demo

Es sollten drei Fälle gezeigt werden:

1. `confirmed`
   Maße und Bezeichnung aus Tabelle + PDF stimmen überein
2. `conflicting`
   Gewicht HTML vs. PDF widerspricht
3. `missing/unverifiable`
   Volumen oder Palette nicht belastbar vorhanden

## 13. Risiken und Gegenmaßnahmen

### Risiko: Heterogene Seitenstrukturen

Gegenmaßnahme:

- Artefaktbasierte Extraktion statt Domain-spezifischer Scraper als Default
- Domain-Regeln nur ergänzend

### Risiko: PDF schwer parsebar

Gegenmaßnahme:

- MVP fokussiert auf textbasierte PDFs
- Scan-PDF/OCR erst später

### Risiko: Preis semantisch unklar

Gegenmaßnahme:

- Preis nie ohne Mengeneinheit finalisieren
- Konflikte offen anzeigen

### Risiko: Warengruppe unscharf

Gegenmaßnahme:

- kleine kontrollierte Taxonomie
- regelbasiertes Mapping vor LLM

### Risiko: LLM halluziniert

Gegenmaßnahme:

- evidenzgebundene feldweise Extraktion
- keine freie Generierung
- `not_found` als explizit erlaubtes Ergebnis

### Risiko: Zu großer Scope

Gegenmaßnahme:

- nur 3 Kategorien
- nur 6 Kernfelder zuerst
- UI einfach halten, Fokus auf Nachvollziehbarkeit

## 14. Konkrete Projektstruktur für den MVP

```text
src/
  api/
    app.py
    routes_extract.py
  core/
    models.py
    schema.py
    enums.py
  ingestion/
    fetcher.py
    renderer.py
    pdf_fetcher.py
  parsing/
    html_parser.py
    jsonld_parser.py
    table_parser.py
    pdf_parser.py
    artifact_builder.py
  extraction/
    fields/
      bezeichnung.py
      lieferant.py
      warengruppe.py
      mengeneinheit.py
      dimensionen.py
      preis.py
      gebinde.py
      palette.py
      gewicht.py
      volumen.py
    llm_field_extractor.py
  normalization/
    units.py
    text.py
    dimensions.py
    currency.py
  validation/
    rules.py
    plausibility.py
    resolver.py
  storage/
    repository.py
  ui/
    streamlit_app.py
tests/
  fixtures/
  test_extractors.py
  test_normalizers.py
  test_validators.py
```

## 15. Sofort umsetzbare Architekturentscheidung

Wenn das Team sofort starten soll, ist die beste MVP-Entscheidung:

- Python
- FastAPI
- PostgreSQL
- BeautifulSoup + extruct + pdfplumber
- optional Playwright
- Streamlit-Demo
- LLM nur feldweise, evidence-bounded, JSON-only

Das liefert in kurzer Zeit eine demonstrierbare Lösung, die fachlich belastbarer ist als ein Chatbot und technisch sauber genug, um danach schrittweise skaliert zu werden.
