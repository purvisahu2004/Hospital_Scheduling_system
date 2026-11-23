# Hospital Scheduling System — Frontend

Open PowerShell in this folder and run `npm install`, then `npx expo start --clear` and press `w`.

Default backend URL: `http://127.0.0.1:8000`. To change it, copy `.env.example` to `.env` and edit `EXPO_PUBLIC_API_URL`.

For a physical phone, use your computer's LAN IP instead of 127.0.0.1.

Web export: `npx expo export --platform web`.

The UI expects the existing FastAPI routes: auth login/register/me; doctors list; appointment slots/book/my/cancel; doctor dashboard/start/complete. Booking body is `{doctor_id, appointment_date, start_time}`; completion body is `{notes, diagnosis}`. Backend remains responsible for authorization, availability, cancellation rules and concurrency.
