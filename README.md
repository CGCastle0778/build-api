# builds-api
Backend API for creating, organizing, and sharing custom game builds.

## Setup

1. Clone the repository and move into the project folder:
   ```bash
   git clone <your-repo-url>
   cd builds-api
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install the project dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run Flask development server:
   ```bash
   export FLASK_APP=builds_api:create_app
   flask run
   ```

## Environment variables

1. Copy `.env.example` to `.env` in the project root and fill in your local values before running the app:
   ```bash
   cp .env.example .env
   ```

Variables used in `.env`:
* `APP_ENV` – selects which configuration profile to load (such as `dev`, `test`, or `prod`).
* `JWT_SECRET` – secret key used to sign and verify authentication tokens.
* `DATABASE_URL` – database connection string (optional in `dev`, which defaults to `sqlite:///dev.db`).

## Migrations
Make sure your virtual environment is active, `.env` is configured, and `FLASK_APP=builds_api:create_app` is set before running database migration commands:

1. Initialize the migration folder (only needed once when setting up migrations for the first time):
   ```bash
   flask db init
   ```

2. Generate a new migration script after creating or updating SQLAlchemy models:
   ```bash
   flask db migrate -m "Describe schema change"
   ```

3. Apply pending migrations to create or update the database tables:
   ```bash
   flask db upgrade
   ```

## Docker Compose setup

### 1. Configure environment variables

Copy `.env.example` to `.env` in the project root and fill in your values:

```bash
cp .env.example .env
```

At minimum, `.env` must define:

```env
APP_ENV=dev
JWT_SECRET=your-dev-secret-here
DATABASE_URL=postgresql://myuser:mypassword@db:5432/mydb
```

Note: the host must be `db` (the Compose service name), not `localhost`.

### 2. Start the app with Docker Compose

Build and start the web API and PostgreSQL together:

```bash
docker compose up -d
```

Run database migrations inside the web container:

```bash
docker compose exec web flask --app builds_api:create_app db upgrade
```

### 3. Verify the containerized API

Check the health endpoint:

```bash
curl http://localhost:8000/health
```

You should see:

```json
{ "status": "ok" }
```

Register a user:

```bash
curl -i -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"email": "testuser@example.com", "password": "test-password-123"}'
```

Log in with that user:

```bash
curl -i -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{"email": "testuser@example.com", "password": "test-password-123"}'
```

### 4. Persistence check (PostgreSQL volume)

To confirm data survives restarts:

```bash
docker compose down
docker compose up -d
```

Then log in again with the same credentials. A `200 OK` response shows the user record persisted in the `postgres_data` volume.


## Production deployment (Render + Neon)

* **Live API URL:** `https://onrender.com`
* **Health check:** `GET /health` -> `200 OK` (`{"status": "ok"}`)

### Environment variables on Render
* `APP_ENV=prod`
* `JWT_SECRET_KEY=<strong-random-secret>`
* `DATABASE_URL=postgresql://neondb_owner:<password>@<neon-host>/neondb?sslmode=require&channel_binding=require`

### Running production database migrations
Before serving requests against a fresh Neon database, apply Alembic migrations:

```bash
APP_ENV=prod FLASK_APP=builds_api:create_app DATABASE_URL="<your-neon-url>" flask db upgrade
```
