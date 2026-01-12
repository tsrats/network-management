#vars
REGISTRY ?= "dev-harbor.khoury.northeastern.edu/nm/network-management"
VERSION ?= "1.1"

.PHONY: help build release

help:
	@echo "Makefile commands:"
	@echo "build"
	@echo "push"
	@echo "all"
    
.DEFAULT_GOAL := all

build:
	@docker buildx build --platform "linux/amd64" --tag ${REGISTRY}:${VERSION} --file Dockerfile.prod .
    
push:
	@docker buildx build --platform "linux/amd64" --tag ${REGISTRY}:${VERSION} --file Dockerfile.prod .
	@docker tag ${REGISTRY}:${VERSION} ${REGISTRY}:latest 
	@docker push ${REGISTRY}:${VERSION} 
	@docker push ${REGISTRY}:latest
    
all: build push