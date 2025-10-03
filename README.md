# network-management

How to test:
1. Obtain `.env` file with secrets
2. Create virtual env with `python3 -m venv .venv`
3. Enter venv with `. .venv/bin/activate`
4. Install requirements with `pip install -r requirements.txt`
5. Export env var for oauth lib `export OAUTHLIB_INSECURE_TRANSPORT=1`
6. Run app with `flask run`
7. Load page at http://127.0.0.1:5000/