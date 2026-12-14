import os
import ssl
from typing import Optional, Union

from pydantic import BaseModel, Field, model_validator


class RedisConfiguration(BaseModel):
    host: str = Field("localhost", description="redis host")
    port: int = Field(6379, description="redis port")
    channel: str = Field(
        "video-streamer", description="redis-channel to publish stream"
    )


class StreamAuthConfiguration(BaseModel):
    type: str = Field(description="authentication type passed to video-streamer")
    username: str = Field("", description="username for the camera")
    password: str = Field("", description="password for the camera")


class StreamConfiguration(BaseModel):
    name: str = Field(description="unique name of the stream in the streams layer")
    uri: str = Field(description="input uri of the camera, passed to video-streamer")
    port: Optional[int] = Field(
        None, description="port of the video-streamer, a free one is used if unset"
    )
    quality: int = Field(4, description="compression rate/quality")
    size: Optional[str] = Field(
        None, description="output size 'width, height', camera size if unset"
    )
    auth: Optional[StreamAuthConfiguration] = None


class TLSConfiguration(BaseModel):
    """TLS settings of a server, shared by the gRPC server and the streams layer.
    Relative paths are resolved against the configuration folder (config_path)"""

    enabled: bool = Field(False, description="serve over TLS, plaintext if false")
    cert_file: Optional[str] = Field(
        None, description="PEM certificate (chain) presented by the server"
    )
    key_file: Optional[str] = Field(
        None,
        description="unencrypted PEM private key belonging to cert_file, "
        "protect it with file permissions",
    )
    ca_file: Optional[str] = Field(
        None,
        description="PEM CA bundle used to verify client certificates, "
        "required if require_client_auth is true",
    )
    require_client_auth: bool = Field(
        False, description="mutual TLS: reject clients without a valid certificate"
    )

    @model_validator(mode="after")
    def check_required_fields(self) -> "TLSConfiguration":
        if not self.enabled:
            return self
        missing = [
            name for name in ("cert_file", "key_file") if not getattr(self, name)
        ]
        if missing:
            raise ValueError(f"TLS is enabled but {', '.join(missing)} is not set")
        if self.require_client_auth and not self.ca_file:
            raise ValueError("require_client_auth needs ca_file to verify clients")
        return self

    def resolve_paths(self, base_dir: str) -> "TLSConfiguration":
        """Return a copy with relative file paths joined to base_dir. If TLS is
        enabled, the files must exist and be loadable, so a bad setup fails at
        startup instead of inside the server that uses them"""
        paths = {}
        for name in ("cert_file", "key_file", "ca_file"):
            path = getattr(self, name)
            if path:
                path = os.path.join(base_dir, os.path.expanduser(path))
                if self.enabled and not os.path.isfile(path):
                    raise ValueError(f"TLS {name} does not exist: {path}")
            paths[name] = path
        resolved = self.model_copy(update=paths)
        if resolved.enabled:
            resolved.check_files()
        return resolved

    def check_files(self) -> None:
        """Load the files to verify them: the certificate and key must
        be valid PEM, the key unencrypted and belonging to the certificate"""

        def encrypted_key() -> bytes:
            # only called by OpenSSL for an encrypted key, without it OpenSSL
            # would ask for the password on the terminal
            raise ValueError(
                f"TLS key_file is encrypted, which is not supported: {self.key_file}"
            )

        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        try:
            context.load_cert_chain(
                self.cert_file, self.key_file, password=encrypted_key
            )
        except ssl.SSLError as e:
            raise ValueError(
                f"TLS cert_file {self.cert_file} and key_file {self.key_file} "
                f"cannot be loaded, are they PEM files that belong together? ({e})"
            ) from e
        if self.ca_file:
            try:
                context.load_verify_locations(cafile=self.ca_file)
            except ssl.SSLError as e:
                raise ValueError(
                    f"TLS ca_file {self.ca_file} cannot be loaded, "
                    f"is it a PEM file with CA certificates? ({e})"
                ) from e


class GrpcConfiguration(BaseModel):
    host: str = Field("[::]", description="address the gRPC server binds to")
    port: int = Field(50051, description="port of the gRPC server")
    tls: TLSConfiguration = Field(default_factory=TLSConfiguration)


class GrpcClientTLSConfiguration(BaseModel):
    """TLS settings of a client connecting to the argussight gRPC server.
    Relative paths start at the working directory"""

    enabled: bool = Field(False, description="connect over TLS, plaintext if false")
    ca_file: Optional[str] = Field(
        None,
        description="PEM CA bundle to verify the server certificate, "
        "gRPC's default roots (public CAs) if unset",
    )
    cert_file: Optional[str] = Field(
        None, description="PEM client certificate, needed if the server uses mTLS"
    )
    key_file: Optional[str] = Field(
        None, description="unencrypted PEM private key belonging to cert_file"
    )
    server_name: Optional[str] = Field(
        None,
        description="name the server certificate is checked against instead of "
        "host, e.g. when connecting through localhost or an IP address",
    )

    @model_validator(mode="after")
    def check_files(self) -> "GrpcClientTLSConfiguration":
        if not self.enabled:
            return self
        if bool(self.cert_file) != bool(self.key_file):
            raise ValueError("cert_file and key_file must be set together")
        for name in ("ca_file", "cert_file", "key_file"):
            path = getattr(self, name)
            if path:
                path = os.path.expanduser(path)
                if not os.path.isfile(path):
                    raise ValueError(f"TLS {name} does not exist: {path}")
                setattr(self, name, path)
        return self


class GrpcClientConfiguration(BaseModel):
    host: str = Field(
        "localhost", description="host of the gRPC server, IPv6 in brackets"
    )
    port: int = Field(50051, description="port of the gRPC server")
    tls: GrpcClientTLSConfiguration = Field(default_factory=GrpcClientTLSConfiguration)

    @property
    def target(self) -> str:
        return f"{self.host}:{self.port}"


class StreamsLayerConfiguration(BaseModel):
    host: str = Field("0.0.0.0", description="address the streams layer binds to")
    port: int = Field(7000, description="port clients connect to for the streams")
    tls: TLSConfiguration = Field(default_factory=TLSConfiguration)

    @property
    def url(self) -> str:
        scheme = "wss" if self.tls.enabled else "ws"
        return f"{scheme}://{self.host}:{self.port}"


class CollectorConfiguration(BaseModel):
    config_path: str
    redis: RedisConfiguration
    log_dir: str = Field(
        "logs", description="directory to store logs, relative to working directory"
    )
    grpc: GrpcConfiguration = Field(default_factory=GrpcConfiguration)
    streams_layer: StreamsLayerConfiguration = Field(
        default_factory=StreamsLayerConfiguration
    )

    @model_validator(mode="after")
    def resolve_tls_paths(self) -> "CollectorConfiguration":
        self.grpc.tls = self.grpc.tls.resolve_paths(self.config_path)
        self.streams_layer.tls = self.streams_layer.tls.resolve_paths(self.config_path)
        return self


def get_config_from_dict(config_data: dict) -> Union[CollectorConfiguration, None]:
    data = CollectorConfiguration(**config_data)
    return data
