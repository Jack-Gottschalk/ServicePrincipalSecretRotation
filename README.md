# Service Principal Secret Rotation

This project provides a Python script to automate the rotation of Azure AD application (service principal) client secrets and securely store the new secret in Azure Key Vault.

## Features
- Checks all client secrets for a target Azure AD application.
- Detects secrets that are expired or expiring soon (within a configurable threshold).
- Automatically creates a new client secret using Microsoft Graph API if a secret is expiring.
- Stores the new secret securely in Azure Key Vault with appropriate tags.
- Prints a summary of all secrets and their expiration status.

## TO DO
- Read a list of service principals and perform the expiration check on all SPs
- Read a list of Key Vaults that should be updated when a new secret is created and update all Vaults with new secret
- Provide a safer way to retrieve the client id and secret for the SP that is actually running this script

## Prerequisites
- Python 3.7+
- Azure AD App Registration with permissions to manage application secrets and access Key Vault
- The following Python packages:
  - `requests`
  - `msal`
  - `azure-identity`
  - `azure-keyvault-secrets`

Install dependencies:
```bash
pip install requests msal azure-identity azure-keyvault-secrets
```

## Configuration
Update the following variables at the top of the script as needed:
- `TENANT_ID`: Azure AD tenant ID
- `CLIENT_ID`: Client ID of the app registration used to authenticate
- `CLIENT_SECRET`: Client secret for the above app registration
- `TARGET_APP_OBJECT_ID`: Object ID of the Azure AD application whose secrets you want to rotate
- `KEY_VAULT_NAME`: Name of the Azure Key Vault to store the secret
- `KEY_VAULT_SECRET_PREFIX`: Prefix for the secret name in Key Vault
- `EXPIRIRY_DAYS_MIN`: Minimum days before expiry to trigger rotation (default: 175)

## Usage
Run the script:
```bash
python "Key Rotation script.py"
```

The script will:
1. List all secrets for the target application and their expiration status.
2. If any secret is expiring within the threshold, it will create a new secret and store it in Key Vault.

## Security Note
- Do **not** commit real credentials to source control. Use environment variables or a secure vault for production.
- Rotate the credentials used by this script regularly.

## License
MIT License
