import os
import asyncio
import datetime
import socket
import ipaddress
from pathlib import Path
from urllib.parse import urlparse
from asyncua import Client, ua
import asyncua.crypto.security_policies as ua_crypto
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.x509 import KeyUsage
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from dotenv import load_dotenv

from config import get_logger

load_dotenv()

logger = get_logger(__name__)

CERT_FILE = Path(os.getenv("OPCUA_CERT_PATH", "/app/certs/backend_cert.pem"))
KEY_FILE = Path(os.getenv("OPCUA_KEY_PATH", "/app/certs/backend_key.pem"))
APP_URI = os.getenv("OPCUA_APP_URI", "urn:python:backend:client")
CERTS_DIR = Path(os.getenv("OPCUA_CERTS_DIR", "/app/certs"))

# --------------------------------------------------------------------------

# Prüfen, ob OPC UA Adresse erreicht werden kann:
async def check_tcp_reachability(url: str, timeout: float = 2.0) -> bool:
    try:
        parsed = urlparse(url)
        host = parsed.hostname
        port = parsed.port or 4840
        if not host:
            return False
            
        _, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port), timeout=timeout
        )
        writer.close()
        await writer.wait_closed()
        return True
    except Exception as e:
        logger.warning(f"TCP-Erreichbarkeitstest fehlgeschlagen für {url}: {e}")
        return False


# --------------------------------------------------------------------------

# Abrufen der Security Policies (unterstützte Endpunkte) vom OPC UA Server:
async def discover_opcua_endpoints(url: str, timeout: int = 5) -> list[dict]:
    logger.info(f"Starte OPC UA Endpoint Discovery für URL: {url} (Timeout: {timeout}s)")

    client = Client(url=url, timeout=timeout)

    try:
        endpoints = await client.connect_and_get_server_endpoints()

        logger.info(
            f"OPC UA Endpoint Discovery erfolgreich: "
            f"{len(endpoints)} Endpoint(s) von {url} empfangen."
        )

        result = []

        for idx, ep in enumerate(endpoints, start=1):
            raw_sec_mode = getattr(ep.SecurityMode, "name", str(ep.SecurityMode))

            sec_mode = raw_sec_mode
            if sec_mode == "None_":
                sec_mode = "None"

            sec_uri = ep.SecurityPolicyUri or ""
            sec_policy = sec_uri.split("#")[-1] if "#" in sec_uri else "None"

            auth_modes = []
            if ep.UserIdentityTokens:
                for token in ep.UserIdentityTokens:
                    if token.TokenType == ua.UserTokenType.Anonymous:
                        auth_modes.append("anonymous")
                    elif token.TokenType == ua.UserTokenType.UserName:
                        auth_modes.append("user_password")
                    elif token.TokenType == ua.UserTokenType.Certificate:
                        auth_modes.append("certificate")

            if not auth_modes:
                logger.warning(
                    f"OPC UA Endpoint {ep.EndpointUrl} bietet keine unterstützte User-Authentifizierung."
                )

            if sec_policy != "None":
                if not hasattr(ua_crypto, f"SecurityPolicy{sec_policy}"):
                    logger.warning(
                        f"OPC UA Endpoint {ep.EndpointUrl} übersprungen: "
                        f"Security Policy '{sec_policy}' wird nicht unterstützt."
                    )
                    continue

            unique_auth_modes = list(set(auth_modes))

            result.append({
                "endpoint_url": ep.EndpointUrl,
                "security_policy": sec_policy,
                "security_policy_uri": sec_uri,
                "security_mode": sec_mode,
                "security_level": ep.SecurityLevel,
                "auth_modes": unique_auth_modes
            })

        result.sort(key=lambda x: x["security_level"], reverse=True)
        return result

    except asyncio.TimeoutError as e:
        logger.error(f"Endpoint Discovery Timeout bei Verbindung zu '{url}' (Timeout: {timeout}s)")
        raise RuntimeError(f"Zeitüberschreitung beim Abfragen der Endpunkte von {url}") from e

    except Exception as e:
        logger.error(f"Endpoint Discovery Fehler bei URL '{url}': {e}", exc_info=True)
        raise RuntimeError(f"Konnte Endpoints von {url} nicht abfragen: {e}") from e

    finally:
        try:
            await client.disconnect()
        except Exception:
            pass

# --------------------------------------------------------------------------

# Zertifikate erstellen und verwalten für einzelne SPS-Verbindungen:
def get_user_certificate_paths(connection_id: str) -> tuple[Path, Path]:
    return (
        CERTS_DIR / f"user_{connection_id}_cert.pem",
        CERTS_DIR / f"user_{connection_id}_key.pem"
    )

def generate_user_cert(connection_id: str) -> tuple[Path, Path]:
    cert_path, key_path = get_user_certificate_paths(connection_id)
    
    if cert_path.exists() and key_path.exists():
        return cert_path, key_path
        
    if cert_path.exists() or key_path.exists():
        logger.error(f"Inkonsistentes User-Zertifikatspaar für {connection_id}. Kontrollierte Neuerstellung.")
        if cert_path.exists(): cert_path.unlink()
        if key_path.exists(): key_path.unlink()

    CERTS_DIR.mkdir(parents=True, exist_ok=True)
    
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Backend User Auth"),
        x509.NameAttribute(NameOID.COMMON_NAME, f"UserIdentity_{connection_id}")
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
            x509.BasicConstraints(ca=False, path_length=None),
            critical=True,
        )
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,
                key_encipherment=True,
                data_encipherment=True,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]),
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
    
    logger.info(f"User-Zertifikatspaar (RSA 2048, CLIENT_AUTH) erstellt: {connection_id}")
    return cert_path, key_path

