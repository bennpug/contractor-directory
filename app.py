"""Entry point: `python app.py` for local development, `gunicorn app:app` in production."""
from contractors import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
