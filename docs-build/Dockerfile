FROM python:3.13-slim-trixie

WORKDIR /python-docker

RUN apt update && apt install -y curl wget

COPY docs-build/requirements.txt requirements.txt
RUN pip3 install -r requirements.txt

COPY ../. .

CMD [ "python3", "-m" , "mkdocs", "serve", "--dev-addr=0.0.0.0:8000"]