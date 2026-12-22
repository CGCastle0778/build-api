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

3.  Install the project dependencies: 
    ```bash
    pip install -r requirements.txt
    ```

4. Run Flask development server:
   ```bash
   export FLASK_APP=builds_api:create_app
   flask run   
   ```

## Environment variables

1. Copy .env.example to .env in the project root and fill in your local values before running the app: 
```bash
cp .env.example .env
```

Variables used in .env:
• APP_ENV – selects which configuration profile to load (such as dev, test, or prod).
• JWT_SECRET – secret key used to sign and verify authentication tokens.
• DATABASE_URL – database connection string (optional in dev, which defaults to sqlite:///dev.db).

## Migrations
Make sure your virtual environment is active, .env is configures, and FLASK_APP=builds_api:create_app is set before running database migration commands:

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