# --------------------------------------------------------------------------

# Globales Anwendungszertifikat erstellen für verschlüsselte Verbindung zum OPC UA Server:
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

    san_list = [
        x509.UniformResourceIdentifier(application_uri),
        x509.DNSName("localhost"),
    ]
    try:
        hostname = socket.gethostname()
        san_list.append(x509.DNSName(hostname))
        local_ip = socket.gethostbyname(hostname)
        san_list.append(x509.IPAddress(ipaddress.ip_address(local_ip)))
    except Exception:
        pass

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.now(datetime.timezone.utc))
        .not_valid_after(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=3650))
        .add_extension(
            x509.BasicConstraints(ca=False, path_length=None),
            critical=True,
        )
        .add_extension(
            x509.SubjectAlternativeName(san_list),
            critical=False,
        )
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,
                key_encipherment=True,
                data_encipherment=True,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([
                ExtendedKeyUsageOID.CLIENT_AUTH,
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
    logger.info(f"Anwendungszertifikat erfolgreich erstellt: {cert_path}")

# --------------------------------------------------------------------------

# Verbindungsaufbau:
async def get_secure_opcua_client(
    url: str, 
    auth_mode: str = "anonymous", 
    user: str = None, 
    password: str = None, 
    connection_id: str = None, 
    security_policy: str = "None",
    security_policy_uri: str = None,
    security_mode: str = "None",
    timeout: int = 5
) -> Client:
    generate_self_signed_cert(CERT_FILE, KEY_FILE, APP_URI)

    client = Client(url=url, timeout=timeout)
    client.application_uri = APP_URI

    target_parsed = urlparse(url)
    target_host = target_parsed.hostname
    target_port = target_parsed.port or 4840

    if target_host and client.server_url.hostname != target_host:
        logger.info(
            f"OPC UA Zielhost wird normalisiert: "
            f"{client.server_url.hostname}:{client.server_url.port or 4840} "
            f"-> {target_host}:{target_port}"
        )
        client.server_url = client.server_url._replace(
            netloc=f"{target_host}:{target_port}"
        )

    if security_policy and security_policy != "None" and security_mode and security_mode != "None":
        policy_class_name = f"SecurityPolicy{security_policy}"
        if not hasattr(ua_crypto, policy_class_name):
            raise RuntimeError(f"Nicht unterstützte Security Policy: {security_policy}")
        
        policy_class = getattr(ua_crypto, policy_class_name)
        
        if security_mode == "Sign":
            mode_val = ua.MessageSecurityMode.Sign
        elif security_mode == "SignAndEncrypt":
            mode_val = ua.MessageSecurityMode.SignAndEncrypt
        else:
            raise RuntimeError(
                f"Nicht unterstützter OPC UA Security Mode: {security_mode}"
            )
            
        endpoints = await client.connect_and_get_server_endpoints()
        
        server_cert = None
        for ep in endpoints:
            sec_uri = ep.SecurityPolicyUri or ""
            sec_policy = sec_uri.split("#")[-1] if "#" in sec_uri else "None"
            raw_sec_mode = getattr(ep.SecurityMode, "name", str(ep.SecurityMode))
            if raw_sec_mode == "None_":
                raw_sec_mode = "None"

            if (sec_policy == security_policy or sec_uri == security_policy_uri) and raw_sec_mode == security_mode:
                server_cert = ep.ServerCertificate
                break

        await client.set_security(
            policy_class,
            certificate=str(CERT_FILE),
            private_key=str(KEY_FILE),
            server_certificate=server_cert,
            mode=mode_val
        )
    
    if auth_mode == "user_password":
        if not user or not password:
            raise RuntimeError("Benutzername oder Passwort für Modus user_password fehlen.")
        client.set_user(user)
        client.set_password(password)
    elif auth_mode == "certificate":
        if not connection_id:
            raise RuntimeError("connection_id fehlt, User-Zertifikat kann nicht zugeordnet werden.")
        user_cert, user_key = generate_user_cert(connection_id)
        
        await client.load_client_certificate(str(user_cert))
        await client.load_private_key(str(user_key))

    try:
        logger.info(f"Verbinde mit OPC UA Server: {url}")
        await client.connect()
        logger.info("VERBINDUNG ERFOLGREICH!")
        return client

    except ua.UaStatusCodeError as e:
        logger.warning(f"OPC UA Status Fehler: {e}")
        if "BadSecurityChecksFailed" in str(e) or "BadCertificateUntrusted" in str(e):
            raise RuntimeError("Zertifikat nicht vertrauenswürdig. Bitte Zertifikat in CODESYS/SPS freigeben.") from e
        raise RuntimeError(f"OPC UA Server lehnte Verbindung ab: {e}") from e

    except asyncio.TimeoutError as e:
        raise RuntimeError(f"Zeitüberschreitung beim Verbindungsaufbau zu {url}") from e

    except Exception as e:
        error_detail = str(e) if str(e).strip() else repr(e)
        raise RuntimeError(f"Verbindungsfehler: {error_detail}") from e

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

def get_cert_bytes_der(cert_path: Path = CERT_FILE) -> bytes:
    if not cert_path.exists():
        raise FileNotFoundError(f"Zertifikat nicht gefunden unter: {cert_path}")
    pem_data = cert_path.read_bytes()
    cert = x509.load_pem_x509_certificate(pem_data)
    return cert.public_bytes(serialization.Encoding.DER)