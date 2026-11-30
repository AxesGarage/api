"""Read-only system information API; no attached-sensor dependencies."""

from flask import Flask

from .system import system_information

app = Flask(__name__)


@app.get("/system")
def system():
    return system_information()


@app.after_request
def prepare_response(response):
    response.headers.set("Access-Control-Allow-Origin", "*")
    response.headers.set("Access-Control-Allow-Methods", "GET, OPTIONS")
    return response
