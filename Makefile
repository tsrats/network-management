#vars
REGISTRY ?= "dev-harbor.khoury.northeastern.edu/nm/network-management"
VERSION ?= ""

.PHONY: help build release

help:
	@echo "Makefile commands:"
	@echo "build"
	@echo "push"
	@echo "all"
	@echo ""
	@echo "Requires VERSION=x.x"
	@echo ""
	@echo "Example: make all VERSION=1.0"
    
.DEFAULT_GOAL := help

build:
	@docker buildx build --platform "linux/amd64" --tag ${REGISTRY}:${VERSION} --file Dockerfile.prod .
    
push:
	@docker buildx build --platform "linux/amd64" --tag ${REGISTRY}:${VERSION} --file Dockerfile.prod .
	@docker tag ${REGISTRY}:${VERSION} ${REGISTRY}:latest 
	@docker push ${REGISTRY}:${VERSION} 
	@docker push ${REGISTRY}:latest
    
all: build push