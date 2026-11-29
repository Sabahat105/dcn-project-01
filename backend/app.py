import os
import socket

from flask import Flask, jsonify

app = Flask(__name__)


def ok(data, status=200):
    return jsonify({"success": True, "data": data}), status


def fail(message, status):
    return jsonify({"success": False, "error": message}), status


@app.get("/api/v1/health")
def health():
    return ok({
        "hostname": socket.gethostname(),
        "ip": os.environ.get("LAB_IP", "127.0.0.1"),
        "db_reachable": False,  
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)