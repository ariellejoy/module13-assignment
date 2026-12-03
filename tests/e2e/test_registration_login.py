import pytest
from playwright.sync_api import Page, expect
from faker import Faker

fake = Faker()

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

# ============================================================
# REGISTRATION TESTS
# ============================================================

@pytest.mark.e2e
def test_register_page_loads(page: Page, base_url):

    page.goto(f"{base_url}/register")

    expect(page).to_have_title("Register")
    expect(page.get_by_role("heading", name="Create Account")).to_be_visible()

    expect(page.get_by_label("Username")).to_be_visible()
    expect(page.get_by_label("Email")).to_be_visible()
    expect(page.get_by_label("First Name")).to_be_visible()
    expect(page.get_by_label("Last Name")).to_be_visible()
    expect(page.get_by_label("Password", exact=True)).to_be_visible()
    expect(page.get_by_label("Confirm Password")).to_be_visible()

    expect(page.get_by_role("button", name="Register")).to_be_visible()

@pytest.mark.e2e
def test_register_successful(page: Page, base_url):

    user = {
        "username": fake.unique.user_name(),
        "email": fake.unique.email(),
        "first_name": fake.first_name(),
        "last_name": fake.last_name(),
        "password": "SecurePass123!",
    }

    page.goto(f"{base_url}/register")

    page.get_by_label("Username").fill(user["username"])
    page.get_by_label("Email").fill(user["email"])
    page.get_by_label("First Name").fill(user["first_name"])
    page.get_by_label("Last Name").fill(user["last_name"])
    page.get_by_label("Password", exact=True).fill(user["password"])
    page.get_by_label("Confirm Password").fill(user["password"])

    page.get_by_role("button", name="Register").click()

    expect(page.locator("#successAlert")).to_be_visible()
    expect(page.locator("#successMessage")).to_contain_text(
        "Registration successful"
    )

    page.wait_for_url("**/login", timeout=5000)

@pytest.mark.e2e
def test_register_passwords_do_not_match(page: Page, base_url):

    page.goto(f"{base_url}/register")

    page.get_by_label("Username").fill(fake.user_name())
    page.get_by_label("Email").fill(fake.email())
    page.get_by_label("First Name").fill(fake.first_name())
    page.get_by_label("Last Name").fill(fake.last_name())
    page.get_by_label("Password", exact=True).fill("SecurePass123!")
    page.get_by_label("Confirm Password").fill("DifferentPass123!")

    page.get_by_role("button", name="Register").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorAlert")).to_contain_text(
        "Passwords do not match"
    )


@pytest.mark.e2e
def test_register_weak_password(page: Page, base_url):

    page.goto(f"{base_url}/register")

    page.get_by_label("Username").fill(fake.user_name())
    page.get_by_label("Email").fill(fake.email())
    page.get_by_label("First Name").fill(fake.first_name())
    page.get_by_label("Last Name").fill(fake.last_name())
    page.get_by_label("Password", exact=True).fill("weak")
    page.get_by_label("Confirm Password").fill("weak")

    page.get_by_role("button", name="Register").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text(
        "Password must be at least 8 characters"
    )

@pytest.mark.e2e
def test_register_invalid_email(page: Page, base_url):

    page.goto(f"{base_url}/register")

    page.get_by_label("Username").fill(fake.user_name())
    page.get_by_label("Email").fill("invalid-email")
    page.get_by_label("First Name").fill(fake.first_name())
    page.get_by_label("Last Name").fill(fake.last_name())
    page.get_by_label("Password", exact=True).fill("SecurePass123!")
    page.get_by_label("Confirm Password").fill("SecurePass123!")

    page.get_by_role("button", name="Register").click()

    # Browser email validation may prevent the JavaScript submit handler
    # from executing.
    expect(page.locator("#email")).to_be_focused()


@pytest.mark.e2e
def test_register_duplicate_username(page: Page, base_url, test_user):

    page.goto(f"{base_url}/register")

    page.get_by_label("Username").fill(test_user.username)
    page.get_by_label("Email").fill(fake.unique.email())
    page.get_by_label("First Name").fill(fake.first_name())
    page.get_by_label("Last Name").fill(fake.last_name())
    page.get_by_label("Password", exact=True).fill("SecurePass123!")
    page.get_by_label("Confirm Password").fill("SecurePass123!")

    page.get_by_role("button", name="Register").click()

    expect(page.locator("#errorAlert")).to_be_visible()

