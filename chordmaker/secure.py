"""The https address of the app, for the browsers of other devices: they only lend the microphone there."""
import datetime
import ipaddress
import subprocess
import sys
from pathlib import Path

from . import NAME
from .translate import tr

LASTS = datetime.timedelta(days=800)  # Safari refuses the ones that last over 825


def certificate(folder: Path, addresses: list[str]) -> tuple[Path, Path]:
    """The certificate of this computer and its key. They are made here and are the same ones until the address changes, so that each device only asks once.
    Nobody else vouches for them, and that is why browsers warn the first time."""
    prepare()
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    cert, key = folder / "certificate.pem", folder / "key.pem"
    now = datetime.datetime.now(datetime.timezone.utc)
    known: list[str] = []
    try:
        old = x509.load_pem_x509_certificate(cert.read_bytes())
        names = old.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        known = [str(ip) for ip in names.get_values_for_type(x509.IPAddress)]
        if key.is_file() and set(addresses) <= set(known) and old.not_valid_after_utc > now + datetime.timedelta(days=1):
            return cert, key
    except (OSError, ValueError, x509.ExtensionNotFound):
        pass
    addresses = list(dict.fromkeys([*addresses, "127.0.0.1", *known]))[:20]  # a router often gives an old address again
    private = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, NAME)])
    made = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(private.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + LASTS)
        .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"), *(x509.IPAddress(ipaddress.ip_address(ip)) for ip in addresses)]), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(private, hashes.SHA256())
    )
    folder.mkdir(parents=True, exist_ok=True)
    key.touch(mode=0o600)
    key.write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    cert.write_bytes(made.public_bytes(serialization.Encoding.PEM))
    return cert, key


def prepare():
    """The launchers install what the app needs only once, and this is needed since 0.37."""
    try:
        import cryptography  # noqa: F401
    except ImportError:
        print("\n  " + tr("Preparando la conexión segura. Solo pasa la primera vez y necesita internet..."))
        subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-q", "cryptography"], check=True)
