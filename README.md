# Event Ticket Booking System

A web app where users search events, book tickets and cancel bookings, and admins manage events and seats.

**Tech stack:** Flask, SQLAlchemy, SQLite, JWT, React, Vite, Tailwind CSS

## Run the backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
flask --app src.app create-admin --email admin@example.com --password "ChangeMe123!"
flask --app src.app run
```

## Run the frontend (in a second terminal)
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

## Tests
- Backend: `python -m pytest` (inside `backend`)
- Frontend: `npm test` (inside `frontend`)

## My AI Usage
I used two AI tools. Gemini generated most of the code and tests. I used Claude for planning, step-by-step guidance, reviewing Gemini's output, fixing test bugs, checking the final repository and drafting this README. Session logs are in `prompts/`.

## Screenshots
![Login](screenshots/login.png)
![User view](screenshots/user-view.png)
![My bookings](screenshots/my-bookings.png)
![Create event](screenshots/create-event.png)
