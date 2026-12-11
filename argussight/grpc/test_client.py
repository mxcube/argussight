import argparse
import logging
import time

from pydantic import ValidationError

import argussight.grpc.argus_service_pb2 as pb2
import argussight.grpc.argus_service_pb2_grpc as pb2_grpc
from argussight.core.video_processes.savers.video_saver import SaveFormat
from argussight.grpc.client import (
    add_connection_arguments,
    config_from_arguments,
    create_channel,
    wait_until_ready,
)
from argussight.grpc.helper_functions import pack_to_any


def run():
    parser = argparse.ArgumentParser(description="test client for argussight")
    add_connection_arguments(parser)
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
        send_requests(pb2_grpc.SpawnerServiceStub(channel))


def send_requests(stub: pb2_grpc.SpawnerServiceStub):
    # Get status
    print("Sending get Status request")
    try:
        response = stub.GetProcesses(pb2.GetProcessesRequest())
    except Exception as e:
        print(e)
    print(response.status, response.error_message)
    print(response.running_processes, response.available_process_types)

    time.sleep(5)

    # Change settings
    print("Sending Change settings request")
    try:
        response = stub.ChangeSettings(
            pb2.ChangeSettingsRequest(
                name="Saver", settings={"personnal_folder": pack_to_any("test2")}
            )
        )
    except Exception as e:
        print(e)
    print(response.status, response.error_message)

    time.sleep(5)

    # Get status
    print("Sending get Status request")
    try:
        response = stub.GetProcesses(pb2.GetProcessesRequest())
    except Exception as e:
        print(e)
    print(response.status, response.error_message)
    print(response.running_processes, response.available_process_types)

    time.sleep(5)

    # Manage process
    print("Sending manage process request")
    try:
        response = stub.ManageProcesses(
            pb2.ManageProcessesRequest(name="Saver", command="save")
        )
    except Exception as e:
        print(e)
    print(response.status, response.error_message)


if __name__ == "__main__":
    run()
