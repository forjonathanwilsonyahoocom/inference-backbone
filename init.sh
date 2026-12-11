#!/bin/bash
sudo mkdir -p datasets/backbone-api
sudo chown -R 10001:10001 ./datasets
sudo chown -R 10001:10001 ./worker-agent-workspace
mkdir -p ./worker-home
sudo chown 10001:10001 ./worker-home
sudo chmod 700 ./worker-home
