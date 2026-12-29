"""Auth code → token.json (GitHub Actions ke liye, jahan Google reachable hai)."""
import json, os, sys

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]
REDIRECT = "http://localhost:8080/"

def main():
    raw = os.environ.get("YOUTUBE_CLIENT_SECRETS_JSON", "").strip()
    code = os.environ.get("CODE", "").strip()
    if not raw:
        print("❌ YOUTUBE_CLIENT_SECRETS_JSON missing"); sys.exit(1)
    if not code:
        print("❌ CODE missing"); sys.exit(1)

    if code.startswith("http"):
        from urllib.parse import urlparse, parse_qs
        code = parse_qs(urlparse(code).query).get("code", [""])[0]
    if not code:
        print("❌ code not found in input"); sys.exit(1)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        import base64
        data = json.loads(base64.b64decode(raw).decode())

    from google_auth_oauthlib.flow import InstalledAppFlow
    # autogenerate_code_verifier=False — warna code sirf usi machine par chalta hai
    flow = InstalledAppFlow.from_client_config(
        data, SCOPES, redirect_uri=REDIRECT, autogenerate_code_verifier=False
    )

    print(f"Exchanging code ({code[:12]}...) redirect_uri={REDIRECT}")
    try:
        flow.fetch_token(code=code)
    except Exception as e:
        msg = str(e)
        print(f"❌ fetch_token failed: {msg[:400]}")
        with open("diag.txt", "w") as f:
            f.write("EXCHANGE FAILED\n")
            f.write(f"redirect_uri: {REDIRECT}\n")
            f.write(f"code_len: {len(code)}\n")
            f.write(f"error: {msg[:800]}\n")
            f.write("hint: invalid_grant = code expired / already used / PKCE mismatch\n")
        sys.exit(1)

    creds = flow.credentials
    tok = json.loads(creds.to_json())
    with open("token_out.json", "w") as f:
        f.write(creds.to_json())

    print("refresh_token:", "YES" if tok.get("refresh_token") else "NO")
    print("scopes:", len(tok.get("scopes", [])))
    print("✅ token_out.json written (value not printed)")

if __name__ == "__main__":
    main()
