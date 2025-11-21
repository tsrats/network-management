import os
from radkit_client.sync import Client
from radkit_genie import parse

host = os.environ.get("RADKIT_HOST", "")
username = os.environ.get("RADKIT_USER", "")
password = os.environ.get("RADKIT_PASSWORD")

def exec(command: str, device: str) -> dict:
    """
    Use RADkit service to exec given command on given
    device. Strip off domain name if given.
    """
    if device[-3:] == "edu":
        device = device.split(".")[0]
    try:
        with Client.create() as client:
            service = client.service_direct(username=username, password=password, host=host).wait()
            result = service.inventory[device].exec(command).wait()
            parsed = parse(result)
            return(parsed[device][command].data)
    except KeyError:
        return 0