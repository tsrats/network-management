import os
from radkit_client.sync import Client
from radkit_genie import parse

host = os.environ.get("RADKIT_HOST", "")
username = os.environ.get("RADKIT_USER", "")
password = os.environ.get("RADKIT_PASSWORD")

def exec(command: str, device: str, parsed: bool=True) -> dict:
    """
    Use RADkit service to exec given command on given device. 
    Strip off domain name if given. Defaults to parsed output.
    """
    if device[-3:] == "edu":
        device = device.split(".")[0]
    try:
        with Client.create() as client:
            service = client.service_direct(username=username, password=password, host=host).wait()
            result = service.inventory[device].exec(command).wait()
            if parsed:
                presult = parse(result)
                return(presult[device][command].data)
            else:
                return(result.data)
    except KeyError:
        return 0