import os
import asyncio
import datetime
from pathlib import Path

from asyncua import Client, ua
from asyncua.crypto.security_policies import SecurityPolicyBasic256Sha256
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from dotenv import load_dotenv

from config import get_logger

load_dotenv()

logger = get_logger(__name__)

CERT_FILE = Path(os.getenv("OPCUA_CERT_PATH", "/app/certs/backend_cert.pem"))
KEY_FILE = Path(os.getenv("OPCUA_KEY_PATH", "/app/certs/backend_key.pem"))
APP_URI = os.getenv("OPCUA_APP_URI", "urn:python:backend:client")

# --------------------------------------------------------------------------

# Zertifikate generieren:
def generate_self_signed_cert(cert_path: Path = CERT_FILE, key_path: Path = KEY_FILE, application_uri: str = APP_URI):
    cert_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)

    if cert_path.exists() and key_path.exists():
        logger.info(f"Bestehende Zertifikate unter {cert_path} gefunden. Generierung wird übersprungen.")
        return

    logger.info("Keine Zertifikate gefunden. Generiere neues RSA-Schlüsselpaar...")
    
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "MyCompany"),
        x509.NameAttribute(NameOID.COMMON_NAME, "PythonAsyncuaBackend"),
    ])

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.now(datetime.timezone.utc))
        .not_valid_after(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=3650))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.UniformResourceIdentifier(application_uri),
                x509.DNSName("localhost")
            ]),
            critical=False,
        )
        .sign(private_key, hashes.SHA256())
    )

    key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )

    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    logger.info(f"Zertifikate erfolgreich erstellt: {cert_path}, {key_path}")

# --------------------------------------------------------------------------

# Polling und Verbindungsaufbau:
async def get_secure_opcua_client(url: str, user: str = None, password: str = None, poll_interval: int = 5) -> Client:
    generate_self_signed_cert(CERT_FILE, KEY_FILE, APP_URI)

    client = Client(url=url)
    
    await client.set_security(
        SecurityPolicyBasic256Sha256,
        certificate=str(CERT_FILE),
        private_key=str(KEY_FILE),
        mode=ua.MessageSecurityMode.SignAndEncrypt
    )
    
    if user and password:
        client.set_user(user)
        client.set_password(password)

    first_attempt = True

    while True:
        try:
            if first_attempt:
                logger.info(f"Sende Erst-Anfrage an {url}. Zertifikat wird übertragen...")
            else:
                logger.debug("Prüfe erneut, ob das Zertifikat freigegeben wurde...")

            await client.connect()
            logger.info("VERBINDUNG ERFOLGREICH! Das Zertifikat wurde in CODESYS akzeptiert.")
            
            return client

        except ua.UaStatusCodeError as e:
            if first_attempt:
                logger.warning("------------------------------------------------------------------")
                logger.warning("Zertifikat wurde von CODESYS abgelehnt (Noch nicht vertrauenswürdig).")
                logger.warning("BITTE JETZT IN CODESYS FREIGEBEN:")
                logger.warning("1. Öffne CODESYS -> Gerät -> Sicherheitskonfiguration -> Zertifikate")
                logger.warning("2. Ziehe das Zertifikat aus 'Quarantäne' nach 'Vertrauenswürdige Zertifikate'")
                logger.warning("------------------------------------------------------------------")
                first_attempt = False

            logger.info(f"Warte auf Freigabe... Nächster Versuch in {poll_interval} Sekunden.")
            await asyncio.sleep(poll_interval)

        except Exception as e:
            logger.error(f"Unerwarteter Verbindungsfehler: {e}. Erneuter Versuch in {poll_interval}s...")
            await asyncio.sleep(poll_interval)

# --------------------------------------------------------------------------

# OPC UA Knoten auswählen:
async def browse_opcua_nodes_recursive(node, max_depth=3, current_depth=0):
    if current_depth >= max_depth:
        return []

    result = []
    try:
        children = await node.get_children()
        for child in children:
            node_class = await child.read_node_class()
            display_name = await child.read_display_name()
            node_id_str = child.nodeid.to_string()

            if node_class == ua.NodeClass.Variable:
                result.append({
                    "node_id": node_id_str,
                    "name": display_name.Text,
                    "type": "variable"
                })
            elif node_class == ua.NodeClass.Object or node_class == ua.NodeClass.Folder:
                sub_children = await browse_opcua_nodes_recursive(child, max_depth, current_depth + 1)
                if sub_children:
                    result.append({
                        "node_id": node_id_str,
                        "name": display_name.Text,
                        "type": "folder",
                        "children": sub_children
                    })
    except Exception as e:
        logger.warning(f"Fehler beim Browsen von Node {node}: {e}")

    return result