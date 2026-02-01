
import requests
import msal
from datetime import datetime, timezone
from azure.identity import ClientSecretCredential
from azure.keyvault.secrets import SecretClient

TENANT_ID = "<tenantID>"
CLIENT_ID = "<clientID>"
CLIENT_SECRET = "<clientSecret>"

TARGET_APP_OBJECT_ID = "<servicePrincipalToAnalyze"
EXPIRIRY_DAYS_MIN = 175

KEY_VAULT_NAME = "<KeyVaultToUpdate"
KEY_VAULT_URL = f"https://{KEY_VAULT_NAME}.vault.azure.net/"

KEY_VAULT_SECRET_PREFIX = "<KeyVaultSecretNameToUpdate>"


AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
GRAPH_SCOPE = ["https://graph.microsoft.com/.default"]
GRAPH_URL = (
    f"https://graph.microsoft.com/v1.0/applications/"
    f"{TARGET_APP_OBJECT_ID}"
    f"?$select=displayName,passwordCredentials"
)

def get_access_token():
    app = msal.ConfidentialClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        client_credential=CLIENT_SECRET
    )
    token = app.acquire_token_for_client(scopes=GRAPH_SCOPE)
     
    if "access_token" not in token:
        raise Exception(f"Auth failed: {token}")

  
    return token["access_token"]


def get_target_app(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(GRAPH_URL, headers=headers)
    response.raise_for_status()
    return response.json()

def get_days_until_expiry(end_date_str):
    end_date = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    return (end_date - now).days

def create_new_secret(app_object_id, token):
    url = f"https://graph.microsoft.com/v1.0/applications/{app_object_id}/addPassword"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    payload = {
        "passwordCredential": {
            "displayName": "Auto-Rotated-Secret"
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()

    result = response.json()

    return {
        "secretText": result["secretText"],  
        "keyId": result["keyId"]
    }

def get_keyvault_client():
    credential = ClientSecretCredential(
        tenant_id=TENANT_ID,
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET
    )

    return SecretClient(
        vault_url=KEY_VAULT_URL,
        credential=credential
    )

def store_secret_in_keyvault(kv_client, secret_value, app_name):
    secret_name = KEY_VAULT_SECRET_PREFIX

    kv_client.set_secret(
        name=secret_name,
        value=secret_value,
        tags={
            "source": "auto-rotation",
            "app": app_name
        }
    )

    print(f"Secret stored in Key Vault as '{secret_name}'")

def print_secrets(app):
    print(f"\nTarget App: {app['displayName']}")
    print("=" * 60)

    secrets = app.get("passwordCredentials", [])
    if not secrets:
        print("No client secrets found.")
        return

    for s in secrets:
        days_left = get_days_until_expiry(s["endDateTime"])

        if days_left < 0:
            status = "Expired"
        elif days_left <= 30:
            status = "Expiring Soon"
        else:
            status = "Valid"

        
        print(f"Secret Name : {s.get('displayName', 'Unnamed')}")
        print(f"Secret ID   : {s['keyId']}")
        print(f"Expires On : {s['endDateTime']}")
        print(f"Days Left  : {days_left}")
        print(f"Status     : {status}")
        print("-" * 60)


def main():
    token = get_access_token()
    target_app = get_target_app(token)
    kv_client = get_keyvault_client()
    print_secrets(target_app)
    
    secrets = target_app.get("passwordCredentials", [])
    now = datetime.now(timezone.utc)

    for s in secrets:
        end_date = datetime.fromisoformat(s["endDateTime"].replace("Z", "+00:00"))
        days_left = (end_date - now).days

        if 0 <= days_left <= EXPIRIRY_DAYS_MIN:
            print("\n Expiring secret detected — creating new secret...\n")

            new_secret = create_new_secret(TARGET_APP_OBJECT_ID, token)

            print("New Secret Created")
            print(f"   Secret ID   : {new_secret['keyId']}")

            store_secret_in_keyvault(
                kv_client,
                new_secret["secretText"],
                target_app["displayName"]
            )
           
            break  # Create only ONE new secret


if __name__ == "__main__":
    main()