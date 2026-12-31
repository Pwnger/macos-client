"""What Apple has answered about the programs sent to it, the newest first: python3 tools/notary.py
Needs no Mac, only openssl and APPSTORE_API_KEY_P8_BASE64, APPSTORE_API_KEY_ID, APPSTORE_API_ISSUER_ID."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

API = "https://appstoreconnect.apple.com/notary/v2/submissions"


def plain(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def token(key, key_id, issuer):
    now = int(time.time())
    claims = {"iss": issuer, "iat": now, "exp": now + 600, "aud": "appstoreconnect-v1"}
    signed = ".".join(plain(json.dumps(part).encode()) for part in ({"alg": "ES256", "kid": key_id, "typ": "JWT"}, claims))
    with tempfile.NamedTemporaryFile() as file:
        file.write(key)
        file.flush()
        run = subprocess.run(["openssl", "dgst", "-sha256", "-sign", file.name], input=signed.encode(), check=True, stdout=subprocess.PIPE)
    # openssl writes two numbers in DER: 30 length, then 02 length number, twice. A token wants 32 bytes of each.
    der, at, both = run.stdout, 2, b""
    for _ in range(2):
        size = der[at + 1]
        both += int.from_bytes(der[at + 2:at + 2 + size], "big").to_bytes(32, "big")
        at += 2 + size
    return f"{signed}.{plain(both)}"


def ask(url, bearer):
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {bearer}"} if bearer else {})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.load(answer)


if __name__ == "__main__":
    given = [os.environ.get(f"APPSTORE_API_{name}", "").strip() for name in ("KEY_P8_BASE64", "KEY_ID", "ISSUER_ID")]
    if not all(given):
        sys.exit("the three APPSTORE_API_ secrets are not set")
    bearer = token(base64.b64decode(given[0]), *given[1:])
    try:
        sent = ask(API, bearer)["data"]
        for one in sorted(sent, key=lambda one: one["attributes"]["createdDate"], reverse=True):
            about = one["attributes"]
            print(about["createdDate"], one["id"], about["status"], about["name"])
            # The reasons of a refusal lie apart.
            if about["status"] in ("Invalid", "Rejected"):
                print(json.dumps(ask(ask(f"{API}/{one['id']}/logs", bearer)["data"]["attributes"]["developerLogUrl"], None), indent=1))
    except urllib.error.HTTPError as error:
        sys.exit(f"Apple answers {error.code}: {error.read(2000).decode(errors='replace')}")
