from flask import jsonify


def ok(data=None, message=None, status_code=200, status=None, **extra):
    payload = {"success": True}
    if status is not None:
        payload["status"] = status
    if data is not None:
        payload["data"] = data
    if message is not None:
        payload["message"] = message
    payload.update(extra)
    return jsonify(payload), status_code


def fail(error, status_code=500, message=None, status=None, **extra):
    payload = {"success": False, "error": error}
    if message is not None:
        payload["message"] = message
    elif isinstance(error, str):
        payload["message"] = error
    if status is not None:
        payload["status"] = status
    payload.update(extra)
    return jsonify(payload), status_code
