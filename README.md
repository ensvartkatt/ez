# SOC-light MVP

Produktionsnära MVP för små/medelstora företag (100–500 anställda). Systemet hämtar säkerhetsrelevant data via Microsoft Graph, normaliserar, aggregerar per timme, kör policyregler före AI och skickar e-post-alerts vid behov. Dashboard-API är read-only.

## Starta lokalt

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export GRAPH_MOCK=true
export SQLITE_PATH=./soc_light.db
export EMAIL_TO=security@example.com

python -m app.main
```

Dashboard API körs på `http://localhost:8000`.

## Hur polling funkar

- Scheduler kör var 60:e minut (konfigurerbart via `POLL_INTERVAL_MINUTES`).
- Graph Collector kör delta queries för varje endpoint i tur och ordning.
- 429 hanteras med retry + exponential backoff.
- Om deltaLink är ogiltig görs full resync för den endpointen.

## Hur alerts triggas

1. Policy Engine körs på den aggregerade sammanfattningen.
2. AI Risk Engine ger risknivå + rekommendation.
3. Alerts skickas endast om policy kräver eller AI-confidence < 0.4.
4. Max 1 alert per timme (dedup via SQLite).

## Konfiguration (env vars)

- `TENANT_ID`, `CLIENT_ID`, `CLIENT_SECRET`
- `GRAPH_BASE_URL` (default `https://graph.microsoft.com/v1.0`)
- `POLL_INTERVAL_MINUTES` (default `60`)
- `SQLITE_PATH` (default `./soc_light.db`)
- `DASHBOARD_BASE_URL` (default `http://localhost:8000`)
- `EMAIL_FROM`, `EMAIL_TO`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`
- `AI_MODE` (`mock` eller `openai`)
- `OPENAI_API_KEY`, `OPENAI_MODEL`
- `TENANT_SIZE` (default `180`)
- `GRAPH_MOCK` (`true` för sampledata)

## Exempeldata för test

Kör med `GRAPH_MOCK=true` för att använda data i `data/sample_graph/`. Då simuleras delta-respons för:

- `auditLogs/signIns`
- `auditLogs/directoryAudits`
- `servicePrincipals`
- `users`

## API endpoints (read-only)

- `GET /status` → grön/gul/röd status
- `GET /alerts/latest` → senaste alert
- `GET /summary/latest` → senaste aggregation
- `GET /summary/24h` → sammanfattning senaste 24h

## Noteringar om policy vs AI

Policy Engine körs före AI och kan inte ignoreras. AI används endast för riskklassificering, förklaring och rekommenderad åtgärd.
