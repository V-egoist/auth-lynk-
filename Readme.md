# Auth Lynk 🛡️

Auth Lynk is a production-grade, highly secure, centralized Authentication and Identity Platform built with **FastAPI** and **MySQL**. 

Adhering strictly to a **One Backend Rule**, this centralized API architecture is engineered to power both a React Web Frontend and a mobile Flutter Frontend simultaneously without changing a single line of backend business logic.

---

## 🚀 Key Features

* **Strict Input Validation:** Powered by Pydantic schemas protecting against malformed JSON data payloads.
* **Dual-Layer Hashing:** Cryptographically secure password and OTP storage using `passlib[bcrypt]`.
* **Live Email Delivery:** Real-world outbound OTP distribution via a customized **Brevo SMTP** relay network integration.
* **Database-Backed Session Tracking:** Secure tracking of active user logins with structural device parsing (**Zero External Dependencies**).
* **Advanced Security Checkpoints:** Real-time **Token Rotation** logic for 7-day Refresh Tokens alongside short-lived 30-minute stateless JWT Access Tokens.
* **Remote Session Revocation:** Server-side `is_revoked` blacklisting capabilities for immediate, secure logouts.

---

## 🛠️ Tech Stack & Environment

* **Backend Engine:** FastAPI (Python 3.10+)
* **Database / ORM:** MySQL 8.0+ via SQLAlchemy Core
* **Development Environment:** Ubuntu Linux via Windows Subsystem for Linux (WSL)
* **Email Gateway:** Brevo SMTP Network Protocol

---

## 📋 Architectural System Flow

The platform handles traffic via a precise, chronological multi-step security gate:

1. **The Registration Gate (`POST /auth/register`):** Validates payload formatting, checks database duplicates, salts/hashes plain-text passwords, and vaults a secondary hashed 6-digit verification OTP.
2. **The Live Dispatch:** Connects over secure TLS Port 587 to drop a live HTML-rendered verification email directly into the user's personal inbox.
3. **The Verification Checkpoint (`POST /auth/verify-otp`):** Targets the newest unexpired OTP token, safely cross-references the incoming string against the vaulted DB hash, increments lock-out attempt counters on failure, and marks the profile as `ACTIVE`.
4. **Session Initialization & Login (`POST /auth/login`):** Validates active credentials, issues a short-lived access JWT, cryptographically generates a raw 64-character hex token, hashes it into the `sessions` table alongside parsed hardware string tags (e.g., `"Chrome on Windows"`), and drops the raw values down to the client layout.
5. **The Silent Refresh Loop (`POST /auth/refresh`):** Runs deep multi-conditional validity checks (Existence, Expiration, Revocation). On clearance, it triggers an immediate token rotation, swapping the database hash in-place and returning new credentials.
6. **The Kill Switch (`POST /auth/logout`):** Flips an immediate server-side `is_revoked = True` status flag, permanently bricking that token family line from accessing future refresh pipelines.

---

## 💻 Local Setup & Installation

### 1. Clone the repository
```bash
git clone [https://github.com/YOUR_USERNAME/auth-lynk.git](https://github.com/YOUR_USERNAME/auth-lynk.git)
cd auth-lynk