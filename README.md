# Piazza - a topic-based discussion platform for the cloud

## Overview

Piazza is a REST-based discussion platform that allows registered users to
submit discussion posts with a specified expiry time on a variety of topics,
and these discussion posts may then be commented on and liked or disliked.

Piazza is implemented in Python, and built using the following libraries:
FastAPI, Pydantic, SQLAlchemy, PyJWT, and `pwdlib`.  It relies upon Uvicorn
to provide the REST/HTTP server, and natively supports containerization using
Docker and deployment via Kubernetes.

Piazza also comes with a comprehensive `pytest`-based test suite.  Instructions
on how to run these tests is provided below.

## Prerequisites

Piazza requires Python 3.14 and depends on the packages listed in
[requirements.txt].  The recommended way to install these packages is using
a virtual environment; e.g.:

    python -m venv .venv                                                                
    source .venv/bin/activate                                                           
    python -m pip install -r requirements.txt                                           

## Configuration

There is only one essential piece of configuration for Piazza to run, and that
is the JWT secret, which is read from the environment variable `JWT_SECRET`,
and needs to be at least 32 characters in length.

It is also possible to configure the location of the Piazza SQLite database
by means of the environment variable `DATABASE_PATH`.  If this is not specified
then Piazza defaults to the file `piazza.db` in the top level project directory.

## Running

Assuming that the appropriate virtual environment has been activated and the
JWT secret has been set, running Piazza is as simple as launching Uvicorn on
`app`; e.g.:

    uvicorn main:app

Uvicorn defaults to port 8000, but this may be changed by appending a
`--port <port>` setting to the command line above.

## API Documentation

Once it is up and running, Piazza's interactive docs may be explored by means
of the built-in Swagger UI at http://localhost:8000/docs.  Alternatively, the
Redoc UI at http://localhost:8000/redoc may also be used.

## Testing

To run Piazza's tests, ensure that the appropriate virtual environment has been
activated and then simply execute the following in the Piazza project directory:

    python -m pytest

There are also some bonus smoke tests available; simply:

    ./smoketest

## Containerization

To build a Docker image, do the following in the Piazza project directory:

    docker build -t piazza:1 .

The version corresponding to commit `1f393910d5729a4718e91d4bb652e538453f627d`
has been built and uploaded to Docker Hub as
https://hub.docker.com/repository/docker/se93jmh0/piazza/tags/1/sha256-2b5b7f3f65ba95e6c1025355343668e09bd926b2b8fdf33ed50543956b7f0b24.
To run this version, use the following command:

    docker run -d --name piazza \
        -p 80:8000 \
        --env-file .env \
        --mount type=volume,source=piazza-data,target=/data \
        se93jmh0/piazza:1

Note that this relies on the volume `piazza-data` to provide persistence.  An
example `.env` file is also provided as [.env.example](.env.example).

## Kubernetes

### Deployment

    kubectl apply -f k8s/
    kubectl rollout status deployment/piazza --timeout=10m
    kubectl set env deployment/piazza JWT_SECRET=0123456789ABCDEFFEDCBA9876543210
    kubectl set env deployment/piazza DATABASE_PATH=/tmp/piazza.db

### Cleanup

    kubectl delete service piazza --wait=true --timeout=10m
    kubectl get services
