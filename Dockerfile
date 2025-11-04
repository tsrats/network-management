FROM python:3.13-slim-trixie

WORKDIR /python-docker

RUN apt update && apt install -y curl wget git

COPY requirements.txt requirements.txt
RUN pip3 install -r requirements.txt

COPY ./app ./app
COPY ./static ./static
COPY ./templates ./templates

CMD [ "python3", "-m" , "flask", "run", "--host=0.0.0.0"]