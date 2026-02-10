FROM python:3.13-slim-trixie

WORKDIR /python-docker

RUN apt update && apt install -y curl wget

COPY requirements.txt requirements.txt
COPY ./radkit_source/cisco_radkit_client-1.9.4-cp313-none-manylinux1_x86_64.whl cisco_radkit_client-1.9.4-cp313-none-manylinux1_x86_64.whl
COPY ./radkit_source/cisco_radkit_common-1.9.4-cp313-none-manylinux1_x86_64.whl cisco_radkit_common-1.9.4-cp313-none-manylinux1_x86_64.whl
COPY ./radkit_source/cisco_radkit_genie-1.9.4-cp313-none-manylinux1_x86_64.whl cisco_radkit_genie-1.9.4-cp313-none-manylinux1_x86_64.whl
RUN pip3 install -r requirements.txt
RUN rm -rf cisco_radkit*

COPY ./app ./app
COPY ./static ./static
COPY ./templates ./templates

CMD [ "python3", "-m" , "flask", "run", "--host=0.0.0.0"]