@pytest.mark.e2e
def test_register_duplicate_email(page: Page, base_url, test_user):

    page.goto(f"{base_url}/register")

    page.get_by_label("Username").fill(fake.unique.user_name())
    page.get_by_label("Email").fill(test_user.email)
    page.get_by_label("First Name").fill(fake.first_name())
    page.get_by_label("Last Name").fill(fake.last_name())
    page.get_by_label("Password", exact=True).fill("SecurePass123!")
    page.get_by_label("Confirm Password").fill("SecurePass123!")

    page.get_by_role("button", name="Register").click()

    expect(page.locator("#errorAlert")).to_be_visible()


# ============================================================
# LOGIN TESTS
# ============================================================

@pytest.mark.e2e
def test_login_page_loads(page: Page, base_url):

    page.goto(f"{base_url}/login")

    expect(page).to_have_title("Login")
    expect(page.get_by_role("heading", name="Welcome!")).to_be_visible()

    expect(page.get_by_label("Username")).to_be_visible()
    expect(page.get_by_label("Password")).to_be_visible()

    expect(page.get_by_role("button", name="Sign in")).to_be_visible()

@pytest.mark.e2e
def test_login_successful(page: Page, base_url, e2e_test_user):

    # Authenticate using the same password used when creating test_user.
    # See the fixture adjustment below.

    page.goto(f"{base_url}/login")

    page.get_by_label("Username").fill(e2e_test_user.username)
    page.get_by_label("Password").fill("TestPass123!")

    page.get_by_role("button", name="Sign in").click()

    expect(page.locator("#successAlert")).to_be_visible()

    page.wait_for_url("**/dashboard", timeout=5000)


@pytest.mark.e2e
def test_login_invalid_password(page: Page, base_url, test_user):

    page.goto(f"{base_url}/login")

    page.get_by_label("Username").fill(test_user.username)
    page.get_by_label("Password").fill("WrongPass123!")

    page.get_by_role("button", name="Sign in").click()

    expect(page.locator("#errorAlert")).to_be_visible()


@pytest.mark.e2e
def test_login_nonexistent_user(page: Page, base_url):

    page.goto(f"{base_url}/login")

    page.get_by_label("Username").fill("nonexistent_user")
    page.get_by_label("Password").fill("SecurePass123!")

    page.get_by_role("button", name="Sign in").click()

    expect(page.locator("#errorAlert")).to_be_visible()

@pytest.mark.e2e
def test_login_remember_me(page: Page, base_url, e2e_test_user):

    page.goto(f"{base_url}/login")

    page.get_by_label("Username").fill(e2e_test_user.username)
    page.get_by_label("Password").fill("TestPass123!")

    page.get_by_label("Remember me").check()

    page.get_by_role("button", name="Sign in").click()

    expect(page.locator("#successAlert")).to_be_visible()

    page.wait_for_url("**/dashboard", timeout=5000)

    # Verify that Remember Me was saved in localStorage.
    expect(page).to_have_url(f"{base_url}/dashboard")

    remember_login = page.evaluate(
        "() => localStorage.getItem('remember_login')"
    )

    remembered_username = page.evaluate(
        "() => localStorage.getItem('remembered_username')"
    )

    assert remember_login == "true"
    assert remembered_username == e2e_test_user.username


@pytest.mark.e2e
def test_login_remember_me_unchecked(page: Page, base_url, e2e_test_user):

    page.goto(f"{base_url}/login")

    # Set previously remembered credentials.
    page.evaluate("""() => {
        localStorage.setItem('remember_login', 'true');
        localStorage.setItem('remembered_username', 'olduser');
    }""")

    page.reload()

    # Enter valid credentials for the test user.
    page.get_by_label("Username").fill(e2e_test_user.username)
    page.get_by_label("Password").fill("TestPass123!")

    # Ensure Remember me is unchecked.
    page.get_by_label("Remember me").uncheck()

    page.get_by_role("button", name="Sign in").click()

    # Verify successful login.
    expect(page.locator("#successAlert")).to_be_visible()
