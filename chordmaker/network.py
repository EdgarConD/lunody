"""Which addresses may reach the app."""
import ipaddress
import socket


HOTSPOT = "192.168.137.1"  # this computer, for the devices that use the wifi it shares from Windows


def lan_addresses() -> list[str]:
    """This computer's private addresses where another device can find it, the one that reaches the router first."""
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
    return reachable([ip for ip in dict.fromkeys(found) if is_lan(ip)])


def reachable(addresses: list[str]) -> list[str]:
    """Without the networks that exist only inside this computer, such as those of WSL, Docker or a virtual machine: there it is the router itself, the number 1."""
    return [ip for ip in addresses if not ip.endswith(".1") or ip == HOTSPOT] or addresses[:1]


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
