"""Client side of the connection to the argussight gRPC server.

The client has to mirror the server's TLS settings: a TLS client cannot talk to a
plaintext server and the other way around, both fail with UNAVAILABLE.

Example:
    config = GrpcClientConfiguration(
        host="argussight.example.org",
        tls={"enabled": True, "ca_file": "certs/ca.crt"},
    )
    with create_channel(config) as channel:
        wait_until_ready(channel)
        stub = pb2_grpc.SpawnerServiceStub(channel)
        response = stub.GetProcesses(pb2.GetProcessesRequest())
"""

import argparse
import logging
from typing import Optional, Sequence, Tuple

import grpc

from argussight.core.config import GrpcClientConfiguration
from argussight.grpc.helper_functions import create_channel_credentials

logger = logging.getLogger(__name__)


def create_channel(
    config: GrpcClientConfiguration,
    options: Optional[Sequence[Tuple[str, object]]] = None,
) -> grpc.Channel:
    """Create a channel to the argussight gRPC server, over TLS if enabled.

    The channel connects lazily, on the first call. Use wait_until_ready to
    check the connection (and the TLS handshake) up front.

    Args:
        config: host, port and TLS settings of the client.
        options: additional gRPC channel options, e.g. message size limits.
    """
    channel_options = list(options or [])
    credentials = create_channel_credentials(config.tls)

    if credentials is None:
        logger.warning(
            f"TLS is disabled, gRPC traffic to {config.target} is unencrypted"
        )
        return grpc.insecure_channel(config.target, options=channel_options)

    if config.tls.server_name:
        # check the server certificate against this name instead of the host
        channel_options.append(
            ("grpc.ssl_target_name_override", config.tls.server_name)
        )
    return grpc.secure_channel(config.target, credentials, options=channel_options)


def add_connection_arguments(parser: argparse.ArgumentParser) -> None:
    """Add the host, port and TLS options of the client to a command line parser,
    see config_from_arguments"""
    group = parser.add_argument_group("connection to the argussight gRPC server")
    group.add_argument("--host", default="localhost", help="server host")
    group.add_argument("--port", type=int, default=50051, help="server port")
    group.add_argument(
        "--tls",
        action="store_true",
        help="connect over TLS, implied by any of the options below",
    )
    group.add_argument(
        "--ca-file", help="CA bundle to verify the server, default: public CAs"
    )
    group.add_argument("--cert-file", help="client certificate, for mutual TLS")
    group.add_argument("--key-file", help="unencrypted client key, for mutual TLS")
    group.add_argument(
        "--server-name", help="name to check the server certificate against"
    )
    group.add_argument(
        "--timeout",
        type=float,
        default=5,
        help="seconds to wait for the connection (default: 5)",
    )


def config_from_arguments(args: argparse.Namespace) -> GrpcClientConfiguration:
    """Build the client configuration from the options of add_connection_arguments.
    Any TLS file or the server name enables TLS, so they are never ignored"""
    tls_options = {
        "ca_file": args.ca_file,
        "cert_file": args.cert_file,
        "key_file": args.key_file,
        "server_name": args.server_name,
    }
    enabled = args.tls or any(value for value in tls_options.values())
    return GrpcClientConfiguration(
        host=args.host,
        port=args.port,
        tls={"enabled": enabled, **tls_options},
    )


def wait_until_ready(channel: grpc.Channel, timeout: float = 5) -> None:
    """Block until the channel is connected, including the TLS handshake.

    Raises:
        ConnectionError: if the server cannot be reached within timeout seconds,
            e.g. wrong host/port, TLS mismatch or an untrusted certificate.
    """
    try:
        grpc.channel_ready_future(channel).result(timeout=timeout)
    except grpc.FutureTimeoutError as e:
        raise ConnectionError(
            f"Could not connect to the gRPC server within {timeout}s, "
            "check host, port and TLS settings"
        ) from e
