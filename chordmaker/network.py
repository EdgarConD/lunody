"""Which addresses may reach the app."""
import ipaddress
import socket


def lan_addresses() -> list[str]:
    """This computer's private addresses, the one that reaches the router first."""
    found = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))  # nothing is sent: this only asks which address would be used
            found.append(probe.getsockname()[0])
        except OSError:
            pass
    try:
        found += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return [ip for ip in dict.fromkeys(found) if is_lan(ip)]


def is_lan(host: str) -> bool:
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_private and not address.is_loopback and not address.is_unspecified and not address.is_link_local


def allowed_host(host: str, lan: bool) -> bool:
    """Other websites can point their own name at this computer, so names are refused and addresses are not."""
    name = host.rsplit(":", 1)[0].lower()
    return name in ("127.0.0.1", "localhost") or (lan and is_lan(name))
