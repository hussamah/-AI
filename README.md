# كشّاف النصوص (Detector)

تطبيق متعدد المنصات (Flutter) يقدّر احتمال أن يكون النص مكتوباً بالذكاء الاصطناعي، بالعربية والإنجليزية، ويعرض درجة مع تفسير مختصر وتلوين للفقرات، دون حكم قاطع. يعمل المحرك على خادم Python (FastAPI) مع Supabase للحسابات، ويُحذف النص الخام بعد 15 يوماً.

The result is a probability with an explanation, never proof of AI authorship.
No LLM is used in the detection engine, and user text is never sent to any AI service.

## Layout

- `app/`: Flutter client (Android, iOS, Windows, macOS)
- `server/`: FastAPI server (all detection logic)
- `supabase/`: migrations and RLS tests
- `eval/`: evaluation harness
- `legal/`: policy drafts (pending legal review)
- `docs/`: architecture and phase reports

## Run locally

```bash
# Server
cd server && pip install -e ".[dev]" && pytest && uvicorn app.main:app --reload

# App
cd app && flutter pub get && flutter test && flutter run

# Database tests (throwaway Postgres; never a live project)
PGDATABASE=detector_test bash supabase/tests/run.sh
```

Copy `server/.env.example` to `server/.env` for local settings. Never commit `.env`.
The Flutter app never receives the Supabase service-role key.
