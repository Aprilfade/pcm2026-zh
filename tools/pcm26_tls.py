#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为手机第二屏生成本地 CA + 服务器证书（自签名，装到手机后即为受信任 HTTPS）。"""
from __future__ import annotations

import ipaddress
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
TLS_DIR = ROOT / "build" / "tls"
CA_CERT = TLS_DIR / "paimon-ca.crt"
CA_KEY = TLS_DIR / "paimon-ca.key"
SRV_CERT = TLS_DIR / "server.crt"
SRV_KEY = TLS_DIR / "server.key"
SRV_PEM = TLS_DIR / "server.pem"


def lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "192.168.31.154"


def ensure() -> bool:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    TLS_DIR.mkdir(parents=True, exist_ok=True)
    ip = lan_ip()
    if CA_CERT.exists() and CA_KEY.exists() and SRV_PEM.exists():
        # 已有证书时检查 IP 是否仍然匹配（IP 变了就重签服务器证书）
        try:
            cert = x509.load_pem_x509_certificate(SRV_CERT.read_bytes())
            san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            if ip not in [str(a) for a in san.get_values_for_type(x509.IPAddress)]:
                _make_server(cert, ip)
        except Exception:
            pass
        return True

    # CA
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Paimon Local CA")])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc) - timedelta(days=1))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(ca_key, hashes.SHA256())
    )
    CA_CERT.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    CA_KEY.write_bytes(ca_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()))
    _make_server(ca_cert, ip, ca_key=ca_key)
    return True


def _make_server(ca_cert, ip: str, ca_key=None) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    if ca_key is None:
        ca_key = serialization.load_pem_private_key(CA_KEY.read_bytes(), password=None)
        ca_cert = x509.load_pem_x509_certificate(CA_CERT.read_bytes())
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    san = x509.SubjectAlternativeName([
        x509.IPAddress(ipaddress.ip_address(ip)),
        x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
        x509.DNSName("localhost"),
    ])
    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Paimon Second Screen")]))
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc) - timedelta(days=1))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=3650))
        .add_extension(san, critical=False)
        .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    SRV_CERT.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    SRV_KEY.write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()))
    SRV_PEM.write_bytes(SRV_CERT.read_bytes() + SRV_KEY.read_bytes())
