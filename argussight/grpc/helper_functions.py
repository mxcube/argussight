import json
from typing import Optional

import grpc
from google.protobuf.any_pb2 import Any

from argussight.core.config import GrpcClientTLSConfiguration, TLSConfiguration


def _read_file(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def create_server_credentials(
    tls: TLSConfiguration,
) -> Optional[grpc.ServerCredentials]:
    """Build the gRPC server credentials from the TLS configuration.

    Returns None if TLS is disabled, the server then has to use a plaintext port.
    If ca_file is set, client certificates are verified against it, and with
    require_client_auth clients without a valid certificate are rejected (mTLS).
    Paths are expected to be resolved already (see TLSConfiguration.resolve_paths)
    """
    if not tls.enabled:
        return None

    root_certificates = _read_file(tls.ca_file) if tls.ca_file else None
    return grpc.ssl_server_credentials(
        [(_read_file(tls.key_file), _read_file(tls.cert_file))],
        root_certificates=root_certificates,
        require_client_auth=tls.require_client_auth,
    )


def create_channel_credentials(
    tls: GrpcClientTLSConfiguration,
) -> Optional[grpc.ChannelCredentials]:
    """Build the gRPC channel credentials of a client from its TLS configuration.

    Returns None if TLS is disabled, the client then has to use a plaintext channel.
    The server certificate is verified against ca_file (gRPC's default roots if
    unset). cert_file and key_file are presented to servers that require mTLS
    """
    if not tls.enabled:
        return None

    return grpc.ssl_channel_credentials(
        root_certificates=_read_file(tls.ca_file) if tls.ca_file else None,
        private_key=_read_file(tls.key_file) if tls.key_file else None,
        certificate_chain=_read_file(tls.cert_file) if tls.cert_file else None,
    )


def pack_to_any(value: any) -> Any:
    any_obj = Any()

    if isinstance(value, str):
        any_obj.value = value.encode("utf-8")

    elif isinstance(value, (dict, list)):
        json_value = json.dumps(value)
        any_obj.value = json_value.encode("utf-8")

    elif isinstance(value, (int, float, bool)):
        any_obj.value = str(value).encode("utf-8")

    # Handle other cases if needed (like numbers, custom types, etc.)
    else:
        raise TypeError(f"Unsupported type: {type(value)}")

    return any_obj


def unpack_from_any(any_obj):
    try:
        # Attempt to decode as a UTF-8 string
        decoded_value = any_obj.value.decode("utf-8")

        if decoded_value == "True":
            return True
        elif decoded_value == "False":
            return False

        # check if int
        if decoded_value.isdigit() or (
            decoded_value[0] == "-" and decoded_value[1:].isdigit()
        ):
            return int(decoded_value)

        # try to check if it is a float
        try:
            return float(decoded_value)
        except ValueError:
            pass

        # If it looks like JSON, parse it
        try:
            return json.loads(decoded_value)
        except json.JSONDecodeError:
            return decoded_value

    except Exception as e:
        raise ValueError(f"Failed to unpack value from Any: {e}")
