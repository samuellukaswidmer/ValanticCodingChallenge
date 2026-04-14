# ValanticCodingChallenge

Evidence-basiertes MVP für Produktdaten-Extraktion und Validierung aus Produkt-URLs.

## Start

API:

```bash
uvicorn src.api.app:app --reload
```

Demo UI:

```bash
streamlit run src/ui/streamlit_app.py
```

OpenAI-Key lokal hinterlegen:

```bash
cp .env.example .env
```

Dann `OPENAI_API_KEY` in `.env` einfügen. Die Datei ist per `.gitignore` vom Repo ausgeschlossen.

## API

`POST /extract`

```json
{
  "product_url": "https://example.com/product/123"
}
```

`GET /jobs/{job_id}`

`GET /jobs/{job_id}/transfer`

Liefert die stabile flache Übergabestruktur für den Domänenwechsel:

```json
{
  "ID": "job_...",
  "url": "...",
  "seo_titel": "...",
  "seo_beschreibung": "...",
  "lieferant": "...",
  "warengruppe": "...",
  "mengeneinheit": "...",
  "masse_lbs_mm": "...",
  "stueck_pro_gebinde": 0,
  "stueck_pro_palette": 0,
  "gewicht_kg": 0.0,
  "volumen_m3": 0.0,
  "verkaufspreis_chf": 0.0
}
```

`POST /workflow/four-domain`

Modelliert den Ablauf als 4 Domänen:

1. `crawl_parse`
   Produkt-URL -> flaches Transfer-DTO
2. `source_discovery`
   Seed-DTO -> weitere Quellen finden + diese erneut durch Domain 1 schicken
3. `manual_validation`
   lineare Beziehungen, Berechnungen, Kategorien, partielle abgeleitete DTOs
4. `final_validation`
   alle DTOs vergleichen -> finales Output-DTO

## MVP-Status

Bereits implementiert:

- kanonisches Antwortmodell mit Feldstatus, Kandidaten, Evidence und Validation-Events
- HTML Fetching
- Parsing von `title`, `h1`, `meta`, `json-ld`, `breadcrumbs`, `tables`, `text_blocks`
- deterministische Extractor-Startpunkte für:
  - `bezeichnung`
  - `seo_titel`
  - `seo_beschreibung`
  - `lieferant`
  - `warengruppe`
  - `mengeneinheit`
  - `dimensionen_mm`
  - `verkaufspreis_chf`
- Resolver mit `confirmed`, `probable`, `conflicting`, `missing`, `unverifiable`
- In-Memory-Run-Repository
- Streamlit-Demo
- AI-basierte Warengruppen-Klassifikation via OpenAI auf feste ERP-Zielkategorien

Noch scaffolded, aber noch nicht fachlich implementiert:

- `stueck_pro_gebinde`
- `stueck_pro_palette`
- `gewicht_kg`
- `volumen_m3`

## Architektur

Die konzeptionelle Ausarbeitung liegt in [solution-architecture-mvp.md](/Users/PraunHSG/Git/ValanticCodingChallenge/solution-architecture-mvp.md).
