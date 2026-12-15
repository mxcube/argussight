# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2026-12-15

### Added

- `streams` section in the root configuration to start camera streams (video-streamer) with argussight and add them to the streams layer
- Camera streams are stopped when argussight shuts down, and on Linux also when argussight is killed
- support for python 3.12 and 3.13
- GRPC server has its own logger, writing to its own log file and to the shared log in `log_dir`
- `grpc` and `streams_layer` sections in the root configuration (host, port and TLS settings), with pydantic models;
- TLS for the gRPC server and the streams layer (`wss://`), optionally with mutual TLS (`require_client_auth`)
- File check for any TLS files detcted, when configuration is loaded

### Removed

- support for python 3.10

### Changed

- Improved default logging to files behavior by increasing log verbosity and enabling Uviocrn `INFO` logs
- `log_dir` in the root configuration is now optional and defaults to `logs` (relative to the working directory)
- `streams_layer_port` is replaced by `streams_layer.port`
- The streams layer binds to `streams_layer.host` instead of always `0.0.0.0`
- `StreamsProxy.run` takes a `StreamsLayerConfiguration` instead of a port

## [0.3.2] - 2026-07-06

### Added

- Possibility to change the log directory through the configuration files

## [0.3.1] - 2026-07-02

### Fixed

- Taking path to configuration folder from the input commands

## [0.3.0] - 2026-06-03

### Added

- GRPC calls to hide and show streams
- GRPC call to remove a stream from the stream proxy

### Removed

- API calls to the stream proxy to interact with streams (adding and removing streams has to go through grpc control server)

### Changed

- Control server communicates with stream proxy through reserved channel

## [0.2.1] - 2026-05-04

### Changed

- Frame dropping mechanism is specific for each client connection
- Connection loss to camera stream will be retried up to 3 times
- Improved signal handling
- Logging colors changed

## [0.2.0] - 2025-02-12

### Added

- Customized loggers for different parts of the application

### Changed

- update version of video-streamer to increase number of supported camera streams

## [0.1.0] - 2025-01-06

### Added

- Proxy for web streams
- GRPC server for process control
- Processes for Recording, Saving and Flow Control
