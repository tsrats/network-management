FROM python:3.13-slim-trixie

WORKDIR /python-docker

RUN apt update && apt install -y curl wget

COPY requirements.txt requirements.txt
RUN pip3 install -r requirements.txt
RUN python3 -m pip download --no-deps --index-url https://radkit.cisco.com/pip cisco_radkit_client cisco_radkit_common cisco_radkit_genie

COPY ./app ./app
COPY ./static ./static
COPY ./templates ./templates

CMD [ "python3", "-m" , "flask", "run", "--host=0.0.0.0"]