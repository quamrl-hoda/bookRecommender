# # src/auth.py

# import random
# import string
# import time
# import streamlit as st


# def generate_otp(length: int = 6) -> str:
#     return "".join(random.choices(string.digits, k=length))


# def init_auth_state():
#     if "auth" not in st.session_state:
#         st.session_state["auth"] = {
#             "is_authenticated": False,
#             "email": None,
#             "otp": None,
#             "otp_expiry": None,
#         }


# def send_otp(email: str):
#     """
#     Demo OTP sender: generates OTP and stores it in session.
#     In production, you'd send this via email or SMS.
#     """
#     otp = generate_otp()
#     expiry = time.time() + 300  # 5 minutes
#     st.session_state["auth"].update(
#         {"email": email, "otp": otp, "otp_expiry": expiry}
#     )
#     # DEMO: show OTP on screen
#     st.info(f"Demo OTP for {email}: **{otp}** (valid for 5 minutes)")


# def verify_otp(user_otp: str) -> bool:
#     auth = st.session_state.get("auth", {})
#     if not auth.get("otp") or not auth.get("otp_expiry"):
#         return False
#     if time.time() > auth["otp_expiry"]:
#         st.error("OTP expired. Please request a new one.")
#         return False
#     if user_otp.strip() == auth["otp"]:
#         auth["is_authenticated"] = True
#         st.success("Logged in successfully!")
#         return True
#     st.error("Invalid OTP.")
#     return False


# # Placeholder for Google OAuth integration (scaffold only)
# def google_oauth_login_button():
#     """
#     Placeholder UI for Google OAuth login.
#     Proper OAuth requires additional setup (redirect URIs, secrets).
#     """
#     st.info("Google OAuth login is a placeholder here. Integrate with "
#             "`streamlit-authenticator` or an OAuth library for production.")
#     st.button("Continue with Google (demo)")
