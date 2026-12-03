
import pytest
from playwright.sync_api import Page, expect


def create_user_data():
    """Generate unique, valid registration information."""
    import uuid

    unique_id = uuid.uuid4().hex[:10]

    return {
        "username": f"testuser_{unique_id}",
        "email": f"test_{unique_id}@example.com",
        "first_name": "Test",
        "last_name": "User",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }


def register_user_through_api(page: Page, base_url: str, user: dict):
    """Create a user through the registration API for login tests."""

    response = page.request.post(
        f"{base_url}/users/register",
        data=user
    )

    assert response.status == 201, (
        f"User registration failed: {response.status} "
        f"{response.text()}"
    )


# ============================================================
# POSITIVE TEST 1: Register with valid information
# ============================================================

def test_successful_registration(page: Page, base_url: str):

    user = create_user_data()

    page.goto(f"{base_url}/register")

    # Locate and fill registration fields
    page.get_by_label("Username").fill(user["username"])
    page.get_by_label("Email").fill(user["email"])
    page.get_by_label("First Name").fill(user["first_name"])
    page.get_by_label("Last Name").fill(user["last_name"])
    page.get_by_label("Password", exact=True).fill(user["password"])
    page.get_by_label("Confirm Password").fill(user["confirm_password"])

    # Submit registration
    with page.expect_response(
        lambda response:
        "/users/register" in response.url
        and response.request.method == "POST"
    ) as response_info:

        page.get_by_role("button", name="Register").click()

    response = response_info.value

    # Verify API response
    assert response.status == 201

    # Verify success message
    expect(page.locator("#successAlert")).to_be_visible()

    expect(page.locator("#successMessage")).to_contain_text(
        "Registration successful!"
    )


# ============================================================
# POSITIVE TEST 2: Login with correct credentials
# ============================================================

def test_successful_login(page: Page, base_url: str):

    user = create_user_data()

    # Create account first
    register_user_through_api(page, base_url, user)

    page.goto(f"{base_url}/login")

    # Enter valid credentials
    page.get_by_label("Username").fill(user["username"])
    page.get_by_label("Password").fill(user["password"])

    # Submit login form
    with page.expect_response(
        lambda response:
        "/users/login" in response.url
        and response.request.method == "POST"
    ) as response_info:

        page.get_by_role("button", name="Sign in").click()

    response = response_info.value

    # Verify successful API response
    assert response.status == 200

    # Verify success message
    expect(page.locator("#successAlert")).to_be_visible()

    expect(page.locator("#successMessage")).to_contain_text(
        "Login successful!"
    )

    # Verify access token is stored
    token = page.evaluate(
        "() => localStorage.getItem('access_token')"
    )

    assert token is not None
    assert len(token) > 0


# ============================================================
# NEGATIVE TEST 1: Register with short password
# ============================================================

def test_registration_with_short_password(page: Page, base_url: str):

    user = create_user_data()

    page.goto(f"{base_url}/register")

    # Fill registration form
    page.get_by_label("Username").fill(user["username"])
    page.get_by_label("Email").fill(user["email"])
    page.get_by_label("First Name").fill(user["first_name"])
    page.get_by_label("Last Name").fill(user["last_name"])

    # Enter an invalid password
    page.get_by_label("Password", exact=True).fill("Test1!")
    page.get_by_label("Confirm Password").fill("Test1!")

    # Track whether the API receives a registration request
    registration_requests = []

    page.on(
        "request",
        lambda request: registration_requests.append(request)
        if "/users/register" in request.url
        and request.method == "POST"
        else None
    )

    # Submit form
    page.get_by_role("button", name="Register").click()

    # Verify frontend error
    expect(page.locator("#errorAlert")).to_be_visible()

    expect(page.locator("#errorMessage")).to_contain_text(
        "Password must be at least 8 characters long"
    )

    # Verify frontend prevented API submission
    assert len(registration_requests) == 0


# ============================================================
# NEGATIVE TEST 2: Login with incorrect password
# ============================================================

def test_login_with_incorrect_password(page: Page, base_url: str):

    user = create_user_data()

    # Create an existing account
    register_user_through_api(page, base_url, user)

    page.goto(f"{base_url}/login")

    # Enter correct username and incorrect password
    page.get_by_label("Username").fill(user["username"])
    page.get_by_label("Password").fill("WrongPassword123!")

    # Submit login form
    with page.expect_response(
        lambda response:
        "/users/login" in response.url
        and response.request.method == "POST"
    ) as response_info:

        page.get_by_role("button", name="Sign in").click()

    response = response_info.value

    # Verify server rejects the credentials
    assert response.status == 401

    # Verify error message
    expect(page.locator("#errorAlert")).to_be_visible()

    expect(page.locator("#errorMessage")).to_contain_text(
        "Invalid username or password"
    )

    # Verify no authentication token was stored
    token = page.evaluate(
        "() => localStorage.getItem('access_token')"
    )

    assert token is None
