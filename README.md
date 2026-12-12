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
