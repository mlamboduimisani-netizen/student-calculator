"""Builds the local database automatically. Run by setup.bat."""
import getpass
import os
import secrets
import sys

import psycopg2

HERE = os.path.dirname(os.path.abspath(__file__))
DB_NAME = "student_calculator"
APP_ROLE = "calc_app"
APP_PASSWORD = "8FkDI5vZ74WpQQQxtEJ6FFdw"
HOST = "localhost"
PORT = int(os.environ.get("PGPORT", "5432"))
ENV_PATH = os.path.join(HERE, ".env")


def fail(message):
    print()
    print("SETUP FAILED: " + message)
    sys.exit(1)


def connect(dbname, password):
    return psycopg2.connect(host=HOST, port=PORT, dbname=dbname, user="postgres",
                            password=password, connect_timeout=5)


def ask_password():
    for _ in range(3):
        pw = getpass.getpass("Type your PostgreSQL 'postgres' password (it stays hidden): ")
        try:
            connect("postgres", pw).close()
            return pw
        except Exception as e:  # noqa
            if "password authentication failed" in str(e):
                print("  That password was not accepted. Try again.")
                continue
            fail("Cannot reach PostgreSQL on %s:%s. Is the PostgreSQL service running? (%s)"
                 % (HOST, PORT, str(e).strip()[:200]))
    fail("The password was wrong three times.")


def prepare_database(pw):
    conn = connect("postgres", pw)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_ROLE,))
    if cur.fetchone():
        cur.execute("ALTER ROLE %s LOGIN PASSWORD '%s'" % (APP_ROLE, APP_PASSWORD))
    else:
        cur.execute("CREATE ROLE %s LOGIN PASSWORD '%s'" % (APP_ROLE, APP_PASSWORD))
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
    if cur.fetchone():
        cur.execute("ALTER DATABASE %s OWNER TO %s" % (DB_NAME, APP_ROLE))
        print("  Database '%s' already exists - keeping it." % DB_NAME)
    else:
        cur.execute("CREATE DATABASE %s OWNER %s" % (DB_NAME, APP_ROLE))
        print("  Database '%s' created." % DB_NAME)
    conn.close()
    # make sure tables created earlier in pgAdmin also belong to the app user
    conn = connect(DB_NAME, pw)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("GRANT ALL ON SCHEMA public TO %s" % APP_ROLE)
    cur.execute("""DO $$ DECLARE r record; BEGIN
        FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
            EXECUTE format('ALTER TABLE %I OWNER TO calc_app', r.tablename);
        END LOOP; END $$""")
    conn.close()


def write_env():
    passcode = None
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, encoding="utf-8") as f:
            for line in f:
                if line.startswith("OWNER_PASSCODE="):
                    passcode = line.split("=", 1)[1].strip()
    if not passcode:
        alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
        passcode = "".join(secrets.choice(alphabet) for _ in range(8))
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.write("DB_HOST=%s\nDB_PORT=%s\nDB_NAME=%s\nDB_USER=%s\nDB_PASSWORD=%s\nOWNER_PASSCODE=%s\n"
                % (HOST, PORT, DB_NAME, APP_ROLE, APP_PASSWORD, passcode))
    return passcode


def main():
    print("=" * 50)
    print("  Student Calculator - database setup")
    print("=" * 50)
    pw = ask_password()
    print("Step 1/3: database and app user")
    prepare_database(pw)
    print("Step 2/3: settings file")
    passcode = write_env()
    print("Step 3/3: tables, settings and topic list")
    import db  # imported after .env exists
    db.ensure_schema()
    settings = db.get_settings()
    topics = db.list_topics()
    print("  Ready: %d topics (%d live). Default VAT rate: %s%%."
          % (len(topics), sum(1 for t in topics if t["active"]), settings["vat_rate"]))
    print()
    print("All done.")
    print("Owner passcode (for the Owner settings page, keep it private): " + passcode)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # noqa
        fail(repr(e))
