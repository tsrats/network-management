import os
from keycloak import KeycloakAdmin, KeycloakOpenIDConnection

keycloak_url = os.environ.get("KC_URL", "")
realm_name = os.environ.get("KC_REALM", "")
client_id = os.environ.get("KC_CLIENT_ID", "")
client_secret_key = os.environ.get("KC_CLIENT_SECRET", "")

keycloak_connection = KeycloakOpenIDConnection(server_url=keycloak_url,
                      client_id=client_id,
                      client_secret_key=client_secret_key,
                      realm_name=realm_name,
                      verify=True)
                      
keycloak_admin = KeycloakAdmin(connection=keycloak_connection)