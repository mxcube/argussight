import argparse
import json
import logging
import threading
import time

import grpc
from pydantic import ValidationError

import argussight.grpc.argus_service_pb2 as pb2
import argussight.grpc.argus_service_pb2_grpc as pb2_grpc
from argussight.grpc.client import (
    add_connection_arguments,
    config_from_arguments,
    create_channel,
    wait_until_ready,
)


def make_request(stub, request_data):
    try:
        print(f"Running {request_data}")
        response = stub.ManageProcesses(
            pb2.ManageProcessesRequest(
                name="initial test",
                order="print",
                wait_time=5,
                args=[json.dumps(request_data)],
            )
        )
        print(
            f"Received response: {response.status, response.error_message} for {request_data}"
        )
    except grpc.RpcError as e:
        print(f"RPC error: {e} on {request_data}")


def test_concurrent_requests(stub, num_requests):
    threads = []
    for i in range(num_requests):
        time.sleep(0.5)
        thread = threading.Thread(target=make_request, args=(stub, f"request {i}"))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()


def run():
    parser = argparse.ArgumentParser(description="concurrent requests to argussight")
    add_connection_arguments(parser)
    parser.add_argument(
        "-n", "--requests", type=int, default=50, help="number of requests"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)

    try:
        config = config_from_arguments(args)
    except ValidationError as e:
        parser.error(str(e))

    with create_channel(config) as channel:
        try:
            wait_until_ready(channel, args.timeout)
        except ConnectionError as e:
            parser.exit(1, f"{e}\n")
        stub = pb2_grpc.SpawnerServiceStub(channel)
        test_concurrent_requests(stub, args.requests)


if __name__ == "__main__":
    run()
