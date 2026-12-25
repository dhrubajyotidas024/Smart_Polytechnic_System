"""Phase 2A — HTTP authentication and access-control tests.
Run only against your own local Smart Polytechnic development server.
No passwords, cookies or page bodies are written to the result CSV.
No student/faculty records, payments, emails or marks are modified.
"""
from collections import Counter
from dataclasses import dataclass
from getpass import getpass
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
import csv
import secrets
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import (
    build_opener, Request, HTTPRedirectHandler, HTTPCookieProcessor, ProxyHandler
)

BASE_URL = "http://127.0.0.1:5000"
REPORT_NAME = "phase2_authentication_results.csv"
ROLES = ("admin", "faculty", "student")
ROLE_PAGES = {
    "admin": "/admin/users",
    "faculty": "/faculty/attendance",
    "student": "/student/profile",
}


class NoRedirect(HTTPRedirectHandler):
    """Inspect redirects instead of automatically following them."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class CSRFParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.token = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "input" and attributes.get("name") == "csrf_token":
            if attributes.get("value") and self.token is None:
                self.token = attributes["value"]


@dataclass
class Response:
    status: int
    location: str = ""
    body: str = ""
    cookies: tuple = ()
    error: str = ""

    def redirect_to(self, path):
        if self.status not in (302, 303):
            return False
        actual = urlsplit(self.location)
        origin = urlsplit(BASE_URL)
        if actual.netloc and (
            actual.netloc != origin.netloc or actual.scheme != origin.scheme
        ):
            return False
        return actual.path == path

    def csrf_token(self):
        parser = CSRFParser()
        parser.feed(self.body)
        return parser.token

    def description(self):
        if self.error:
            return f"Request failed ({self.error})"
        if self.location:
            # Do not expose query parameters, cookies or response bodies.
            return f"HTTP {self.status} -> {urlsplit(self.location).path}"
        return f"HTTP {self.status}"


class Browser:
    def __init__(self):
        self.opener = build_opener(
            ProxyHandler({}), HTTPCookieProcessor(CookieJar()), NoRedirect()
        )

    def request(self, path, fields=None):
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Expected a local application path.")
        data = None if fields is None else urlencode(fields).encode("utf-8")
        request = Request(BASE_URL + path, data=data)
        try:
            response = self.opener.open(request, timeout=30)
        except HTTPError as error:
            response = error
        except (URLError, TimeoutError, OSError) as error:
            return Response(status=0, error=type(error).__name__)

        with response:
            try:
                return Response(
                    status=response.code,
                    location=response.headers.get("Location", ""),
                    body=response.read(2_000_000).decode("utf-8", errors="replace"),
                    cookies=tuple(response.headers.get_all("Set-Cookie", [])),
                )
            except (TimeoutError, OSError) as error:
                return Response(status=0, error=type(error).__name__)


class Suite:
    def __init__(self):
        self.rows = []

    def record(self, title, expected, actual, passed, blocked=False):
        status = "BLOCKED" if blocked else "PASS" if passed else "FAIL"
        row = {
            "test_id": f"AUTH-{len(self.rows) + 1:02d}",
            "test_case": title,
            "expected_result": expected,
            "actual_result": actual,
            "status": status,
        }
        self.rows.append(row)
        print(f"[{status:7}] {row['test_id']} {title}: {actual}")
        return passed

    def response(self, title, expected, response, condition, detail=""):
        actual = response.description()
        if detail:
            actual += " | " + detail
        return self.record(title, expected, actual, condition)

    def save(self, path):
        with Path(path).open("w", encoding="utf-8-sig", newline="") as file:
            fields = ("test_id", "test_case", "expected_result", "actual_result", "status")
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(self.rows)

    def summary(self):
        counts = Counter(row["status"] for row in self.rows)
        print("\n" + "=" * 55)
        print("PHASE 2A — AUTHENTICATION TEST RESULTS")
        print(f"TOTAL: {len(self.rows)}")
        print(f"PASS: {counts['PASS']} | FAIL: {counts['FAIL']} | BLOCKED: {counts['BLOCKED']}")
        print("=" * 55)
        return counts


def prompt_credentials():
    credentials = {}
    print("\nUse known active accounts from your own local project.")
    print("Passwords will not be displayed or saved. Do not share them in chat.\n")
    for role in ROLES:
        username = input(f"{role.capitalize()} username: ").strip()
        password = getpass(f"{role.capitalize()} password: ")
        if not username or not password:
            raise ValueError(f"Missing {role} credentials.")
        credentials[role] = (username, password)
    return credentials


def run_suite(credentials, suite):
    anonymous = Browser()
    login = anonymous.request("/login")
    suite.response(
        "Login page and CSRF form", "200 with CSRF token",
        login, login.status == 200 and bool(login.csrf_token()),
        "CSRF token present" if login.csrf_token() else "CSRF token missing"
    )

    for role in ROLES:
        for path in (f"/{role}/dashboard", ROLE_PAGES[role]):
            response = anonymous.request(path)
            suite.response(
                f"Unauthenticated access to {path}", "302 to /login",
                response, response.redirect_to("/login")
            )

    response = anonymous.request("/login", {
        "username": "nonexistent_auth_test_" + secrets.token_hex(8),
        "password": secrets.token_urlsafe(18),
    })
    suite.response("Login without CSRF token", "400", response, response.status == 400)

    # A single harmless incorrect-password attempt; never guess passwords.
    wrong = Browser()
    token = wrong.request("/login").csrf_token()
    if token:
        wrong_password = secrets.token_urlsafe(24)
        while wrong_password == credentials["student"][1]:
            wrong_password = secrets.token_urlsafe(24)
        response = wrong.request("/login", {
            "username": credentials["student"][0],
            "password": wrong_password,
            "csrf_token": token,
        })
        protected = wrong.request("/student/dashboard")
        suite.record(
            "Incorrect password rejected",
            "Login rejected and protected page redirects to /login",
            f"{response.description()}; protected page: {protected.description()}",
            response.status == 200 and protected.redirect_to("/login")
        )
    else:
        suite.record("Incorrect password rejected", "Valid login CSRF token required",
                     "Unable to obtain token", False, blocked=True)

    for role in ROLES:
        print(f"\n--- {role.upper()} ---")
        browser = Browser()
        dashboard_path = f"/{role}/dashboard"
        token = browser.request("/login").csrf_token()
        if not token:
            suite.record(f"{role} login", "302 to own dashboard",
                         "Unable to obtain CSRF token", False, blocked=True)
            suite.record(f"{role} dependent checks", "Successful login required",
                         "Not executed", False, blocked=True)
            continue

        username, password = credentials[role]
        response = browser.request("/login", {
            "username": username, "password": password, "csrf_token": token,
        })
        logged_in = suite.response(
            f"{role} valid login", f"302 to {dashboard_path}",
            response, response.redirect_to(dashboard_path)
        )
        if not logged_in:
            suite.record(f"{role} dependent checks", "Successful login required",
                         "Check account role, credentials and active status", False, blocked=True)
            continue

        cookie_flags = any(
            "httponly" in cookie.lower() and "samesite=lax" in cookie.lower()
            for cookie in response.cookies
        )
        suite.record(f"{role} session cookie flags", "HttpOnly and SameSite=Lax",
                     "Both present" if cookie_flags else "One or both flags missing", cookie_flags)

        dashboard = browser.request(dashboard_path)
        suite.response(f"{role} own dashboard", "200", dashboard, dashboard.status == 200)
        own_page = browser.request(ROLE_PAGES[role])
        suite.response(f"{role} own protected module", "200", own_page, own_page.status == 200)

        for other in ROLES:
            if other == role:
                continue
            for path in (f"/{other}/dashboard", ROLE_PAGES[other]):
                response = browser.request(path)
                suite.response(f"{role} denied {path}", "403", response, response.status == 403)

        response = browser.request("/login")
        suite.response(f"{role} login page while signed in", f"302 to {dashboard_path}",
                       response, response.redirect_to(dashboard_path))

        response = browser.request("/logout")
        suite.response(f"{role} GET logout blocked", "405", response, response.status == 405)

        response = browser.request("/logout", {})
        still_signed_in = browser.request(dashboard_path)
        suite.record(
            f"{role} logout without CSRF blocked",
            "400 and own session remains active",
            f"{response.description()}; dashboard: {still_signed_in.description()}",
            response.status == 400 and still_signed_in.status == 200
        )

        token = still_signed_in.csrf_token() or own_page.csrf_token() or dashboard.csrf_token()
        if not token:
            suite.record(f"{role} valid logout", "302 to /login",
                         "CSRF logout token unavailable", False, blocked=True)
            suite.record(f"{role} protected page after logout", "302 to /login",
                         "Valid logout was not executed", False, blocked=True)
            continue

        response = browser.request("/logout", {"csrf_token": token})
        suite.response(f"{role} valid logout", "302 to /login", response,
                       response.redirect_to("/login"))

        response = browser.request(dashboard_path)
        suite.response(f"{role} protected page after logout", "302 to /login",
                       response, response.redirect_to("/login"))

    return suite


def main():
    suite = Suite()
    check = Browser().request("/login")
    if check.status != 200 or not check.csrf_token():
        suite.response("Local server readiness", "200 with login CSRF token",
                       check, False)
        suite.summary()
        suite.save(REPORT_NAME)
        print("Start the correct Flask server on port 5000 before testing.")
        return 1

    # Credential data stays in memory only, and is never written to the CSV.
    credentials = prompt_credentials()
    try:
        run_suite(credentials, suite)
    finally:
        credentials.clear()

    counts = suite.summary()
    suite.save(REPORT_NAME)
    print(f"Report saved: {Path(REPORT_NAME).resolve()}")
    print("OTP, registration, admissions and password resets need separate tests.")
    return int(bool(counts["FAIL"] or counts["BLOCKED"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nTesting cancelled.")
        sys.exit(2)
    except ValueError as error:
        print(f"Testing could not start: {error}")
        sys.exit(2)
