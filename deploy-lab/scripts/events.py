"""Build AWS Lambda Function URL events (payload format 2.0), used by the tests and the local emulator check."""
import json

GOOD = {"tenure_months": 3, "plan": "basic", "contract": "monthly", "region": "East", "monthly_charge": 299.0,
        "usage_hours": 2.5, "support_tickets": 4, "payment_failures": 2, "last_login_days": 30}


def url_event(method, path, body=None):
    return {
        "version": "2.0", "routeKey": "$default", "rawPath": path, "rawQueryString": "",
        "headers": {"content-type": "application/json", "host": "example.lambda-url.ap-south-1.on.aws"},
        "requestContext": {"accountId": "anonymous", "apiId": "example", "domainName": "example.lambda-url.ap-south-1.on.aws",
                           "domainPrefix": "example", "http": {"method": method, "path": path, "protocol": "HTTP/1.1",
                                                                "sourceIp": "203.0.113.1", "userAgent": "lab-test"},
                           "requestId": "lab-request", "routeKey": "$default", "stage": "$default",
                           "time": "30/Nov/2026:10:00:00 +0000", "timeEpoch": 1796032800000},
        "body": json.dumps(body) if body is not None else None, "isBase64Encoded": False,
    }
