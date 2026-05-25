from app.utils.security import hash_password, verify_password

# 1. Test a standard password
print("--- Test 1: Standard Password ---")
p1 = "ShortPass123"
h1 = hash_password(p1)
print(f"Match: {verify_password(p1, h1)}")

# 2. Test a password that is EXACTLY 72 characters
print("\n--- Test 2: 72 Character Password ---")
p2 = "a" * 72
h2 = hash_password(p2)
print(f"Match: {verify_password(p2, h2)}")

# 3. Test a password that is OVER the limit (Should NOT crash now)
print("\n--- Test 3: 100 Character Password ---")
p3 = "b" * 100
try:
    h3 = hash_password(p3)
    print(f"Match: {verify_password(p3, h3)}")
    print("Success: Truncation worked and prevented the crash!")
except ValueError as e:
    print(f"FAIL: Still crashing with error: {e}")